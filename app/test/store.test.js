const test = require("node:test"), assert = require("node:assert/strict"), fs = require("node:fs"), os = require("node:os"), path = require("node:path");
const { Store, safeName, kindOf } = require("../lib/store.js"), V = require("../lib/versions.js");
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), "ưng edit "));
test("tên có dấu, ký tự cấm, tên riêng của Windows", () => { assert.equal(safeName("Tour Đà Lạt: 3N2Đ / hè?"), "Tour Đà Lạt 3N2Đ hè"); assert.equal(safeName("con"), "Không tên con"); assert.equal(safeName("  "), "Không tên"); assert.equal(safeName("abc..."), "abc"); });
test("một dự án nhiều video, trùng tên không đè", () => {
  const s = new Store(tmp()), p = s.createProject("Đám cưới"), q = s.createProject("Đám cưới"); assert.notEqual(s.dir(p.id), s.dir(q.id));
  const a = s.createVideo(p.id, { name: "Teaser", genre: "cuoi" }), b = s.createVideo(p.id, { name: "Teaser" }); assert.notEqual(s.dir(a.id), s.dir(b.id));
  s.rename(a.id, "Teaser 60s"); s.rename(p.id, "Cưới Lan"); const all = new Store(s.root).scan(), P = all.find((x) => x.id === p.id); assert.equal(P.name, "Cưới Lan"); assert.equal(P.videos.length, 2); assert.ok(P.videos.some((v) => v.name === "Teaser 60s")); assert.throws(() => s.rename(a.id, " "));
});
test("thêm clip: chép vào, trùng tên không đè, bỏ file lạ", async () => {
  const s = new Store(tmp()), v = s.createVideo(s.createProject("P").id, { name: "V" }), d = tmp(), f = path.join(d, "Clip số 1.MP4"); fs.writeFileSync(f, "x"); fs.writeFileSync(path.join(d, "a.exe"), "x");
  const r = await s.addSources(v.id, [f, f, path.join(d, "a.exe")]); assert.deepEqual(r.map((x) => x.name || "bỏ"), ["Clip số 1.mp4", "Clip số 1 (2).mp4", "bỏ"]); assert.equal(s.video(v.id).sources.length, 2); assert.ok(fs.existsSync(f)); assert.equal(kindOf("a.SVG"), "image");
});
test("phiên bản: chụp, sửa tại chỗ, quay lại", () => {
  const d = tmp(), w = d + "/work", vs = d + "/versions"; fs.mkdirSync(w + "/assets", { recursive: true }); fs.mkdirSync(vs); fs.mkdirSync(w + "/renders");
  fs.writeFileSync(w + "/index.html", "một"); fs.writeFileSync(w + "/assets/a.mp4", "AAAA"); fs.writeFileSync(w + "/renders/x", "bỏ"); const s1 = V.signature(w); const v1 = V.snapshot(w, vs, 1); assert.equal(V.signature(w), s1);
  fs.writeFileSync(w + "/index.html", "hai!"); fs.writeFileSync(w + "/moi.txt", "m"); assert.notEqual(V.signature(w), s1); const v2 = V.snapshot(w, vs, 2);
  fs.writeFileSync(w + "/assets/a.mp4", "BBBBB"); assert.equal(fs.readFileSync(v1 + "/files/assets/a.mp4", "utf8"), "AAAA"); assert.ok(!fs.existsSync(v1 + "/files/renders"));
  V.restore(w, v1); assert.equal(fs.readFileSync(w + "/index.html", "utf8"), "một"); assert.equal(fs.readFileSync(w + "/assets/a.mp4", "utf8"), "AAAA"); assert.ok(!fs.existsSync(w + "/moi.txt")); assert.ok(fs.existsSync(w + "/renders/x"));
  V.restore(w, v2); assert.equal(fs.readFileSync(w + "/index.html", "utf8"), "hai!"); assert.equal(fs.readFileSync(w + "/moi.txt", "utf8"), "m");
});
test("mở timeline mà chưa sửa gì thì không thành bản mới; sửa thật thì có", () => {
  const d = tmp(), w = d + "/work", vs = d + "/versions"; fs.mkdirSync(w, { recursive: true }); fs.mkdirSync(vs); fs.writeFileSync(w + "/index.html", "phim"); const s0 = V.signature(w), v1 = V.snapshot(w, vs, 1);
  fs.mkdirSync(w + "/.transcode-cache"); fs.writeFileSync(w + "/.transcode-cache/.lock-a.mp4", ""); fs.writeFileSync(w + "/.transcode-cache/a.webm", "x"); assert.ok(V.same(w, v1)); assert.equal(V.signature(w), s0);
  fs.utimesSync(w + "/index.html", new Date(), new Date(1e12)); assert.ok(V.same(w, v1)); fs.writeFileSync(w + "/index.html", "phiM"); assert.ok(!V.same(w, v1)); V.restore(w, v1); assert.ok(V.same(w, v1));
  const m = v1 + "/manifest.json", l = JSON.parse(fs.readFileSync(m)); l.push({ r: ".transcode-cache/.lock-a.mp4", size: 0, m: 1 }); fs.writeFileSync(m, JSON.stringify(l)); assert.ok(V.same(w, v1)); V.restore(w, v1); // bản cũ lỡ ghi file tạm
});
test("chọn thư mục: lấy cả thư mục con, bỏ file ẩn và file lạ", async () => {
  const { expand } = require("../lib/store.js"), d = tmp(); fs.mkdirSync(d + "/ngày 2/máy A", { recursive: true }); for (const f of ["c10.mp4", "c2.mp4", "._c2.mp4", "ghi chú.txt", "ngày 2/máy A/a.MOV", "ngày 2/nhạc.mp3"]) fs.writeFileSync(path.join(d, f), "x");
  assert.deepEqual((await expand([d])).map((x) => x.name), ["c2.mp4", "c10.mp4", "a.MOV", "nhạc.mp3"]); assert.deepEqual((await expand([d + "/ghi chú.txt"])).map((x) => x.kind), ["other"]); await assert.rejects(expand([d], 2));
});
test("bỏ file đã gửi thì file mới sau đó vẫn được báo cho Claude", async () => {
  const s = new Store(tmp()), v = s.createVideo(s.createProject("P").id, { name: "V" }), d = tmp(); for (const n of ["a", "b", "c"]) fs.writeFileSync(`${d}/${n}.mp4`, n); await s.addSources(v.id, [`${d}/a.mp4`, `${d}/b.mp4`]); s.update(v.id, (x) => { x.sentSources = 2; }); s.removeSource(v.id, "a.mp4"); await s.addSources(v.id, [`${d}/c.mp4`]); const x = s.video(v.id); assert.deepEqual(x.sources.slice(x.sentSources).map((y) => y.name), ["c.mp4"]);
});
