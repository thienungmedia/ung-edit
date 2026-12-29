/* timeline — Premiere-style editor for a HyperFrames project's root clips. */
(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const EPS = 1e-4;
const clone = (o) => (o == null ? o : JSON.parse(JSON.stringify(o)));

// ------------------------------------------------------------ state
let P = null;
let clips = [];
let FPS = 25, FR = 1 / 25, W = 1080, H = 1920;
let pps = 40;
let playhead = 0;
let tool = 'select';
let snapOn = true;
let sel = new Set();
let gapSel = null;
let locks = new Set();
let undoStack = [], redoStack = [];
let dirty = false, saving = false, saveTimer = null, needsReload = false;
let rev = null, conflict = false;
let hasLinked = false;
let rowsMeta = [];
let fxClipboard = null;
let luts = [];
const HDR = 132;
// ------------------------------------------------------------ layers (kind of block -> colour + name)
const LAYERS = {
  text3d: ['CHỮ 3D', '3d'], text: ['CHỮ', 'chữ'], 'text-front': ['CHỮ TRƯỚC', 'chữ'], ui: ['UI', 'ui'], photo: ['ẢNH', 'ảnh'], 'photo-front': ['ẢNH TRƯỚC', 'ảnh'],
  fx: ['FX', 'fx'], 'fx-front': ['FX TRƯỚC', 'fx'], matte: ['NGƯỜI', 'người'], video: ['VIDEO', 'video'],
  voice: ['GIỌNG', 'giọng'], music: ['NHẠC', 'nhạc'], sfx: ['SFX', 'sfx'],
};
const layerOf = (c) => c.layer && LAYERS[c.layer] ? c.layer : (c.layer = c.kind === 'video' ? 'video' : c.kind === 'image' ? 'photo' : c.kind === 'graphic' ? 'text'
  : /sfx|whoosh|pop|click|impact|sparkle|riser|ping/i.test(c.id + c.src) ? 'sfx' : /bgm|music|nhac/i.test(c.id + c.src) ? 'music' : 'voice');
let cam = [], camSel = -1, hasCam = false;
const peaksCache = new Map();

// ------------------------------------------------------------ utils
const snapF = (t) => Math.round(t * FPS) / FPS;
const end = (c) => c.start + c.duration;
const isVisual = (c) => c.kind !== 'audio';
const isMedia = (c) => c.kind === 'video' || c.kind === 'audio';
const byId = (id) => clips.find((c) => c.id === id);
function tc(t) {
  let f = Math.max(0, Math.round(t * FPS));
  const ff = f % FPS; f = (f - ff) / FPS;
  const ss = f % 60; f = (f - ss) / 60;
  const mm = f % 60; const hh = (f - mm) / 60;
  return [hh, mm, ss, ff].map((n) => String(n).padStart(2, '0')).join(':');
}
function parseTc(s) {
  s = String(s).trim();
  if (/^-?\d+(\.\d+)?$/.test(s)) return parseFloat(s);
  const p = s.split(/[:;.]/).map((x) => parseInt(x, 10) || 0);
  while (p.length < 4) p.unshift(0);
  const [hh, mm, ss, ff] = p.slice(-4);
  return hh * 3600 + mm * 60 + ss + ff / FPS;
}
function toast(msg, ms = 2200) {
  const t = $('#toast'); t.textContent = msg; t.style.display = 'block';
  clearTimeout(toast._t); toast._t = setTimeout(() => (t.style.display = 'none'), ms);
}
const maxEnd = () => Math.max(P ? P.duration : 0, ...clips.map(end), 1);
const mediaLen = (c) => (P.mediaLengths && P.mediaLengths[c.src]) || Infinity;
const rowKey = (c, linked) => (linked ? 'a1' : isVisual(c) ? 'v' + c.v : 'a' + c.a);

// ------------------------------------------------------------ effects model
const PROPS = {
  pos: { name: 'Position', dims: 2, def: () => [W / 2, H / 2], step: 1, unit: '' },
  scale: { name: 'Scale', dims: 1, def: () => [100], step: 0.5, unit: '%' },
  rot: { name: 'Rotation', dims: 1, def: () => [0], step: 0.5, unit: '°' },
  opacity: { name: 'Opacity', dims: 1, def: () => [100], step: 1, unit: '%', min: 0, max: 100 },
};
const COLOR = [
  ['temp', 'Nhiệt độ màu', -100, 100, 1, 0],
  ['tint', 'Tint', -100, 100, 1, 0],
  ['exposure', 'Exposure', -3, 3, 0.05, 0],
  ['contrast', 'Contrast', -100, 100, 1, 0],
  ['highlights', 'Highlights', -100, 100, 1, 0],
  ['shadows', 'Shadows', -100, 100, 1, 0],
  ['whites', 'Whites', -100, 100, 1, 0],
  ['blacks', 'Blacks', -100, 100, 1, 0],
  ['saturation', 'Saturation', 0, 200, 1, 100],
  ['vibrance', 'Vibrance', -100, 100, 1, 0],
];
const fxOf = (c) => (c.fx = c.fx || {});
function prop(c, p) { const f = fxOf(c); return f[p] || (f[p] = { v: PROPS[p].def(), kf: [] }); }
function ease(t, on) { return on ? (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t)) : t; }
function valAt(c, p, trel) {
  const o = c.fx && c.fx[p]; if (!o) return PROPS[p].def();
  const kf = o.kf || [];
  if (!kf.length) return o.v || PROPS[p].def();
  if (trel <= kf[0][0]) return kf[0].slice(1);
  for (let i = 0; i < kf.length - 1; i++) {
    const a = kf[i], b = kf[i + 1];
    if (trel <= b[0]) { const u = ease((trel - a[0]) / Math.max(1e-6, b[0] - a[0]), o.ease); return a.slice(1).map((x, k) => x + (b[k + 1] - x) * u); }
  }
  return kf[kf.length - 1].slice(1);
}
const trelOf = (c) => Math.max(0, Math.min(c.duration, playhead - c.start));
function setPropVal(c, p, vals) {
  const o = prop(c, p);
  if (o.kf && o.kf.length) {
    const t = +snapF(trelOf(c)).toFixed(3);
    const k = o.kf.find((x) => Math.abs(x[0] - t) < FR / 2);
    if (k) vals.forEach((v, i) => (k[i + 1] = v)); else { o.kf.push([t, ...vals]); o.kf.sort((a, b) => a[0] - b[0]); }
  } else o.v = vals;
}
function isDefaultProp(c, p) {
  const o = c.fx && c.fx[p]; if (!o) return true;
  if (o.kf && o.kf.length) return false;
  return JSON.stringify(o.v) === JSON.stringify(PROPS[p].def());
}
function cleanFx(c) {
  if (!c.fx) return null;
  const out = {};
  for (const p of Object.keys(PROPS)) if (!isDefaultProp(c, p)) out[p] = c.fx[p];
  if (c.fx.color && colorActive(c.fx.color)) out.color = c.fx.color;
  return Object.keys(out).length ? out : null;
}
function colorActive(col) {
  if (!col) return false;
  if (col.lut) return true;
  return COLOR.some(([k, , , , , d]) => Math.abs((col[k] ?? d) - d) > 1e-6);
}
function shiftKf(c, d) { // keep keyframes on the same picture when the head moves by d
  if (!c.fx) return;
  for (const p of Object.keys(PROPS)) { const o = c.fx[p]; if (o && o.kf) o.kf.forEach((k) => (k[0] = +(k[0] - d).toFixed(3))); }
}

// ------------------------------------------------------------ load
async function load() {
  const r = await fetch('/api/project'); P = await r.json();
  FPS = P.fps || 25; FR = 1 / FPS; W = P.width; H = P.height; rev = P.rev;
  $('#proj-name').textContent = P.name;
  const vis = P.clips.filter((c) => c.kind !== 'audio');
  const vkeys = [...new Set(vis.map((c) => (c.z != null ? c.z : c.trackIndex + 1)))].sort((a, b) => a - b);
  hasLinked = P.clips.some((c) => c.kind === 'video');
  const aud = P.clips.filter((c) => c.kind === 'audio');
  const akeys = [...new Set(aud.map((c) => c.trackIndex))].sort((a, b) => a - b);
  cam = clone(P.camera || []); hasCam = P.camera != null;
  clips = P.clips.map((c) => {
    const o = { ...c };
    if (c.kind !== 'audio') o.v = vkeys.indexOf(c.z != null ? c.z : c.trackIndex + 1) + 1;
    else o.a = akeys.indexOf(c.trackIndex) + 1 + (hasLinked ? 1 : 0);
    layerOf(o);
    if (o.duration == null) o.duration = isMedia(o) ? Math.max(FR, mediaLen(o) - o.mediaStart) : 3;
    return o;
  });
  fetch('/api/luts').then((r) => r.json()).then((d) => { luts = d.luts || []; renderFx(); });
  zoomFit();
  render();
  loadPlayer();
}

