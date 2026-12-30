// Phần khởi động nằm cố định trong app. Mã thật (main.js, lib, giao diện, kỹ năng) chạy từ gói cập nhật nếu có, nên cập nhật chỉ tải vài MB.
const { app } = require("electron"), path = require("node:path"), K = require("./lib/chon-ban.js"), pkg = require("./package.json");
if (process.env.UNG_USERDATA) app.setPath("userData", process.env.UNG_USERDATA);
if (!app.requestSingleInstanceLock()) app.quit();
else {
  const dir = path.join(app.getPath("userData"), "goi"), c = K.choose(dir, pkg.pack, app.getVersion());
  globalThis.UNG_BOOT = { root: __dirname, shipped: pkg.pack, version: c.version, ready: () => K.ready(dir, c.version) };
  if (!c.code) require("./main.js");
  else try { require(path.join(c.code, "main.js")); } catch (e) { console.error(e); K.bad(dir, c.version); app.relaunch(); app.exit(0); }
}
