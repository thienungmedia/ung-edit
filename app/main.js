const { app, BrowserWindow, ipcMain, dialog, shell, protocol, Menu, Notification, nativeTheme } = require("electron");
const path = require("node:path"), fs = require("node:fs"), { spawn, execFile } = require("node:child_process"), { Readable } = require("node:stream");
const P = require("./lib/paths.js"), { Store, expand, read, write, safeName } = require("./lib/store.js"), V = require("./lib/versions.js"), C = require("./lib/claude.js"), { Learn } = require("./lib/learn.js"), PR = require("./lib/prompt.js"), GENRES = require("./lib/genres.js"), R = require("./lib/render.js"), T = require("./lib/timeline.js"), U = require("./lib/update.js");
const RELEASES = "https://github.com/thienungmedia/ung-edit/releases/latest";
const B = globalThis.UNG_BOOT, VERSION = require("./package.json").version; // boot.js đã chọn bộ mã này
protocol.registerSchemesAsPrivileged([{ scheme: "ung", privileges: { standard: true, secure: true, stream: true, supportFetchAPI: true } }]);
let win, L, env, store, learn, packs, cfg, cfgFile, account = null; const jobs = new Map(); // id video -> { kind, stop }
const send = (m) => { if (win && !win.isDestroyed()) win.webContents.send("ung", m); };
const saveCfg = (o) => { cfg = { ...cfg, ...o }; write(cfgFile, cfg); return cfg; };
const inside = (root, p) => { const r = path.relative(root, p); return r && !r.startsWith("..") && !path.isAbsolute(r); };
const work = (id) => path.join(store.dir(id), "work"), hasFilm = (id) => fs.existsSync(path.join(work(id), "index.html"));
const templates = () => read(path.join(packs.active().templates, "templates.json"), []);
const pubAcc = (a) => ({ installed: a.installed, version: a.version, loggedIn: a.loggedIn, email: a.email, plan: a.plan });
// Cập nhật: tự tải ở nền, xong thì báo; người dùng bấm một nút để mở lại, hoặc lần mở app sau tự dùng bản mới.
let upd = null, looking = null;
const lookUpdate = () => (looking ||= (async () => {
  const m = await packs.check(app.getVersion()); if (!m) return upd; if (m.needApp) upd = { needApp: true, version: m.version, notes: m.notes };
  else { const r = await packs.install(m, undefined, (f) => send({ t: "update", p: f })); upd = { ready: true, version: m.version, app: read(path.join(r.dir, "code", "package.json"), {}).version, notes: m.notes }; }
  send({ t: "update", upd }); return upd;
})().catch((e) => { send({ t: "update", upd }); throw e; }).finally(() => { looking = null; }));
const autoUpdate = () => lookUpdate().catch((e) => console.error("cập nhật:", e.message));
function news() { const v = packs.active().version, old = cfg.lastPack; if (v === old) return null; saveCfg({ lastPack: v }); return old && v > old ? read(path.join(packs.dir, String(v), "ok.json"), {}).notes || "" : null; }
function videoOut(id) { const v = store.video(id); return { ...v, film: hasFilm(id), busy: jobs.get(id)?.kind || null, live: jobs.get(id)?.live || null }; }
function serve(req) {
  const u = new URL(req.url), rel = decodeURIComponent(u.pathname).slice(1); let root;
  if (u.host === "app") { const ui = packs.active().ui; if (ui && rel.startsWith("renderer/") && fs.existsSync(path.join(ui, "index.html"))) return file(ui, rel.slice(9), req); root = path.join(__dirname); } else if (u.host === "tpl") root = packs.active().templates; else if (u.host === "video") { const k = rel.indexOf("/"); try { root = store.dir(rel.slice(0, k)); } catch { return new Response("", { status: 404 }); } return file(root, rel.slice(k + 1), req); } else return new Response("", { status: 404 });
  return file(root, rel, req);
}
const MIME = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".ttf": "font/ttf", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4" };
function file(root, rel, req) {
  const f = path.resolve(root, rel); if (!inside(root, f)) return new Response("", { status: 403 }); let st; try { st = fs.statSync(f); } catch { return new Response("", { status: 404 }); } if (!st.isFile()) return new Response("", { status: 404 });
  const h = { "Content-Type": MIME[path.extname(f).toLowerCase()] || "application/octet-stream", "Accept-Ranges": "bytes", "Cache-Control": "no-cache" }, m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.get("range") || ""); let a = 0, b = st.size - 1, status = 200;
  if (m && (m[1] || m[2])) { if (m[1]) { a = +m[1]; if (m[2]) b = Math.min(b, +m[2]); } else a = Math.max(0, st.size - +m[2]); if (a > b) return new Response("", { status: 416, headers: { "Content-Range": `bytes */${st.size}` } }); status = 206; h["Content-Range"] = `bytes ${a}-${b}/${st.size}`; }
  h["Content-Length"] = String(Math.max(0, b - a + 1)); return new Response(st.size ? Readable.toWeb(fs.createReadStream(f, { start: a, end: b })) : null, { status, headers: h });
}
async function refreshAccount() { account = await C.status(L, env); return pubAcc(account); }
function busy(id) { if (jobs.has(id)) throw new Error("Video này đang được xử lý. Đợi xong hoặc bấm Dừng."); }
const vdir = (id, n) => path.join(store.dir(id), "versions", "v" + n), nextN = (v) => Math.max(v.lastN || 0, 0, ...v.versions.map((x) => x.n)) + 1; // số bản không dùng lại sau khi xoá
function switchTo(id, n) { // đang xem bản nào thì làm trên bản đó. Trả về bản đang dùng trước đó nếu có đổi
  const v = store.video(id), from = v.current; n = Number(n); if (!n || n === from) return null; if (!v.versions.some((x) => x.n === n)) throw new Error("Không có phiên bản này."); T.close();
  if (from && hasFilm(id) && !V.same(work(id), vdir(id, from))) { const k = nextN(v); V.snapshot(work(id), path.join(store.dir(id), "versions"), k); store.update(id, (x) => { x.lastN = k; x.versions.push({ n: k, note: "Phần đang làm dở, được giữ lại", at: Date.now(), preview: null }); }); }
  V.restore(work(id), vdir(id, n)); store.update(id, (x) => { x.current = n; }); return from;
}
async function newVersion(id, note, job) { // chụp phiên bản rồi dựng bản xem trước
  const vd = path.join(store.dir(id), "versions"), v0 = store.video(id), n = nextN(v0); V.snapshot(work(id), vd, n);
  store.update(id, (v) => { v.lastN = n; v.versions.push({ n, note: note.slice(0, 140), at: Date.now(), preview: null }); v.current = n; }); send({ t: "video", id }); await makePreview(id, n, job); return n;
}
async function makePreview(id, n, job) {
  const v = store.video(id), rel = `versions/v${n}/xem-truoc.mp4`; job.live = { phase: "Đang dựng bản xem trước", pct: 0 }; send({ t: "progress", id, ...job.live });
  const dur = await R.preview(L, env, work(id), v.aspect, path.join(store.dir(id), rel), (p) => { job.live.pct = p; send({ t: "progress", id, ...job.live }); }, job);
  store.update(id, (x) => { const y = x.versions.find((z) => z.n === n); if (y) Object.assign(y, { preview: rel, dur }); x.thumb = rel.replace(".mp4", ".jpg"); });
}
async function ready(id) {
  busy(id); if (!account?.loggedIn) await refreshAccount(); if (!account.installed) throw new Error("Máy chưa có Claude Code. Mở phần Tài khoản để cài."); if (!account.loggedIn) throw new Error("Claude chưa đăng nhập. Mở phần Tài khoản để đăng nhập.");
}
async function chat(id, text, files = [], moved = null) {
  busy(id); text = String(text || "").trim().slice(0, 20000);
  const v = store.video(id), dir = store.dir(id), active = packs.active(), template = templates().find((t) => t.id === v.templateId), acc = account.account; const job = { kind: "claude", live: { steps: [], text: "" } }; jobs.set(id, job);
  try {
    store.update(id, (x) => { x.messages.push({ who: "user", text: text || (files.length ? "Mình gửi thêm file." : "Dựng video này theo thể loại đã chọn."), ...(files.length ? { files } : {}), at: Date.now() }); }); send({ t: "video", id });
    const w = work(id); fs.mkdirSync(path.join(dir, ".ung"), { recursive: true }); for (const f of ["learned.json", "ask.json"]) fs.rmSync(path.join(dir, ".ung", f), { force: true }); const before = V.signature(w);
    const system = PR.system({ v, skill: active.skill, templates: active.templates, template, rules: learn.forPrompt(acc, v.genre), shell: P.WIN ? "Windows: PowerShell (or Git Bash). Use forward slashes in paths" : "macOS zsh" });
    const sent = v.sentSources || 0, fresh = v.sources.slice(sent).filter((s) => !files.includes(s.name)).map((s) => `- source/${s.name} (${s.kind})`).join("\n");
    const extra = (files.length ? `\n\nFile đính kèm theo tin nhắn này:\n${files.map((f) => `- source/${f}`).join("\n")}` : "") + (moved ? `\n\n[Phim trong work/ vừa được đưa về bản ${v.current} vì người dùng đang xem bản đó. Đọc lại index.html trước khi sửa.]` : "") + PR.NOTE;
    const prompt = v.sessionId ? (fresh ? `File mới thêm:\n${fresh}\n\n` : "") + (text || "Mình gửi thêm file.") + extra : PR.first(v, text) + extra;
    const go = (sessionId, pr) => { const r = C.run({ L, env, cwd: dir, prompt: pr, system, sessionId, model: cfg.model, readDirs: [active.skill, active.templates], skill: active.skill, tmp: path.join(app.getPath("userData"), "run", id), emit: (e) => { const s = job.live.steps; if (e.t === "step") { s.push({ id: e.id, text: e.text }); if (s.length > 200) s.shift(); } else if (e.t === "step-end") { const x = s.find((y) => y.id === e.id); if (x) { x.done = true; x.ok = e.ok; } } send({ t: "claude", id, e }); } }); job.stop = r.stop; return r.done; };
    let r = await go(v.sessionId, prompt); if (r.error && /no conversation found|session.*not found/i.test(r.error + r.raw)) r = await go(null, PR.first(v, text) + extra); // phiên cũ bị xoá trên máy: mở phiên mới
    const learned = learn.add(acc, read(path.join(dir, ".ung", "learned.json"), []), { name: v.name });
    const ask = r.error || r.stopped ? [] : PR.asks(read(path.join(dir, ".ung", "ask.json"), []));
    store.update(id, (x) => { if (r.session) x.sessionId = r.session; if (r.session) x.sentSources = v.sources.length; x.messages.push({ who: r.error ? "error" : "claude", text: r.stopped ? "Đã dừng theo ý bạn. Phần đã làm vẫn được giữ." : r.error || r.text || "Xong.", steps: job.live.steps.map((s) => s.text).filter((s, i, a) => s !== a[i - 1]).slice(-40), at: Date.now(), learned: learned.map((x) => x.text), ...(ask.length ? { ask } : {}) }); }); send({ t: "video", id }); if (learned.length) send({ t: "learned", rules: learned });
    if (!r.error && !r.stopped && hasFilm(id) && V.signature(w) !== before) { job.kind = "preview"; job.stop = () => R.stop(job); const n = await newVersion(id, text.split("\n").filter((l) => l.startsWith("→ ")).map((l) => l.slice(2)).join(", ") || text || "Bản dựng đầu tiên", job).catch((e) => { store.update(id, (x) => { x.messages.push({ who: "error", text: job.stopped ? "Đã dừng dựng bản xem trước." : "Dựng bản xem trước bị lỗi. Nhắn “sửa lỗi dựng hình” để Claude xem lại.", detail: e.message.slice(0, 600), at: Date.now() }); }); return null; }); if (n) store.update(id, (x) => { const m = x.messages.findLast((y) => y.who === "claude"); if (m) m.version = n; }); }
    if (win && !win.isFocused() && Notification.isSupported()) { const n = new Notification({ title: v.name, body: r.error ? "Claude cần bạn xem lại." : ask.length ? "Claude đang hỏi bạn: " + ask[0].q : "Claude đã xong, mở app để xem." }); n.on("click", () => { win.show(); win.focus(); }); n.show(); }
  } finally { jobs.delete(id); send({ t: "video", id }); }
}
const tlFrom = new Map(); // id video -> bản đang dùng trước khi mở timeline ở bản khác
async function saveHandEdit(id) { // chỉnh tay trong timeline -> phiên bản mới
  busy(id); const v = store.video(id), base = v.current, back = tlFrom.get(id); tlFrom.delete(id); if (!hasFilm(id)) return null;
  if (base && V.same(work(id), vdir(id, base))) { if (back) switchTo(id, back); return null; } // chưa sửa gì: không tạo bản mới, trả về như cũ
  const job = { kind: "preview" }; job.stop = () => R.stop(job); jobs.set(id, job); send({ t: "video", id }); try { return await newVersion(id, base ? `Chỉnh tay từ bản ${base}` : "Chỉnh tay trên timeline", job); } finally { jobs.delete(id); send({ t: "video", id }); }
}
const api = {
  boot: async () => (B.ready(), { cfg, genres: GENRES, templates: templates(), missing: P.missing(L), news: news(), version: VERSION, pack: packs.active().version, libraryName: path.basename(store.root), exportDir: cfg.exportDir }),
  account: refreshAccount,
  projects: () => store.scan(), newProject: (n) => store.createProject(n), rename: (id, n) => store.rename(id, n),
  trash: async (id) => { const d = store.dir(id); for (const k of jobs.keys()) if (inside(d, store.dir(k)) || k === id) throw new Error("Đang có video được xử lý trong này. Dừng trước rồi xoá."); T.close(); await shell.trashItem(d); store.scan(); },
  newVideo: async (pid, o) => { const v = store.createVideo(pid, o); if (o.files?.length) await store.addSources(v.id, o.files.map(String), (n) => send({ t: "copy", id: v.id, name: n })); return videoOut(v.id); },
  video: videoOut, setVideo: (id, o) => { store.update(id, (v) => { for (const k of ["templateId", "genre", "customGenre", "script"]) if (k in o) v[k] = o[k] === null ? null : String(o[k]); }); return videoOut(id); },
  addFiles: async (id, files) => { const r = await store.addSources(id, files.map(String), (n) => send({ t: "copy", id, name: n })); send({ t: "video", id }); return r; },
  removeSource: async (id, name) => { busy(id); const f = store.removeSource(id, name); if (fs.existsSync(f)) await shell.trashItem(f); return videoOut(id); },
  expand: async (paths) => expand(paths.map(String)),
  pickFolder: async () => { const r = await dialog.showOpenDialog(win, { title: "Chọn thư mục source", buttonLabel: "Chọn thư mục", properties: ["openDirectory", "multiSelections"] }); if (r.canceled) return []; const f = await expand(r.filePaths); if (!f.length) throw new Error("Thư mục này không có video, ảnh hay nhạc."); return f; },
  pick: async () => { const r = await dialog.showOpenDialog(win, { properties: ["openFile", "multiSelections"], filters: [{ name: "Video, ảnh, nhạc", extensions: ["mp4", "mov", "m4v", "mkv", "webm", "avi", "mts", "mxf", "png", "jpg", "jpeg", "webp", "svg", "heic", "mp3", "wav", "m4a", "aac", "flac"] }] }); return r.canceled ? [] : expand(r.filePaths); },
  chat: async (id, text, files, n) => { // kiểm tra và chép file xong mới nhận tin, lỗi thì khung chat còn nguyên
    await ready(id); const names = files?.length ? (await store.addSources(id, files.map(String))).filter((x) => !x.skipped).map((x) => x.name) : []; const moved = switchTo(id, n);
    chat(id, text, names, moved).catch((e) => { send({ t: "video", id }); send({ t: "toast", bad: true, text: e.message }); }); },
  stop: (id) => { const j = jobs.get(id); if (j) j.stop?.(); },
  useVersion: async (id, n) => { busy(id); switchTo(id, n); return videoOut(id); },
  deleteVersion: async (id, n) => {
    busy(id); const v = store.video(id), i = v.versions.findIndex((x) => x.n === n); if (i < 0) throw new Error("Không có phiên bản này."); if (v.versions.length < 2) throw new Error("Đây là bản duy nhất nên không xoá được.");
    if (v.current === n) { T.close(); const to = (v.versions[i - 1] || v.versions[i + 1]).n; V.restore(work(id), vdir(id, to)); store.update(id, (x) => { x.current = to; }); }
    if (fs.existsSync(vdir(id, n))) await shell.trashItem(vdir(id, n));
    store.update(id, (x) => { x.lastN = Math.max(x.lastN || 0, ...x.versions.map((y) => y.n)); x.versions = x.versions.filter((y) => y.n !== n); if (x.thumb?.startsWith(`versions/v${n}/`)) x.thumb = (x.versions.find((y) => y.n === x.current && y.preview) || x.versions.findLast((y) => y.preview))?.preview.replace(".mp4", ".jpg") || null; }); return videoOut(id);
  },
  timeline: async (id, n) => { busy(id); if (!hasFilm(id)) throw new Error("Video chưa có bản dựng để chỉnh."); const from = switchTo(id, n); if (from) tlFrom.set(id, from); return T.open(L, env, packs.active().skill, work(id), cfg.exportDir); }, closeTimeline: async (id) => { T.close(); return saveHandEdit(id); },
  export: async (id, opts, dir, n) => {
    busy(id); const from = switchTo(id, n); if (!hasFilm(id)) throw new Error("Video chưa có bản dựng để xuất."); const v = store.video(id), job = { kind: "export", live: { phase: "Đang dựng hình", pct: 0 } }; job.stop = () => R.stop(job); jobs.set(id, job); send({ t: "video", id });
    try { const r = await R.exportFilm(L, env, { work: work(id), aspect: v.aspect, name: v.name, dir: dir || cfg.exportDir, opts }, (phase, pct) => { job.live = { phase, pct }; send({ t: "progress", id, phase, pct }); }, job); saveCfg({ exportOpts: opts }); store.update(id, (x) => { (x.exports ||= []).push({ file: r.out, at: Date.now(), n: x.current }); }); return r; } finally { jobs.delete(id); if (from) switchTo(id, from); send({ t: "video", id }); }
  },
  pickDir: async (key) => { const r = await dialog.showOpenDialog(win, { properties: ["openDirectory", "createDirectory"] }); if (r.canceled) return null; if (key === "exportDir") saveCfg({ exportDir: r.filePaths[0] }); return r.filePaths[0]; },
  reveal: (id) => { const e = store.video(id).exports?.at(-1); if (e && fs.existsSync(e.file)) shell.showItemInFolder(e.file); else throw new Error("Không thấy file này nữa, có thể đã bị dời hoặc xoá."); },
  rules: () => learn.list(account?.account), addRule: (text, genre) => learn.add(account?.account, [{ rule: text, genre }], { name: "Tự ghi" }), editRule: (id, p) => learn.edit(account?.account, id, p), removeRule: (id) => learn.remove(account?.account, id),
  setCfg: (o) => { const x = {}; if ("model" in o && ["", "opus", "sonnet", "haiku"].includes(o.model)) x.model = o.model; if ("welcomed" in o) x.welcomed = !!o.welcomed; return saveCfg(x); },
  openClaude: (what) => { // cài và đăng nhập đều do Claude Code tự làm, app không đụng tới mật khẩu
    if (what === "install") return shell.openExternal("https://code.claude.com/docs/en/setup"); const b = C.find(); if (!b) return shell.openExternal("https://code.claude.com/docs/en/setup");
    if (P.WIN) spawn("cmd.exe", ["/c", "start", "", b.endsWith(".js") ? L.node : b, ...(b.endsWith(".js") ? [b] : []), "auth", "login"], { detached: true, windowsHide: true });
    else { const f = path.join(app.getPath("userData"), "dang-nhap-claude.command"); fs.writeFileSync(f, `#!/bin/sh\nexec "${b.replace(/["$`\\]/g, "\\$&")}" auth login\n`, { mode: 0o755 }); shell.openPath(f); }
  },
  checkUpdate: () => lookUpdate(), restart: () => { if (jobs.size) throw new Error("Đang có video được xử lý. Xong việc đó rồi mở lại app, bản mới đã nằm sẵn trong máy."); T.close(); win.forced = true; app.relaunch(); app.quit(); },
  openReleases: () => shell.openExternal(RELEASES),
};
function menu() { const mac = process.platform === "darwin"; Menu.setApplicationMenu(Menu.buildFromTemplate([...(mac ? [{ role: "appMenu" }] : []), { label: "Tệp", submenu: [{ label: "Dự án mới", accelerator: "CmdOrCtrl+N", click: () => send({ t: "menu", k: "new-project" }) }, { label: "Xuất video", accelerator: "CmdOrCtrl+E", click: () => send({ t: "menu", k: "export" }) }, { type: "separator" }, mac ? { role: "close", label: "Đóng" } : { role: "quit", label: "Thoát" }] }, { label: "Sửa", submenu: [{ role: "undo", label: "Hoàn tác" }, { role: "redo", label: "Làm lại" }, { type: "separator" }, { role: "cut", label: "Cắt" }, { role: "copy", label: "Chép" }, { role: "paste", label: "Dán" }, { role: "selectAll", label: "Chọn hết" }] }, { label: "Cửa sổ", submenu: [{ role: "minimize", label: "Thu nhỏ" }, { role: "togglefullscreen", label: "Toàn màn hình" }, ...(app.isPackaged ? [] : [{ role: "toggleDevTools" }])] }])); }
app.whenReady().then(async () => {
  const ud = app.getPath("userData"), dev = app.isPackaged ? null : path.resolve(B.root, ".."); L = P.layout({ resources: process.resourcesPath, userData: ud, dev }); env = P.env(L); try { P.seedCache(L); } catch (e) { console.error(e); }
  cfgFile = path.join(ud, "cai-dat.json"); const vids = path.join(app.getPath("videos"), "Ung Edit"); cfg = { library: path.join(vids, "Dự án"), exportDir: path.join(vids, "Đã xuất"), model: "", welcomed: false, ...read(cfgFile, {}) }; if (process.env.UNG_LIBRARY) Object.assign(cfg, { library: path.join(process.env.UNG_LIBRARY, "Dự án"), exportDir: path.join(process.env.UNG_LIBRARY, "Đã xuất") });
  store = new Store(cfg.library); learn = new Learn(path.join(ud, "hoc")); packs = new U.Packs(path.join(ud, "goi"), { version: B.shipped, skill: L.skillShipped, templates: L.templatesShipped }, undefined, B.version);
  setTimeout(autoUpdate, 6000); setInterval(autoUpdate, 6 * 3600 * 1000);
  protocol.handle("ung", serve); nativeTheme.themeSource = "dark"; menu();
  win = new BrowserWindow({ width: 1440, height: 900, minWidth: 1024, minHeight: 660, backgroundColor: "#0d1311", title: "Ưng Edit", titleBarStyle: process.platform === "darwin" ? "hiddenInset" : "default", autoHideMenuBar: true, webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, sandbox: true, nodeIntegration: false } });
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) shell.openExternal(url); return { action: "deny" }; }); win.webContents.on("will-navigate", (e, u) => { if (!u.startsWith("ung://app/")) e.preventDefault(); });
  win.webContents.session.setPermissionRequestHandler((_w, p, cb) => cb(["fullscreen", "clipboard-sanitized-write"].includes(p)));
  win.on("close", (e) => { if (jobs.size && !win.forced) { e.preventDefault(); const r = dialog.showMessageBoxSync(win, { type: "question", buttons: ["Ở lại", "Dừng và thoát"], defaultId: 0, cancelId: 0, message: "Đang có video được xử lý.", detail: "Thoát bây giờ sẽ dừng việc đang chạy. Phần đã làm vẫn được giữ." }); if (r === 1) { win.forced = true; win.close(); } } });
  ipcMain.handle("ung", async (e, ch, ...a) => { if (e.senderFrame !== win.webContents.mainFrame || !Object.hasOwn(api, ch)) return { error: "Không được phép." }; try { return { value: await api[ch](...a) }; } catch (x) { return { error: x.message || String(x) }; } });
  win.loadURL("ung://app/renderer/index.html");
});
app.on("second-instance", () => { win?.show(); win?.focus(); });
const quit = () => { for (const j of jobs.values()) j.stop?.(); T.close(); };
app.on("before-quit", () => { if (win && !win.isDestroyed() && !jobs.size) win.forced = true; }); app.on("will-quit", quit); app.on("window-all-closed", () => { quit(); setTimeout(() => app.quit(), jobs.size ? 1500 : 0); });
