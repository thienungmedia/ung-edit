// Tải và xếp mọi công cụ đi kèm app vào vendor/<nền tảng>. Chỉ lấy từ nguồn chính thức, có mã băm thì kiểm tra.
// node scripts/fetch-vendor.mjs mac-arm64 | win-x64
import { execFileSync as x } from "node:child_process"; import { createHash } from "node:crypto"; import fs from "node:fs"; import path from "node:path"; import { Readable } from "node:stream"; import { pipeline } from "node:stream/promises";
const ROOT = path.resolve(import.meta.dirname, ".."), T = process.argv[2]; const WIN = T === "win-x64";
if (!["mac-arm64", "win-x64"].includes(T)) throw new Error("mac-arm64 | win-x64");
const HF = "0.10.81", NODE = "v26.15.1", CHROME = "158.0.8127.107", PY = "3.12.16", PYREL = "20261215", WHISPER = "v1.9.6", WHISPER_WIN = "b5907";
const V = path.join(ROOT, "vendor", T), D = path.join(ROOT, "vendor-src", "dl"), COMMON = path.join(ROOT, "vendor", "common");
for (const d of [V, D, COMMON, V + "/bin"]) fs.mkdirSync(d, { recursive: true });
const sha = (f) => { const h = createHash("sha256"), fd = fs.openSync(f), b = Buffer.alloc(1 << 22); let n; while ((n = fs.readSync(fd, b))) h.update(b.subarray(0, n)); fs.closeSync(fd); return h.digest("hex"); };
async function dl(url, name, want) {
  const f = path.join(D, name);
  if (!fs.existsSync(f)) { console.log("↓", name); const r = await fetch(url); if (!r.ok) throw new Error(`${r.status} ${url}`); await pipeline(Readable.fromWeb(r.body), fs.createWriteStream(f + ".part")); fs.renameSync(f + ".part", f); }
  const got = sha(f); if (want && got !== want) { fs.rmSync(f); throw new Error(`Sai mã băm: ${name}`); }
  if (!want) console.log("  sha256", name, got); return f;
}
const ghDigest = async (repo, tag, name) => { const j = await (await fetch(`https://api.github.com/repos/${repo}/releases/tags/${tag}`)).json(); const a = j.assets?.find((a) => a.name === name); if (!a) throw new Error(`${repo} ${tag} ${name}: không thấy`); return a.digest?.replace("sha256:", ""); };
const fresh = (d) => { fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d, { recursive: true }); return d; };
const done = (d) => fs.existsSync(path.join(d, ".ok")), ok = (d) => fs.writeFileSync(path.join(d, ".ok"), "");

