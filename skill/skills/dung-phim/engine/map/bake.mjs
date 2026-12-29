#!/usr/bin/env node
// bake.mjs — record the real-imagery camera move of every map segment in <project>/map.json.
//
//   node bake.mjs <project-dir>             bakes each segment into <project-dir>/assets/map/<id>.mp4
//   node bake.mjs <project-dir> --only map2 bakes one segment
//   A segment whose camera and length did not change since the last bake is skipped (--force redoes it),
//   so moving cues around never needs a re-bake.
//
// Why bake: HyperFrames renders must be deterministic and offline, and live tiles are neither.
// MapLibre runs in headless Chrome, each frame waits for every tile, and only the moving frames are
// captured; the hold is the last frame cloned by ffmpeg. Output is all-intra (-g 1) so every frame
// seeks cleanly. Pins, rings, labels and the lot border are NOT baked: build.mjs draws them live.
import { createRequire } from "node:module";
import { execSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { loadMap, makePlan } from "./mapplan.mjs";
import { centerFor } from "./geo.mjs";

const dir = resolve(process.argv[2] || ".");
const only = process.argv.includes("--only") ? process.argv[process.argv.indexOf("--only") + 1] : null;
const force = process.argv.includes("--force");
const plan = makePlan(loadMap(join(dir, "map.json")));
const { W, H, FPS: fps, style } = plan;
const MAXZ = 19;

function loadPuppeteer() {
  const roots = [process.env.HYPERFRAMES_PUPPETEER_CORE, join(homedir(), "node_modules")];
  try { roots.push(join(execSync("npm root -g", { encoding: "utf8" }).trim(), "puppeteer-core")); } catch {}
  for (const r of roots.filter(Boolean)) {
    const p = r.endsWith("puppeteer-core") ? r : join(r, "puppeteer-core");
    if (existsSync(join(p, "package.json"))) return createRequire(join(p, "package.json"))(p);
  }
  throw new Error("Thiếu puppeteer-core. Cài từ thư mục home: cd ~ && npm install --global puppeteer-core");
}

function findChrome() {
  if (process.env.CHROME && existsSync(process.env.CHROME)) return process.env.CHROME;
  for (const base of [join(homedir(), ".cache", "hyperframes", "chrome", "chrome-headless-shell"), join(homedir(), ".cache", "puppeteer", "chrome-headless-shell")]) {
    if (!existsSync(base)) continue;
    for (const v of readdirSync(base).sort().reverse())
      for (const inner of readdirSync(join(base, v))) {
        const bin = join(base, v, inner, "chrome-headless-shell");
        if (existsSync(bin)) return bin;
      }
  }
  throw new Error("Không tìm thấy Chrome. Đặt CHROME=/đường/dẫn/chrome-headless-shell, hoặc chạy một lần `npx hyperframes render` để nó tải về.");
}

const PAGE = `<!doctype html><html><head>
<link href="https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/dist/maplibre-gl.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/dist/maplibre-gl.js"></script>
<style>*{margin:0}html,body,#map{width:${W}px;height:${H}px;overflow:hidden;background:#05070d}.maplibregl-control-container{display:none!important}</style>
</head><body><div id="map"></div><script>
var map=new maplibregl.Map({container:"map",style:{version:8,
  sources:{s:{type:"raster",tiles:[${JSON.stringify(style.tiles)}],tileSize:256,maxzoom:${MAXZ}}},
  layers:[{id:"bg",type:"background",paint:{"background-color":"#05070d"}},{id:"s",type:"raster",source:"s",paint:{"raster-fade-duration":0}}]},
  center:${JSON.stringify(plan.views.wide.center)},zoom:${plan.views.wide.zoom},interactive:false,attributionControl:false,fadeDuration:0,
  preserveDrawingBuffer:true,maxTileCacheSize:8000,pixelRatio:1});
window.__ready=new Promise(function(r){map.on("load",r);});
window.__cam=function(c){map.jumpTo(c);};
window.__idle=function(ms){return new Promise(function(res){var done=false;
  var t=setTimeout(function(){if(!done){done=true;res(true);}},ms);
  map.once("idle",function(){if(!done){done=true;clearTimeout(t);requestAnimationFrame(function(){res(false);});}});
  map.triggerRepaint();});};
</script></body></html>`;

const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2);