// ------------------------------------------------------------ Program monitor (player, swapped in the background)
let player = null, playing = false, swapping = null, swapAgain = false;
function makePlayer(rev) {
  const p = document.createElement('hyperframes-player');
  p.setAttribute('src', `/composition/index.html?rev=${rev}`);
  p.setAttribute('muted', '');
  return p;
}
let prevRev = 0;
function waitReady(p, ms = 90000) {
  return new Promise((res) => {
    const t0 = performance.now();
    const tick = () => { if (!p.isConnected) return res(false); if (p.ready) return res(true); if (performance.now() - t0 > ms) return res(false); setTimeout(tick, 150); };
    tick();
  });
}
async function loadPlayer() {
  const h = $('#player-holder');
  h.querySelectorAll('hyperframes-player, .msg').forEach((e) => e.remove());
  h.insertAdjacentHTML('beforeend', '<div class="msg" id="pmsg">Đang tải xem trước…</div>');
  player = makePlayer(++prevRev); h.prepend(player);
  setPreviewState('loading');
  const ok = await waitReady(player);
  $('#pmsg') && $('#pmsg').remove();
  if (!ok) { setPreviewState('err'); return; }
  seekNow(); setPreviewState(dirty ? 'stale' : 'ok'); updateOverlay();
}
// load a fresh player hidden behind the current one, swap when it can show the frame
async function refreshPreview() {
  if (swapping) { swapAgain = true; return; }
  if (playing) { needsReload = true; return; }
  const h = $('#player-holder');
  const np = makePlayer(++prevRev); np.classList.add('pending');
  h.appendChild(np); swapping = np;
  setPreviewState('loading');
  const ok = await waitReady(np);
  if (ok) {
    try { np.currentTime = playhead; } catch (e) {}
    await new Promise((r) => setTimeout(r, 450));
    if (playing) { np.remove(); swapping = null; needsReload = true; return; }
    const old = player; player = np; np.classList.remove('pending'); old && old.remove();
    setPreviewState(dirty ? 'stale' : 'ok');
  } else { np.remove(); setPreviewState('err'); }
  swapping = null; hideGradeFrame();
  if (swapAgain) { swapAgain = false; refreshPreview(); }
}
function setPreviewState(s) {
  const el = $('#preview-state');
  el.className = 'badge ' + ({ ok: '', loading: 'dim', stale: 'dirty', err: 'err' }[s] || 'dim');
  el.textContent = { ok: 'Xem trước khớp timeline', loading: 'Đang cập nhật xem trước…', stale: 'Xem trước chưa cập nhật', err: 'Lỗi xem trước' }[s];
}
const pwin = () => { try { return player && player.iframeElement && player.iframeElement.contentWindow; } catch (e) { return null; } };
let seekT = 0, seekPending = null, nudge = 0;
function seekNow() { if (!player || !player.ready) return; nudge = nudge ? 0 : 1e-4; try { player.currentTime = playhead + nudge; } catch (e) {} }
function seekPlayer() {
  const now = performance.now();
  if (now - seekT > 60) { seekT = now; seekNow(); }
  else { clearTimeout(seekPending); seekPending = setTimeout(() => { seekT = performance.now(); seekNow(); }, 70); }
}
function togglePlay(force) {
  if (!player || !player.ready) { toast('Xem trước chưa tải xong'); return; }
  const want = force != null ? force : !playing;
  if (want) {
    hideGradeFrame();
    try { player.muted = false; player.removeAttribute('muted'); } catch (e) {}
    if (playhead >= maxEnd() - FR) setPlayhead(0);
    try { player.currentTime = playhead; } catch (e) {}
    player.play(); playing = true; $('#btn-play').textContent = '❚❚'; $('#play-state').textContent = '▶ ĐANG PHÁT'; updateOverlay();
    const startedAt = performance.now();
    const loop = () => {
      if (!playing) return;
      if (player.paused && performance.now() - startedAt > 500) { stopped(); return; }
      setPlayhead(player.currentTime, { fromPlayer: true, follow: true });
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  } else { player.pause(); stopped(); }
}
function stopped() { playing = false; try { $('#src-video').pause(); } catch (e) {} $('#btn-play').textContent = '▶︎'; $('#play-state').textContent = '❚❚ TẠM DỪNG'; updateOverlay(); if (needsReload && !dirty) { needsReload = false; refreshPreview(); } }

// live Motion/Opacity: push keyframes into the running composition, no reload
function tnfx(win) {
  if (win.__tnfx) return win.__tnfx;
  const tl = win.__timelines && win.__timelines.main; if (!tl) return null;
  const reg = {};
  const vars = (p, v) => (p === 'pos' ? { x: v[0] - W / 2, y: v[1] - H / 2 } : p === 'scale' ? { scale: v[0] / 100 } : p === 'rot' ? { rotation: v[0] } : { opacity: v[0] / 100 });
  const apply = (id, fx, s) => {
    (reg[id] || []).forEach((t) => t.kill()); reg[id] = [];
    const el = win.document.getElementById(id); if (!el) return;
    if (!fx) { win.gsap && win.gsap.set(el, { x: 0, y: 0, scale: 1, rotation: 0, opacity: 1 }); return; }
    for (const p of ['pos', 'scale', 'rot', 'opacity']) {
      const o = fx[p]; if (!o) continue;
      const kf = (o.kf || []).slice().sort((a, b) => a[0] - b[0]);
      if (!kf.length) { reg[id].push(tl.set(el, vars(p, o.v), s)); continue; }
      reg[id].push(tl.set(el, vars(p, kf[0].slice(1)), s));
      for (let i = 0; i < kf.length - 1; i++) {
        const a = kf[i], b = kf[i + 1];
        reg[id].push(tl.fromTo(el, vars(p, a.slice(1)), { ...vars(p, b.slice(1)), duration: Math.max(0.001, b[0] - a[0]), ease: o.ease ? 'power1.inOut' : 'none', immediateRender: false }, s + a[0]));
      }
    }
  };
  return (win.__tnfx = { apply });
}
function livePush(c) {
  const w = pwin(); if (!w) return;
  const f = tnfx(w); if (!f) return;
  try { f.apply(c.id, cleanFx(c) ? { ...cleanFx(c), color: undefined } : { pos: { v: [W / 2, H / 2] }, scale: { v: [100] }, rot: { v: [0] }, opacity: { v: [100] } }, c.start); } catch (e) {}
  seekNow();
}

// ------------------------------------------------------------ playhead
function setPlayhead(t, o = {}) {
  playhead = Math.max(0, Math.min(t, maxEnd() + 30));
  const x = HDR + playhead * pps;
  $('#playhead').style.left = x + 'px';
  $('#tl-tc').textContent = tc(playhead); $('#pm-tc').textContent = tc(playhead);
  syncSource(); markLog();
  if (o.follow) {
    const sc = $('#tl-scroll');
    if (x > sc.scrollLeft + sc.clientWidth - 40 || x < sc.scrollLeft + HDR) sc.scrollLeft = x - HDR - 40;
  }
  if (!o.fromPlayer) { seekPlayer(); hideGradeFrame(); }
  updateFxPlayhead();
  if (!playing) updateOverlay();
}

// ------------------------------------------------------------ render timeline
function trackCounts() {
  const nV = Math.max(1, ...clips.filter(isVisual).map((c) => c.v)) + 1;
  const nA = Math.max(hasLinked ? 1 : 0, 1, ...clips.filter((c) => c.kind === 'audio').map((c) => c.a)) + 1;
  return { nV, nA };
}
const els = new Map();
const LOCK_SVG = (on) => `<svg viewBox="0 0 24 24"><path d="M6 10h12v10H6z"/><path d="${on ? 'M8 10V7a4 4 0 018 0v3' : 'M8 10V7a4 4 0 017.5-2'}" fill="none" stroke="currentColor" stroke-width="2"/></svg>`;
function render() {
  const { nV, nA } = trackCounts();
  const rows = $('#rows'); rows.innerHTML = ''; rowsMeta = []; els.clear();
  $('#tl-inner').style.width = HDR + (maxEnd() + 20) * pps + 'px';
  let top = 0;
  const addRow = (type, n, h) => {
    const key = type + n;
    const r = document.createElement('div');
    r.className = 'row ' + type + (locks.has(key) ? ' locked' : '');
    r.style.height = h + 'px';
    const inRow = clips.filter((c) => (type === 'v' ? isVisual(c) && c.v === n : c.kind === 'audio' && c.a === n)), cnt = {};
    inRow.forEach((c) => (cnt[layerOf(c)] = (cnt[c.layer] || 0) + 1));
    const main = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a])[0];
    const sub = main ? LAYERS[main][0] : type === 'a' && n === 1 && hasLinked && clips.some((c) => c.hasAudio) ? 'TIẾNG VIDEO' : '';
    r.innerHTML = `<div class="hdr"><button class="lock ${locks.has(key) ? 'on' : ''}" title="Khoá track">${LOCK_SVG(locks.has(key))}</button><span class="sub">${sub}</span><span class="tname">${type.toUpperCase() + n}</span></div><div class="lane"></div>`;
    r.querySelector('.lock').onclick = () => { locks.has(key) ? locks.delete(key) : locks.add(key); render(); };
    rows.appendChild(r);
    const m = { key, type, n, top, h, el: r, lane: r.querySelector('.lane') };
    rowsMeta.push(m); top += h + 1;
    m.lane.addEventListener('mousedown', (e) => laneDown(e, m));
    return m;
  };
  for (let v = nV; v >= 1; v--) addRow('v', v, clips.some((c) => isVisual(c) && c.v === v) ? 28 : 15);
  if (hasCam) { rows.appendChild(camRow()); top += 27; }
  const d = document.createElement('div'); d.className = 'row divider'; d.innerHTML = '<div class="hdr"></div><div class="lane"></div>';
  rows.appendChild(d); top += 7;
  for (let a = 1; a <= nA; a++) addRow('a', a, clips.some((c) => c.kind === 'audio' && c.a === a) || (a === 1 && hasLinked && clips.some((c) => c.hasAudio)) ? 28 : 15);
  for (const c of clips) {
    makeClipEl(c, false);
    if (c.kind === 'video' && c.hasAudio) makeClipEl(c, true);
  }
  if (gapSel) drawGap();
  drawRuler();
  setPlayhead(playhead, { fromPlayer: true });
  renderFx(); renderLog();
  $('#pm-dur').textContent = tc(maxEnd());
}
function laneFor(c, linked) { const k = rowKey(c, linked); return rowsMeta.find((m) => m.key === k); }
function makeClipEl(c, linked) {
  const m = laneFor(c, linked); if (!m) return;
  const el = document.createElement('div');
  const fx = cleanFx(c);
  el.className = 'clip L-' + (linked ? 'voice' : layerOf(c)) + ' ' + (linked ? 'linked' : c.kind) + (c.group ? ' grouped' : '') + (sel.has(c.id) ? ' sel' : '') + (fx && !linked ? ' hasfx' : '') + (fx && fx.color && !linked ? ' hascolor' : '');
  el.dataset.id = c.id;
  let inner = '';
  if (!linked && c.kind === 'video' && c.layer !== 'matte') inner += `<img class="thumb" loading="lazy" src="/api/thumb?src=${encodeURIComponent(c.src)}&t=${(c.mediaStart + 0.05).toFixed(1)}">`;
  if (linked || c.kind === 'audio') inner += '<canvas></canvas>';
  const badge = !linked && fx ? `<span class="fxb" title="Có hiệu ứng">fx</span>` : '';
  inner += `<div class="name">${badge}${esc(c.label)}${c.kind === 'audio' || linked ? volTag(c) : ''}</div><div class="eL"></div><div class="eR"></div>`;
  el.innerHTML = inner;
  el.title = `${c.label}\n${tc(c.start)} → ${tc(end(c))}  (${c.duration.toFixed(2)}s)`;
  m.lane.appendChild(el);
  positionEl(el, c);
  const ent = els.get(c.id) || [null, null]; ent[linked ? 1 : 0] = el; els.set(c.id, ent);
  el.addEventListener('mousedown', (e) => clipDown(e, c, linked));
  el.addEventListener('contextmenu', (e) => clipMenu(e, c));
  el.addEventListener('dblclick', () => setPlayhead(c.start));
  if (linked || c.kind === 'audio') drawWave(el, c);
}
function volTag(c) { const db = 20 * Math.log10(Math.max(1e-6, c.volume ?? 1)); return Math.abs(db) > 0.05 ? `  <span style="opacity:.8">${db <= -60 ? '-∞' : db.toFixed(1)} dB</span>` : ''; }
function positionEl(el, c) { el.style.left = c.start * pps + 'px'; el.style.width = Math.max(2, c.duration * pps) + 'px'; }
function refreshClip(c) {
  const ent = els.get(c.id); if (!ent) return;
  ent.forEach((el, i) => {
    if (!el) return;
    const m = laneFor(c, i === 1);
    if (m && el.parentNode !== m.lane) m.lane.appendChild(el);
    positionEl(el, c);
  });
}
function drawWave(el, c) {
  const pk = peaksCache.get(c.src);
  if (!pk) {
    peaksCache.set(c.src, 'loading');
    fetch('/api/peaks?src=' + encodeURIComponent(c.src)).then((r) => r.json()).then((d) => {
      const b = atob(d.data); const a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i);
      peaksCache.set(c.src, a);
      $$('.clip canvas').forEach((cv) => { const cc = byId(cv.parentNode.dataset.id); if (cc && cc.src === c.src) drawWave(cv.parentNode, cc); });
    }).catch(() => peaksCache.delete(c.src));
    return;
  }
  if (pk === 'loading') return;
  const cv = el.querySelector('canvas'); if (!cv) return;
  const w = Math.min(4000, Math.max(2, Math.round(c.duration * pps))), h = 26;
  cv.width = w; cv.height = h;
  const g = cv.getContext('2d'); g.clearRect(0, 0, w, h); g.fillStyle = c.layer === 'music' ? '#8f7bff' : c.layer === 'sfx' ? '#5fb4ff' : '#45dd7c';
  const vol = Math.min(2, c.volume ?? 1);
  const i0 = c.mediaStart * 100, span = c.duration * 100;
  const ST = w > 60 ? 3 : 1; // bars, like the reference
  for (let x = 0; x < w; x += ST) {
    const a = Math.floor(i0 + (x / w) * span), b = Math.max(a + 1, Math.floor(i0 + ((x + ST) / w) * span));
    let mx = 0; for (let i = a; i < b && i < pk.length; i++) if (pk[i] > mx) mx = pk[i];
    const hh = Math.min(h / 2 - 1, Math.pow(mx / 255, .7) * (h / 2 - 2) * Math.max(vol, c.layer === 'music' ? .6 : vol));
    g.fillRect(x, h / 2 - hh, ST > 1 ? 2 : 1, Math.max(1, hh * 2));
  }
}
function drawRuler() {
  const r = $('#ruler');
  const sc = $('#tl-scroll');
  const steps = [FR, 2 * FR, 5 * FR, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300];
  const major = steps.find((s) => s * pps >= 80) || 600;
  const minor = major / 5;
  const t0 = Math.max(0, (sc.scrollLeft - HDR) / pps - major), t1 = (sc.scrollLeft + sc.clientWidth) / pps + major;
  let frag = '';
  for (let t = Math.floor(t0 / minor) * minor; t <= t1; t += minor) {
    const isMaj = Math.abs(t / major - Math.round(t / major)) < 1e-6;
    frag += `<div class="tick" style="left:${t * pps}px;height:${isMaj ? 12 : 5}px"></div>`;
    if (isMaj) frag += `<div class="lab" style="left:${t * pps}px">${tc(t)}</div>`;
  }
  r.innerHTML = frag;
}