// Node
if (!done(V + "/node")) {
  const n = WIN ? `node-${NODE}-win-x64.zip` : `node-${NODE}-darwin-arm64.tar.gz`;
  const sums = await (await fetch(`https://nodejs.org/dist/${NODE}/SHASUMS256.txt`)).text();
  const f = await dl(`https://nodejs.org/dist/${NODE}/${n}`, n, sums.split("\n").find((l) => l.endsWith(n)).split(" ")[0]);
  const t = fresh(D + "/x-node-" + T); x("tar", ["-xf", f, "-C", t, "--strip-components=1"]); fresh(V + "/node");
  fs.copyFileSync(t + (WIN ? "/node.exe" : "/bin/node"), V + "/node/" + (WIN ? "node.exe" : "node")); fs.copyFileSync(t + "/LICENSE", V + "/node/LICENSE"); fs.rmSync(t, { recursive: true }); ok(V + "/node");
}
// ffmpeg + ffprobe
if (!done(V + "/ffmpeg")) {
  fresh(V + "/ffmpeg");
  for (const b of ["ffmpeg", "ffprobe"]) { const n = `${b}-${WIN ? "win32-x64" : "darwin-arm64"}`; const f = await dl(`https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/${n}`, n, await ghDigest("eugeneware/ffmpeg-static", "b6.1.1", n)); const o = `${V}/ffmpeg/${b}${WIN ? ".exe" : ""}`; fs.copyFileSync(f, o); fs.chmodSync(o, 0o755); }
  const l = `${WIN ? "win32-x64" : "darwin-arm64"}.LICENSE`; fs.copyFileSync(await dl(`https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/${l}`, l), V + "/ffmpeg/LICENSE"); ok(V + "/ffmpeg");
}
// Python + numpy + opencv
if (!done(V + "/python")) {
  const n = `cpython-${PY}+${PYREL}-${WIN ? "x86_64-pc-windows-msvc" : "aarch64-apple-darwin"}-install_only_stripped.tar.gz`;
  const f = await dl(`https://github.com/astral-sh/python-build-standalone/releases/download/${PYREL}/${encodeURIComponent(n)}`, n, await ghDigest("astral-sh/python-build-standalone", PYREL, n));
  fresh(V + "/python"); x("tar", ["-xf", f, "-C", V + "/python", "--strip-components=1"]);
  const site = WIN ? V + "/python/Lib/site-packages" : V + "/python/lib/python3.12/site-packages";
  x("uv", ["pip", "install", "--target", site, "--python-version", "3.12", "--python-platform", WIN ? "x86_64-pc-windows-msvc" : "aarch64-apple-darwin", "--only-binary", ":all:", "numpy", "opencv-python-headless", "yt-dlp"], { stdio: "inherit" });
  if (WIN) fs.copyFileSync(V + "/python/python.exe", V + "/python/python3.exe");
  ok(V + "/python");
}
// HyperFrames + onnxruntime + sharp đúng nền tảng
if (!done(V + "/hf")) {
  fresh(V + "/hf"); fs.writeFileSync(V + "/hf/package.json", JSON.stringify({ private: true, dependencies: { hyperframes: HF, "onnxruntime-node": "1.21.1", sharp: "*" } }));
  x("npm", ["install", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund", ...(WIN ? ["--os=win32", "--cpu=x64"] : ["--os=darwin", "--cpu=arm64"])], { cwd: V + "/hf", stdio: "inherit" });
  { const d = V + "/hf/node_modules/hyperframes/dist"; let n = 0; for (const f of fs.readdirSync(d)) if (/^chunk-.*\.js$/.test(f)) { const t = fs.readFileSync(d + "/" + f, "utf8"); if (t.includes("server.listen(port);")) { fs.writeFileSync(d + "/" + f, t.replaceAll("server.listen(port);", 'server.listen(port, "127.0.0.1");')); n++; } } if (n !== 1) throw new Error("HyperFrames đổi cách mở cổng, xem lại chỗ vá 127.0.0.1"); } // chỉ máy này xem được phim, máy khác trong mạng thì không
  const o = V + "/hf/node_modules/onnxruntime-node/bin"; for (const nv of fs.readdirSync(o)) for (const os of fs.readdirSync(`${o}/${nv}`)) if (os !== (WIN ? "win32" : "darwin")) fs.rmSync(`${o}/${nv}/${os}`, { recursive: true }); else for (const a of fs.readdirSync(`${o}/${nv}/${os}`)) if (a !== (WIN ? "x64" : "arm64")) fs.rmSync(`${o}/${nv}/${os}/${a}`, { recursive: true });
  ok(V + "/hf");
}
// Trình duyệt dựng hình
if (!done(V + "/chrome")) {
  const p = WIN ? "win64" : "mac-arm64"; const f = await dl(`https://storage.googleapis.com/chrome-for-testing-public/${CHROME}/${p}/chrome-headless-shell-${p}.zip`, `chs-${CHROME}-${p}.zip`);
  fresh(V + "/chrome"); x("unzip", ["-q", f, "-d", V + "/chrome"]); ok(V + "/chrome");
}
// whisper.cpp
if (!done(V + "/whisper")) {
  fresh(V + "/whisper");
  if (WIN) { const f = await dl(`https://github.com/ggml-org/whisper.cpp/releases/download/${WHISPER_WIN}/whisper-bin-x64.zip`, `whisper-${WHISPER_WIN}-x64.zip`, "ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b"); const t = fresh(D + "/x-whisper"); x("unzip", ["-q", f, "-d", t]); const r = fs.existsSync(t + "/Release") ? t + "/Release" : t; for (const n of fs.readdirSync(r)) if (n === "whisper-cli.exe" || /^(ggml|whisper).*\.dll$/.test(n)) fs.copyFileSync(`${r}/${n}`, `${V}/whisper/${n}`); }
  else { const f = await dl(`https://github.com/ggml-org/whisper.cpp/archive/refs/tags/${WHISPER}.tar.gz`, `whisper-${WHISPER}.tar.gz`); const t = fresh(D + "/x-whisper-src"); x("tar", ["-xf", f, "-C", t, "--strip-components=1"]);
    x("cmake", ["-S", t, "-B", t + "/b", "-DCMAKE_BUILD_TYPE=Release", `-DCMAKE_C_FLAGS="-ffile-prefix-map=${D}=/build"`, `-DCMAKE_CXX_FLAGS="-ffile-prefix-map=${D}=/build"`, `-DCMAKE_OBJC_FLAGS="-ffile-prefix-map=${D}=/build"`, "-DBUILD_SHARED_LIBS=OFF", "-DGGML_METAL=ON", "-DGGML_METAL_EMBED_LIBRARY=ON", "-DGGML_OPENMP=OFF", "-DGGML_NATIVE=OFF", "-DCMAKE_OSX_DEPLOYMENT_TARGET=12.0", "-DWHISPER_BUILD_TESTS=OFF", "-DWHISPER_BUILD_SERVER=OFF"], { stdio: "inherit" }); x("cmake", ["--build", t + "/b", "-j", "8", "--target", "whisper-cli"], { stdio: "inherit" }); fs.copyFileSync(t + "/b/bin/whisper-cli", V + "/whisper/whisper-cli"); fs.copyFileSync(t + "/LICENSE", V + "/whisper/LICENSE"); fs.rmSync(t, { recursive: true }); }
  ok(V + "/whisper");
}
// Model dùng chung
fs.mkdirSync(COMMON + "/models", { recursive: true });
// Windows sạch không có sẵn thư viện chạy Visual C++: đặt bản có chữ ký của Microsoft cạnh từng công cụ cần nó
if (WIN) {
  const f = await dl("https://files.pythonhosted.org/packages/98/33/be9ef68901200813fc174a06758b4ae48ca4eb58fa783280dd879d5fd048/msvc_runtime-14.51.36231-cp312-cp312-win_amd64.whl", "msvc-runtime.whl", "89f70d1a37bb64164cdb09d02dd82d6b1400e1310be2995b4ed5a9f23efe2222"), t = fresh(D + "/x-msvc"); x("unzip", ["-q", f, "-d", t]); const r = t + "/msvc_runtime-14.51.36231.data/data/Scripts/";
  for (const d of ["/whisper", "/python", "/hf/node_modules/onnxruntime-node/bin/napi-v3/win32/x64"]) for (const n of ["msvcp140.dll", "msvcp140_1.dll", "vcomp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"]) if (!fs.existsSync(V + d + "/" + n)) fs.copyFileSync(r + n, V + d + "/" + n);
}
const m = COMMON + "/models/ggml-large-v3-turbo-q5_0.bin"; if (!fs.existsSync(m)) fs.renameSync(await dl("https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin", "turbo-q5.bin", "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"), m);
const u = COMMON + "/models/u2net_human_seg.onnx"; if (!fs.existsSync(u)) fs.renameSync(await dl("https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx", "u2net.onnx", "01eb6a29a5c4d8edb30b56adad9bb3a2a0535338e480724a213e0acfd2d1c73c"), u);
// Lệnh gọn trong bin/
const B = V + "/bin";
if (WIN) { fs.writeFileSync(B + "/hf.cmd", '@echo off\r\n"%~dp0..\\node\\node.exe" "%~dp0..\\hf\\node_modules\\hyperframes\\bin\\hyperframes.mjs" %*\r\n'); }
fs.writeFileSync(B + "/hf", `#!/bin/sh\nd="$(cd "$(dirname "$0")/.." && pwd)"\nexec "$d/node/node" "$d/hf/node_modules/hyperframes/bin/hyperframes.mjs" "$@"\n`); fs.chmodSync(B + "/hf", 0o755);
if (!WIN) fs.writeFileSync(B + "/python3", `#!/bin/sh\nd="$(cd "$(dirname "$0")/.." && pwd)"\nexec "$d/python/bin/python3.12" "$@"\n`, { mode: 0o755 });
console.log("XONG", T);
