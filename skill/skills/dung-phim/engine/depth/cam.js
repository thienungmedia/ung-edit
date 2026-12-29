/* Virtual camera. Layers = root clips with data-depth (px: <0 behind the presenter, >0 in front).
   At rest (z=0,x=0,y=0) every layer sits exactly where it was drawn. Uses the CSS translate/scale properties, so the
   timeline's own Motion keyframes (transform) still add on top. */
(function () {
  var tl = window.__timelines && window.__timelines.main; if (!tl) return;
  var read = function (id, d) { try { return JSON.parse(document.getElementById(id).textContent); } catch (e) { return d; } };
  var F = 1400, root = document.querySelector('[data-composition-id="main"]');
  var W = +root.getAttribute('data-width') || 1080, H = +root.getAttribute('data-height') || 1920, DUR = +root.getAttribute('data-duration') || 1;
  var K = read('tn-cam', []), HEAD = read('tn-head', []);
  var E = { io: function (u) { return u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; }, out: function (u) { return 1 - Math.pow(1 - u, 4); }, 'in': function (u) { return u * u * u; }, lin: function (u) { return u; }, sine: function (u) { return .5 - Math.cos(Math.PI * u) / 2; } };
  function at(t) {
    if (!K.length) return { x: 0, y: 0, z: 0 };
    if (t <= K[0].t) return K[0];
    for (var i = 0; i < K.length - 1; i++) { var a = K[i], b = K[i + 1]; if (t <= b.t) { var u = (E[b.e] || E.io)((t - a.t) / Math.max(1e-6, b.t - a.t)); return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, z: a.z + (b.z - a.z) * u }; } }
    return K[K.length - 1];
  }
  function head(t) {
    if (!HEAD.length) return [W / 2, H / 2];
    if (t <= HEAD[0][0]) return [HEAD[0][1], HEAD[0][2]];
    for (var i = 0; i < HEAD.length - 1; i++) { var a = HEAD[i], b = HEAD[i + 1]; if (t <= b[0]) { var u = (t - a[0]) / Math.max(1e-6, b[0] - a[0]); return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u]; } }
    var l = HEAD[HEAD.length - 1]; return [l[1], l[2]];
  }
  function apply(t) {
    var c = at(t), h = head(t);
    document.querySelectorAll('[data-depth]').forEach(function (el) {
      var s0 = +el.getAttribute('data-start') || 0, d = +el.getAttribute('data-duration') || DUR;
      if (t < s0 - .05 || t > s0 + d + .05) return;
      var z = +el.getAttribute('data-depth') || 0, den = F - z - c.z, near = den < 160, s = (F - z) / Math.max(160, den);
      var ox = 0, oy = 0, f = el.getAttribute('data-follow');
      if (f) { f = f.split(','); ox = (h[0] - f[0]) * (f[2] == null ? 1 : +f[2]); oy = (h[1] - f[1]) * (f[3] == null ? 1 : +f[3]); }
      // the camera aims at (W/2+c.x, H/2+c.y): that point stays put on screen while everything scales around it
      var px = ox - c.x, py = oy - c.y;
      el.style.translate = (px * s + c.x).toFixed(2) + 'px ' + (py * s + c.y).toFixed(2) + 'px';
      el.style.scale = s.toFixed(5); el.style.transformOrigin = '50% 50%';
      if (z > 0) { // flies past the lens: blur and vanish
        var k = Math.max(0, Math.min(1, (s - 1.7) / 1.3)); el.style.filter = near || k >= 1 ? 'opacity(0)' : k > 0 ? 'blur(' + (k * 26).toFixed(1) + 'px) opacity(' + (1 - k).toFixed(3) + ')' : 'none';
      }
    });
  }
  var p = { _t: 0 }; Object.defineProperty(p, 't', { get: function () { return p._t; }, set: function (v) { p._t = v; apply(v); } });
  tl.fromTo(p, { t: 0 }, { t: DUR, duration: DUR, ease: 'none' }, 0);
  apply(0);
  window.__tncam = { set: function (k) { K = k; apply(p._t); }, get: function () { return K; }, at: at };
})();