// ------------------------------------------------------------ Effect Controls
const selected = () => (sel.size === 1 ? byId([...sel][0]) : null);
function renderFx() {
  const b = $('#fx-body');
  const c = selected();
  if (sel.size) showTab('fx');
  if (!c && camSel >= 0 && cam[camSel]) return renderCamFx(b);
  if (!c) {
    const n = sel.size;
    b.innerHTML = n > 1 ? `<div class="empty">Đang chọn ${n} clip.</div>
      ${fxClipboard ? `<button id="fx-paste-all">Dán hiệu ứng vào ${n} clip</button> <button id="fx-paste-color">Chỉ dán màu</button>` : '<div class="dim small">Copy hiệu ứng từ một clip (⌘C) rồi dán vào nhiều clip một lúc (⌥⌘V).</div>'}` :
      (gapSel ? `<div class="empty">Khoảng trống ${(gapSel.e - gapSel.s).toFixed(2)}s trên ${gapSel.row.toUpperCase()}. Bấm Delete để xoá và kéo phía sau lùi lại.</div>` : '<div class="empty">Chọn một clip trên timeline để xem thông số.</div>');
    const pa = $('#fx-paste-all'); if (pa) pa.onclick = () => pasteFx(false);
    const pc = $('#fx-paste-color'); if (pc) pc.onclick = () => pasteFx(true);
    return;
  }
  const kindName = { video: 'Video', graphic: 'Chữ / hiệu ứng', image: 'Ảnh', audio: 'Âm thanh' }[c.kind];
  const db = 20 * Math.log10(Math.max(1e-6, c.volume ?? 1));
  const linkBtn = c.kind === 'video' ? (c.hasAudio ? '<button id="fx-unlink" title="Tách tiếng ra track A riêng">🔗 Bỏ liên kết âm thanh</button>' : (findLinkPartner(c) ? '<button id="fx-relink">🔗 Liên kết lại</button>' : '<span class="dim small">Âm thanh đã tách riêng</span>')) : '';
  let html = `
  <div class="fx-sec"><h4>${esc(kindName)}: ${esc(c.label)}</h4>
    <div class="fx-row"><label>Tên</label><input type="text" id="fx-label" value="${esc(c.label)}" style="flex:1"></div>
    <div class="fx-row"><label>Track</label><span>${isVisual(c) ? 'V' + c.v : 'A' + c.a}${c.hasAudio ? ' + A1' : ''}</span><span class="spacer"></span>${linkBtn}</div>
    <div class="fx-row"><label>Bắt đầu</label><input type="text" id="fx-start" value="${tc(c.start)}"><label style="width:auto">Dài</label><input type="text" id="fx-dur" value="${tc(c.duration)}"></div>
    ${isMedia(c) ? `<div class="fx-row"><label>Điểm vào nguồn</label><input type="text" id="fx-in" value="${tc(c.mediaStart)}"></div>` : ''}
  </div>`;
  if (isVisual(c)) {
    html += `<div class="fx-sec"><h4>Chuyển động (Motion) <span class="spacer"></span><button class="mini" data-reset="motion" title="Đặt lại">↺</button></h4>${['pos', 'scale', 'rot'].map((p) => propRow(c, p)).join('')}</div>
      <div class="fx-sec"><h4>Độ mờ (Opacity) <span class="spacer"></span><button class="mini" data-reset="opacity" title="Đặt lại">↺</button></h4>${propRow(c, 'opacity')}</div>`;
  }
  if (c.kind === 'video') {
    const col = (c.fx && c.fx.color) || {};
    const lutOpts = ['<option value="">(Không dùng LUT)</option>', ...luts.map((n) => `<option value="luts/${esc(n)}" ${col.lut === 'luts/' + n ? 'selected' : ''}>${esc(n)}</option>`), '<option value="__upload">＋ Tải LUT (.cube) lên…</option>'].join('');
    html += `<div class="fx-sec"><h4>Màu (Lumetri cơ bản) <span class="spacer"></span><button class="mini" id="col-view" title="Xem khung hình đã chỉnh màu">👁</button><button class="mini" data-reset="color" title="Đặt lại">↺</button></h4>
      <div class="fx-row"><label>LUT</label><select id="col-lut" style="flex:1">${lutOpts}</select></div>
      <div class="fx-row"><label>Độ đậm LUT</label><input type="range" class="col" data-k="lutAmt" min="0" max="100" step="1" value="${col.lutAmt ?? 100}"><input type="number" class="coln" data-k="lutAmt" value="${col.lutAmt ?? 100}" style="width:60px"></div>
      ${COLOR.map(([k, name, mn, mx, st, d]) => `<div class="fx-row"><label>${name}</label><input type="range" class="col" data-k="${k}" min="${mn}" max="${mx}" step="${st}" value="${col[k] ?? d}"><input type="number" class="coln" data-k="${k}" step="${st}" value="${col[k] ?? d}" style="width:60px"></div>`).join('')}
      <div class="fx-row dim small">Màu áp thật vào video khi lưu (vài giây mỗi clip). Lúc kéo thanh trượt, màn hình hiện khung hình đã chỉnh.</div></div>`;
  }
  if (c.kind === 'audio' || c.hasAudio) {
    html += `<div class="fx-sec"><h4>Âm lượng</h4>
    <div class="fx-row"><label>Level</label><input type="range" id="fx-vol" min="-40" max="12" step="0.1" value="${Math.max(-40, db).toFixed(1)}"><input type="number" id="fx-voln" step="0.5" value="${db <= -60 ? -60 : db.toFixed(1)}" style="width:60px"> dB</div>
    <div class="fx-row"><label></label><button id="fx-mute">${(c.volume ?? 1) === 0 ? 'Bỏ tắt tiếng' : 'Tắt tiếng clip'}</button></div></div>`;
  }
  if (c.kind === 'graphic') html += '<div class="fx-sec"><div class="fx-row dim small">Kéo dài / cắt ngắn: chữ vẫn chạy hiệu ứng ra ở cuối clip. Kéo mép trái: chữ hiện muộn hơn. Đổi chữ, màu chữ: nhắn Claude.</div></div>';
  b.innerHTML = html;
  bindFx(c);
  updateFxPlayhead();
}
function propRow(c, p) {
  const P_ = PROPS[p], o = c.fx && c.fx[p], anim = !!(o && o.kf && o.kf.length);
  const v = valAt(c, p, trelOf(c));
  const inputs = v.map((x, i) => `<input type="number" class="pv" data-p="${p}" data-i="${i}" step="${P_.step}" value="${(+x).toFixed(p === 'pos' ? 1 : 1)}">`).join('');
  const kfs = anim ? o.kf.map((k, i) => `<span class="kf" data-p="${p}" data-i="${i}" style="left:${(k[0] / Math.max(c.duration, FR)) * 100}%" title="${tc(c.start + k[0])}"></span>`).join('') : '';
  return `<div class="fx-row prop" data-p="${p}">
    <button class="sw ${anim ? 'on' : ''}" data-p="${p}" title="Bật/tắt keyframe (đồng hồ)">⏱</button>
    <label class="scrub" data-p="${p}" title="Kéo ngang để chỉnh">${P_.name}</label>${inputs}<span class="unit">${P_.unit}</span>
    <span class="kfnav">${anim ? `<button class="mini" data-kprev="${p}">◀</button><button class="mini" data-ktog="${p}">◆</button><button class="mini" data-knext="${p}">▶</button>` : ''}</span>
    <div class="kftrack" data-p="${p}">${kfs}<div class="kfph"></div></div>
    ${p !== 'opacity' || true ? `<label class="ez" title="Chuyển động mượt giữa các keyframe"><input type="checkbox" data-ease="${p}" ${o && o.ease ? 'checked' : ''}>mượt</label>` : ''}
  </div>`;
}
function updateFxPlayhead() {
  const c = selected(); if (!c) return;
  const u = Math.max(0, Math.min(1, (playhead - c.start) / Math.max(c.duration, FR)));
  $$('.kfph').forEach((e) => (e.style.left = u * 100 + '%'));
  if (!document.activeElement || !document.activeElement.classList.contains('pv')) {
    $$('.pv').forEach((inp) => { const v = valAt(c, inp.dataset.p, trelOf(c)); inp.value = (+v[+inp.dataset.i]).toFixed(1); });
  }
  $$('[data-ktog]').forEach((bt) => { const o = c.fx && c.fx[bt.dataset.ktog]; const at = o && o.kf.some((k) => Math.abs(k[0] - trelOf(c)) < FR / 2); bt.classList.toggle('on', !!at); });
}
function bindFx(c) {
  const on = (sel_, ev, fn) => $$(sel_).forEach((e) => e.addEventListener(ev, fn));
  on('#fx-label', 'change', (e) => commit(() => { c.label = e.target.value || c.id; }));
  on('#fx-start', 'change', (e) => commit(() => { c.start = Math.max(0, snapF(parseTc(e.target.value))); overwrite([c]); }));
  on('#fx-dur', 'change', (e) => commit(() => { let d = Math.max(FR, snapF(parseTc(e.target.value))); if (isMedia(c)) d = Math.min(d, mediaLen(c) - c.mediaStart); c.duration = d; overwrite([c]); }));
  on('#fx-in', 'change', (e) => commit(() => { c.mediaStart = Math.max(0, Math.min(snapF(parseTc(e.target.value)), mediaLen(c) - c.duration)); }));
  const setDb = (v) => commit(() => { c.volume = v <= -60 ? 0 : +Math.pow(10, v / 20).toFixed(4); });
  on('#fx-vol', 'change', (e) => setDb(parseFloat(e.target.value)));
  on('#fx-vol', 'input', (e) => { $('#fx-voln').value = e.target.value; });
  on('#fx-voln', 'change', (e) => setDb(parseFloat(e.target.value)));
  on('#fx-mute', 'click', () => commit(() => { c.volume = (c.volume ?? 1) === 0 ? 1 : 0; }));
  on('#fx-unlink', 'click', () => unlink(c));
  on('#fx-relink', 'click', () => relink(c));
  // motion
  on('.pv', 'change', (e) => {
    const p = e.target.dataset.p; const vals = valAt(c, p, trelOf(c)).slice();
    vals[+e.target.dataset.i] = clampProp(p, parseFloat(e.target.value) || 0);
    commit(() => setPropVal(c, p, vals), { motion: c });
  });
  on('.sw', 'click', (e) => {
    const p = e.currentTarget.dataset.p, o = prop(c, p);
    commit(() => {
      if (o.kf && o.kf.length) { o.v = valAt(c, p, trelOf(c)); o.kf = []; }
      else { o.kf = [[+snapF(trelOf(c)).toFixed(3), ...(o.v || PROPS[p].def())]]; }
    }, { motion: c });
  });
  on('[data-ktog]', 'click', (e) => {
    const p = e.currentTarget.dataset.ktog, o = prop(c, p), t = +snapF(trelOf(c)).toFixed(3);
    commit(() => {
      const i = o.kf.findIndex((k) => Math.abs(k[0] - t) < FR / 2);
      if (i >= 0) { o.kf.splice(i, 1); if (!o.kf.length) o.v = valAt(c, p, t); }
      else { o.kf.push([t, ...valAt(c, p, t)]); o.kf.sort((a, b) => a[0] - b[0]); }
    }, { motion: c });
  });
  on('[data-kprev]', 'click', (e) => { const o = c.fx[e.currentTarget.dataset.kprev]; const t = trelOf(c); const k = [...o.kf].reverse().find((k) => k[0] < t - FR / 2); if (k) setPlayhead(c.start + k[0], { follow: true }); });
  on('[data-knext]', 'click', (e) => { const o = c.fx[e.currentTarget.dataset.knext]; const t = trelOf(c); const k = o.kf.find((k) => k[0] > t + FR / 2); if (k) setPlayhead(c.start + k[0], { follow: true }); });
  on('[data-ease]', 'change', (e) => commit(() => { prop(c, e.target.dataset.ease).ease = e.target.checked; }, { motion: c }));
  on('[data-reset]', 'click', (e) => {
    const w = e.currentTarget.dataset.reset;
    commit(() => {
      if (w === 'motion') ['pos', 'scale', 'rot'].forEach((p) => c.fx && delete c.fx[p]);
      if (w === 'opacity') c.fx && delete c.fx.opacity;
      if (w === 'color') c.fx && delete c.fx.color;
    }, w === 'color' ? {} : { motion: c });
  });
  // scrub labels (drag horizontally, like Premiere's blue numbers)
  $$('.scrub').forEach((lb) => lb.addEventListener('mousedown', (e) => {
    e.preventDefault();
    const p = lb.dataset.p, before = snapshot(), x0 = e.clientX, v0 = valAt(c, p, trelOf(c)).slice();
    let moved = false;
    const mm = (ev) => {
      const dx = ev.clientX - x0; if (Math.abs(dx) > 1) moved = true;
      const k = PROPS[p].step * (ev.shiftKey ? 10 : 1);
      setPropVal(c, p, v0.map((x, i) => clampProp(p, i === 0 ? x + dx * k : x + (p === 'pos' ? 0 : 0))));
      livePush(c); updateFxPlayhead(); updateOverlay();
    };
    const mu = () => { window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu); if (moved) { undoStack.push(before); redoStack = []; changed({ motion: c }); } };
    window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
  }));
  // keyframe diamonds: click = go there, drag = move, Alt-click = delete
  $$('.kf').forEach((k) => k.addEventListener('mousedown', (e) => {
    e.preventDefault(); e.stopPropagation();
    const p = k.dataset.p, i = +k.dataset.i, o = c.fx[p], tr = k.parentNode.getBoundingClientRect();
    if (e.altKey) { commit(() => { o.kf.splice(i, 1); if (!o.kf.length) o.v = valAt(c, p, 0); }, { motion: c }); return; }
    const before = snapshot(), kf = o.kf[i]; let moved = false;
    const mm = (ev) => { moved = true; kf[0] = +snapF(Math.max(0, Math.min(c.duration, ((ev.clientX - tr.left) / tr.width) * c.duration))).toFixed(3); k.style.left = (kf[0] / c.duration) * 100 + '%'; };
    const mu = () => {
      window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu);
      if (moved) { o.kf.sort((a, b) => a[0] - b[0]); undoStack.push(before); redoStack = []; changed({ motion: c }); }
      else setPlayhead(c.start + kf[0], { follow: true });
    };
    window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
  }));
  $$('.kftrack').forEach((t) => t.addEventListener('mousedown', (e) => { if (e.target !== t) return; const r = t.getBoundingClientRect(); setPlayhead(snapF(c.start + ((e.clientX - r.left) / r.width) * c.duration)); }));
  // colour
  const colGet = () => Object.assign({ lutAmt: 100 }, (c.fx && c.fx.color) || {});
  const colPreview = () => showGradeFrame(c, colGet());
  $$('.col').forEach((r) => {
    r.addEventListener('input', () => { $(`.coln[data-k="${r.dataset.k}"]`).value = r.value; c.fx = c.fx || {}; c.fx.color = { ...colGet(), [r.dataset.k]: parseFloat(r.value) }; colPreview(); });
    r.addEventListener('change', () => { const v = parseFloat(r.value); undoStack.push(snapshotWith(c, r.dataset.k)); redoStack = []; c.fx.color = { ...colGet(), [r.dataset.k]: v }; changed({ color: true }); colPreview(); });
    r.addEventListener('dblclick', () => { const d = r.dataset.k === 'lutAmt' ? 100 : COLOR.find((x) => x[0] === r.dataset.k)[5]; commit(() => { c.fx = c.fx || {}; c.fx.color = { ...colGet(), [r.dataset.k]: d }; }, { color: true }); colPreview(); });
  });
  $$('.coln').forEach((n) => n.addEventListener('change', () => { commit(() => { c.fx = c.fx || {}; c.fx.color = { ...colGet(), [n.dataset.k]: parseFloat(n.value) || 0 }; }, { color: true }); colPreview(); }));
  on('#col-lut', 'change', (e) => {
    if (e.target.value === '__upload') { uploadLut(c); return; }
    commit(() => { c.fx = c.fx || {}; c.fx.color = { ...colGet(), lut: e.target.value || undefined }; if (!c.fx.color.lut) delete c.fx.color.lut; }, { color: true });
    colPreview();
  });
  on('#col-view', 'click', () => (gradeShown ? hideGradeFrame() : colPreview()));
}
function snapshotWith() { return snapshot(); }
function clampProp(p, v) { const P_ = PROPS[p]; if (P_.min != null) v = Math.max(P_.min, v); if (P_.max != null) v = Math.min(P_.max, v); return v; }
function uploadLut(c) {
  const inp = document.createElement('input'); inp.type = 'file'; inp.accept = '.cube';
  inp.onchange = async () => {
    const f = inp.files[0]; if (!f) { renderFx(); return; }
    const r = await fetch('/api/lut?name=' + encodeURIComponent(f.name), { method: 'POST', body: await f.arrayBuffer() });
    const d = await r.json(); if (!r.ok) { toast(d.error || 'Không tải được LUT'); renderFx(); return; }
    luts = (await (await fetch('/api/luts')).json()).luts;
    commit(() => { c.fx = c.fx || {}; c.fx.color = { lutAmt: 100, ...(c.fx.color || {}), lut: d.lut }; }, { color: true });
    showGradeFrame(c, c.fx.color);
    toast('Đã thêm LUT ' + f.name);
  };
  inp.click();
  setTimeout(renderFx, 300);
}

