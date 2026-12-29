// Dự án và video trên đĩa: <thư viện>/<dự án>/project.json, <dự án>/<video>/video.json
const fs = require("node:fs"), path = require("node:path"), { randomUUID } = require("node:crypto");
const read = (f, d) => { try { return JSON.parse(fs.readFileSync(f, "utf8")); } catch { return d; } };
const write = (f, o) => { const t = `${f}.${process.pid}.tmp`; fs.writeFileSync(t, JSON.stringify(o, null, 1)); fs.renameSync(t, f); };
const RESERVED = /^(con|prn|aux|nul|com\d|lpt\d)$/i;
function safeName(n) { let s = String(n || "").normalize("NFC").replace(/[<>:"/\\|?*\u0000-\u001f]/g, " ").replace(/\s+/g, " ").trim().slice(0, 60).replace(/[. ]+$/, ""); if (!s || RESERVED.test(s)) s = "Không tên" + (s ? " " + s : ""); return s; }
function freeDir(root, name) { const b = safeName(name); let d = path.join(root, b), k = 2; while (fs.existsSync(d)) d = path.join(root, `${b} (${k++})`); return d; }
const VIDEO_EXT = /\.(mp4|mov|m4v|mkv|webm|avi|mts|mxf)$/i, AUDIO_EXT = /\.(mp3|wav|m4a|aac|flac|ogg)$/i, IMAGE_EXT = /\.(png|jpe?g|webp|svg|heic)$/i;
const kindOf = (f) => (VIDEO_EXT.test(f) ? "video" : AUDIO_EXT.test(f) ? "audio" : IMAGE_EXT.test(f) ? "image" : "other");
// Mở thư mục thành danh sách clip, ảnh, nhạc bên trong (cả thư mục con). File lẻ giữ nguyên để báo nếu không dùng được.
async function expand(paths, max = 3000) {
  const out = [], put = (f, size) => { if (out.length >= max) throw new Error(`Thư mục có hơn ${max} file. Chọn thư mục nhỏ hơn giúp mình.`); out.push({ path: f, name: path.basename(f), kind: kindOf(f), size }); };
  const dir = async (d) => { const es = await fs.promises.readdir(d, { withFileTypes: true }); es.sort((a, b) => a.name.localeCompare(b.name, "vi", { numeric: true })); for (const e of es) { if (e.name.startsWith(".")) continue; const f = path.join(d, e.name); if (e.isDirectory()) await dir(f); else if (e.isFile() && kindOf(f) !== "other") put(f, (await fs.promises.stat(f)).size); } };
  for (const p of paths) { const st = await fs.promises.stat(p); if (st.isDirectory()) await dir(p); else if (st.isFile()) put(p, st.size); } return out;
}
class Store {
  constructor(root) { this.root = root; fs.mkdirSync(root, { recursive: true }); this.index = new Map(); this.scan(); }
  scan() {
    this.index.clear(); const out = [];
    for (const d of fs.readdirSync(this.root, { withFileTypes: true })) {
      if (!d.isDirectory()) continue; const dir = path.join(this.root, d.name), p = read(path.join(dir, "project.json")); if (!p?.id) continue;
      this.index.set(p.id, dir); const videos = [];
      for (const e of fs.readdirSync(dir, { withFileTypes: true })) { if (!e.isDirectory()) continue; const vd = path.join(dir, e.name), v = read(path.join(vd, "video.json")); if (v?.id) { this.index.set(v.id, vd); videos.push({ id: v.id, name: v.name, genre: v.genre, updated: v.updated, versions: v.versions?.length || 0, thumb: v.thumb || null }); } }
      out.push({ ...p, videos: videos.sort((a, b) => b.updated - a.updated) });
    }
    return out.sort((a, b) => b.updated - a.updated);
  }
  dir(id) { const d = this.index.get(id) || (this.scan(), this.index.get(id)); if (!d) throw new Error("Không tìm thấy dự án hoặc video này."); return d; }
  createProject(name) { const dir = freeDir(this.root, name); fs.mkdirSync(dir); const p = { id: randomUUID(), name: String(name || "").trim() || path.basename(dir), created: Date.now(), updated: Date.now() }; write(path.join(dir, "project.json"), p); this.index.set(p.id, dir); return { ...p, videos: [] }; }
  createVideo(projectId, o) {
    const pd = this.dir(projectId), dir = freeDir(pd, o.name || "Video"); for (const s of ["source", "work", "versions"]) fs.mkdirSync(path.join(dir, s), { recursive: true });
    const v = { id: randomUUID(), projectId, name: String(o.name || "").trim() || path.basename(dir), genre: o.genre || "khac", customGenre: String(o.customGenre || "").slice(0, 400), templateId: o.templateId || null, aspect: ["9:16", "16:9", "1:1"].includes(o.aspect) ? o.aspect : "9:16", script: String(o.script || "").slice(0, 40000), sources: [], messages: [], versions: [], current: null, sessionId: null, created: Date.now(), updated: Date.now() };
    write(path.join(dir, "video.json"), v); this.index.set(v.id, dir); this.touchProject(pd); return v;
  }
  touchProject(pd) { const f = path.join(pd, "project.json"), p = read(f); if (p) write(f, { ...p, updated: Date.now() }); }
  video(id) { const v = read(path.join(this.dir(id), "video.json")); if (!v) throw new Error("File thông tin video bị hỏng."); return v; }
  update(id, fn) { const f = path.join(this.dir(id), "video.json"), v = this.video(id), r = fn(v) || v; r.updated = Date.now(); write(f, r); return r; }
  rename(id, name) { const n = String(name || "").trim(); if (!n) throw new Error("Tên không được để trống."); const d = this.dir(id), pf = path.join(d, "project.json"); if (fs.existsSync(pf)) { write(pf, { ...read(pf), name: n, updated: Date.now() }); return; } this.update(id, (v) => { v.name = n; }); }
  async addSources(id, files, onEach) {
    const dir = path.join(this.dir(id), "source"), added = [];
    for (const f of files) {
      const st = await fs.promises.stat(f); if (!st.isFile()) continue; const kind = kindOf(f); if (kind === "other") { added.push({ skipped: path.basename(f) }); continue; }
      const { name, ext } = path.parse(f); let out = path.join(dir, safeName(name) + ext.toLowerCase()), k = 2; while (fs.existsSync(out)) out = path.join(dir, `${safeName(name)} (${k++})${ext.toLowerCase()}`);
      onEach?.(path.basename(f)); await fs.promises.copyFile(f, out, fs.constants.COPYFILE_FICLONE); added.push({ name: path.basename(out), kind, size: st.size });
    }
    const ok = added.filter((x) => !x.skipped); if (ok.length) this.update(id, (v) => { v.sources.push(...ok); }); return added;
  }
  removeSource(id, name) { const f = path.join(this.dir(id), "source", path.basename(name)); this.update(id, (v) => { const i = v.sources.findIndex((s) => s.name === name); if (i >= 0 && i < (v.sentSources || 0)) v.sentSources--; v.sources = v.sources.filter((s) => s.name !== name); }); return f; }
}
module.exports = { Store, expand, safeName, kindOf, read, write };
