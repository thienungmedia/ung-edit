// Gói cập nhật (mã app, giao diện, kỹ năng, mẫu) do chủ app ký. Người dùng chỉ nhận gói đúng chữ ký và mới hơn.
const fs = require("node:fs"), path = require("node:path"), zlib = require("node:zlib"), crypto = require("node:crypto");
const REPO = "thienungmedia/ung-edit-cap-nhat", FEED = process.env.UNG_FEED || `https://github.com/${REPO}/releases/latest/download/`; // UNG_FEED chỉ để thử; gói vẫn phải đúng chữ ký
const keyFile = path.join(__dirname, "..", "assets", "owner.pub.pem"); const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");
const body = (m) => Buffer.from(JSON.stringify([m.version, m.sha256, m.size, m.notes, m.minApp, m.created]));
const verify = (m, pub = fs.readFileSync(keyFile)) => { try { return Number.isInteger(m.version) && crypto.verify(null, body(m), pub, Buffer.from(m.sig, "base64")); } catch { return false; } };
const sign = (m, priv) => ({ ...m, sig: crypto.sign(null, body(m), priv).toString("base64") });
function walk(root, rel = "", out = []) { for (const e of fs.readdirSync(path.join(root, rel), { withFileTypes: true })) { if (e.name === ".DS_Store" || e.name === "__pycache__") continue; const r = rel ? rel + "/" + e.name : e.name; if (e.isDirectory()) walk(root, r, out); else if (e.isFile()) out.push(r); } return out.sort(); }
function pack(dirs) { const files = {}; for (const [k, d] of Object.entries(dirs)) if (fs.statSync(d).isFile()) files[k] = fs.readFileSync(d).toString("base64"); else for (const r of walk(d)) files[k + "/" + r] = fs.readFileSync(path.join(d, r)).toString("base64"); return zlib.gzipSync(JSON.stringify(files), { level: 9 }); }
const goodPath = (r) => /^(skill|templates|ui|code)\//.test(r) && !r.split("/").some((x) => x === ".." || x === "" || x === ".") && !/[\\:\0]/.test(r);
function unpack(buf, dir) { const f = JSON.parse(zlib.gunzipSync(buf, { maxOutputLength: 1 << 30 })); if (!Object.keys(f).every(goodPath)) throw new Error("Gói có đường dẫn lạ."); for (const [r, b] of Object.entries(f)) { const o = path.join(dir, r); fs.mkdirSync(path.dirname(o), { recursive: true }); fs.writeFileSync(o, Buffer.from(b, "base64")); } }
class Packs {
  constructor(dir, shipped, pub, on) { this.on = on; this.dir = dir; this.shipped = shipped; this.pub = pub; fs.mkdirSync(dir, { recursive: true }); }
  newest() { return fs.readdirSync(this.dir).filter((n) => /^\d+$/.test(n) && fs.existsSync(path.join(this.dir, n, "ok.json"))).map(Number).reduce((a, b) => Math.max(a, b), this.shipped.version); }
  // Gói đang chạy được chốt lúc mở app; gói tải thêm chỉ dùng từ lần mở sau, để mã, giao diện và kỹ năng luôn cùng một bản.
  active() { const v = this.on ?? this.newest(); return v > this.shipped.version ? { version: v, skill: path.join(this.dir, String(v), "skill"), templates: path.join(this.dir, String(v), "templates"), ui: path.join(this.dir, String(v), "ui") } : this.shipped; }
  async check(appVersion, get = (u) => fetch(u, { signal: AbortSignal.timeout(20000) })) {
    const r = await get(FEED + "pack.json"); if (r.status === 404) return null; if (!r.ok) throw new Error("Chưa kiểm tra được bản cập nhật."); const m = await r.json();
    if (!verify(m, this.pub)) throw new Error("Bản cập nhật không đúng chữ ký của chủ app nên đã bị bỏ qua."); if (m.version <= this.newest()) return null; if (cmp(m.minApp, appVersion) > 0) return { ...m, needApp: true }; return m;
  }
  async install(m, get = (u) => fetch(u, { signal: AbortSignal.timeout(1800000) }), step = () => {}) {
    if (!verify(m, this.pub) || m.version <= this.newest()) throw new Error("Bản cập nhật không hợp lệ."); const r = await get(FEED + "pack.bin"); if (!r.ok) throw new Error("Tải bản cập nhật không thành công."); let b; if (r.body) { const p = []; let n = 0; for await (const c of r.body) { n += c.length; if (n > m.size) break; p.push(c); step(n / m.size); } b = Buffer.concat(p); } else b = Buffer.from(await r.arrayBuffer()); if (b.length !== m.size || sha(b) !== m.sha256) throw new Error("File cập nhật tải về không khớp, đã bỏ.");
    const d = path.join(this.dir, String(m.version)), t = d + ".part"; fs.rmSync(t, { recursive: true, force: true }); unpack(b, t); fs.writeFileSync(path.join(t, "ok.json"), JSON.stringify(m)); fs.rmSync(d, { recursive: true, force: true }); fs.renameSync(t, d); return { version: m.version, dir: d };
  }
}
function cmp(a, b) { const x = String(a || "0").split(".").map(Number), y = String(b || "0").split(".").map(Number); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0); return 0; }
function diff(a, b) { const h = (d) => new Map(walk(d).map((r) => [r, sha(fs.readFileSync(path.join(d, r)))])), x = h(a), y = h(b); return { them: [...y.keys()].filter((k) => !x.has(k)), sua: [...y.keys()].filter((k) => x.has(k) && x.get(k) !== y.get(k)), bo: [...x.keys()].filter((k) => !y.has(k)) }; }
module.exports = { Packs, verify, sign, pack, unpack, sha, cmp, diff, walk, REPO, FEED };