// graded still over the monitor while adjusting colour (exact ffmpeg result)
let gradeShown = false, gradeTimer = null;
function showGradeFrame(c, col) {
  clearTimeout(gradeTimer);
  gradeTimer = setTimeout(() => {
    const t = c.mediaStart + Math.max(0, Math.min(c.duration - FR, playhead - c.start));
    const img = $('#grade-frame');
    img.onload = () => { img.style.display = 'block'; gradeShown = true; };
    img.src = `/api/gradeframe?src=${encodeURIComponent(c.src)}&t=${t.toFixed(2)}&color=${encodeURIComponent(JSON.stringify(col))}`;
  }, 120);
}
function hideGradeFrame() { clearTimeout(gradeTimer); const img = $('#grade-frame'); if (img) img.style.display = 'none'; gradeShown = false; }

// position handle on the Program monitor
function updateOverlay() {
  const ov = $('#pos-handle'); if (!ov) return;
  const c = selected();
  if (!c || !isVisual(c) || playing || playhead < c.start - EPS || playhead > end(c) + EPS) { ov.style.display = 'none'; return; }
  const box = $('#player-holder').getBoundingClientRect(), mon = $('#monitor').getBoundingClientRect();
  const k = box.width / W; const [x, y] = valAt(c, 'pos', trelOf(c));
  ov.style.display = 'block';
  ov.style.left = box.left - mon.left + x * k + 'px'; ov.style.top = box.top - mon.top + y * k + 'px';
}
// visible content box of a clip inside the player (frame px), for snapping
function contentBox(c) {
  const w = pwin(); if (!w) return null;
  const doc = w.document, root = doc.getElementById(c.id); if (!root) return null;
  let L = 1e9, T = 1e9, R = -1e9, B = -1e9;
  const add = (r) => { if (!r || r.width < 1 || r.height < 1) return; if (r.width > W * 0.95 && r.height > H * 0.95) return;
    L = Math.min(L, r.left); T = Math.min(T, r.top); R = Math.max(R, r.right); B = Math.max(B, r.bottom); };
  const vis = (el) => !el.checkVisibility || el.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const walk = (el) => {
    if (!vis(el)) return;
    const tag = el.tagName.toLowerCase();
    if (tag === 'audio' || tag === 'script' || tag === 'style' || tag === 'template') return;
    if (tag === 'svg' || tag === 'img' || tag === 'canvas' || tag === 'video') { add(el.getBoundingClientRect()); return; }
    const cs = w.getComputedStyle(el);
    const bg = cs.backgroundColor, painted = (bg && !/rgba\(.*,\s*0\)$|transparent/.test(bg)) || cs.backgroundImage !== 'none' || parseFloat(cs.borderTopWidth) > 0;
    if (painted) add(el.getBoundingClientRect());
    for (const n of el.childNodes) {
      if (n.nodeType === 3 && n.textContent.trim()) { const rg = doc.createRange(); rg.selectNodeContents(n); for (const r of rg.getClientRects()) add(r); }
      else if (n.nodeType === 1) walk(n);
    }
  };
  walk(root);
  if (R < L) return null;
  const vw = w.innerWidth || W, f = W / vw; // iframe viewport -> frame px
  return { l: L * f, t: T * f, r: R * f, b: B * f };
}
function showGuides(gx, gy) {
  const box = $('#player-holder').getBoundingClientRect(), mon = $('#monitor').getBoundingClientRect();
  const vx = $('#snap-v'), hy = $('#snap-h');
  vx.style.display = gx == null ? 'none' : 'block'; hy.style.display = gy == null ? 'none' : 'block';
  const k = box.width / W;
  if (gx != null) { vx.style.left = box.left - mon.left + gx * k + 'px'; vx.style.top = box.top - mon.top + 'px'; vx.style.height = box.height + 'px'; }
  if (gy != null) { hy.style.top = box.top - mon.top + gy * k + 'px'; hy.style.left = box.left - mon.left + 'px'; hy.style.width = box.width + 'px'; }
}
const SAFE_X = 60; // side margins also snap
$('#pos-handle').addEventListener('mousedown', (e) => {
  const c = selected(); if (!c) return;
  e.preventDefault();
  const box = $('#player-holder').getBoundingClientRect(), k = box.width / W;
  const before = snapshot(), v0 = valAt(c, 'pos', trelOf(c)).slice(), x0 = e.clientX, y0 = e.clientY;
  const cb = contentBox(c), th = 8 / k; // 8 screen px
  let moved = false;
  const snap1 = (val, cands) => { let best = null; for (const [off, tgt] of cands) { const d = tgt - (val + off); if (Math.abs(d) <= th && (!best || Math.abs(d) < Math.abs(best.d))) best = { d, g: tgt }; } return best; };
  const mm = (ev) => {
    moved = true;
    let nx = v0[0] + (ev.clientX - x0) / k, ny = v0[1] + (ev.clientY - y0) / k;
    if (ev.shiftKey) { if (Math.abs(ev.clientX - x0) > Math.abs(ev.clientY - y0)) ny = v0[1]; else nx = v0[0]; }
    let gx = null, gy = null;
    if (!(ev.metaKey || ev.ctrlKey)) {
      // candidates: [offset from pos to the measured line, target]
      const cx = [[0, W / 2]], cy = [[0, H / 2]];
      if (cb) {
        const ox = (cb.l + cb.r) / 2 - v0[0], oy = (cb.t + cb.b) / 2 - v0[1];
        cx.unshift([ox, W / 2]); cy.unshift([oy, H / 2]);
        cx.push([cb.l - v0[0], SAFE_X], [cb.r - v0[0], W - SAFE_X]);
      }
      const sx = (ev.shiftKey && nx === v0[0]) ? null : snap1(nx, cx), sy = (ev.shiftKey && ny === v0[1]) ? null : snap1(ny, cy);
      if (sx) { nx += sx.d; gx = sx.g; }
      if (sy) { ny += sy.d; gy = sy.g; }
    }
    showGuides(gx, gy);
    setPropVal(c, 'pos', [Math.round(nx), Math.round(ny)]); livePush(c); updateOverlay(); updateFxPlayhead();
  };
  const mu = () => { showGuides(null, null); window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu); if (moved) { undoStack.push(before); redoStack = []; changed({ motion: c }); } };
  window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
});

