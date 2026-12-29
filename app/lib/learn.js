// Quy tắc học được, tách riêng theo tài khoản Claude (chỉ lưu mã băm, nằm trên máy người dùng).
const fs = require("node:fs"), path = require("node:path"), { randomUUID } = require("node:crypto"), { read, write } = require("./store.js");
const norm = (s) => String(s || "").normalize("NFC").replace(/\s+/g, " ").trim();
class Learn {
  constructor(dir) { this.dir = dir; fs.mkdirSync(dir, { recursive: true }); }
  file(acc) { if (!/^[a-f0-9]{24}$/.test(acc || "")) throw new Error("Chưa biết tài khoản Claude nào đang dùng."); return path.join(this.dir, acc + ".json"); }
  list(acc) { return read(this.file(acc), { rules: [] }).rules; }
  save(acc, rules) { write(this.file(acc), { rules }); return rules; }
  add(acc, items, from = {}) {
    const rules = this.list(acc), added = [];
    for (const x of Array.isArray(items) ? items : []) { const text = norm(x?.rule ?? x?.text).slice(0, 500); if (text.length < 6 || rules.some((r) => norm(r.text).toLowerCase() === text.toLowerCase())) continue; const r = { id: randomUUID(), text, quote: norm(x.quote).slice(0, 300), genre: x.genre && x.genre !== "all" ? String(x.genre) : "all", on: true, created: Date.now(), from: from.name || "" }; rules.push(r); added.push(r); }
    if (added.length) this.save(acc, rules); return added;
  }
  edit(acc, id, patch) { return this.save(acc, this.list(acc).map((r) => (r.id === id ? { ...r, ...("text" in patch && norm(patch.text) ? { text: norm(patch.text).slice(0, 500) } : {}), ...("on" in patch ? { on: !!patch.on } : {}), ...("genre" in patch ? { genre: String(patch.genre) } : {}) } : r))); }
  remove(acc, id) { return this.save(acc, this.list(acc).filter((r) => r.id !== id)); }
  forPrompt(acc, genre) { return this.list(acc).filter((r) => r.on && (r.genre === "all" || r.genre === genre)).slice(-120).map((r) => `- ${r.text}`).join("\n"); }
}
module.exports = { Learn };
