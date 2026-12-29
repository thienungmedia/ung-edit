const test = require("node:test"), assert = require("node:assert/strict"), fs = require("node:fs"), os = require("node:os"), path = require("node:path"), crypto = require("node:crypto");
const { plan, pct } = require("../lib/render.js"), U = require("../lib/update.js"); const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), "gói "));
test("tuỳ chọn xuất ra đúng lệnh", () => {
  let p = plan({ aspect: "9:16" }); assert.deepEqual(p.dim, [1080, 1920]); assert.ok(p.render.includes("portrait")); assert.deepEqual(p.video, ["-c:v", "copy"]); assert.equal(p.ext, ".mp4");
  p = plan({ aspect: "16:9", size: "4k", codec: "h265", fps: 60, quality: "cao" }); assert.ok(p.render.includes("landscape-4k") && p.render.includes("60")); assert.ok(p.video.includes("hvc1")); p = plan({ aspect: "1:1", codec: "prores", alpha: true }); assert.ok(p.render.includes("4444")); assert.equal(p.ext, ".mov");
  p = plan({ aspect: "9:16", size: "720" }); assert.ok(p.video.join(" ").includes("scale=720:1280")); assert.ok(!plan({ aspect: "9:16", alpha: true }).render.includes("4444")); assert.throws(() => plan({ aspect: "9:16", fps: 24 })); assert.equal(pct("Rendering 12% ... 48.5 %"), 48.5);
});
test("cập nhật: chữ ký đúng mới nhận; sai, cũ, sửa nội dung đều bị chặn", async () => {
  const { publicKey, privateKey } = crypto.generateKeyPairSync("ed25519"), pub = publicKey.export({ type: "spki", format: "pem" }), src = tmp(); fs.mkdirSync(src + "/skill/a b", { recursive: true }); fs.mkdirSync(src + "/templates"); fs.writeFileSync(src + "/skill/a b/x.md", "mới"); fs.writeFileSync(src + "/templates/t.json", "{}");
  const bin = U.pack({ skill: src + "/skill", templates: src + "/templates" }), m = U.sign({ version: 5, sha256: U.sha(bin), size: bin.length, notes: "Thêm mẫu", minApp: "1.0.0", created: 1 }, privateKey); const P = new U.Packs(tmp(), { version: 1, skill: "s", templates: "t" }, pub);
  const get = (meta, b = bin) => async (u) => (u.endsWith("json") ? { ok: true, status: 200, json: async () => meta } : { ok: true, arrayBuffer: async () => b }); assert.equal((await P.check("1.0.0", get(m))).version, 5); assert.ok((await P.check("0.9.0", get(m))).needApp);
  await assert.rejects(P.check("1.0.0", get({ ...m, notes: "bị sửa" })), /chữ ký/); await assert.rejects(P.install(m, get(m, Buffer.from("giả"))), /không khớp/); assert.equal(P.active().version, 1);
  const a = await P.install(m, get(m)); assert.equal(a.version, 5); assert.equal(fs.readFileSync(path.join(a.skill, "a b/x.md"), "utf8"), "mới"); assert.equal(await P.check("1.0.0", get(m)), null); await assert.rejects(P.install(m, get(m))); assert.equal(await P.check("1.0.0", async () => ({ status: 404 })), null);
});
test("gói có đường dẫn thoát ra ngoài bị chặn", () => { const b = require("node:zlib").gzipSync(JSON.stringify({ "skill/../../x": "eA==" })); assert.throws(() => U.unpack(b, tmp()), /đường dẫn lạ/); });