// ------------------------------------------------------------ link / unlink / paste attributes
function freeAudioTrack(s, e) {
  for (let a = hasLinked ? 2 : 1; a < 100; a++) if (!clips.some((x) => x.kind === 'audio' && x.a === a && x.start < e - EPS && end(x) > s + EPS)) return a;
  return 2;
}
function unlink(c) {
  if (!c.hasAudio) return;
  commit(() => {
    const id = newId(c.id + '_a');
    clips.push({ id, kind: 'audio', tag: 'audio', label: c.label + ' (âm thanh)', src: c.src, start: c.start, duration: c.duration, mediaStart: c.mediaStart,
      volume: c.volume ?? 1, a: freeAudioTrack(c.start, end(c)), create: true, hasAudio: false, fx: null });
    c.hasAudio = false;
  });
  toast('Đã tách âm thanh ra track riêng. Giờ kéo hình và tiếng riêng được.');
}
function findLinkPartner(c) {
  return clips.find((x) => x.kind === 'audio' && x.src === c.src && Math.abs(x.start - c.start) < FR / 2 && Math.abs(x.duration - c.duration) < FR / 2 && Math.abs(x.mediaStart - c.mediaStart) < FR / 2);
}
function relink(c) {
  const a = findLinkPartner(c); if (!a) { toast('Không tìm thấy tiếng khớp đúng vị trí để liên kết lại'); return; }
  commit(() => { c.hasAudio = true; c.volume = a.volume; clips.splice(clips.indexOf(a), 1); sel.delete(a.id); });
}
function copyFx(c) { fxClipboard = clone(cleanFx(c)) || {}; toast('Đã copy hiệu ứng của "' + c.label + '"'); renderFx(); }
function pasteFx(colorOnly) {
  if (!fxClipboard) { toast('Chưa copy hiệu ứng nào (chọn clip rồi ⌘C)'); return; }
  const targets = [...sel].map(byId).filter((c) => c && isVisual(c));
  if (!targets.length) return;
  commit(() => targets.forEach((c) => {
    c.fx = c.fx || {};
    if (!colorOnly) for (const p of Object.keys(PROPS)) { if (fxClipboard[p]) c.fx[p] = clone(fxClipboard[p]); else delete c.fx[p]; }
    if (c.kind === 'video') { if (fxClipboard.color) c.fx.color = clone(fxClipboard.color); else if (colorOnly) delete c.fx.color; }
  }), { color: true });
  toast(`Đã dán ${colorOnly ? 'màu' : 'hiệu ứng'} vào ${targets.length} clip`);
}

// ------------------------------------------------------------ context menu
function clipMenu(e, c) {
  e.preventDefault();
  if (!sel.has(c.id)) { sel = new Set([c.id]); render(); }
  const items = [];
  if (c.kind === 'video' && c.hasAudio) items.push(['🔗 Bỏ liên kết âm thanh', () => unlink(c)]);
  if (c.kind === 'video' && !c.hasAudio && findLinkPartner(c)) items.push(['🔗 Liên kết lại âm thanh', () => relink(c)]);
  if (isVisual(c)) items.push(['Copy hiệu ứng  ⌘C', () => copyFx(c)]);
  if (fxClipboard) { items.push(['Dán hiệu ứng  ⌥⌘V', () => pasteFx(false)]); items.push(['Chỉ dán màu', () => pasteFx(true)]); }
  if (cleanFx(c)) items.push(['Xoá hết hiệu ứng', () => commit(() => { c.fx = null; }, { color: true, motion: c })]);
  if (c.group) items.push(['Tách nhóm (kéo riêng từng lớp)', () => commit(() => { const g = c.group; clips.forEach((x) => { if (x.group === g) x.group = null; }); })]);
  items.push(['—']);
  items.push(['Cắt tại đầu đọc  ⌘K', () => splitAtPlayhead()]);
  items.push(['Xoá  Delete', () => deleteSelection()]);
  items.push(['Xoá và kéo phía sau lùi lại  ⇧Delete', () => rippleDeleteSelection()]);
  showMenu(items, e.clientX, e.clientY);
}
function showMenu(items, x, y) {
  const m = $('#ctx'); m.innerHTML = items.map(([t], i) => (t === '—' ? '<hr>' : `<div data-i="${i}">${esc(t)}</div>`)).join('');
  m.style.display = 'block';
  const r = m.getBoundingClientRect();
  m.style.left = Math.min(x, innerWidth - r.width - 8) + 'px'; m.style.top = Math.min(y, innerHeight - r.height - 8) + 'px';
  m.querySelectorAll('[data-i]').forEach((d) => (d.onclick = () => { m.style.display = 'none'; items[+d.dataset.i][1](); }));
}
window.addEventListener('mousedown', (e) => { if (!e.target.closest('#ctx')) $('#ctx').style.display = 'none'; });

// ------------------------------------------------------------ history / save
const snapshot = () => JSON.stringify({ clips, cam });
const restore = (j) => { const o = JSON.parse(j); clips = o.clips; if (JSON.stringify(cam) !== JSON.stringify(o.cam)) { cam = o.cam; pushCam(); } camSel = -1; };
function pushUndo() { undoStack.push(snapshot()); if (undoStack.length > 300) undoStack.shift(); redoStack = []; }
function commit(fn, o = {}) { pushUndo(); fn(); changed(o); }
function changed(o = {}) {
  if (undoStack.length) syncGroups(JSON.parse(undoStack[undoStack.length - 1]).clips);
  render(); markDirty();
  if (o.motion) livePush(o.motion);
  if ((!o.motion && !o.cam) || o.color) needsReload = true;
  if (o.cam) pushCam();
  if (o.motion && !o.color) {/* live already */}
}
function undo() { if (!undoStack.length) return; redoStack.push(snapshot()); restore(undoStack.pop()); pruneSel(); clips.forEach((c) => c.fx && livePush(c)); needsReload = true; render(); markDirty(); }
function redo() { if (!redoStack.length) return; undoStack.push(snapshot()); restore(redoStack.pop()); pruneSel(); needsReload = true; render(); markDirty(); }
function pruneSel() { sel = new Set([...sel].filter((id) => byId(id))); }
function markDirty() {
  dirty = true; const s = $('#save-state'); s.className = 'badge dirty'; s.textContent = 'Chưa lưu';
  if (needsReload) setPreviewState('stale');
  if ($('#autosave').checked) { clearTimeout(saveTimer); saveTimer = setTimeout(save, 1200); }
}
let mouseDown = false;
window.addEventListener('mousedown', () => (mouseDown = true), true);
window.addEventListener('mouseup', () => (mouseDown = false), true);
async function save(force) {
  if (conflict) return;
  if (saving || (mouseDown && !force)) { clearTimeout(saveTimer); saveTimer = setTimeout(save, 600); return; }
  clearTimeout(saveTimer);
  saving = true; const s = $('#save-state'); s.textContent = 'Đang lưu…';
  const body = {
    rev,
    duration: Math.max(...clips.map(end), 0.04),
    clips: clips.map((c) => ({
      id: c.id, kind: c.kind, label: c.label, src: c.src, start: +c.start.toFixed(3), duration: +c.duration.toFixed(3),
      mediaStart: +(c.mediaStart || 0).toFixed(3), volume: c.volume ?? 1, hasAudio: !!c.hasAudio,
      trackIndex: isVisual(c) ? c.v - 1 : 100 + c.a, z: isVisual(c) ? c.v : null, cloneOf: c.cloneOf || null, create: !!c.create,
      fx: cleanFx(c), group: c.group || null, layer: layerOf(c),
    })),
    camera: hasCam ? cam : null,
  };
  const wasReload = needsReload; needsReload = false;
  const snapAtSave = snapshot();
  try {
    const r = await fetch('/api/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const d = await r.json();
    if (d.conflict) { showConflict(d.error); throw new Error('file đổi bên ngoài'); }
    if (!r.ok || !d.ok) throw new Error(d.error || r.status);
    rev = d.rev; P.duration = d.duration;
    clips.forEach((c) => { delete c.cloneOf; delete c.create; });
    const changedSince = snapshot() !== snapAtSave.replace(/"(cloneOf|create)":[^,}]*,?/g, '');
    dirty = false; s.className = 'badge'; s.textContent = 'Đã lưu ' + new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    if (wasReload) refreshPreview(); else setPreviewState('ok');
  } catch (e) { needsReload = needsReload || wasReload; s.className = 'badge err'; s.textContent = 'Lỗi lưu: ' + e.message; }
  saving = false;
}
// app hỏi lưu nốt trước khi đóng timeline
addEventListener('message', async (e) => { if (e.data !== 'ung-save' || e.source !== window.parent) return; clearTimeout(saveTimer); for (let i = 0; i < 30 && (dirty || saving) && !conflict; i++) { if (!saving) await save(true); if (dirty || saving) await new Promise((r) => setTimeout(r, 100)); } e.source.postMessage('ung-saved', '*'); });
function showConflict(msg) {
  conflict = true;
  const b = $('#offline'); b.innerHTML = esc(msg || 'File vừa được thay đổi ở chỗ khác.') + ' <button onclick="location.reload()">Tải lại</button>'; b.classList.remove('hidden');
}

