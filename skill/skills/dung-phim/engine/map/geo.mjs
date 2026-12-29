// geo.mjs — Web Mercator math shared by bake and build.
// MapLibre's world is 512·2^zoom px wide at any zoom (independent of raster tileSize), so with
// pitch 0 / bearing 0 a lng,lat projects to the screen exactly as below. That lets build.mjs place
// every pin, ring and lot border without a browser, matching the baked basemap pixel for pixel.

const R_EARTH_KM = 6371.0088;

export function worldPx([lng, lat], zoom) {
  const ws = 512 * 2 ** zoom;
  const s = Math.sin((lat * Math.PI) / 180);
  return [((lng + 180) / 360) * ws, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * ws];
}

/** Screen position of `pt` for a camera {center, zoom} on a W×H canvas. */
export function project(pt, view, W, H) {
  const p = worldPx(pt, view.zoom);
  const c = worldPx(view.center, view.zoom);
  return [p[0] - c[0] + W / 2, p[1] - c[1] + H / 2];
}

export function haversineKm(a, b) {
  const toR = (d) => (d * Math.PI) / 180;
  const dLat = toR(b[1] - a[1]);
  const dLng = toR(b[0] - a[0]);
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(toR(a[1])) * Math.cos(toR(b[1])) * Math.sin(dLng / 2) ** 2;
  return 2 * R_EARTH_KM * Math.asin(Math.sqrt(h));
}

/** Polygon (lng,lat ring) approximating a circle of `km` around `c`. */
export function circleRing(c, km, n = 120) {
  const dLat = km / 110.574;
  const dLng = km / (111.32 * Math.cos((c[1] * Math.PI) / 180));
  return Array.from({ length: n }, (_, i) => {
    const t = (i / n) * 2 * Math.PI;
    return [c[0] + dLng * Math.cos(t), c[1] + dLat * Math.sin(t)];
  });
}

/**
 * Largest zoom at which every point stays inside the box of half-size (halfW, halfH) px
 * around `center` (the camera stays centred on the lot, so the fit is symmetric).
 */
export function fitZoom(center, points, halfW, halfH, maxZoom = 19) {
  const c0 = worldPx(center, 0);
  let need = 0; // required 2^-zoom scale
  for (const p of points) {
    const q = worldPx(p, 0);
    need = Math.max(need, Math.abs(q[0] - c0[0]) / halfW, Math.abs(q[1] - c0[1]) / halfH);
  }
  if (need === 0) return maxZoom;
  return Math.min(maxZoom, Math.log2(1 / need));
}

/** "1,2 km" / "850 m" in Vietnamese number style. */
export function fmtDistance(km) {
  if (km < 1) return `${Math.round((km * 1000) / 10) * 10} m`;
  return `${km.toFixed(1).replace(".", ",")} km`;
}

/** Inverse of worldPx. */
export function unworld([x, y], zoom) {
  const ws = 512 * 2 ** zoom;
  const lng = (x / ws) * 360 - 180;
  const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / ws))) * 180) / Math.PI;
  return [lng, lat];
}

/** Camera centre that puts `pt` at screen point `focus` on a W×H canvas. */
export function centerFor(pt, zoom, focus, W, H) {
  const p = worldPx(pt, zoom);
  return unworld([p[0] - (focus[0] - W / 2), p[1] - (focus[1] - H / 2)], zoom);
}
