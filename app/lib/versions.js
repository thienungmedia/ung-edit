// Mỗi lần sửa = một bản chụp thư mục work/. File không đổi được nối cứng từ bản trước nên không tốn thêm chỗ.
const fs = require("node:fs"), path = require("node:path"), { createHash } = require("node:crypto");
const SKIP = new Set(["renders", "node_modules", ".hyperframes", ".ung-timeline", ".DS_Store", "tmp", "snapshots", ".git", ".ung"]);
// Thư mục/file bắt đầu bằng dấu chấm là file tạm của công cụ (ví dụ .transcode-cache do trình xem trước tạo), không phải phim.
const temp = (name) => name.startsWith(".") || SKIP.has(name), film = (f) => !f.r.split("/").some(temp);
function list(root, rel = "", out = []) { for (const e of fs.readdirSync(path.join(root, rel), { withFileTypes: true })) { if (temp(e.name)) continue; const r = rel ? rel + "/" + e.name : e.name; if (e.isDirectory()) list(root, r, out); else if (e.isFile()) { const s = fs.statSync(path.join(root, r)); out.push({ r, size: s.size, m: Math.round(s.mtimeMs) }); } } return out; }
const sig = (files) => createHash("sha1").update(files.map((f) => `${f.r}|${f.size}|${f.m}`).sort().join("\n")).digest("hex");
const signature = (work) => (fs.existsSync(work) ? sig(list(work)) : "");
const MAN = "manifest.json";
function snapshot(work, versionsDir, n) {
  const files = list(work), dir = path.join(versionsDir, "v" + n), tmp = dir + ".part"; fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp + "/files", { recursive: true });
  let prev = new Map(), pd = null;
  for (let k = n - 1; k > 0 && !pd; k--) { const d = path.join(versionsDir, "v" + k); if (fs.existsSync(path.join(d, MAN))) { pd = d; prev = new Map(JSON.parse(fs.readFileSync(path.join(d, MAN))).map((f) => [f.r, f])); } }
  for (const f of files) {
    const o = path.join(tmp, "files", f.r), p = prev.get(f.r); fs.mkdirSync(path.dirname(o), { recursive: true });
    if (p && p.size === f.size && p.m === f.m) try { fs.linkSync(path.join(pd, "files", f.r), o); continue; } catch { /* ổ không hỗ trợ nối cứng: chép */ }
    fs.copyFileSync(path.join(work, f.r), o, fs.constants.COPYFILE_FICLONE);
  }
  fs.writeFileSync(path.join(tmp, MAN), JSON.stringify(files)); fs.renameSync(tmp, dir); return dir;
}
// work/ có đúng là phim của bản này không: so nội dung, không chỉ so giờ sửa.
function same(work, vdir) {
  let old; try { old = JSON.parse(fs.readFileSync(path.join(vdir, MAN))).filter(film); } catch { return false; } const now = list(work), m = new Map(old.map((f) => [f.r, f])); if (now.length !== old.length) return false;
  return now.every((f) => { const o = m.get(f.r); if (!o || o.size !== f.size) return false; if (o.m === f.m) return true; try { return fs.readFileSync(path.join(work, f.r)).equals(fs.readFileSync(path.join(vdir, "files", f.r))); } catch { return false; } });
}
function restore(work, vdir) {
  const files = JSON.parse(fs.readFileSync(path.join(vdir, MAN))).filter(film), keep = new Set(files.map((f) => f.r));
  for (const f of files) { const o = path.join(work, f.r); try { const s = fs.statSync(o); if (s.size === f.size && Math.round(s.mtimeMs) === f.m) continue; } catch { /* chưa có */ } fs.mkdirSync(path.dirname(o), { recursive: true }); fs.copyFileSync(path.join(vdir, "files", f.r), o + ".part", fs.constants.COPYFILE_FICLONE); fs.renameSync(o + ".part", o); fs.utimesSync(o, new Date(), new Date(f.m)); }
  for (const f of list(work)) if (!keep.has(f.r)) fs.rmSync(path.join(work, f.r));
}
module.exports = { signature, snapshot, restore, same, list };
