#!/usr/bin/env node
// map3d.mjs <project> [--draft] : bakes the tilted satellite flight of <project>/map3d.json
//   assets/map/fly.mp4  graded satellite + tinted water + optional 3D buildings (no labels, no outline)
//   assets/map/track.js window.MAPTRACK: one camera matrix per frame, so outlines, routes, pins and cards are drawn LIVE
//                       on the exact spot (map3d_live.js). Changing text, colours or cue times never needs a new bake.
// camera key: "fit":[[lng,lat],...] instead of center+zoom puts all those points inside the safe box (box:[x0,y0,x1,y1])
// building: a tower on the real lot, see building3d.js
// map3d.json: { duration, camera:[{t,center:[lng,lat],zoom,pitch,bearing,ease}], look:{dim,water,buildings,sat} }
import { createRequire } from "node:module";
import { execSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";

const dir = resolve(process.argv[2] || "."), draft = process.argv.includes("--draft");
const M = JSON.parse(readFileSync(join(dir, "map3d.json"), "utf8"));
const [W, H] = M.size || [1080, 1920], FPS = M.fps || 25, N = Math.round(M.duration * FPS), step = draft ? 5 : 1;
const L = { dim: 0.5, sat: -0.25, water: "#0f9c8a", buildings: false, ...(M.look || {}) };
const B = M.building ? JSON.parse(JSON.stringify(M.building)) : null;
if (B?.plan?.image) B.plan.image = `data:image/${/png$/i.test(B.plan.image) ? "png" : "jpeg"};base64,${readFileSync(join(dir, B.plan.image)).toString("base64")}`;
if (B?.facade) for (const k of ["front", "side"]) if (B.facade[k]) { const p = join(dir, B.facade[k]); B.facade[k] = `data:image/${/png$/i.test(p) ? "png" : "jpeg"};base64,${readFileSync(p).toString("base64")}`; }
const cam = [...M.camera].sort((a, b) => a.t - b.t).map((k) => ({ pitch: 0, bearing: 0, ease: "io", ...k }));
const EASE = { lin: (x) => x, io: (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2), out: (x) => 1 - (1 - x) ** 3, in: (x) => x ** 3, sine: (x) => 0.5 - Math.cos(Math.PI * x) / 2 };
const merc = ([lng, lat]) => [(lng + 180) / 360, 0.5 - Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / (2 * Math.PI)];
const unmerc = ([x, y]) => [x * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180) / Math.PI];
// "height": keep the point <height> metres above the centre in the middle of the frame
function raise(c, h) { if (!h) return { center: c.center, zoom: c.zoom, pitch: c.pitch, bearing: c.bearing }; const d = h * Math.tan((c.pitch * Math.PI) / 180), b = (c.bearing * Math.PI) / 180; return { center: [c.center[0] + (d * Math.sin(b)) / (111320 * Math.cos((c.center[1] * Math.PI) / 180)), c.center[1] + (d * Math.cos(b)) / 110574], zoom: c.zoom, pitch: c.pitch, bearing: c.bearing }; }
// zoom and centre are tied together: the target glides on screen instead of swinging away while the camera falls
function at(t) {
  let i = cam.findIndex((k) => k.t > t); if (i === 0) return raise(cam[0], cam[0].height || 0); if (i < 0) return raise(cam[cam.length - 1], cam[cam.length - 1].height || 0);
  const a = cam[i - 1], b = cam[i], u = (EASE[b.ease] || EASE.io)((t - a.t) / (b.t - a.t)), z = a.zoom + (b.zoom - a.zoom) * u;
  const A = merc(a.center), B = merc(b.center), pitch = a.pitch + (b.pitch - a.pitch) * u, bearing = a.bearing + (b.bearing - a.bearing) * u, dz = b.zoom - a.zoom;
  const k = Math.abs(dz) < 0.05 ? u : (1 - 2 ** (-(z - a.zoom))) / (1 - 2 ** (-dz));
  return raise({ center: unmerc([A[0] + (B[0] - A[0]) * k, A[1] + (B[1] - A[1]) * k]), zoom: z, pitch, bearing }, (a.height || 0) + ((b.height || 0) - (a.height || 0)) * u);
}
function puppet() {
  const roots = [process.env.HYPERFRAMES_PUPPETEER_CORE, join(homedir(), "node_modules")];
  try { roots.push(join(execSync("npm root -g", { encoding: "utf8" }).trim(), "puppeteer-core")); } catch {}
  for (const r of roots.filter(Boolean)) { const p = r.endsWith("puppeteer-core") ? r : join(r, "puppeteer-core"); if (existsSync(join(p, "package.json"))) return createRequire(join(p, "package.json"))(p); }
  throw new Error("Thiếu puppeteer-core. Cài: npm install --global puppeteer-core");
}
function chrome() {
  if (process.env.CHROME) return process.env.CHROME;
  for (const base of [".cache/hyperframes/chrome/chrome-headless-shell", ".cache/puppeteer/chrome-headless-shell"].map((p) => join(homedir(), p)))
    if (existsSync(base)) for (const v of readdirSync(base).sort().reverse()) for (const i of readdirSync(join(base, v))) { const b = join(base, v, i, "chrome-headless-shell"); if (existsSync(b)) return b; }
  throw new Error("Không tìm thấy Chrome (đặt CHROME=...)");
}
const font = B ? readFileSync(new URL("../assets/fonts/BeVietnamPro-ExtraBold.ttf", import.meta.url)).toString("base64") : "";
const bl = L.buildings === true ? {} : L.buildings || null;
const layers = [
  { id: "bg", type: "background", paint: { "background-color": "#05070d" } },
  { id: "sat", type: "raster", source: "s", paint: { "raster-fade-duration": 0, "raster-brightness-max": L.dim, "raster-saturation": L.sat, "raster-contrast": 0.12 } },
  ...(L.water ? [{ id: "water", type: "fill", source: "o", "source-layer": "water", paint: { "fill-color": L.water, "fill-opacity": 0.5, "fill-antialias": true } },
    { id: "river", type: "line", source: "o", "source-layer": "waterway", minzoom: 11, paint: { "line-color": L.water, "line-opacity": 0.6, "line-width": ["interpolate", ["exponential", 2], ["zoom"], 12, 1, 18, 22] } }] : []),
  ...(bl ? [{ id: "b3", type: "fill-extrusion", source: "o", "source-layer": "building", minzoom: 13, filter: [">=", ["coalesce", ["get", "render_height"], 0], bl.min_height ?? 25], paint: { "fill-extrusion-color": bl.color || "#6f86ad", "fill-extrusion-height": ["coalesce", ["get", "render_height"], 6], "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0], "fill-extrusion-opacity": bl.opacity ?? 0.8, "fill-extrusion-vertical-gradient": true } }] : []),
];
const PAGE = `<!doctype html><html><head><script src="https://cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/dist/maplibre-gl.js"></script>
<style>*{margin:0}html,body,#map{width:${W}px;height:${H}px;overflow:hidden;background:#05070d}canvas{position:absolute;left:0;top:0}.maplibregl-control-container{display:none}</style></head><body><div id="map"></div><script>
var map=new maplibregl.Map({container:"map",interactive:false,attributionControl:false,fadeDuration:0,maxTileCacheSize:4000,pixelRatio:1,maxPitch:75,canvasContextAttributes:{preserveDrawingBuffer:true,antialias:true},
 center:${JSON.stringify(cam[0].center || cam[0].fit[0])},zoom:${cam[0].zoom || 12},
 style:{version:8,light:{anchor:"map",position:[1.4,210,35],intensity:.55},sources:{s:{type:"raster",tiles:["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],tileSize:256,maxzoom:${M.max_tile_zoom || 18}},
  o:{type:"vector",url:"https://tiles.openfreemap.org/planet"}},layers:${JSON.stringify(layers)}}});
window.__ready=new Promise(r=>map.on("load",r));
window.__fit=(k)=>{const [x0,y0,x1,y1]=k.box||[150,640,930,1480];map.jumpTo({center:k.fit[0],zoom:12,pitch:k.pitch,bearing:k.bearing});
 for(let i=0;i<14;i++){const p=k.fit.map(q=>map.project(q)),X=p.map(v=>v.x),Y=p.map(v=>v.y),w=Math.max(...X)-Math.min(...X),h=Math.max(...Y)-Math.min(...Y),c=[(Math.max(...X)+Math.min(...X))/2,(Math.max(...Y)+Math.min(...Y))/2];
  map.jumpTo({center:map.unproject([c[0]-(x0+x1)/2+${W}/2,c[1]-(y0+y1)/2+${H}/2])});if(k.fit.length>1)map.jumpTo({zoom:Math.min(k.max_zoom||18,map.getZoom()+.8*Math.log2(Math.min((x1-x0)/Math.max(w,1),(y1-y0)/Math.max(h,1))))});}
 return {center:map.getCenter().toArray(),zoom:map.getZoom()};};
window.__go=(c,o,ms,bt)=>new Promise(res=>{window.__bt=bt;map.jumpTo(c);let d=false;const fin=(late)=>{if(d)return;d=true;
  // exact ground homography from four projected points, in metres-like units around the origin
  const s=o.s,P=[[-s,-s],[s,-s],[s,s],[-s,s]].map(([x,y])=>{const X=o.x+x,Y=o.y+y,p=map.project([X*360-180,Math.atan(Math.sinh(Math.PI*(1-2*Y)))*180/Math.PI]);return [x/s,y/s,p.x,p.y]});
  res({late,P})};const t=setTimeout(()=>fin(true),ms);map.once("idle",()=>{clearTimeout(t);requestAnimationFrame(()=>fin(false))});map.triggerRepaint();});
</script>${B ? `<style>@font-face{font-family:BVP3;src:url(data:font/ttf;base64,${font}) format("truetype")}</style><script>${["unit3d.js", "building3d.js"].map((f) => readFileSync(new URL("./" + f, import.meta.url), "utf8")).join("\n")}</script><script type="module">import * as T from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";
await window.__ready;await document.fonts.load("800 100px BVP3","Căn");try{map.addLayer(await BUILDING3D(T,map,${JSON.stringify(B)}));window.__tower=1}catch(e){window.__tower="lỗi tòa nhà: "+(e.stack||e)}</script>` : ""}</body></html>`;
// 4 point pairs -> 3x3 (h33 = 1)
function homography(P) {
  const A = [], b = [];
  for (const [x, y, u, v] of P) { A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u); A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v); }
  for (let i = 0; i < 8; i++) { let p = i; for (let r = i + 1; r < 8; r++) if (Math.abs(A[r][i]) > Math.abs(A[p][i])) p = r; [A[i], A[p]] = [A[p], A[i]]; [b[i], b[p]] = [b[p], b[i]];
    for (let r = 0; r < 8; r++) if (r !== i) { const f = A[r][i] / A[i][i]; for (let c = i; c < 8; c++) A[r][c] -= f * A[i][c]; b[r] -= f * b[i]; } }
  return b.map((v, i) => v / A[i][i]);
}
const out = join(dir, "assets/map"), tmp = join(dir, ".fly"); mkdirSync(out, { recursive: true }); rmSync(tmp, { recursive: true, force: true }); mkdirSync(tmp);
const pm = puppet(), browser = await (pm.launch ? pm : pm.default).launch({ executablePath: chrome(), headless: true, args: ["--no-sandbox", "--hide-scrollbars", "--enable-webgl", "--ignore-gpu-blocklist", process.platform === "darwin" ? "--use-angle=metal" : "--use-angle=swiftshader", "--enable-unsafe-swiftshader", `--window-size=${W},${H}`] });
async function open() { const page = await browser.newPage(); page.on("pageerror", (e) => console.error("trang:", e.message)); await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 }); await page.setContent(PAGE, { waitUntil: "load" }); await page.evaluate(() => window.__ready);
  if (B) { await page.waitForFunction(() => window.__tower, { timeout: 40000 }); const e = await page.evaluate(() => window.__tower); if (e !== 1) throw new Error(e); } return page; }
