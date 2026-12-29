const { spawn } = require("node:child_process"), path = require("node:path"), { killTree } = require("./claude.js");
let cur = null;
async function open(L, env, skill, work, exportDir) {
  if (cur?.work === work && cur.p.exitCode === null) return cur.url; close();
  const p = spawn(L.python, [path.join(skill, "skills/dung-phim/timeline/scripts/timeline_server.py"), work, "--no-open", "--port", String(4300 + Math.floor(Math.random() * 400))], { env: { ...env, TN_EXPORT_DIR: exportDir }, detached: process.platform !== "win32", windowsHide: true });
  const url = await new Promise((res, rej) => { let o = "", e = ""; const t = setTimeout(() => rej(new Error("Timeline mở quá lâu.")), 25000); p.stdout.on("data", (d) => { o += d; const m = o.match(/\{.*\}/); if (m) { clearTimeout(t); res(JSON.parse(m[0]).url); } }); p.stderr.on("data", (d) => { e = (e + d).slice(-600); }); p.on("error", rej); p.on("close", () => { clearTimeout(t); rej(new Error("Timeline không mở được. " + e)); }); }).catch((x) => { killTree(p); throw x; });
  cur = { work, p, url }; return url;
}
function close() { if (cur) killTree(cur.p); cur = null; }
module.exports = { open, close, origin: () => (cur ? new URL(cur.url).origin : null) };
