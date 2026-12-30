// Chọn bộ mã để chạy: gói cập nhật mới nhất đã tải, hoặc bản kèm trong app. Gói nào mở 2 lần không lên được thì bỏ, quay về bản trước.
const fs = require("node:fs"), path = require("node:path"), { cmp } = require("./update.js");
const read = (f) => { try { return JSON.parse(fs.readFileSync(f)); } catch { return null; } };
function choose(dir, shipped, shell) {
  let all = []; try { all = fs.readdirSync(dir).filter((n) => /^\d+$/.test(n)).map(Number).filter((n) => n > shipped).sort((a, b) => b - a); } catch { /* chưa có gói nào */ }
  const f = path.join(dir, "dang-mo.json"), t = read(f);
  for (const v of all) {
    const d = path.join(dir, String(v)), ok = read(path.join(d, "ok.json")); if (!ok || cmp(ok.minApp, shell) > 0 || fs.existsSync(path.join(d, "hong")) || !fs.existsSync(path.join(d, "code", "main.js"))) continue;
    const n = t?.v === v ? t.n : 0; if (n >= 2) { bad(dir, v); continue; }
    fs.writeFileSync(f, JSON.stringify({ v, n: n + 1 })); return { version: v, code: path.join(d, "code") };
  }
  return { version: shipped, code: null };
}
const bad = (dir, v) => fs.writeFileSync(path.join(dir, String(v), "hong"), "");
function ready(dir, version) { // giao diện đã lên: gói này chạy được, dọn các gói cũ hơn
  fs.rmSync(path.join(dir, "dang-mo.json"), { force: true });
  try { for (const n of fs.readdirSync(dir)) if (/^\d+$/.test(n) && +n < version) fs.rmSync(path.join(dir, n), { recursive: true, force: true }); } catch (e) { console.error(e); }
}
module.exports = { choose, bad, ready };