const first = await open(); for (const k of cam) if (k.fit) Object.assign(k, await first.evaluate((k) => window.__fit(k), k));
const O = merc(M.origin || cam[cam.length - 1].center), idx = []; for (let i = 0; i < N; i += step) idx.push(i);
const mats = []; let late = 0; const t0 = Date.now(), workers = Math.min(3, idx.length);
await Promise.all(Array.from({ length: workers }, async (_, w) => {
  const a = Math.floor((idx.length * w) / workers), b = Math.floor((idx.length * (w + 1)) / workers), page = w ? await open() : first;
  for (let j = a; j < b; j++) {
    const c = at(idx[j] / FPS), s = 0.12 * 2 ** -c.zoom, r = await page.evaluate((c, o, ms, t) => window.__go(c, o, ms, t), c, { x: merc(c.center)[0], y: merc(c.center)[1], s }, 12000, idx[j] / FPS);
    if (r.late) late++;
    // matrix takes (mercator - origin) * K
    const K = 2 ** 20, cx = (merc(c.center)[0] - O[0]) * K, cy = (merc(c.center)[1] - O[1]) * K, k = s * K;
    mats[j] = homography(r.P.map(([x, y, u, v]) => [x * k + cx, y * k + cy, u, v])).map((v) => +v.toPrecision(9)).concat(+c.pitch.toFixed(2), +c.zoom.toFixed(3), +c.bearing.toFixed(2));
    writeFileSync(join(tmp, `f${String(j).padStart(5, "0")}.jpg`), await page.screenshot({ type: "jpeg", quality: 95 }));
  }
}));
await browser.close();
const ff = spawnSync("ffmpeg", ["-y", "-v", "error", "-framerate", String(FPS / step), "-i", join(tmp, "f%05d.jpg"), "-r", String(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "5", "-crf", "17", "-movflags", "+faststart", join(out, "fly.mp4")], { stdio: "inherit" });
if (ff.status) throw new Error("ffmpeg lỗi");
writeFileSync(join(out, "track.js"), `window.MAPTRACK=${JSON.stringify({ fps: FPS / step, origin: O, K: 2 ** 20, m: mats })};`);
rmSync(tmp, { recursive: true, force: true });
console.log(`${idx.length} khung, ${((Date.now() - t0) / 1000).toFixed(0)} giây${late ? `, CẢNH BÁO ${late} khung thiếu ảnh nền: chạy lại` : ""}`);
