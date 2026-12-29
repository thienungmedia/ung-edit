// Nơi để công cụ kèm app, và môi trường chạy cho mọi tiến trình con.
const path = require("node:path"), fs = require("node:fs"), os = require("node:os");
const WIN = process.platform === "win32", PLAT = WIN ? "win-x64" : "mac-" + process.arch;
function layout({ resources, userData, dev }) {
  const vendor = dev ? path.join(dev, "vendor", PLAT) : path.join(resources, "vendor"), common = dev ? path.join(dev, "vendor", "common") : path.join(resources, "vendor-common");
  const shell = WIN ? "chrome-headless-shell-win64/chrome-headless-shell.exe" : "chrome-headless-shell-mac-arm64/chrome-headless-shell";
  const e = WIN ? ".exe" : "";
  return { vendor, common, userData, node: path.join(vendor, "node", "node" + e), ffmpeg: path.join(vendor, "ffmpeg", "ffmpeg" + e), ffprobe: path.join(vendor, "ffmpeg", "ffprobe" + e),
    python: WIN ? path.join(vendor, "python", "python.exe") : path.join(vendor, "python", "bin", "python3.12"), hfJs: path.join(vendor, "hf", "node_modules", "hyperframes", "bin", "hyperframes.mjs"),
    puppeteer: path.join(vendor, "hf", "node_modules", "puppeteer-core"), chrome: path.join(vendor, "chrome", shell), whisper: path.join(vendor, "whisper", "whisper-cli" + e),
    whisperModel: path.join(common, "models", "ggml-large-v3-turbo-q5_0.bin"), matteModel: path.join(common, "models", "u2net_human_seg.onnx"),
    skillShipped: dev ? path.join(dev, "skill") : path.join(resources, "skill"), templatesShipped: dev ? path.join(dev, "templates") : path.join(resources, "templates"), cache: path.join(userData, "hf-cache") };
}
function env(L, base = process.env) {
  const sep = WIN ? ";" : ":", out = { ...base };
  for (const k of Object.keys(out)) if (/^(ELECTRON_|NODE_OPTIONS$|CLAUDECODE$|CLAUDE_CODE_|PYTHONHOME$|PYTHONPATH$)/.test(k)) delete out[k];
  const pk = Object.keys(out).find((k) => k.toUpperCase() === "PATH") || "PATH";
  const dirs = [path.join(L.vendor, "bin"), path.dirname(L.ffmpeg), ...(WIN ? [path.dirname(L.python)] : []), path.dirname(L.node)];
  out[pk] = [...dirs, out[pk] || "", ...(WIN ? [] : ["/usr/bin", "/bin", "/usr/sbin", "/sbin"])].join(sep);
  return Object.assign(out, { UNG_NODE: L.node, UNG_HF_JS: L.hfJs, UNG_WHISPER_MODEL: L.whisperModel, HYPERFRAMES_WHISPER_PATH: L.whisper, HYPERFRAMES_BROWSER_PATH: L.chrome, HYPERFRAMES_FFMPEG_PATH: L.ffmpeg, HYPERFRAMES_FFPROBE_PATH: L.ffprobe,
    HYPERFRAMES_PUPPETEER_CORE: L.puppeteer, CHROME: L.chrome, HYPERFRAMES_PYTHON: L.python, HYPERFRAMES_CACHE_DIR: L.cache, HYPERFRAMES_NO_TELEMETRY: "1", DO_NOT_TRACK: "1", HYPERFRAMES_NO_UPDATE_CHECK: "1", HYPERFRAMES_NO_AUTO_INSTALL: "1", HYPERFRAMES_SKIP_SKILLS: "1",
    PYTHONUTF8: "1", PYTHONDONTWRITEBYTECODE: "1", PYTHONNOUSERSITE: "1" });
}
// Model tách nền phải nằm trong bộ nhớ đệm riêng của bộ dựng hình.
function seedCache(L) {
  const d = path.join(L.cache, "background-removal", "models"), f = path.join(d, "u2net_human_seg.onnx");
  if (fs.existsSync(f) || !fs.existsSync(L.matteModel)) return; fs.mkdirSync(d, { recursive: true, mode: 0o700 }); fs.chmodSync(L.cache, 0o700);
  fs.copyFileSync(L.matteModel, f + ".part", fs.constants.COPYFILE_FICLONE); fs.renameSync(f + ".part", f);
}
const missing = (L) => ["node", "ffmpeg", "ffprobe", "python", "hfJs", "chrome", "whisper", "whisperModel", "matteModel"].filter((k) => !fs.existsSync(L[k]));
module.exports = { WIN, PLAT, layout, env, seedCache, missing, home: os.homedir() };
