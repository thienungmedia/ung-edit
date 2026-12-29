// Chạy Claude Code nguyên bản của người dùng ở chế độ ẩn (claude -p) và dịch luồng sự kiện thành các bước dễ đọc.
const { spawn, execFile } = require("node:child_process"), fs = require("node:fs"), path = require("node:path"), os = require("node:os"), { createHash } = require("node:crypto");
const WIN = process.platform === "win32";
function candidates(home = os.homedir(), e = process.env) {
  if (WIN) { const npm = path.join(e.APPDATA || path.join(home, "AppData/Roaming"), "npm/node_modules/@anthropic-ai/claude-code"); return [path.join(home, ".local/bin/claude.exe"), path.join(e.LOCALAPPDATA || "", "Microsoft/WinGet/Links/claude.exe"), path.join(npm, "bin/claude.exe"), path.join(npm, "cli.js"), ...(e.PATH || e.Path || "").split(";").filter(Boolean).map((d) => path.join(d, "claude.exe"))]; }
  return [path.join(home, ".local/bin/claude"), "/opt/homebrew/bin/claude", "/usr/local/bin/claude", path.join(home, ".claude/local/claude"), path.join(home, ".npm-global/bin/claude"), ...(e.PATH || "").split(":").filter(Boolean).map((d) => path.join(d, "claude"))];
}
let found = null;
function find() {
  if (found && fs.existsSync(found)) return found; found = candidates().find((p) => p && fs.existsSync(p)) || null;
  return found;
}
async function findDeep() { // máy cài qua nvm, volta…: hỏi shell đăng nhập
  if (find() || WIN) return found;
  const o = await new Promise((r) => execFile(process.env.SHELL || "/bin/zsh", ["-lic", "command -v claude"], { timeout: 8000 }, (_e, s) => r(String(s || "")))); const p = o.trim().split("\n").pop(); if (p && p.startsWith("/") && fs.existsSync(p)) found = p; return found;
}
const cmd = (bin, args, node) => (bin.endsWith(".js") ? [node, [bin, ...args]] : [bin, args]);
async function status(L, env) {
  const bin = await findDeep(); if (!bin) return { installed: false };
  const run = (a) => new Promise((r) => { const [c, x] = cmd(bin, a, L.node); execFile(c, x, { env, timeout: 20000, windowsHide: true }, (e, so) => r({ code: e ? 1 : 0, out: String(so) })); });
  const [v, a] = await Promise.all([run(["--version"]), run(["auth", "status"])]); let d = {}; try { d = JSON.parse(a.out); } catch { /* bản cũ */ }
  const email = String(d.email || "").trim().toLowerCase();
  return { installed: true, version: v.out.trim().split(" ")[0], loggedIn: !!d.loggedIn, email, plan: d.subscriptionType || d.authMethod || "", account: d.loggedIn ? createHash("sha256").update(`ung-edit:${d.orgId || ""}:${email || d.apiProvider || "api"}`).digest("hex").slice(0, 24) : null };
}
const base = (p) => String(p || "").split(/[\\/]/).pop();
function describe(name, i = {}) { // tên công cụ -> câu tiếng Việt
  const c = String(i.command || ""), f = base(i.file_path || i.path || i.notebook_path);
  if (name === "Read") return /\.(png|jpe?g|webp)$/i.test(f) ? `Xem hình ${f}` : /(GUIDE|SKILL|rules|references)/.test(i.file_path || "") ? "Đọc hướng dẫn dựng" : `Đọc ${f}`;
  if (/^(Write|Edit|MultiEdit)$/.test(name)) return /\.html$/.test(f) ? (name === "Write" ? "Dựng khung phim" : "Chỉnh chữ và hình") : /learned/.test(f) ? "Ghi nhớ ý bạn" : name === "Write" ? "Chuẩn bị một bước xử lý" : "Sửa một bước xử lý"; if (name === "Glob" || name === "Grep") return "Tìm trong dự án"; if (name === "Skill") return "Mở kỹ năng dựng phim";
  if (name === "WebSearch") return `Tìm trên mạng: ${String(i.query || "").slice(0, 70)}`; if (name === "WebFetch") return "Đọc một trang web"; if (/Todo|Task/.test(name)) return null;
  if (name === "Bash" || name === "PowerShell") {
    for (const [r, t] of [[/transcribe\.py/, "Nghe và chép lời"], [/prep\.py/, "Chuẩn bị clip: tách tiếng, nghe lời, tìm điểm cắt"], [/matte\.py|remove-background/, "Tách người khỏi nền"], [/event_scan|event_cut/, "Xem và chọn cảnh"], [/mapscene|map3d|outline\.py|bake\.mjs/, "Dựng bản đồ"], [/music\.py|bgm_loop|media-use/, "Làm nhạc nền"], [/\bhf (check|lint)/, "Kiểm tra lỗi"], [/\bhf snapshot/, "Chụp khung hình để xem lại"], [/\bhf render/, "Dựng thử"], [/\bhf (catalog|add)/, "Lấy hiệu ứng có sẵn"], [/build\w*\.py|film\.py/, "Dựng các lớp chữ và hình"], [/ffprobe/, "Đo thông số clip"], [/ffmpeg/, "Xử lý hình và tiếng"]]) if (r.test(c)) return t;
    return /[à-ỹđ]/i.test(i.description || "") ? String(i.description).slice(0, 90) : "Chạy một bước xử lý";
  }
  return name.replace(/^mcp__/, "");
}
const LIMIT = /(usage|session|weekly|rate).{0,20}limit|limit (reached|resets)|429/i, AUTH = /not logged in|\/login|authentication|401|expired/i;
const friendly = (m) => (LIMIT.test(m) ? "Tài khoản Claude của bạn đã hết hạn mức lúc này. Việc đã làm vẫn còn nguyên; đợi hạn mức mở lại rồi bấm Tiếp tục." : AUTH.test(m) ? "Claude chưa đăng nhập hoặc phiên đăng nhập đã hết hạn. Mở phần Tài khoản để đăng nhập lại." : /ENOTFOUND|ECONN|network|fetch failed|offline/i.test(m) ? "Không kết nối được tới Claude. Kiểm tra mạng rồi bấm Tiếp tục." : "Claude dừng giữa chừng: " + m.slice(0, 300));
class Parser { // nhận từng dòng stream-json, phát sự kiện gọn cho giao diện
  constructor(emit) { this.emit = emit; this.buf = ""; this.text = []; this.session = null; this.result = null; this.tools = new Map(); }
  push(s) { this.buf += s; let k; while ((k = this.buf.indexOf("\n")) >= 0) { const l = this.buf.slice(0, k).trim(); this.buf = this.buf.slice(k + 1); if (l) { let o; try { o = JSON.parse(l); } catch { continue; } this.one(o); } } }
  one(o) {
    if (o.session_id) this.session = o.session_id; if (o.parent_tool_use_id) return;
    if (o.type === "stream_event") { const d = o.event?.delta; if (d?.type === "text_delta") this.emit({ t: "delta", text: d.text }); else if (o.event?.type === "content_block_start" && o.event.content_block?.type === "thinking") this.emit({ t: "thinking" }); }
    else if (o.type === "assistant") for (const b of o.message?.content || []) { if (b.type === "text" && b.text.trim()) { this.text.push(b.text.trim()); this.emit({ t: "text", text: b.text.trim() }); } else if (b.type === "tool_use") { const s = describe(b.name, b.input); if (s) { this.tools.set(b.id, s); this.emit({ t: "step", id: b.id, text: s }); } } }
    else if (o.type === "user") for (const b of Array.isArray(o.message?.content) ? o.message.content : []) if (b.type === "tool_result" && this.tools.has(b.tool_use_id)) this.emit({ t: "step-end", id: b.tool_use_id, ok: !b.is_error });
    if (o.type === "result") this.result = o;
  }
}
function killTree(p) { if (!p || p.exitCode !== null) return; if (WIN) spawn("taskkill", ["/PID", String(p.pid), "/T", "/F"], { windowsHide: true }); else { try { process.kill(-p.pid, "SIGTERM"); } catch { /* đã tắt */ } setTimeout(() => { if (p.exitCode === null) try { process.kill(-p.pid, "SIGKILL"); } catch { /* đã tắt */ } }, 4000).unref(); } }
const SHELL = ["hf", "ffmpeg", "ffprobe", "python3", "python", "node", "ls", "cat", "head", "tail", "mkdir", "cp", "mv", "wc", "sed", "grep", "find", "cd", "pwd", "echo", "sort", "test", "sleep", "touch", "diff", "Get-ChildItem", "Get-Content", "New-Item", "Copy-Item", "Move-Item", "Set-Location", "Test-Path"];
function settings(readDirs) {
  const abs = (p) => "//" + p.replace(/\\/g, "/").replace(/^\//, "").replace(/^([A-Za-z]):/, (_m, d) => d.toLowerCase());
  return { permissions: { additionalDirectories: readDirs, allow: ["Read", "Glob", "Grep", "Skill", "WebSearch", "WebFetch", ...["Bash", "PowerShell"].flatMap((t) => SHELL.map((c) => `${t}(${c}:*)`))],
    deny: [...readDirs.map((d) => `Edit(${abs(d)}/**)`), "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/.claude/**)", "Read(~/.claude.json)", "Read(~/.ung-edit-owner/**)", "Read(**/.env)"] } };
}
function run({ L, env, cwd, prompt, system, sessionId, model, readDirs, skill, tmp, emit }) {
  const bin = find(); if (!bin) throw new Error("Chưa cài Claude Code trên máy này."); fs.mkdirSync(tmp, { recursive: true });
  const sf = path.join(tmp, "system.md"), cf = path.join(tmp, "settings.json"); fs.writeFileSync(sf, system); fs.writeFileSync(cf, JSON.stringify(settings(readDirs)));
  const args = ["-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--setting-sources", "", "--strict-mcp-config", "--no-chrome", "--permission-mode", "acceptEdits", "--permission-prompts", "none", "--settings", cf, "--plugin-dir", skill, "--append-system-prompt-file", sf, ...(model ? ["--model", model] : []), ...(sessionId ? ["--resume", sessionId] : [])];
  const [c, a] = cmd(bin, args, L.node), p = spawn(c, a, { cwd, env, detached: !WIN, windowsHide: true, stdio: ["pipe", "pipe", "pipe"] }), ps = new Parser(emit); let err = "", stopped = false;
  p.stdout.setEncoding("utf8"); p.stdout.on("data", (d) => ps.push(d)); p.stderr.setEncoding("utf8"); p.stderr.on("data", (d) => { err = (err + d).slice(-4000); }); p.stdin.on("error", () => {}); p.stdin.end(prompt);
  const done = new Promise((res) => { p.on("error", (e) => res({ ok: false, error: friendly(e.message) })); p.on("close", (code) => { const r = ps.result, bad = !r || r.is_error || code !== 0; res({ ok: !bad && !stopped, stopped, session: ps.session, text: ps.text.at(-1) || (typeof r?.result === "string" ? r.result : ""), error: bad && !stopped ? friendly(String(r?.result || r?.errors?.join("; ") || err || `mã ${code}`)) : null, raw: bad ? err.slice(-800) : "", cost: r?.total_cost_usd, denied: (r?.permission_denials || []).length }); }); });
  return { done, stop: () => { stopped = true; killTree(p); } };
}
module.exports = { status, find, findDeep, run, Parser, describe, friendly, settings, killTree, candidates };
