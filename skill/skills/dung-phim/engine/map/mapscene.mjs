#!/usr/bin/env node
// mapscene.mjs — write the map segments of a film in the house style (see styles/bds/map.md).
//
//   node mapscene.mjs <project>               hybrid: compositions/<seg>.html + map_layer.json, which the
//                                             talking-head build.py splices into its index.html
//   node mapscene.mjs <project> --standalone  map-only film: also writes index.html (SFX, music if
//                                             assets/bgm/bed.wav exists), no footage
//
// Times in map.json are ABSOLUTE film seconds, anchored to the spoken words (cue = word start).
import { copyFileSync, existsSync, mkdirSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { FPS, H, SAFE, W, loadMap, makePlan } from "./mapplan.mjs";
import { ICONS, iconFor } from "./icons.mjs";

const SKILL = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const dir = resolve(process.argv[2] || ".");
const standalone = process.argv.includes("--standalone");
const plan = makePlan(loadMap(join(dir, "map.json")));
const { M, style } = plan;
const r2 = (x) => Math.round(x * 100) / 100;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const BLUE = M.accent || "#4F97FF", BLUE2 = "#1A5CF2";

// ------------------------------------------------------------------ house style (from build_flat_example.py)
const FONTS = `
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-SemiBold.ttf');font-weight:600;font-style:normal}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-ExtraBold.ttf');font-weight:800;font-style:normal}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-Black.ttf');font-weight:900;font-style:normal}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-BlackItalic.ttf');font-weight:900;font-style:italic}
@font-face{font-family:'PFD';src:url('assets/fonts/PlayfairDisplay-Italic.ttf');font-weight:400 900;font-style:italic}
@font-face{font-family:'AntonVN';src:url('assets/fonts/Anton-Regular.ttf');font-weight:400;font-style:normal}`;
const CSS = `
#root{position:absolute;inset:0;overflow:hidden;font-family:'BVP',sans-serif;-webkit-font-smoothing:antialiased;color:#fff}
.h{opacity:0;visibility:hidden}
.ov{position:absolute;left:0;top:0}
.glass{position:absolute;background:rgba(12,16,26,.82);-webkit-backdrop-filter:blur(22px);backdrop-filter:blur(22px);border:1.5px solid rgba(255,255,255,.16);border-radius:32px;color:#fff;box-shadow:0 26px 70px rgba(0,0,0,.45)}
.lab{font-weight:600;font-size:28px;line-height:1.3;letter-spacing:.12em;text-transform:uppercase;color:rgba(255,255,255,.66)}
.num{font-family:'AntonVN';font-weight:400;font-variant-numeric:tabular-nums;line-height:1.05}
.blue{color:${BLUE}}
.serif{font-family:'PFD';font-style:italic;font-weight:600}
.l1{display:block;font-weight:800;font-size:54px;line-height:1.3;color:#fff;text-transform:uppercase;letter-spacing:.01em;filter:drop-shadow(0 3px 16px rgba(0,0,0,.75))}
.key{display:inline-block;font-weight:900;font-style:italic;font-size:104px;line-height:1.25;padding:4px 30px 0 0;text-transform:uppercase;letter-spacing:-.015em;
  background:linear-gradient(180deg,#BFE0FF 0%,#6AAEFF 50%,#2F7BFF 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 6px 22px rgba(0,0,0,.65))}
.chip{position:absolute;padding:12px 28px;border-radius:999px;background:${BLUE2};color:#fff;font-weight:900;font-size:32px;letter-spacing:.06em;white-space:nowrap;box-shadow:0 12px 30px rgba(0,0,0,.45)}
.credit{position:absolute;right:22px;bottom:18px;padding:5px 12px;border-radius:8px;background:rgba(0,0,0,.55);font-size:18px;font-weight:600;opacity:.85}`;

const HELPERS = (start) => `
const S=${start};
const tl=gsap.timeline({paused:true});
const $=(s)=>document.querySelector(s);
const L=(t)=>Math.max(0,+(t-S).toFixed(3));
const IN=(s,t,o={})=>tl.fromTo(s,{autoAlpha:0,x:o.x??0,y:o.y??0,scale:o.s??1,rotation:o.r??0},{autoAlpha:1,x:0,y:0,scale:1,rotation:0,duration:o.d??0.5,ease:o.e??'power4.out'},L(t));
const OUT=(s,t,o={})=>tl.fromTo(s,{autoAlpha:1,x:0,y:0},{autoAlpha:0,x:o.x??0,y:o.y??-60,duration:o.d??0.3,ease:'power3.in',immediateRender:false},L(t));
const WIPE=(s,t,d)=>{tl.fromTo(s,{autoAlpha:1,clipPath:'inset(0% 100% 0% 0%)'},{clipPath:'inset(0% 0% 0% 0%)',duration:d??0.45,ease:'power3.inOut'},L(t));tl.set(s,{clipPath:'none'},L(t)+(d??0.45));};
const RISE=(s,t,d)=>{tl.fromTo(s,{autoAlpha:1,y:50,clipPath:'inset(0% 0% 100% 0%)'},{y:0,clipPath:'inset(0% 0% 0% 0%)',duration:d??0.5,ease:'power3.out'},L(t));tl.set(s,{clipPath:'none'},L(t)+(d??0.5));};
const STAMP=(s,t,r,o={})=>tl.fromTo(s,{autoAlpha:0,scale:2.2,rotation:(r??-4)-10,xPercent:o.xp??0,yPercent:o.yp??0},{autoAlpha:1,scale:1,rotation:r??0,xPercent:o.xp??0,yPercent:o.yp??0,duration:0.32,ease:'back.out(1.3)'},L(t));
const SPOP=(s,t,c)=>tl.fromTo(s,{autoAlpha:0,scale:0,svgOrigin:c},{autoAlpha:1,scale:1,svgOrigin:c,duration:0.38,ease:'back.out(2.2)'},L(t));
const DRAW=(sel,t,d)=>{const p=$(sel);const Ln=Math.ceil(p.getTotalLength())+2;p.style.strokeDasharray=Ln;tl.fromTo(p,{strokeDashoffset:Ln},{strokeDashoffset:0,duration:d??0.5,ease:'power2.inOut'},L(t));};
const COUNT=(sel,to,dec,t,d)=>{const el=$(sel);const o={v:0};tl.fromTo(o,{v:0},{v:to,duration:d??0.9,ease:'power3.out',onUpdate:()=>{el.textContent=o.v.toFixed(dec).replace('.',',')}},L(t));};
const PULSE=(s,c,t,end)=>{const n=Math.max(0,Math.floor((end-t)/1.6)-1);tl.fromTo(s,{autoAlpha:0.9,scale:0.6,svgOrigin:c},{autoAlpha:0,scale:3,svgOrigin:c,duration:1.6,ease:'power1.out',repeat:n,immediateRender:false},L(t));};`;

const CUES = []; // [time, sfx, volume?]
const sfx = (t, name, vol) => { if (t != null) CUES.push(vol == null ? [r2(t), name] : [r2(t), name, vol]); };

// "120 m²" → Anton count-up 120 + unit; "5,2 tỷ" → 5,2 with one decimal
function numParts(v) {
  const m = /^\s*(\d+(?:[.,]\d+)?)\s*(.*)$/.exec(String(v));
  if (!m) return null;
  const dec = m[1].includes(",") || m[1].includes(".") ? m[1].split(/[.,]/)[1].length : 0;
  return { n: parseFloat(m[1].replace(",", ".")), dec, unit: m[2], text: m[1] };
}
const overlap = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

// ------------------------------------------------------------------ area segment: pin, rings, POIs
function areaScene(seg) {
  const id = seg.id, c = seg.cues || {}, end = seg.to;
  const [lx, ly] = plan.area.lot;
  const pois = plan.area.pois.filter((p) => c[p.id] != null).sort((a, b) => c[a.id] - c[b.id]);
  const rings = c.rings != null ? plan.area.rings : [];
  const shortName = M.lot?.name || "VỊ TRÍ DỰ ÁN";
  const H_ = [], JS = [];
  const ringLabels = rings.map((r, i) => {
    if (ly - r.r > SAFE.top + 40) return { ...r, i, y: ly - r.r };
    if (ly + r.r < SAFE.bottom - 30) return { ...r, i, y: ly + r.r };
    return null;
  }).filter(Boolean);

  // POI cards: try spots around each marker, keep the one overlapping least with everything placed
  const tagW = 60 + 21 * shortName.length;
  // weight: how bad it is to cover each thing (another card worst, then labels and markers)
  const obstacles = [
    { x: lx - 50, y: ly - 104, w: 100, h: 124, k: 40 }, { x: lx - tagW / 2, y: ly + 26, w: tagW, h: 64, k: 30 },
    ...plan.area.pois.filter((p) => c[p.id] != null).map((p) => ({ x: p.x - 38, y: p.y - 38, w: 76, h: 76, k: 15 })),
    ...ringLabels.map((r) => ({ x: lx - 75, y: r.y - 28, w: 150, h: 56, k: 40 })),
  ];
  // only the POI being spoken about gets a full card; earlier ones shrink to a mini chip by their marker
  const minisDone = [];
  const minis = pois.map((p) => {
    const meta = p.label || p.distance, w = 40 + 19 * String(meta).length, h = 50;
    const o = p.side === "right" ? 1 : -1, mk = { x: p.x - 36, y: p.y - 36, w: 72, h: 72 };
    const cand = [[o, 0], [-o, 0], [0, 1], [0, -1]].map(([dx, dy]) => {
      const y0 = dy ? (dy > 0 ? p.y + 42 : p.y - 42 - h) : p.y - h / 2;
      const x0 = dx ? (dx > 0 ? p.x + 42 : p.x - 42 - w) : p.x - w / 2;
      const y = Math.max(SAFE.top, Math.min(SAFE.bottom - h, y0));
      return { x: Math.max(SAFE.left, Math.min(SAFE.right(y + h) - w, x0)), y, w, h, meta };
    });
    let best = cand[0], bs = Infinity;
    cand.forEach((b, k) => { let sc = k * 30 + 50 * overlap(b, mk); for (const q of [...obstacles, ...minisDone]) sc += (q.k || 30) * overlap(b, q); if (sc < bs) { bs = sc; best = b; } });
    minisDone.push(best);
    return best;
  });
  const placed = [];
  const CH = 118;
  const cards = pois.map((p) => {
    const meta = p.label || p.distance;
    const w = Math.min(600, Math.max(280, 84 + 21.5 * Math.max(String(p.name).length, String(meta).length + 2)));
    const g = 46, out = p.side === "right" ? 1 : -1;
    const sx = (d) => (d > 0 ? p.x + g : p.x - g - w);
    const vy = p.y > ly ? 1 : -1;
    const cand = [
      { x: sx(out), y: p.y - CH / 2 }, { x: sx(out), y: p.y - CH - 8 }, { x: sx(out), y: p.y + 8 },
      { x: p.x - w / 2, y: vy > 0 ? p.y + g : p.y - g - CH }, { x: p.x - w / 2, y: vy > 0 ? p.y - g - CH : p.y + g },
      { x: sx(-out), y: p.y - CH / 2 }, { x: sx(out), y: p.y + vy * (CH + 30) - CH / 2 }, { x: p.x - w / 2, y: p.y + vy * (g + CH + 40) - (vy > 0 ? 0 : CH) },
      { x: sx(-out), y: p.y + vy * (CH + 30) - CH / 2 },
    ].map((b) => {
      const y = Math.max(SAFE.top, Math.min(SAFE.bottom - CH, b.y));
      return { x: Math.max(SAFE.left, Math.min(SAFE.right(y + CH) - w, b.x)), y, w, h: CH };
    });
    let best = cand[0], bs = Infinity;
    const ci = pois.indexOf(p);
    cand.forEach((b, k) => { let s = k * 60; for (const o of obstacles) s += o.k * overlap(b, o); minis.slice(0, ci).forEach((m) => { s += 25 * overlap(b, m); }); if (s < bs) { bs = s; best = b; } });
    return { ...best, ex: Math.max(best.x, Math.min(best.x + w, p.x)), ey: Math.max(best.y, Math.min(best.y + CH, p.y)), meta };
  });

  const route = (p) => {
    const mx = (lx + p.x) / 2, my = (ly + p.y) / 2, dx = p.x - lx, dy = p.y - ly, len = Math.hypot(dx, dy) || 1;
    const b = 0.16 * len * (p.side === "right" ? 1 : -1);
    return `M${lx} ${ly} Q${r2(mx - (dy / len) * b)} ${r2(my + (dx / len) * b)} ${p.x} ${p.y}`;
  };

  H_.push(`<div id="${id}-all">`);
  H_.push(`<svg class="ov" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><defs>`);
  pois.forEach((p, i) => H_.push(`<mask id="${id}-m${i}" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}"><path id="${id}-mp${i}" d="${route(p)}" fill="none" stroke="#fff" stroke-width="16"/></mask>`));
  H_.push(`</defs>`);
  rings.forEach((r, i) => H_.push(`<circle id="${id}-ring${i}" class="h" cx="${lx}" cy="${ly}" r="${r.r}" fill="${BLUE}" fill-opacity="${r2(0.08 - i * 0.02)}" stroke="#fff" stroke-opacity=".9" stroke-width="3" stroke-dasharray="14 10"/>`));
  pois.forEach((p, i) => H_.push(`<path d="${route(p)}" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-dasharray="2 15" mask="url(#${id}-m${i})"/>`));
  pois.forEach((p, i) => H_.push(`<line id="${id}-lead${i}" class="h" x1="${p.x}" y1="${p.y}" x2="${r2(cards[i].ex)}" y2="${r2(cards[i].ey)}" stroke="#fff" stroke-width="3"/>`));
  H_.push(`<circle id="${id}-pa" class="h" cx="${lx}" cy="${ly}" r="40" fill="none" stroke="${BLUE}" stroke-width="5"/><circle id="${id}-pb" class="h" cx="${lx}" cy="${ly}" r="40" fill="none" stroke="${BLUE}" stroke-width="5"/>`);
  H_.push(`<circle id="${id}-dot" class="h" cx="${lx}" cy="${ly}" r="14" fill="${BLUE2}" stroke="#fff" stroke-width="5"/>`);
  pois.forEach((p, i) => H_.push(`<g id="${id}-poi${i}" class="h"><circle cx="${p.x}" cy="${p.y}" r="33" fill="#fff"/><circle cx="${p.x}" cy="${p.y}" r="27" fill="${BLUE2}"/><svg x="${p.x - 16}" y="${p.y - 16}" width="32" height="32" viewBox="0 0 24 24"><path d="${ICONS[iconFor(p)]}" fill="#fff"/></svg></g>`));
  H_.push(`</svg>`);
  H_.push(`<div id="${id}-pin" class="h" style="position:absolute;left:${lx - 44}px;top:${ly - 102}px;filter:drop-shadow(0 8px 14px rgba(0,0,0,.5))"><svg width="88" height="88" viewBox="0 0 24 24"><path d="${ICONS.pin}" fill="${BLUE2}" stroke="#fff" stroke-width="1"/></svg></div>`);
  H_.push(`<div id="${id}-tag" class="chip h" style="left:${lx}px;top:${ly + 26}px">${esc(shortName)}</div>`);
  ringLabels.forEach((r) => H_.push(`<div id="${id}-rl${r.i}" class="h" style="position:absolute;left:${lx}px;top:${r.y}px;padding:6px 18px;border-radius:999px;background:#fff;color:#0A1A3A;font-weight:900;font-size:30px;white-space:nowrap">${esc(r.label)}</div>`));
  pois.forEach((p, i) => {
    const k = cards[i], np = p.label ? null : numParts(k.meta);
    const meta = np ? `<span class="num blue" style="font-size:44px">${esc(np.text)}</span> <span style="font-weight:800;font-size:30px;opacity:.85">${esc(np.unit)}</span>`
      : `<span class="blue" style="font-weight:900;font-size:34px">${esc(k.meta)}</span>`;
    H_.push(`<div id="${id}-card${i}" class="glass h" style="left:${r2(k.x)}px;top:${r2(k.y)}px;width:${k.w}px;height:${CH}px;padding:14px 26px;border-radius:28px;display:flex;flex-direction:column;justify-content:center"><div style="font-weight:800;font-size:32px;line-height:1.35;white-space:nowrap">${esc(p.name)}</div><div style="margin-top:2px;white-space:nowrap">${meta}</div></div>`);
  });
  minis.forEach((m, i) => H_.push(`<div id="${id}-mini${i}" class="h" style="position:absolute;left:${r2(m.x)}px;top:${r2(m.y)}px;height:${m.h}px;padding:0 16px;border-radius:999px;background:rgba(12,16,26,.85);border:1.5px solid rgba(255,255,255,.18);display:flex;align-items:center;font-weight:900;font-size:28px;color:${BLUE};white-space:nowrap">${esc(m.meta)}</div>`));
  if (c.title != null && M.title) {
    const T = M.title;
    H_.push(`<div id="${id}-title" style="position:absolute;left:120px;width:768px;top:300px">
  ${T.kicker ? `<span id="${id}-tk" class="h" style="display:inline-block;padding:10px 24px;border-radius:999px;background:${BLUE2};font-weight:900;font-size:30px;letter-spacing:.14em">${esc(T.kicker)}</span>` : ""}
  <span id="${id}-tn" class="key h">${esc(T.name || "")}</span>
  ${T.sub ? `<span id="${id}-ts" class="serif h" style="display:block;font-size:54px;line-height:1.25;filter:drop-shadow(0 3px 16px rgba(0,0,0,.8))">${esc(T.sub)}</span>` : ""}
</div>`);
  }
  H_.push(`<div class="credit" data-layout-ignore>${esc(style.credit)}</div>`);
  H_.push(`</div>`);

  // ---- motion + sound, every cue at its own word
  if (c.title != null && M.title) {
    if (M.title.kicker) JS.push(`RISE('#${id}-tk',${c.title})`);
    JS.push(`WIPE('#${id}-tn',${r2(c.title + 0.15)},0.5)`); sfx(c.title + 0.15, "whoosh");
    if (M.title.sub) { JS.push(`RISE('#${id}-ts',${r2(c.title + 0.6)})`); sfx(c.title + 0.6, "click-soft"); }
    const tout = c.title_out ?? r2(Math.min(...[c.pin, c.rings, ...pois.map((p) => c[p.id])].filter((x) => x != null), end) - 0.35);
    JS.push(`OUT('#${id}-title',${tout},{y:-70})`);
  }
  if (c.pin != null) {
    JS.push(`tl.fromTo('#${id}-pin',{autoAlpha:0,y:-120},{autoAlpha:1,y:0,duration:0.55,ease:'bounce.out'},L(${c.pin}))`);
    JS.push(`SPOP('#${id}-dot',${c.pin},'${lx} ${ly}')`);
    JS.push(`PULSE('#${id}-pa','${lx} ${ly}',${r2(c.pin + 0.3)},${end})`, `PULSE('#${id}-pb','${lx} ${ly}',${r2(c.pin + 1.1)},${end})`);
    JS.push(`tl.fromTo('#${id}-tag',{autoAlpha:0,y:30,xPercent:-50},{autoAlpha:1,y:0,xPercent:-50,duration:0.45,ease:'power4.out'},L(${r2(c.pin + 0.25)}))`);
    sfx(c.pin, "pop-low"); sfx(c.pin + 0.3, "click-soft");
  }
  rings.forEach((r, i) => {
    const t = r2(c.rings + i * 0.5);
    JS.push(`tl.fromTo('#${id}-ring${i}',{autoAlpha:0,scale:0.15,svgOrigin:'${lx} ${ly}'},{autoAlpha:1,scale:1,svgOrigin:'${lx} ${ly}',duration:0.9,ease:'power3.out'},L(${t}))`);
    if (ringLabels.some((q) => q.i === i)) JS.push(`STAMP('#${id}-rl${i}',${r2(t + 0.55)},0,{xp:-50,yp:-50})`);
    sfx(t, "whoosh-low");
  });
  pois.forEach((p, i) => {
    const t = c[p.id];
    JS.push(`DRAW('#${id}-mp${i}',${t},0.6)`);
    JS.push(`SPOP('#${id}-poi${i}',${t},'${p.x} ${p.y}')`);
    JS.push(`tl.fromTo('#${id}-lead${i}',{autoAlpha:0},{autoAlpha:1,duration:0.2},L(${r2(t + 0.1)}))`);
    const k = cards[i], dir = k.x + k.w / 2 > p.x ? 1 : -1;
    JS.push(i % 2 ? `IN('#${id}-card${i}',${r2(t + 0.05)},{y:${p.y > ly ? 70 : -70}})` : `IN('#${id}-card${i}',${r2(t + 0.05)},{x:${dir * 90}})`);
    sfx(t, i % 2 ? "pop-high" : "pop");
    const nt = i + 1 < pois.length ? c[pois[i + 1].id] : null;
    // a ring label under this card steps aside while the card is up
    ringLabels.filter((r) => overlap(k, { x: lx - 75, y: r.y - 28, w: 150, h: 56 }) > 0).forEach((r) => {
      JS.push(`tl.to('#${id}-rl${r.i}',{autoAlpha:0,duration:0.2,immediateRender:false},L(${t}))`);
      if (nt != null) JS.push(`tl.to('#${id}-rl${r.i}',{autoAlpha:1,duration:0.2,immediateRender:false},L(${r2(nt - 0.1)}))`);
    });
    if (nt != null) {
      JS.push(`OUT('#${id}-card${i}',${r2(nt - 0.3)},{${i % 2 ? "y:40" : `x:${-dir * 60}`},d:0.25})`);
      JS.push(`OUT('#${id}-lead${i}',${r2(nt - 0.3)},{y:0,d:0.2})`);
      JS.push(`STAMP('#${id}-mini${i}',${r2(nt - 0.08)},0)`);
    }
  });
  JS.push(`OUT('#${id}-all',${r2(end - 0.3)},{y:0,d:0.28})`);
  return { html: H_.join("\n"), js: JS.join(";\n") + ";" };
}

// ------------------------------------------------------------------ lot segment: highlight, photo, facts, CTA
function lotScene(seg) {
  const id = seg.id, c = seg.cues || {}, end = seg.to;
  const [cx, cy] = plan.lot.center, poly = plan.lot.polygon;
  const H_ = [], JS = [];
  H_.push(`<div id="${id}-all">`);
  H_.push(`<svg class="ov" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`);
  let topY = cy - 90;
  if (poly) {
    const d = "M" + poly.map((p) => p.join(" ")).join(" L") + " Z";
    topY = Math.min(...poly.map((p) => p[1])) - 20;
    H_.push(`<path id="${id}-glow" d="${d}" fill="none" stroke="${BLUE}" stroke-opacity=".4" stroke-width="22" stroke-linejoin="round"/>`);
    H_.push(`<path id="${id}-fill" class="h" d="${d}" fill="${BLUE}" fill-opacity=".28"/>`);
    H_.push(`<path id="${id}-line" d="${d}" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round"/>`);
  } else {
    const R = M.lot?.highlight_px || 74;
    topY = cy - R - 24;
    H_.push(`<circle id="${id}-fill" class="h" cx="${cx}" cy="${cy}" r="${R}" fill="${BLUE}" fill-opacity=".22"/>`);
    H_.push(`<circle id="${id}-pa" class="h" cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="${BLUE}" stroke-width="5"/>`);
    H_.push(`<circle id="${id}-line" cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="#fff" stroke-width="7" transform="rotate(-90 ${cx} ${cy})"/>`);
    H_.push(`<circle id="${id}-dot" class="h" cx="${cx}" cy="${cy}" r="12" fill="${BLUE2}" stroke="#fff" stroke-width="4"/>`);
  }
  H_.push(`</svg>`);
  H_.push(`<div id="${id}-chip" class="chip h" style="left:${cx}px;top:${r2(Math.max(SAFE.top + 70, topY))}px">${esc(M.lot?.label || "LÔ ĐẤT")}</div>`);

  // lower band: one card at a time (photo → facts → cta), each leaves before the next arrives
  const band = [];
  if (c.photo != null && M.lot?.image) band.push(["photo", c.photo]);
  if (c.facts != null && M.facts?.length) band.push(["facts", c.facts]);
  if (c.cta != null && M.cta) band.push(["cta", c.cta]);
  // default: centred on the frame; placement is decided per video (see references/rules.md)
  const BAND = { x: 240, w: 600 };
  const top = 770;
  band.forEach(([kind, t], k) => {
    const next = band[k + 1]?.[1];
    const outT = r2((c[`${kind}_out`] ?? (next != null ? next - 0.32 : end - 0.3)));
    if (kind === "photo") {
      H_.push(`<div id="${id}-photo" class="glass h" style="left:${BAND.x}px;top:${top}px;width:${BAND.w}px;padding:14px;border-radius:34px">
  <img src="${esc(M.lot.image)}" alt="" style="display:block;width:${BAND.w - 28}px;height:${M.lot.image_height || 360}px;object-fit:cover;border-radius:24px">
  ${M.lot.image_caption ? `<div class="lab" style="padding:14px 10px 4px">${esc(M.lot.image_caption)}</div>` : ""}
</div>`);
      JS.push(`IN('#${id}-photo',${t},{x:140,r:3})`); sfx(t, "whoosh-low");
      JS.push(`OUT('#${id}-photo',${outT},{x:-160})`);
    }
    if (kind === "facts") {
      const rows = M.facts.map((f, i) => {
        const np = numParts(f.value);
        const v = np ? `<span id="${id}-fv${i}" class="num" style="font-size:${f.big ? 84 : 52}px;${f.big ? `color:${BLUE}` : ""}">${esc(np.text)}</span><span style="font-weight:800;font-size:${f.big ? 40 : 30}px;margin-left:8px">${esc(np.unit)}</span>`
          : `<span style="font-weight:800;font-size:36px">${esc(f.value)}</span>`;
        return `<div id="${id}-f${i}" class="h" style="display:flex;justify-content:space-between;align-items:baseline;gap:20px;padding:8px 0;border-top:2px solid rgba(255,255,255,.12)"><span class="lab">${esc(f.label)}</span><span>${v}</span></div>`;
      }).join("\n");
      H_.push(`<div id="${id}-facts" class="glass h" style="left:${BAND.x}px;top:${top}px;width:${BAND.w}px;padding:30px 64px 30px 40px">
  ${M.facts_title ? `<div style="font-weight:900;font-style:italic;font-size:44px;margin-bottom:10px">${esc(M.facts_title)}</div>` : ""}
${rows}
</div>`);
      JS.push(`IN('#${id}-facts',${t},{y:140})`); sfx(t, "whoosh");
      M.facts.forEach((f, i) => {
        const ft = r2(f.at ?? t + 0.35 + i * 0.4);
        JS.push(`IN('#${id}-f${i}',${ft},{x:${i % 2 ? -50 : 50},d:0.4})`);
        const np = numParts(f.value);
        if (np) { JS.push(`COUNT('#${id}-fv${i}',${np.n},${np.dec},${ft},0.8)`); sfx(ft + 0.75, f.big ? "impact-bass-1" : "ping", f.big ? 0.25 : undefined); }
        else sfx(ft, "click-soft");
      });
      JS.push(`OUT('#${id}-facts',${outT},{y:120})`);
    }
    if (kind === "cta") {
      const C = M.cta;
      H_.push(`<div id="${id}-cta" class="glass h" style="left:${BAND.x}px;top:${top}px;width:${BAND.w}px;padding:34px 40px;display:flex;flex-direction:column;align-items:center;text-align:center;gap:10px">
  ${C.name ? `<div style="font-weight:800;font-size:38px">${esc(C.name)}</div>` : ""}
  ${C.address ? `<div class="lab" style="letter-spacing:.04em;text-transform:none;font-size:28px">${esc(C.address)}</div>` : ""}
  <div class="num" style="font-size:84px;color:${BLUE};margin-top:6px;white-space:nowrap">${esc(C.phone || "")}</div>
  <div id="${id}-btn" class="h" style="margin-top:8px;padding:16px 44px;border-radius:999px;background:${BLUE2};font-weight:900;font-size:36px;letter-spacing:.06em">${esc(C.button || "LIÊN HỆ NGAY")}</div>
</div>`);
      JS.push(`IN('#${id}-cta',${t},{x:-140})`); sfx(t, "whoosh-low");
      JS.push(`STAMP('#${id}-btn',${r2(t + 0.7)},0)`); sfx(t + 0.7, "pop-high");
      JS.push(`tl.fromTo('#${id}-btn',{scale:1},{scale:1.06,duration:0.45,ease:'sine.inOut',yoyo:true,repeat:${Math.max(1, Math.floor((outT - t - 1.2) / 0.45) - 1)},immediateRender:false},L(${r2(t + 1.1)}))`);
    }
  });
  H_.push(`<div class="credit" data-layout-ignore>${esc(style.credit)}</div>`);
  H_.push(`</div>`);

  if (c.outline != null) {
    const t = c.outline;
    JS.push(`DRAW('#${id}-line',${t},0.9)`);
    if (poly) { JS.push(`DRAW('#${id}-glow',${t},0.9)`); JS.push(`tl.fromTo('#${id}-fill',{autoAlpha:0},{autoAlpha:1,duration:0.5},L(${r2(t + 0.8)}))`); }
    else {
      JS.push(`tl.fromTo('#${id}-fill',{autoAlpha:0},{autoAlpha:1,duration:0.5},L(${r2(t + 0.7)}))`);
      JS.push(`SPOP('#${id}-dot',${t},'${cx} ${cy}')`);
      JS.push(`PULSE('#${id}-pa','${cx} ${cy}',${r2(t + 0.9)},${end})`);
    }
    JS.push(`STAMP('#${id}-chip',${r2(t + 0.6)},0,{xp:-50,yp:-100})`);
    sfx(t, "click-soft"); sfx(t + 0.6, "pop-low"); sfx(t + 0.95, "sparkle", 0.25);
  } else {
    JS.push(`tl.set(['#${id}-line'${poly ? `,'#${id}-glow'` : ""}],{autoAlpha:0},0)`);
  }
  JS.push(`OUT('#${id}-all',${r2(end - 0.3)},{y:0,d:0.28})`);
  return { html: H_.join("\n"), js: JS.join(";\n") + ";" };
}

// ------------------------------------------------------------------ write
mkdirSync(join(dir, "compositions"), { recursive: true });
for (const sub of ["fonts", "sfx"]) {
  mkdirSync(join(dir, "assets", sub), { recursive: true });
  for (const f of readdirSync(join(SKILL, "assets", sub))) if (!existsSync(join(dir, "assets", sub, f))) copyFileSync(join(SKILL, "assets", sub, f), join(dir, "assets", sub, f));
}
const segs = plan.segments;
const root = [], rootJs = [];
segs.forEach((seg, i) => {
  const { html, js } = seg.view === "lot" ? lotScene(seg) : areaScene(seg);
  writeFileSync(join(dir, "compositions", `${seg.id}.html`), `<template>
  <style>${FONTS}${CSS}</style>
  <div id="root" data-composition-id="${seg.id}" data-width="${W}" data-height="${H}">
${html}
  </div>
  <script>
  (function(){
${HELPERS(seg.from)}
${js}
    window.__timelines["${seg.id}"] = tl;
  })();
  </script>
</template>
`);
  const prev = segs[i - 1], next = segs[i + 1];
  const joinedBefore = prev && Math.abs(prev.to - seg.from) < 0.05;
  const joinedAfter = next && Math.abs(next.from - seg.to) < 0.05;
  root.push(`      <div id="${seg.id}-wrap" style="position:absolute;inset:0;z-index:2;opacity:0">
        <video id="${seg.id}-video" class="clip" src="assets/map/${seg.id}.mp4" muted playsinline data-start="${seg.from}" data-duration="${seg.dur}" data-track-index="20" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>
      </div>
      <div id="${seg.id}" data-composition-id="${seg.id}" data-composition-src="compositions/${seg.id}.html" data-start="${seg.from}" data-duration="${seg.dur}" data-track-index="21" data-track-kind="graphics" data-width="${W}" data-height="${H}" style="z-index:3"></div>`);
  if (joinedBefore || (standalone && i === 0)) rootJs.push(`tl.set('#${seg.id}-wrap',{opacity:1},${seg.from});`);
  else { rootJs.push(`tl.fromTo('#${seg.id}-wrap',{opacity:0,scale:1.14},{opacity:1,scale:1,duration:0.35,ease:'power3.out'},${seg.from});`); sfx(seg.from, "whoosh"); }
  if (!joinedAfter && !(standalone && i === segs.length - 1)) { rootJs.push(`tl.to('#${seg.id}-wrap',{opacity:0,duration:0.25,ease:'power2.in'},${r2(seg.to - 0.25)});`); sfx(seg.to - 0.25, "whoosh-low"); }
  if (seg.fly && seg.view === "lot") sfx(seg.from + 0.1, "whoosh-low");
});
CUES.sort((a, b) => a[0] - b[0]);
writeFileSync(join(dir, "map_layer.json"), JSON.stringify({ html: root.join("\n"), js: rootJs.join("\n"), cues: CUES, segments: segs.map(({ id, view, from, to }) => ({ id, view, from, to })) }, null, 2));

if (standalone) {
  const PEAK = { pop: .12, "pop-high": .10, "pop-low": .133, whoosh: .162, "whoosh-low": .198, "click-soft": .073, "key-press": .076, ping: .324, "impact-bass-1": .073, sparkle: .027 };
  const LEN = { pop: .72, "pop-high": .61, "pop-low": .80, whoosh: .575, "whoosh-low": .70, "click-soft": .366, "key-press": .40, ping: 1.32, "impact-bass-1": 2.12, sparkle: 1.80 };
  const VOL = { pop: .55, "pop-high": .5, "pop-low": .55, whoosh: .35, "whoosh-low": .35, "click-soft": .9, "key-press": 1.0, ping: .45, "impact-bass-1": .28, sparkle: .2 };
  const DUR = r2(segs[segs.length - 1].to);
  const lanes = []; let last = -1;
  const tags = CUES.filter((q) => { const ok = q[0] - last >= 0.15; if (ok) last = q[0]; return ok; }).map(([t, n, v], k) => {
    const s = Math.max(0, r2(t + 0.04 - PEAK[n])), e = s + LEN[n];
    let lane = lanes.findIndex((x) => x <= s); if (lane < 0) { lanes.push(e); lane = lanes.length - 1; } else lanes[lane] = e;
    return `      <audio id="sfx-${String(k + 1).padStart(2, "0")}" class="clip" src="assets/sfx/${n}.mp3" data-start="${s}" data-duration="${r2(Math.min(LEN[n], DUR - s))}" data-track-index="${3 + lane}" data-volume="${v ?? VOL[n]}"></audio>`;
  });
  const bgm = existsSync(join(dir, "assets", "bgm", "bed.wav")) ? `      <audio id="bgm" class="clip" src="assets/bgm/bed.wav" data-start="0" data-duration="${DUR}" data-track-index="2" data-volume="${M.music_volume ?? 0.35}" data-fade-out="2"></audio>` : "";
  writeFileSync(join(dir, "index.html"), `<!doctype html>
<html lang="vi">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=${W}, height=${H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: ${W}px; height: ${H}px; overflow: hidden; background: #05070d; }
      #root { position: relative; width: ${W}px; height: ${H}px; overflow: hidden; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${DUR}" data-width="${W}" data-height="${H}">
${root.join("\n")}
${bgm}
${tags.join("\n")}
    </div>
    <script>
      const tl = gsap.timeline({ paused: true });
${rootJs.join("\n")}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
`);
  console.log(`index.html: ${DUR}s, ${tags.length} SFX${bgm ? ", có nhạc" : ", CHƯA có nhạc (assets/bgm/bed.wav)"}`);
}
for (const s of segs) {
  const miss = Object.keys(s.cues || {}).filter((k) => !["title", "title_out", "pin", "rings", "outline", "photo", "photo_out", "facts", "facts_out", "cta", "cta_out"].includes(k) && !plan.area.pois.some((p) => p.id === k));
  console.log(`${s.id} (${s.view}) ${s.from}→${s.to}s${miss.length ? `  CẢNH BÁO: cue không khớp tiện ích nào: ${miss.join(", ")}` : ""}`);
  if (!existsSync(join(dir, "assets", "map", `${s.id}.mp4`))) console.log(`  chưa bake: node ${join(SKILL, "map", "bake.mjs")} ${dir}`);
}
