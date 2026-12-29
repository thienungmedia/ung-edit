// mapplan.mjs — map.json → views, segments, camera shots and projected points (1080×1920 only).
// bake.mjs and mapscene.mjs both call makePlan(), so baked imagery and drawn overlays always agree.
import { readFileSync } from "node:fs";
import { centerFor, circleRing, fitZoom, fmtDistance, haversineKm, project } from "./geo.mjs";

export const W = 1080, H = 1920, FPS = 25;
// Where TikTok, Reels and Shorts draw nothing on top: y 288–1248, x 120–888 (right edge 780 below y 840).
export const SAFE = { left: 120, top: 288, bottom: 1248, right: (y) => (y > 840 ? 780 : 888) };
export const FOCUS = { area: [504, 760], lot: [540, 600] };

export const STYLES = {
  satellite: {
    tiles: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    credit: "Ảnh vệ tinh: Esri, Maxar, Earthstar Geographics",
  },
  dark: { tiles: "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png", credit: "© CARTO, © OpenStreetMap" },
  light: { tiles: "https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png", credit: "© CARTO, © OpenStreetMap" },
};

const r2 = (x) => Math.round(x * 100) / 100;

function lngLat(v, what) {
  if (!Array.isArray(v) || v.length !== 2 || !v.every(Number.isFinite))
    throw new Error(`${what}: cần [kinh độ, vĩ độ], ví dụ [106.7009, 10.7769]; nhận ${JSON.stringify(v)}`);
  if (v[1] > 100 && v[0] < 30)
    throw new Error(`${what}: bị đảo. Google Maps cho "vĩ độ, kinh độ"; map.json cần [kinh độ, vĩ độ].`);
  return v;
}

export const loadMap = (file) => JSON.parse(readFileSync(file, "utf8"));

/** Map-only films: lay segments and cues out on a default rhythm when map.json gives none. */
function autoSegments(M, pois) {
  const segs = [];
  let t = 0;
  const area = { id: "map1", view: "area", fly: true, from: 0, cues: {} };
  if (M.title) { area.cues.title = 0.4; area.cues.title_out = 3.0; }
  area.cues.pin = M.title ? 3.2 : 1.9;
  t = area.cues.pin + 0.6;
  if ((M.rings_km || []).length) { area.cues.rings = t; t += 0.5 * M.rings_km.length + 0.3; }
  pois.forEach((p) => { area.cues[p.id] = r2(t); t += 1.5; });
  area.to = r2(t + 1.2);
  segs.push(area);
  const lot = { id: "map2", view: "lot", fly: true, from: area.to, cues: {} };
  t = area.to + 2.3;
  lot.cues.outline = r2(t); t += 1.2;
  if (M.lot?.image) { lot.cues.photo = r2(t); t += 3.2; }
  if (M.facts?.length) { lot.cues.facts = r2(t); t += 2.6 + 0.5 * M.facts.length; }
  if (M.cta) { lot.cues.cta = r2(t); t += 4.0; }
  lot.to = r2(t + 0.6);
  segs.push(lot);
  return segs;
}

export function makePlan(M) {
  const style = STYLES[M.map_style || "satellite"] || STYLES.satellite;
  const lot = M.lot || {};
  const center = lngLat(lot.center, "lot.center");
  const polygon = lot.polygon?.length >= 3 ? lot.polygon.map((p, i) => lngLat(p, `lot.polygon[${i}]`)) : null;
  const rings = (M.rings_km || []).filter((k) => k > 0).sort((a, b) => a - b);
  const pois = (M.pois || []).map((p, i) => {
    const at = lngLat(p.at, `pois[${i}].at`);
    const km = haversineKm(center, at);
    return { ...p, id: p.id || `poi${i + 1}`, at, km, distance: fmtDistance(km) };
  });

  const maxZ = Math.min(19, M.max_zoom || 18.6);
  const zPoi = pois.length ? fitZoom(center, pois.map((p) => p.at), 330, 350, maxZ) : null;
  const zRing = rings.length ? fitZoom(center, circleRing(center, rings[rings.length - 1], 8), 384, 470, maxZ) : 15.5;
  const zArea = r2(M.camera?.area_zoom ?? Math.min(zPoi ?? zRing, 16.5));
  const zLot = r2(M.camera?.lot_zoom ?? Math.max(zArea + 1.2, polygon ? fitZoom(center, polygon, 170, 170, maxZ) : 18.2));
  const zWide = r2(M.camera?.wide_zoom ?? Math.max(zArea - 2.6, 8));
  const views = {
    wide: { center: centerFor(center, zWide, FOCUS.area, W, H), zoom: zWide, focus: FOCUS.area },
    area: { center: centerFor(center, zArea, FOCUS.area, W, H), zoom: zArea, focus: FOCUS.area },
    lot: { center: centerFor(center, zLot, FOCUS.lot, W, H), zoom: zLot, focus: FOCUS.lot },
  };

  const segments = (M.segments?.length ? M.segments : autoSegments(M, pois)).map((s, i) => {
    const id = s.id || `map${i + 1}`;
    const view = s.view === "lot" ? "lot" : "area";
    const dur = r2(s.to - s.from);
    if (!(dur > 0)) throw new Error(`segments[${i}]: "to" phải lớn hơn "from"`);
    const fly = s.fly !== false;
    const fromView = view === "area" ? views.wide : views.area;
    const move = fly ? Math.min(view === "area" ? 2.0 : 2.3, dur * 0.45) : 0;
    return { ...s, id, view, dur, fly, move: r2(move), shot: { from: fly ? fromView : views[view], to: views[view] } };
  });

  const px = (p, v) => project(p, v, W, H).map(r2);
  const A = views.area, Lv = views.lot;
  const lotA = px(center, A);
  return {
    M, W, H, FPS, style, center, views, segments,
    area: {
      lot: lotA,
      rings: rings.map((km) => ({ km, label: Number.isInteger(km) ? `${km} km` : fmtDistance(km), r: r2(Math.abs(px(circleRing(center, km, 4)[1], A)[1] - lotA[1])) })),
      pois: pois.map((p) => { const [x, y] = px(p.at, A); return { ...p, x, y, side: p.label_side || (x > lotA[0] ? "right" : "left") }; }),
    },
    lot: { center: px(center, Lv), polygon: polygon ? polygon.map((p) => px(p, Lv)) : null },
  };
}
