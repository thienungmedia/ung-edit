// Đăng bản cập nhật cho mọi người (chạy từ máy chủ app, không nằm trong app).
// node scripts/publish.mjs --notes "Có gì mới" [--min-app 1.0.0] [--dry]
import fs from "node:fs"; import path from "node:path"; import os from "node:os"; import { execFileSync } from "node:child_process"; import { createRequire } from "node:module";
const U = createRequire(import.meta.url)("../app/lib/update.js"), R = path.resolve(import.meta.dirname, ".."), arg = (n, d) => { const i = process.argv.indexOf(n); return i < 0 ? d : process.argv[i + 1]; };
const O = os.homedir() + "/.ung-edit-owner", C = os.homedir() + "/.claude/skills", notes = arg("--notes"); if (!notes) throw new Error("Thiếu --notes");
const o = execFileSync("python3", [R + "/scripts/build-skill.py", "--source", C + "/thienung-editor", "--hf", C, "--out", R + "/skill", "--private", O + "/private.json"], { encoding: "utf8" }); console.log(o.trim());
const bin = U.pack({ skill: R + "/skill", templates: R + "/templates", ui: R + "/app/renderer" }), r = await fetch(U.FEED + "pack.json"); if (!r.ok && r.status !== 404) throw new Error("GitHub trả lời " + r.status); const live = r.ok ? (await r.json()).version : 1;
const m = U.sign({ version: live + 1, sha256: U.sha(bin), size: bin.length, notes, minApp: arg("--min-app", JSON.parse(fs.readFileSync(R + "/app/package.json")).version), created: Date.now() }, fs.readFileSync(O + "/key.pem")); if (!U.verify(m)) throw new Error("Khoá ký không khớp với app.");
const own = JSON.parse(fs.readFileSync(R + "/app/package.json")).pack; if (m.version < own) throw new Error(`App đang kèm gói ${own}, gói đăng lên không được thấp hơn (${m.version}).`);
const d = R + "/dist/goi-" + m.version; fs.mkdirSync(d, { recursive: true }); fs.writeFileSync(d + "/pack.bin", bin); fs.writeFileSync(d + "/pack.json", JSON.stringify(m)); console.log(`gói ${m.version}: ${(bin.length / 1e6).toFixed(1)} MB`);
if (!process.argv.includes("--dry")) console.log(execFileSync("gh", ["release", "create", "goi-" + m.version, d + "/pack.json", d + "/pack.bin", "--repo", U.REPO, "--title", "Bản cập nhật " + m.version, "--notes", notes, "--latest"], { encoding: "utf8" }));
