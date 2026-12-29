// Xem trước và xuất file.
const { spawn } = require("node:child_process"), fs = require("node:fs"), path = require("node:path"), { killTree } = require("./claude.js"), { safeName } = require("./store.js");
const PRESET = { "9:16": ["portrait", "portrait-4k", [720, 1280], [1080, 1920], [2160, 3840]], "16:9": ["landscape", "landscape-4k", [1280, 720], [1920, 1080], [3840, 2160]], "1:1": ["square", "square-4k", [720, 720], [1080, 1080], [2160, 2160]] };
const Q = { nhe: { h264: 24, h265: 27, preset: "medium", a: "160k" }, chuan: { h264: 19, h265: 22, preset: "medium", a: "256k" }, cao: { h264: 14, h265: 17, preset: "slow", a: "320k" } };
const LOUD = "loudnorm=I=-14:TP=-1.5:LRA=11";
function plan({ aspect, size = "1080", fps = 25, codec = "h264", quality = "chuan", alpha = false }) {
  const P = PRESET[aspect]; if (!P) throw new Error("Tỉ lệ khung không hợp lệ."); if (!["720", "1080", "4k"].includes(size) || ![25, 30, 60].includes(fps) || !["h264", "h265", "prores"].includes(codec) || !Q[quality]) throw new Error("Tuỳ chọn xuất không hợp lệ.");
  const dim = size === "720" ? P[2] : size === "4k" ? P[4] : P[3], q = Q[quality]; alpha = alpha && codec === "prores"; const mov = codec !== "h264";
  const render = ["render", "--fps", String(fps), "--resolution", size === "4k" ? P[1] : P[0], ...(alpha ? ["--format", "mov", "--prores-profile", "4444"] : mov ? ["--format", "mov", "--prores-profile", "hq"] : size === "720" ? ["--quality", "delivery", "--crf", "12"] : ["--quality", "delivery", "--crf", String(q.h264)])];
  const scale = size === "720" ? ["-vf", `scale=${dim[0]}:${dim[1]}:flags=lanczos`] : [];
  let v; if (codec === "h264") v = size === "720" ? [...scale, "-c:v", "libx264", "-crf", String(q.h264), "-preset", q.preset, "-pix_fmt", "yuv420p"] : ["-c:v", "copy"];
  else if (codec === "h265") v = [...scale, "-c:v", "libx265", "-crf", String(q.h265), "-preset", q.preset, "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1", "-x265-params", "log-level=error"];
  else v = size === "720" ? [...scale, "-c:v", "prores_ks", "-profile:v", alpha ? "4" : "3", "-pix_fmt", alpha ? "yuva444p10le" : "yuv422p10le"] : ["-c:v", "copy"];
  return { render, video: v, audio: codec === "prores" ? ["-c:a", "pcm_s24le"] : ["-c:a", "aac", "-b:a", q.a], mid: mov ? ".mov" : ".mp4", ext: codec === "prores" ? ".mov" : ".mp4", dim };
}
function exec(bin, args, { cwd, env, onLine, job }) {
  return new Promise((res, rej) => {
    if (job?.stopped) return rej(new Error("Đã dừng.")); const p = spawn(bin, args, { cwd, env, detached: process.platform !== "win32", windowsHide: true }); if (job) job.p = p; let tail = "";
    const on = (d) => { tail = (tail + d).slice(-6000); if (onLine) for (const l of String(d).split(/[\r\n]+/)) if (l) onLine(l); }; p.stdout.setEncoding("utf8").on("data", on); p.stderr.setEncoding("utf8").on("data", on);
    p.on("error", rej); p.on("close", (c) => (job?.stopped ? rej(new Error("Đã dừng.")) : c === 0 ? res(tail) : rej(Object.assign(new Error(tail.trim().split("\n").slice(-6).join("\n") || `mã ${c}`), { tail }))));
  });
}
const pct = (l) => { const m = [...l.matchAll(/(\d{1,3}(?:\.\d+)?)\s*%/g)].pop(); return m ? Math.min(100, +m[1]) : null; };
async function probe(L, env, f) { const d = JSON.parse(await exec(L.ffprobe, ["-v", "error", "-show_streams", "-show_format", "-of", "json", f], { env })); const v = d.streams.find((s) => s.codec_type === "video"); return { w: v?.width, h: v?.height, fps: v ? v.avg_frame_rate.split("/").reduce((a, b) => a / b) : 0, codec: v?.codec_name, pix: v?.pix_fmt, audio: d.streams.some((s) => s.codec_type === "audio"), dur: +d.format.duration, size: +d.format.size }; }
async function loud(L, env, f, job) { const t = await exec(L.ffmpeg, ["-nostdin", "-hide_banner", "-nostats", "-i", f, "-vn", "-af", LOUD + ":print_format=json", "-f", "null", "-"], { env, job }); const m = JSON.parse(t.match(/\{[^{}]*"input_i"[^{}]*\}/)[0]); return /inf/.test(m.input_i) ? null : `${LOUD}:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true`; }
const hf = (L, a, o) => exec(L.node, [L.hfJs, ...a], o);
async function preview(L, env, work, aspect, out, on, job) { // bản nháp nhẹ để xem trong app
  fs.mkdirSync(path.dirname(out), { recursive: true }); const t = out.replace(/\.mp4$/, ".part.mp4");
  await hf(L, ["render", "--fps", "25", "--resolution", PRESET[aspect][0], "--quality", "draft", "-o", t], { cwd: work, env, job, onLine: (l) => { const p = pct(l); if (p !== null) on?.(p); } }); fs.renameSync(t, out);
  const d = (await probe(L, env, out)).dur; await exec(L.ffmpeg, ["-nostdin", "-v", "error", "-y", "-ss", String(Math.min(d * .35, 6)), "-i", out, "-frames:v", "1", "-vf", "scale=360:-2", out.replace(/\.mp4$/, ".jpg")], { env, job }); return d;
}
async function exportFilm(L, env, { work, aspect, name, dir, opts }, on, job) {
  const P = plan({ aspect, ...opts }); fs.mkdirSync(dir, { recursive: true }); fs.mkdirSync(path.join(work, "renders"), { recursive: true }); const mid = path.join(work, "renders", `_xuat-${Date.now()}${P.mid}`);
  try {
    on("Đang dựng hình", 0); await hf(L, [...P.render, "-o", mid], { cwd: work, env, job, onLine: (l) => { const p = pct(l); if (p !== null) on("Đang dựng hình", p * .85); } });
    const m = await probe(L, env, mid); on("Đang cân âm lượng", 86); const af = m.audio ? await loud(L, env, mid, job) : null;
    let out = path.join(dir, safeName(name) + P.ext), k = 2; while (fs.existsSync(out)) out = path.join(dir, `${safeName(name)} (${k++})${P.ext}`); const part = out + ".part" + P.ext;
    try { await exec(L.ffmpeg, ["-nostdin", "-hide_banner", "-stats", "-loglevel", "error", "-y", "-i", mid, "-map", "0:v:0", ...(m.audio ? ["-map", "0:a:0"] : []), ...P.video, ...(m.audio ? [...(af ? ["-af", af] : []), "-ar", "48000", ...P.audio] : []), "-movflags", "+faststart", part], { env, job, onLine: (l) => { const t = l.match(/time=(\d+):(\d+):([\d.]+)/); if (t) on("Đang ghi file", 87 + 12 * Math.min(1, (t[1] * 3600 + t[2] * 60 + +t[3]) / m.dur)); } }); fs.renameSync(part, out); } finally { fs.rmSync(part, { force: true }); }
    return { out, ...(await probe(L, env, out)) };
  } finally { fs.rmSync(mid, { force: true }); }
}
const stop = (job) => { job.stopped = true; killTree(job.p); };
module.exports = { plan, preview, exportFilm, stop, probe, exec, pct };