const pmod = loadPuppeteer();
const puppeteer = pmod.launch ? pmod : pmod.default;
let browser = await puppeteer.launch({
  executablePath: findChrome(),
  headless: true,
  args: ["--no-sandbox", "--hide-scrollbars", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--enable-webgl", `--window-size=${W},${H}`],
});
mkdirSync(join(dir, "assets", "map"), { recursive: true });
try {
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.setContent(PAGE, { waitUntil: "load" });
  await page.evaluate(() => window.__ready);
  for (const seg of plan.segments) {
    if (only && seg.id !== only) continue;
    const key = JSON.stringify({ shot: seg.shot, move: seg.move, dur: seg.dur, W, H, fps, tiles: style.tiles });
    const out = join(dir, "assets", "map", `${seg.id}.mp4`);
    const keyFile = join(dir, "assets", "map", `${seg.id}.bake.json`);
    if (!force && existsSync(out) && existsSync(keyFile) && readFileSync(keyFile, "utf8") === key) {
      console.log(`[${seg.id}] không đổi, bỏ qua`);
      continue;
    }
    const shot = { id: seg.id, from: seg.shot.from, to: seg.shot.to, focus: [seg.shot.from.focus, seg.shot.to.focus], move: seg.move, duration: seg.dur };
    const frames = join(dir, ".bake", shot.id);
    rmSync(frames, { recursive: true, force: true });
    mkdirSync(frames, { recursive: true });
    const n = shot.move > 0 ? Math.max(2, Math.round(shot.move * fps)) : 1;
    const holdS = Math.max(0, shot.duration - n / fps);
    console.log(`[${shot.id}] zoom ${shot.from.zoom} → ${shot.to.zoom}, ${n} khung chuyển động + giữ ${holdS.toFixed(1)}s`);
    const t0 = Date.now();
    let timeouts = 0;
    for (let i = 0; i < n; i++) {
      const k = n === 1 ? 1 : ease(i / (n - 1));
      const lerp = (a, b) => a + (b - a) * k;
      // keep the lot gliding in a straight line from one focus point to the other while zooming
      const zoom = lerp(shot.from.zoom, shot.to.zoom);
      const focus = [lerp(shot.focus[0][0], shot.focus[1][0]), lerp(shot.focus[0][1], shot.focus[1][1])];
      await page.evaluate((c) => window.__cam(c), { center: centerFor(plan.center, zoom, focus, W, H), zoom });
      if (await page.evaluate((ms) => window.__idle(ms), 15000)) timeouts++;
      const img = await page.screenshot({ type: "jpeg", quality: 94, clip: { x: 0, y: 0, width: W, height: H } });
      writeFileSync(join(frames, `f${String(i).padStart(4, "0")}.jpg`), img);
      if (i % 30 === 0 || i === n - 1)
        console.log(`  ${i + 1}/${n} · ${((Date.now() - t0) / 1000 / (i + 1)).toFixed(2)} s/khung`);
    }
    if (timeouts) console.warn(`  CẢNH BÁO: ${timeouts} khung chưa tải đủ ảnh nền — nên bake lại.`);
    const r = spawnSync("ffmpeg", [
      "-y", "-loglevel", "error", "-framerate", String(fps), "-i", join(frames, "f%04d.jpg"),
      "-vf", `tpad=stop_mode=clone:stop_duration=${holdS.toFixed(3)}`, "-t", String(shot.duration),
      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "1", "-crf", "19", "-movflags", "+faststart", out,
    ], { stdio: "inherit" });
    if (r.status !== 0) throw new Error(`ffmpeg lỗi khi ghi ${out}`);
    rmSync(frames, { recursive: true, force: true });
    writeFileSync(keyFile, key);
    console.log(`  → ${out}`);
  }
} finally {
  await browser?.close();
  rmSync(join(dir, ".bake"), { recursive: true, force: true });
}