// ------------------------------------------------------------ edit ops
let uid = 0;
function newId(base) { base = base.replace(/_s\d+$/, ''); let id; do { id = `${base}_s${++uid}`; } while (byId(id)); return id; }
const near = (a, b) => Math.abs(a - b) < FR / 2;
const matesOf = (c) => clips.filter((m) => m !== c && m.group === c.group && near(m.start, c.start) && near(end(m), end(c)));
// clips of one group (picture + cut-out + voice, or the two halves of an effect) follow each other's moves, trims, deletes and colour
function syncGroups(prev) {
  const was = new Map(prev.map((c) => [c.id, c])), same = (a, b) => near(a.start, b.start) && near(a.duration, b.duration) && near(a.mediaStart || 0, b.mediaStart || 0);
  const pend = (p) => p.start + p.duration, moved = [];
  for (const c of [...clips]) {
    const p = was.get(c.id); if (!p || !c.group) continue;
    const timing = !same(c, p), look = c.kind === 'video' && JSON.stringify(cleanFx(c)) !== JSON.stringify(p.fx ? cleanFx(clone(p)) : null);
    if (!timing && !look) continue;
    for (const m of clips) {
      const q = was.get(m.id); if (m === c || !q || q.group !== p.group || m.group !== c.group || !near(q.start, p.start) || !near(pend(q), pend(p))) continue;
      if (timing && same(m, q)) { m.start = c.start; m.duration = c.duration; if (isMedia(m)) m.mediaStart = Math.max(0, (q.mediaStart || 0) + ((isMedia(c) ? c.mediaStart - (p.mediaStart || 0) : 0))); moved.push(m); }
      if (look && m.kind === 'video') m.fx = clone(c.fx);
    }
  }
  for (const p of prev) {
    if (!p.group || byId(p.id)) continue;
    clips = clips.filter((m) => { const q = was.get(m.id); return !(q && q.group === p.group && m.group === p.group && same(m, q) && near(q.start, p.start) && near(pend(q), pend(p))); });
  }
  if (moved.length) overwrite(moved);
  pruneSel();
}
function splitAt(c, t, solo) {
  t = snapF(t);
  if (t <= c.start + FR / 2 || t >= end(c) - FR / 2) return null;
  if (c.kind === 'graphic') { toast('Không cắt đôi được khối chữ / hiệu ứng. Hãy kéo mép để đổi thời lượng.'); return null; }
  const n = { ...clone(c), id: newId(c.id), start: t, duration: end(c) - t, mediaStart: (c.mediaStart || 0) + (t - c.start), cloneOf: c.cloneOf || (c.create ? null : c.id) };
  if (c.create) n.create = true;
  const mates = c.group && !solo ? matesOf(c) : [];
  shiftKf(n, t - c.start);
  c.duration = t - c.start;
  clips.splice(clips.indexOf(c) + 1, 0, n);
  if (c.group && !solo) { const g = c.group.replace(/~\d+$/, '') + '~' + (++uid); n.group = g; for (const m of mates) { const x = splitAt(m, t, true); if (x) x.group = g; } }
  return n;
}
function trimHead(c, to) { const d = to - c.start; c.start = to; c.duration -= d; if (isMedia(c)) c.mediaStart = (c.mediaStart || 0) + d; shiftKf(c, d); }
const sameRow = (a, b) => (isVisual(a) && isVisual(b) && a.v === b.v) || (a.kind === 'audio' && b.kind === 'audio' && a.a === b.a);
function overwrite(moved) {
  const ids = new Set(moved.map((m) => m.id));
  for (const m of moved) {
    for (const o of [...clips]) {
      if (ids.has(o.id) || !sameRow(o, m)) continue;
      if (!(o.start < end(m) - EPS && end(o) > m.start + EPS)) continue;
      if (o.start >= m.start - EPS && end(o) <= end(m) + EPS) { clips.splice(clips.indexOf(o), 1); sel.delete(o.id); }
      else if (o.start < m.start && end(o) > end(m)) {
        if (o.kind !== 'graphic') { const r = splitAt(o, end(m)); if (r) ids.add(r.id); }
        o.duration = m.start - o.start;
      } else if (o.start < m.start) o.duration = m.start - o.start;
      else trimHead(o, end(m));
    }
  }
}
function shiftAfter(t, delta, except) { for (const c of clips) if (!except.has(c.id) && c.start >= t - EPS) c.start = Math.max(0, c.start + delta); }
function rippleDeleteSelection() {
  const list = [...sel].map(byId).filter(Boolean).sort((a, b) => b.start - a.start);
  if (!list.length) return;
  commit(() => { for (const c of list) { const s = c.start, e = end(c); clips.splice(clips.indexOf(c), 1); shiftAfter(e, -(e - s), new Set()); } sel.clear(); });
}
function deleteSelection() {
  if (!sel.size && camSel >= 0) { const i = camSel; camSel = -1; commit(() => cam.splice(i, 1), { cam: true }); return; }
  if (gapSel) return rippleDeleteGap();
  if (!sel.size) return;
  commit(() => { clips = clips.filter((c) => !sel.has(c.id)); sel.clear(); });
}
function rippleDeleteGap() { const g = gapSel; if (!g) return; commit(() => { shiftAfter(g.e, -(g.e - g.s), new Set()); gapSel = null; }); }
function splitAtPlayhead() {
  let targets = [...sel].map(byId).filter(Boolean);
  if (!targets.length) targets = clips.filter((c) => c.kind !== 'graphic' && !locks.has(rowKey(c)) && c.start < playhead - EPS && end(c) > playhead + EPS);
  targets = targets.filter((c) => c.start < playhead - EPS && end(c) > playhead + EPS);
  if (!targets.length) { toast('Không có clip nào nằm dưới đầu đọc để cắt'); return; }
  commit(() => targets.forEach((c) => splitAt(c, playhead)));
}
function rippleTrimToPlayhead(head) {
  let c = selected();
  if (!c) c = clips.find((x) => isVisual(x) && x.v === 1 && x.start < playhead && end(x) > playhead);
  if (!c || !(c.start < playhead - EPS && end(c) > playhead + EPS)) { toast('Đặt đầu đọc vào giữa một clip (hoặc chọn clip) rồi bấm Q / W'); return; }
  commit(() => {
    if (head) { const cut = snapF(playhead) - c.start, oldEnd = end(c); if (isMedia(c)) c.mediaStart += cut; c.duration -= cut; shiftKf(c, cut); shiftAfter(oldEnd, -cut, new Set([c.id])); setPlayhead(c.start); }
    else { const oldEnd = end(c), cut = oldEnd - snapF(playhead); c.duration -= cut; shiftAfter(oldEnd, -cut, new Set([c.id])); }
  });
}

// ------------------------------------------------------------ mouse: clips
function snapPoints(excl) { const pts = [0, playhead]; for (const c of clips) if (!excl.has(c.id)) pts.push(c.start, end(c)); return pts; }
function snapTime(t, pts, alt) {
  if (!snapOn || alt) return { t, hit: null };
  const tol = 8 / pps; let best = null;
  for (const p of pts) { const d = Math.abs(p - t); if (d <= tol && (best == null || d < Math.abs(best - t))) best = p; }
  return best == null ? { t, hit: null } : { t: best, hit: best };
}
function showSnap(t) { const s = $('#snapline'); if (t == null) { s.style.display = 'none'; return; } s.style.display = 'block'; s.style.left = HDR + t * pps + 'px'; }
function rowAtY(clientY) {
  const y = clientY - $('#rows').getBoundingClientRect().top;
  return rowsMeta.find((m) => y >= m.top && y < m.top + m.h + 1) || [...rowsMeta].sort((a, b) => Math.abs(a.top + a.h / 2 - y) - Math.abs(b.top + b.h / 2 - y))[0];
}
function timeAtX(clientX) { return (clientX - $('#rows').getBoundingClientRect().left - HDR) / pps; }

function clipDown(e, c, linked) {
  if (e.button !== 0) return;
  e.stopPropagation(); e.preventDefault();
  const part = e.target.classList.contains('eL') ? 'L' : e.target.classList.contains('eR') ? 'R' : 'body';
  if (locks.has(rowKey(c, linked))) return;
  if (tool === 'razor') {
    let t = timeAtX(e.clientX); t = snapTime(t, [playhead], e.altKey).t;
    commit(() => {
      if (e.shiftKey) clips.filter((x) => x.kind !== 'graphic' && x.start < t - EPS && end(x) > t + EPS).forEach((x) => splitAt(x, t));
      else splitAt(c, t);
    });
    return;
  }
  gapSel = null; camSel = -1;
  if (e.shiftKey || e.metaKey) { sel.has(c.id) ? sel.delete(c.id) : sel.add(c.id); }
  else if (!sel.has(c.id)) sel = new Set([c.id]);
  $$('.clip').forEach((el) => el.classList.toggle('sel', sel.has(el.dataset.id)));
  renderFx(); updateOverlay();
  const before = snapshot();
  const x0 = e.clientX, row0 = rowAtY(e.clientY);
  const group = part === 'body' ? [...sel].map(byId).filter((x) => x && !locks.has(rowKey(x))) : [c];
  const orig = new Map(group.map((g) => [g.id, { start: g.start, duration: g.duration, mediaStart: g.mediaStart || 0, v: g.v, a: g.a }]));
  const others = new Map(clips.map((x) => [x.id, x.start]));
  const pts = snapPoints(new Set(group.map((g) => g.id)));
  const o = orig.get(c.id);
  let moved = false;
  const ripple = tool === 'ripple' && part !== 'body';
  const lenLimit = isMedia(c) ? mediaLen(c) : Infinity;
  const rowClips = clips.filter((x) => x !== c && sameRow(x, c));
  const prevEnd = Math.max(0, ...rowClips.filter((x) => end(x) <= o.start + EPS).map(end));
  const nextStart = Math.min(Infinity, ...rowClips.filter((x) => x.start >= o.start + o.duration - EPS).map((x) => x.start));
  const kf0 = c.fx ? clone(c.fx) : null;
  const mm = (ev) => {
    const dx = ev.clientX - x0;
    if (!moved && Math.abs(dx) < 3 && Math.abs(ev.clientY - e.clientY) < 3) return;
    moved = true;
    let dt = dx / pps;
    if (part === 'body') {
      const minStart = Math.min(...group.map((g) => orig.get(g.id).start));
      dt = Math.max(dt, -minStart);
      const sA = snapTime(o.start + dt, pts, ev.altKey), sB = snapTime(o.start + o.duration + dt, pts, ev.altKey);
      let hit = null;
      if (sA.hit != null && (sB.hit == null || Math.abs(sA.t - (o.start + dt)) <= Math.abs(sB.t - (o.start + o.duration + dt)))) { dt = sA.t - o.start; hit = sA.hit; }
      else if (sB.hit != null) { dt = sB.t - o.start - o.duration; hit = sB.hit; }
      dt = Math.max(snapF(dt), -minStart);
      showSnap(hit);
      const r = rowAtY(ev.clientY);
      let dv = 0, da = 0;
      if (!linked && isVisual(c) && r.type === 'v') dv = r.n - row0.n;
      if (c.kind === 'audio' && r.type === 'a') da = r.n - row0.n;
      for (const g of group) {
        const og = orig.get(g.id);
        g.start = og.start + dt;
        if (isVisual(g)) g.v = Math.max(1, og.v + dv); else g.a = Math.max(hasLinked ? 2 : 1, og.a + da);
        refreshClip(g);
      }
    } else if (part === 'L') {
      const ns = snapTime(o.start + dt, pts, ev.altKey); showSnap(ns.hit);
      let t = snapF(ns.t);
      const lo = Math.max(ripple ? -Infinity : prevEnd, isMedia(c) ? o.start - o.mediaStart : -Infinity, 0);
      t = Math.min(Math.max(t, lo), o.start + o.duration - FR);
      const d = t - o.start;
      c.fx = clone(kf0);
      if (ripple) {
        c.start = o.start; c.duration = o.duration - d; if (isMedia(c)) c.mediaStart = o.mediaStart + d;
        for (const x of clips) if (x !== c && others.get(x.id) >= o.start + o.duration - EPS) { x.start = others.get(x.id) - d; refreshClip(x); }
      } else { c.start = t; c.duration = o.duration - d; if (isMedia(c)) c.mediaStart = o.mediaStart + d; }
      if (isMedia(c)) shiftKf(c, d);
      refreshClip(c);
    } else {
      const ne = snapTime(o.start + o.duration + dt, pts, ev.altKey); showSnap(ne.hit);
      let t = snapF(ne.t);
      const hi = Math.min(ripple ? Infinity : nextStart, isMedia(c) ? o.start + (lenLimit - o.mediaStart) : Infinity);
      t = Math.max(Math.min(t, hi), o.start + FR);
      c.duration = t - o.start;
      if (ripple) { const d = c.duration - o.duration; for (const x of clips) if (x !== c && others.get(x.id) >= o.start + o.duration - EPS) { x.start = Math.max(0, others.get(x.id) + d); refreshClip(x); } }
      refreshClip(c);
    }
    $('#tl-hint').textContent = part === 'body' ? `Dời ${dt >= 0 ? '+' : ''}${dt.toFixed(2)}s` : `Thời lượng ${c.duration.toFixed(2)}s`;
  };
  const mu = () => {
    window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu);
    showSnap(null); $('#tl-hint').textContent = '';
    if (!moved) { if (!e.shiftKey && !e.metaKey) { sel = new Set([c.id]); render(); } return; }
    undoStack.push(before); redoStack = [];
    if (part === 'body') overwrite(group);
    changed();
  };
  window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
}

