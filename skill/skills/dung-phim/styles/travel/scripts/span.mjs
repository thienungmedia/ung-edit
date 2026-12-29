// Estimate each block's [start,end] by running its GSAP code against a recording stub.
import fs from 'fs';
const blocks = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const helpers = fs.readFileSync(process.argv[3], 'utf8');
const out = [];
for (const b of blocks) {
  const rec = []; let exit = false; const ex = (v) => { if (v && (v.autoAlpha === 0 || v.opacity === 0)) exit = true; };
  const dur = (v) => { if (!v) return 0; let d = v.duration ?? 0.5; const st = v.stagger; if (st) d += (typeof st === 'number' ? st : (st.each ?? 0)) * 8; if (v.repeat > 0) d *= (v.repeat + 1); return d; };
  const tl = {
    fromTo(t, a, v, p) { ex(v); rec.push([+p || 0, dur(v)]); return tl; },
    to(t, v, p) { ex(v); rec.push([+p || 0, dur(v)]); return tl; },
    from(t, v, p) { rec.push([+p || 0, dur(v)]); return tl; },
    set(t, v, p) { rec.push([+p || 0, 0]); return tl; },
    call(f, a, p) { rec.push([+p || 0, 0]); return tl; },
    add() { return tl; },
  };
  const el = { getTotalLength: () => 100, style: {}, textContent: '' };
  const gsap = { timeline: () => tl, set() {}, to() {}, utils: { toArray: () => [] } };
  const document = { querySelector: () => el, querySelectorAll: () => [el] };
  try {
    new Function('gsap', 'document', 'window', helpers.replace(/const tl=gsap\.timeline\(\{paused:true\}\);/, 'const tl=gsap.timeline();') + '\n' + b.js)(gsap, document, { __timelines: {} });
  } catch (e) { out.push({ id: b.id, err: String(e) }); continue; }
  const s = Math.min(...rec.map(r => r[0])), e = Math.max(...rec.map(r => r[0] + r[1]));
  out.push({ id: b.id, start: s, end: e, n: rec.length, exit });
}
console.log(JSON.stringify(out));