// ------------------------------------------------------------ mouse: empty lane
function laneDown(e, m) {
  if (e.button !== 0 || e.target !== m.lane) return;
  const x0 = e.clientX, y0 = e.clientY; let moving = false;
  const inner = $('#tl-inner').getBoundingClientRect();
  const mq = $('#marquee');
  const mm = (ev) => {
    if (!moving && Math.hypot(ev.clientX - x0, ev.clientY - y0) < 4) return;
    moving = true;
    Object.assign(mq.style, { display: 'block', left: Math.min(x0, ev.clientX) - inner.left + 'px', top: Math.min(y0, ev.clientY) - inner.top + 'px', width: Math.abs(ev.clientX - x0) + 'px', height: Math.abs(ev.clientY - y0) + 'px' });
  };
  const mu = (ev) => {
    window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu);
    mq.style.display = 'none';
    if (moving) {
      const ta = timeAtX(Math.min(x0, ev.clientX)), tb = timeAtX(Math.max(x0, ev.clientX));
      const ia = rowsMeta.indexOf(rowAtY(Math.min(y0, ev.clientY))), ib = rowsMeta.indexOf(rowAtY(Math.max(y0, ev.clientY)));
      const keys = new Set(rowsMeta.slice(ia, ib + 1).map((x) => x.key));
      if (!ev.shiftKey) sel.clear();
      for (const c of clips) { const k1 = rowKey(c), k2 = c.hasAudio ? 'a1' : null; if ((keys.has(k1) || (k2 && keys.has(k2))) && c.start < tb && end(c) > ta && !locks.has(k1)) sel.add(c.id); }
      gapSel = null; render(); return;
    }
    const t = timeAtX(ev.clientX);
    const rowC = clips.filter((c) => rowKey(c) === m.key || (m.key === 'a1' && c.hasAudio));
    const s = Math.max(0, ...rowC.filter((c) => end(c) <= t + EPS).map(end));
    const nx = Math.min(Infinity, ...rowC.filter((c) => c.start >= t - EPS).map((c) => c.start));
    sel.clear(); camSel = -1;
    gapSel = isFinite(nx) && nx - s > FR / 2 ? { row: m.key, s, e: nx } : null;
    setPlayhead(snapF(t));
    render();
  };
  window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
}
function drawGap() {
  const m = rowsMeta.find((r) => r.key === gapSel.row); if (!m) return;
  const d = document.createElement('div'); d.className = 'gap';
  d.style.left = gapSel.s * pps + 'px'; d.style.width = (gapSel.e - gapSel.s) * pps + 'px';
  m.lane.appendChild(d);
}

// ------------------------------------------------------------ ruler scrub
$('#ruler').addEventListener('mousedown', (e) => {
  const go = (ev) => setPlayhead(snapF(Math.max(0, timeAtX(ev.clientX))));
  if (playing) togglePlay(false);
  go(e);
  const mu = () => { window.removeEventListener('mousemove', go); window.removeEventListener('mouseup', mu); };
  window.addEventListener('mousemove', go); window.addEventListener('mouseup', mu);
});

// ------------------------------------------------------------ zoom
const ZMIN = 2, ZMAX = 600;
function setZoom(newPps, anchorT = playhead) { zoomed = true;
  const sc = $('#tl-scroll');
  const ax = HDR + anchorT * pps - sc.scrollLeft;
  pps = Math.max(ZMIN, Math.min(ZMAX, newPps));
  $('#zoom').value = Math.round(1000 * Math.log(pps / ZMIN) / Math.log(ZMAX / ZMIN));
  render();
  sc.scrollLeft = HDR + anchorT * pps - ax;
  drawRuler();
}
let zoomed = false;
new ResizeObserver(() => { if (!zoomed && clips.length && $('#tl-scroll').clientWidth) { zoomFit(); render(); } }).observe($('#tl-scroll'));
function zoomFit() { const w = $('#tl-scroll').clientWidth - HDR - 30; pps = Math.max(ZMIN, Math.min(ZMAX, w / maxEnd())); $('#zoom').value = Math.round(1000 * Math.log(pps / ZMIN) / Math.log(ZMAX / ZMIN)); }
$('#zoom').addEventListener('input', (e) => setZoom(ZMIN * Math.pow(ZMAX / ZMIN, e.target.value / 1000)));
$('#zoom-in').onclick = () => setZoom(pps * 1.4);
$('#zoom-out').onclick = () => setZoom(pps / 1.4);
$('#zoom-fit').onclick = () => { zoomFit(); render(); $('#tl-scroll').scrollLeft = 0; };
$('#tl-scroll').addEventListener('wheel', (e) => { if (e.altKey || e.ctrlKey) { e.preventDefault(); setZoom(pps * (e.deltaY < 0 ? 1.15 : 1 / 1.15), timeAtX(e.clientX)); } }, { passive: false });
$('#tl-scroll').addEventListener('scroll', () => drawRuler());

// ------------------------------------------------------------ export
function openExport() {
  const m = $('#export'); m.classList.remove('hidden');
  const n = $('#ex-name'); if (!n.value) n.value = `${P.name} - EDIT`;
  $('#ex-dir').textContent = P.exportDir;
  exportUi(lastPing && lastPing.export);
}
async function startExport() {
  if (dirty) await save(true);
  if (dirty || conflict) { toast('Chưa lưu được, chưa xuất'); return; }
  const r = await fetch('/api/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: $('#ex-name').value }) });
  const d = await r.json(); if (!r.ok) { toast(d.error || 'Không xuất được'); return; }
  exportUi({ state: 'render', pct: 0, msg: 'Đang dựng video…' });
}
function exportUi(ex) {
  if (!ex) return;
  const busy = ex.state === 'render' || ex.state === 'audio';
  $('#ex-go').disabled = busy; $('#ex-cancel').style.display = busy ? '' : 'none';
  $('#ex-bar').style.display = busy || ex.state === 'done' ? 'block' : 'none';
  $('#ex-fill').style.width = (ex.pct || 0) + '%';
  $('#ex-msg').textContent = ex.state === 'done' ? `Xong sau ${ex.secs}s: ${ex.out}` : ex.state === 'error' ? 'Lỗi: ' + ex.msg : busy ? `${ex.msg} ${Math.round(ex.pct || 0)}%` : '';
  $('#ex-reveal').style.display = ex.state === 'done' ? '' : 'none';
  $('#btn-export').textContent = busy ? `Đang xuất ${Math.round(ex.pct || 0)}%` : 'Xuất video';
}
$('#btn-export').onclick = openExport;
$('#ex-go').onclick = startExport;
$('#ex-close').onclick = () => $('#export').classList.add('hidden');
$('#ex-cancel').onclick = () => fetch('/api/export/cancel', { method: 'POST' });
$('#ex-reveal').onclick = () => fetch('/api/reveal', { method: 'POST' });

// ------------------------------------------------------------ tools / buttons
function setTool(t) { tool = t; $$('[data-tool]').forEach((b) => b.classList.toggle('on', b.dataset.tool === t)); document.body.className = 'tool-' + t; }
$$('[data-tool]').forEach((b) => (b.onclick = () => setTool(b.dataset.tool)));
$('#btn-snap').onclick = () => { snapOn = !snapOn; $('#btn-snap').classList.toggle('on', snapOn); toast('Snap ' + (snapOn ? 'bật' : 'tắt'), 900); };
$('#btn-save').onclick = () => save(true);
$('#btn-help').onclick = () => $('#help').classList.remove('hidden');
function editPoints() { return [...new Set([0, ...clips.flatMap((c) => [c.start, end(c)])])].sort((a, b) => a - b); }
const acts = {
  start: () => setPlayhead(0, { follow: true }), end: () => setPlayhead(maxEnd(), { follow: true }),
  back: () => setPlayhead(snapF(playhead - FR), { follow: true }), fwd: () => setPlayhead(snapF(playhead + FR), { follow: true }),
  play: () => togglePlay(),
  prevedit: () => { const p = editPoints().filter((t) => t < playhead - EPS); if (p.length) setPlayhead(p[p.length - 1], { follow: true }); },
  nextedit: () => { const p = editPoints().find((t) => t > playhead + EPS); if (p != null) setPlayhead(p, { follow: true }); },
};
$$('[data-act]').forEach((b) => (b.onclick = () => acts[b.dataset.act]()));

// ------------------------------------------------------------ keyboard
window.addEventListener('keydown', (e) => {
  if (e.target.matches('input, textarea, select')) { if (e.key === 'Escape') e.target.blur(); return; }
  const k = e.key.toLowerCase(), cmd = e.metaKey || e.ctrlKey;
  if (cmd && k === 's') { e.preventDefault(); save(true); return; }
  if (cmd && k === 'z') { e.preventDefault(); e.shiftKey ? redo() : undo(); return; }
  if (cmd && k === 'k') { e.preventDefault(); splitAtPlayhead(); return; }
  if (cmd && k === 'a') { e.preventDefault(); sel = new Set(clips.filter((c) => !locks.has(rowKey(c))).map((c) => c.id)); render(); return; }
  if (cmd && k === 'c') { const c = selected(); if (c) { e.preventDefault(); copyFx(c); } return; }
  if (cmd && e.altKey && (k === 'v' || e.code === 'KeyV')) { e.preventDefault(); pasteFx(false); return; }
  if (cmd && k === 'l') { e.preventDefault(); const c = selected(); if (c && c.kind === 'video') (c.hasAudio ? unlink(c) : relink(c)); return; }
  if (cmd) return;
  switch (e.key) {
    case ' ': e.preventDefault(); togglePlay(); break;
    case 'ArrowLeft': e.preventDefault(); setPlayhead(snapF(playhead - FR * (e.shiftKey ? 5 : 1)), { follow: true }); break;
    case 'ArrowRight': e.preventDefault(); setPlayhead(snapF(playhead + FR * (e.shiftKey ? 5 : 1)), { follow: true }); break;
    case 'ArrowUp': e.preventDefault(); acts.prevedit(); break;
    case 'ArrowDown': e.preventDefault(); acts.nextedit(); break;
    case 'Home': acts.start(); break;
    case 'End': acts.end(); break;
    case 'Delete': case 'Backspace': e.preventDefault(); e.shiftKey ? rippleDeleteSelection() : deleteSelection(); break;
    case 'Escape': sel.clear(); gapSel = null; hideGradeFrame(); render(); break;
    case '=': case '+': setZoom(pps * 1.4); break;
    case '-': case '_': setZoom(pps / 1.4); break;
    case '\\': zoomFit(); render(); $('#tl-scroll').scrollLeft = 0; break;
    default:
      if (k === 'v') setTool('select');
      else if (k === 'b') setTool('ripple');
      else if (k === 'c') setTool('razor');
      else if (k === 's') $('#btn-snap').click();
      else if (k === 'k') togglePlay(false);
      else if (k === 'l') togglePlay(true);
      else if (k === 'q') rippleTrimToPlayhead(true);
      else if (k === 'w') rippleTrimToPlayhead(false);
  }
});
window.addEventListener('beforeunload', (e) => { if (dirty) { e.preventDefault(); e.returnValue = ''; } });

// ------------------------------------------------------------ panel splitters
$$('.vsplit').forEach((s) => s.addEventListener('mousedown', (e) => {
  const fx = $('#' + s.dataset.split), w0 = fx.offsetWidth, x0 = e.clientX;
  const mm = (ev) => { fx.style.width = Math.max(180, w0 + ev.clientX - x0) + 'px'; updateOverlay(); };
  const mu = () => { window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu); };
  window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
}));
$$('.hsplit').forEach((s) => s.addEventListener('mousedown', (e) => {
  const up = $('#upper'), h0 = up.offsetHeight, y0 = e.clientY;
  const mm = (ev) => { up.style.height = Math.max(160, h0 + ev.clientY - y0) + 'px'; updateOverlay(); };
  const mu = () => { window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu); drawRuler(); };
  window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
}));
window.addEventListener('resize', () => { drawRuler(); updateOverlay(); });

// ------------------------------------------------------------ heartbeat: server alive, external edits, bake + export progress
let offline = false, lastPing = null;
setInterval(async () => {
  let d = null;
  try { const r = await fetch('/api/ping', { cache: 'no-store' }); if (r.ok) d = await r.json(); } catch (e) {}
  const ok = !!d;
  if (ok !== !offline) {
    offline = !ok;
    if (!conflict) { $('#offline').innerHTML = 'Giao diện đã bị tắt (server không chạy). Video chưa tải sẵn sẽ hiện đen và thay đổi không lưu được. Nhắn Claude "mở timeline" để mở lại.'; $('#offline').classList.toggle('hidden', ok); }
    if (ok) { if (dirty) save(); else refreshPreview(); }
  }
  if (!d) return;
  const pend = d.preview ? d.preview.pending : 0;
  if (lastPing && lastPing.preview && lastPing.preview.pending > 0 && pend <= 0) refreshPreview(); // light proxies ready
  if (pend > 0 && !swapping) { const el = $('#preview-state'); el.className = 'badge dim'; el.textContent = 'Đang tạo bản xem trước nhẹ…'; }
  lastPing = d;
  if (d.bake && saving) $('#save-state').textContent = `Đang áp màu ${d.bake.done}/${d.bake.total} clip…`;
  if (!saving && !dirty && rev && d.rev !== rev && !conflict) showConflict('File vừa được thay đổi ở chỗ khác (ví dụ Claude vừa sửa).');
  exportUi(d.export);
}, 1000);

// ------------------------------------------------------------ camera lane
const CAMD = { x: 0, y: 0, z: 0, e: 'io' };
function pushCam() { const w = pwin(); if (w && w.__tncam) { w.__tncam.set(clone(cam)); seekNow(); } }
function camRow() {
  const r = document.createElement('div'); r.className = 'row cam'; r.style.height = '26px';
  r.innerHTML = '<div class="hdr"><button class="lock" id="cam-add" title="Thêm điểm camera tại đầu đọc">＋</button><span class="sub">CAMERA</span></div><div class="lane"><i class="camline"></i></div>';
  const lane = r.querySelector('.lane');
  cam.forEach((k, i) => {
    const d = document.createElement('div'); d.className = 'camkf' + (i === camSel ? ' on' : ''); d.style.left = k.t * pps + 'px'; d.title = `Camera ${tc(k.t)}\nTiến ${k.z}  ·  ngang ${k.x}  ·  dọc ${k.y}`;
    d.addEventListener('mousedown', (e) => {
      e.stopPropagation(); e.preventDefault(); if (e.button) return;
      if (e.altKey) { camSel = -1; commit(() => cam.splice(i, 1), { cam: true }); return; }
      sel.clear(); gapSel = null; camSel = i; const before = snapshot(), x0 = e.clientX, t0 = k.t; let moved = false;
      const lo = i ? cam[i - 1].t + FR : 0, hi = i < cam.length - 1 ? cam[i + 1].t - FR : maxEnd();
      const mm = (ev) => { if (Math.abs(ev.clientX - x0) < 3 && !moved) return; moved = true; k.t = +Math.max(lo, Math.min(hi, snapF(t0 + (ev.clientX - x0) / pps))).toFixed(3); d.style.left = k.t * pps + 'px'; pushCam(); };
      const mu = () => { window.removeEventListener('mousemove', mm); window.removeEventListener('mouseup', mu); if (moved) { undoStack.push(before); redoStack = []; changed({ cam: true }); } else { setPlayhead(k.t); render(); } showTab('fx'); };
      window.addEventListener('mousemove', mm); window.addEventListener('mouseup', mu);
    });
    lane.appendChild(d);
  });
  lane.addEventListener('mousedown', (e) => { if (e.target === lane && !e.button) { sel.clear(); camSel = -1; setPlayhead(snapF(timeAtX(e.clientX))); render(); } });
  lane.addEventListener('dblclick', (e) => { if (e.target === lane) addCam(snapF(timeAtX(e.clientX))); });
  r.querySelector('#cam-add').onclick = () => addCam(snapF(playhead));
  return r;
}
function addCam(t) {
  if (cam.some((k) => near(k.t, t))) return;
  const w = pwin(), v = w && w.__tncam ? w.__tncam.at(t) : CAMD;
  commit(() => { sel.clear(); cam.push({ ...CAMD, t: +t.toFixed(3), x: Math.round(v.x), y: Math.round(v.y), z: Math.round(v.z) }); cam.sort((a, b) => a.t - b.t); camSel = cam.findIndex((k) => near(k.t, t)); }, { cam: true });
  showTab('fx');
}
function renderCamFx(b) {
  const k = cam[camSel];
  const row = (n, key, mn, mx) => `<div class="fx-row"><label>${n}</label><input type="range" data-ck="${key}" min="${mn}" max="${mx}" step="5" value="${k[key]}"><input type="number" data-cn="${key}" value="${k[key]}" style="width:62px"></div>`;
  b.innerHTML = `<div class="fx-sec"><h4>Điểm camera ${camSel + 1}/${cam.length} · ${tc(k.t)}</h4>${row('Tiến / lùi', 'z', 0, 700)}${row('Nhắm ngang', 'x', -400, 400)}${row('Nhắm dọc', 'y', -700, 700)}
    <div class="fx-row"><label>Kiểu chạy tới</label><select id="cam-e" style="flex:1">${[['io', 'Mượt hai đầu'], ['out', 'Nhanh rồi êm'], ['in', 'Lấy đà'], ['sine', 'Trôi nhẹ'], ['lin', 'Đều']].map(([v, n]) => `<option value="${v}" ${k.e === v ? 'selected' : ''}>${n}</option>`).join('')}</select></div>
    <div class="fx-row"><button id="cam-del">Xoá điểm này</button></div><div class="fx-row dim small">Lớp chữ, ảnh ở gần hay xa sẽ tự trôi nhanh chậm theo camera. Kéo ◆ trên hàng CAMERA để đổi thời điểm.</div></div>`;
  let before = null;
  $$('[data-ck]', b).forEach((r) => {
    r.oninput = () => { before = before || snapshot(); k[r.dataset.ck] = +r.value; $(`[data-cn="${r.dataset.ck}"]`, b).value = r.value; pushCam(); };
    r.onchange = () => { if (before) { undoStack.push(before); redoStack = []; before = null; changed({ cam: true }); } };
  });
  $$('[data-cn]', b).forEach((n) => (n.onchange = () => commit(() => { k[n.dataset.cn] = parseFloat(n.value) || 0; }, { cam: true })));
  $('#cam-e').onchange = (e) => commit(() => { k.e = e.target.value; }, { cam: true });
  $('#cam-del').onclick = deleteSelection;
}

// ------------------------------------------------------------ left column: build list + effects tabs
let tab = 'log';
function showTab(t) { tab = t; $$('[data-tab]').forEach((b) => b.classList.toggle('on', b.dataset.tab === t)); $('#log-body').style.display = t === 'log' ? '' : 'none'; $('#fx-body').style.display = t === 'fx' ? '' : 'none'; }
$$('[data-tab]').forEach((b) => (b.onclick = () => showTab(b.dataset.tab)));
let logItems = [];
function renderLog() {
  const seen = new Set();
  logItems = [...clips.filter((c) => c.kind !== 'audio' && !['video', 'matte'].includes(layerOf(c))).filter((c) => { if (!c.group) return true; const k = c.group + c.start; return seen.has(k) ? false : seen.add(k); })
    .map((c) => ({ t: c.start, layer: c.layer, id: c.id, name: c.label.replace(/ \((trước|sau)\)$/, '') })),
    ...cam.map((k, i) => ({ t: k.t, layer: 'cam', cam: i, name: i === 0 ? 'Camera mở đầu' : k.z > cam[i - 1].z + 15 ? 'Camera tiến vào' : k.z < cam[i - 1].z - 15 ? 'Camera lùi ra' : 'Camera đổi góc' }))].sort((a, b) => a.t - b.t);
  $('#log-body').innerHTML = logItems.map((x, i) => `<div class="li" data-li="${i}"><time>${tc(x.t).slice(3)}</time><span class="chip L-${x.layer}">${x.layer === 'cam' ? 'cam' : LAYERS[x.layer][1]}</span><span class="ln">${esc(x.name)}</span></div>`).join('') || '<div class="empty">Chưa có lớp nào.</div>';
  $$('[data-li]').forEach((d) => (d.onclick = () => { const x = logItems[+d.dataset.li]; sel = new Set(x.id ? [x.id] : []); camSel = x.id ? -1 : x.cam; setPlayhead(Math.min(x.t + (x.id ? 0.4 : 0), maxEnd()), { follow: true }); render(); showTab('log'); }));
  logN = -1; markLog();
}
let logN = -1;
function markLog() {
  const n = logItems.filter((x) => x.t <= playhead + EPS).length; if (n === logN) return; logN = n;
  $$('[data-li]').forEach((d, i) => { d.classList.toggle('done', i < n); d.classList.toggle('now', i === n - 1); });
  $('#log-count').textContent = `${n}/${logItems.length} lớp`;
  const now = $('.li.now'); if (now && playing) now.scrollIntoView({ block: 'nearest' });
}

// ------------------------------------------------------------ source monitor (the untouched clip at the same moment)
function syncSource() {
  const v = $('#src-video'); if (!v) return;
  const c = clips.find((x) => x.kind === 'video' && layerOf(x) === 'video' && playhead >= x.start - EPS && playhead < end(x));
  if (!c) { v.style.visibility = 'hidden'; return; }
  v.style.visibility = '';
  if (v.dataset.src !== c.src) { v.dataset.src = c.src; v.src = '/composition/' + c.src.split('/').map(encodeURIComponent).join('/'); $('#src-name').textContent = c.src.split('/').pop(); }
  const t = (c.mediaStart || 0) + playhead - c.start;
  if (playing) { if (v.paused) v.play().catch(() => {}); if (Math.abs(v.currentTime - t) > 0.18) v.currentTime = t; }
  else if (Math.abs(v.currentTime - t) > FR / 2) v.currentTime = t;
}

// ------------------------------------------------------------ menus (every item is a real command)
const MENUS = {
  file: () => [['Lưu  ⌘S', () => save(true)], ['Xuất video…', openExport]],
  edit: () => [['Hoàn tác  ⌘Z', undo], ['Làm lại  ⇧⌘Z', redo], ['—'], ['Copy hiệu ứng  ⌘C', () => selected() && copyFx(selected())], ['Dán hiệu ứng  ⌥⌘V', () => pasteFx(false)], ['Chỉ dán màu', () => pasteFx(true)]],
  clip: () => [['Cắt tại đầu đọc  ⌘K', splitAtPlayhead], ['Cắt đầu tới đầu đọc  Q', () => rippleTrimToPlayhead(true)], ['Cắt đuôi tới đầu đọc  W', () => rippleTrimToPlayhead(false)], ['—'], ['Xoá  Delete', deleteSelection], ['Xoá và kéo lùi  ⇧Delete', rippleDeleteSelection], ...(hasCam ? [['—'], ['Thêm điểm camera tại đầu đọc', () => addCam(snapF(playhead))]] : [])],
  view: () => [['Phóng to  =', () => setZoom(pps * 1.4)], ['Thu nhỏ  −', () => setZoom(pps / 1.4)], ['Vừa khung  \\', () => $('#zoom-fit').click()], ['—'], ['Phím tắt', () => $('#help').classList.remove('hidden')]],
};
$$('[data-menu]').forEach((b) => (b.onclick = () => { const r = b.getBoundingClientRect(); showMenu(MENUS[b.dataset.menu](), r.left, r.bottom + 6); }));

setTool('select');
load().catch((e) => { document.body.innerHTML = '<pre style="color:#f88;padding:20px">Không đọc được dự án: ' + esc(e.message) + '</pre>'; });
})();
