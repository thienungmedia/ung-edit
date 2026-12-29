#!/usr/bin/env python3
"""timeline: a Premiere-style timeline editor for a HyperFrames project.

    python3 timeline_server.py <project_dir> [--port 4100] [--no-open]

Serves the editor UI and proxies the HyperFrames player (started here with `hyperframes play`) so the
Program monitor shows the real composition. Reads/writes the root clips of <project>/index.html:
timing, tracks (z-index), volume, linked/unlinked sound, Motion/Opacity keyframes (data-tn-fx + an
inline runtime) and Lumetri-style colour + LUT (baked per clip with ffmpeg into assets/graded/).
Exports to ~/Movies/Ung Edit at −14 LUFS / −1 dBTP. Every save keeps a backup in
<project>/.ung-timeline/backups/.
"""
import argparse, base64, glob, hashlib, html, http.client, json, os, re, shutil, signal, socket, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
UI = os.path.join(SKILL, "ui")
LUTLIB = os.path.join(SKILL, "luts")
sys.path.insert(0, os.path.join(os.path.dirname(SKILL), "engine", "scripts")) if os.path.isdir(os.path.join(os.path.dirname(SKILL), "engine")) else None
from ung import hf_cmd
WIN = os.name == "nt"


def kill_tree(pid):
    if WIN: subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else: os.killpg(os.getpgid(pid), signal.SIGTERM)

EXPORT_DIR = os.environ.get("TN_EXPORT_DIR") or os.path.expanduser("~/Movies/Ung Edit")
FPS = 25
LOCK = threading.Lock()
STATUS = {"bake": None, "export": {"state": "idle"}, "preview": {"pending": 0}}
# The HyperFrames player defers loading any media file over 32 MB until the very frame its clip starts,
# which shows black frames at cuts on first playback. The Program monitor therefore plays light
# proxies (< 30 MB) of big sources; renders/exports still read the originals from disk.
PREVIEW_LIMIT = 30 * 1024 * 1024
PREVIEW = {}

# ------------------------------------------------------------------ index.html model
TAG_RE = re.compile(r"<(video|audio|img|div)\b([^>]*)>", re.S)
CAM_RE = re.compile(r'(<script id="tn-cam"[^>]*>)(.*?)(</script>)', re.S)
ATTR_RE = re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')


def attrs_of(s):
    return {k: html.unescape(v) for k, v in ATTR_RE.findall(s)}


def rev_of(proj):
    return hashlib.md5(open(os.path.join(proj, "index.html"), "rb").read()).hexdigest()[:12]


def read_project(proj):
    src = open(os.path.join(proj, "index.html"), encoding="utf-8").read()
    root = None
    clips = []
    for m in TAG_RE.finditer(src):
        tag, a = m.group(1), attrs_of(m.group(2))
        if tag == "div" and a.get("data-composition-id") and not a.get("data-composition-src"):
            if root is None:
                root = a
            continue
        if "data-start" not in a or "id" not in a:
            continue
        is_comp = bool(a.get("data-composition-src"))
        if tag == "div" and not is_comp:
            continue
        kind = "audio" if tag == "audio" else ("graphic" if is_comp else ("image" if tag == "img" else "video"))
        z = re.search(r"z-index\s*:\s*(-?\d+)", a.get("style", ""))
        try:
            start = float(a["data-start"])
        except ValueError:
            continue
        fx = None
        if a.get("data-tn-fx"):
            try:
                fx = json.loads(a["data-tn-fx"])
            except Exception:
                fx = None
        baked = bool(a.get("data-tn-src"))
        bare = re.findall(r"\s(muted)(?=[\s>/]|$)", m.group(2))
        clips.append({
            "id": a["id"], "tag": tag, "kind": kind,
            "label": a.get("data-label") or a["id"],
            "src": a.get("data-tn-src") if baked else (a.get("data-composition-src") or a.get("src", "")),
            "start": start,
            "duration": float(a["data-duration"]) if a.get("data-duration") else None,
            "mediaStart": float(a.get("data-tn-ms") if baked else (a.get("data-media-start", 0) or 0)),
            "trackIndex": int(float(a.get("data-track-index", 0) or 0)),
            "volume": float(a["data-volume"]) if a.get("data-volume") not in (None, "") else 1.0,
            "hasAudio": tag == "video" and a.get("data-has-audio") == "true" and not bare,
            "z": int(z.group(1)) if z else None,
            "fx": fx,
            "layer": a.get("data-tn-layer"), "group": a.get("data-tn-group"),
        })
    dur = float(root.get("data-duration", 0)) if root else 0
    w = int(float(root.get("data-width", 1080))) if root else 1080
    h = int(float(root.get("data-height", 1920))) if root else 1920
    lengths = {}
    for c in clips:
        if c["kind"] in ("video", "audio") and c["src"] not in lengths:
            lengths[c["src"]] = probe_len(os.path.join(proj, c["src"]))
    m = CAM_RE.search(src)
    try:
        camera = json.loads(m.group(2)) if m else None
    except ValueError:
        camera = None
    return {"name": os.path.basename(os.path.abspath(proj)), "camera": camera, "duration": dur, "width": w, "height": h,
            "fps": FPS, "clips": clips, "mediaLengths": lengths, "rev": rev_of(proj)}


_len_cache = {}


def probe_len(path):
    if path in _len_cache:
        return _len_cache[path]
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        v = float(out)
    except Exception:
        v = None
    _len_cache[path] = v
    return v


def fmt(x):
    return ("%.3f" % float(x)).rstrip("0").rstrip(".") if x is not None else "0"


def set_attr(open_tag, name, value):
    val = html.escape(str(value), quote=True)
    pat = re.compile(r'(\s%s\s*=\s*")[^"]*(")' % re.escape(name))
    if pat.search(open_tag):
        return pat.sub(lambda m: m.group(1) + val + m.group(2), open_tag, count=1)
    end = -2 if open_tag.endswith("/>") else -1
    return open_tag[:end] + f' {name}="{val}"' + open_tag[end:]


def del_attr(open_tag, name):
    return re.sub(r'\s%s\s*=\s*"[^"]*"' % re.escape(name), "", open_tag)


def set_bool(open_tag, name, on):
    has = re.search(r"\s%s(?=[\s>/])" % re.escape(name), open_tag)
    if on and not has:
        end = -2 if open_tag.endswith("/>") else -1
        return open_tag[:end] + f" {name}" + open_tag[end:]
    if not on and has:
        return open_tag[:has.start()] + open_tag[has.end():]
    return open_tag


def set_z(open_tag, z):
    m = re.search(r'\sstyle\s*=\s*"([^"]*)"', open_tag)
    if m:
        st = re.sub(r"z-index\s*:\s*-?\d+\s*;?", "", m.group(1)).strip().rstrip(";")
        st = (st + ";" if st else "") + f"z-index:{z}"
        return open_tag[:m.start(1)] + st + open_tag[m.end(1):]
    return set_attr(open_tag, "style", f"z-index:{z}")


def element_span(src, cid):
    m = re.search(r'<(video|audio|img|div)\b[^>]*\sid="%s"[^>]*>' % re.escape(cid), src, re.S)
    if not m:
        return None
    tag = m.group(1)
    if tag == "img" or m.group(0).endswith("/>"):
        return m.start(), m.end(), m.end()
    close = re.compile(r"\s*</%s>" % tag).match(src, m.end())
    return m.start(), m.end(), close.end() if close else m.end()


def root_open(src):
    return re.search(r'<div\b(?![^>]*data-composition-src)[^>]*data-composition-id="[^"]*"[^>]*>', src)


# ------------------------------------------------------------------ colour
def color_active(col):
    if not col:
        return False
    if col.get("lut"):
        return True
    return any(abs(float(col.get(k, 0) or 0)) > 1e-6 for k in
               ("temp", "tint", "exposure", "contrast", "highlights", "shadows", "whites", "blacks", "vibrance")) \
        or abs(float(col.get("saturation", 100)) - 100) > 1e-6


def ensure_lut(proj, rel):
    p = os.path.join(proj, rel)
    if not os.path.isfile(p):
        lib = os.path.join(LUTLIB, os.path.basename(rel))
        if os.path.isfile(lib):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            shutil.copy2(lib, p)
    return p


def fesc(p):
    return p.replace("\\", "\\\\").replace("'", "\\'").replace(":", "\\:")


def color_chain(proj, col):
    g = lambda k, d=0.0: float(col.get(k, d) or d)
    parts = []
    if col.get("lut"):
        p = fesc(ensure_lut(proj, col["lut"]))
        amt = g("lutAmt", 100) / 100
        if amt >= 0.999:
            parts.append(f"lut3d=file='{p}':interp=tetrahedral")
        elif amt > 0.001:
            parts.append(f"split[tna][tnb];[tnb]lut3d=file='{p}':interp=tetrahedral[tnl];[tna][tnl]blend=all_mode=normal:all_opacity={amt:.3f}")
    if g("temp"):
        parts.append(f"colortemperature=temperature={6500 - g('temp') * 35:.0f}:mix=1:pl=1")
    if g("tint"):
        t = -g("tint") / 100 * 0.25
        parts.append(f"colorbalance=gs={t:.3f}:gm={t:.3f}:gh={t:.3f}")
    if g("exposure"):
        k = 2 ** g("exposure")
        parts.append(f"lutrgb=r='clip(val*{k:.4f},0,maxval)':g='clip(val*{k:.4f},0,maxval)':b='clip(val*{k:.4f},0,maxval)'")
    c, s = g("contrast"), g("saturation", 100)
    if c or abs(s - 100) > 1e-6:
        parts.append(f"eq=contrast={1 + c / 100 * 0.8:.3f}:saturation={s / 100:.3f}")
    hl, sh, wh, bl = g("highlights"), g("shadows"), g("whites"), g("blacks")
    if hl or sh or wh or bl:
        p0 = f"{-bl / 100 * 0.15:.3f}/0" if bl < 0 else f"0/{bl / 100 * 0.15:.3f}"
        p3 = f"{1 - wh / 100 * 0.15:.3f}/1" if wh > 0 else f"1/{1 + wh / 100 * 0.15:.3f}"
        parts.append(f"curves=master='{p0} 0.25/{0.25 + sh / 100 * 0.12:.3f} 0.75/{0.75 + hl / 100 * 0.12:.3f} {p3}'")
    if g("vibrance"):
        parts.append(f"vibrance=intensity={g('vibrance') / 100:.3f}")
    return ",".join(parts) if parts else "null"


def color_key(proj, src, col):
    lut_m = ""
    if col.get("lut"):
        p = ensure_lut(proj, col["lut"])
        lut_m = str(os.path.getmtime(p)) if os.path.exists(p) else ""
    full = os.path.join(proj, src)
    raw = json.dumps(col, sort_keys=True) + "|" + src + "|" + str(os.path.getmtime(full)) + "|" + lut_m
    return hashlib.md5(raw.encode()).hexdigest()[:10]


def has_alpha(full):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name:stream_tags=alpha_mode", "-of", "default=nk=1:nw=1", full],
                       capture_output=True, text=True).stdout.split()
    return full.endswith(".webm") and "vp9" in r and "1" in r


VP9A = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-row-mt", "1", "-deadline", "realtime", "-cpu-used", "6", "-auto-alt-ref", "0"]


def bake(proj, src, bs, be, col, out):
    full = os.path.join(proj, src)
    if has_alpha(full):   # presenter cut-out: grade the colour, keep the alpha
        tmp = out + ".part.webm"
        fc = f"[0:v]format=yuva420p,split[ca][cb];[ca]alphaextract[al];[cb]format=yuv420p,{color_chain(proj, col)},format=yuv420p[cc];[cc][al]alphamerge,format=yuva420p[v]"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-ss", f"{bs:.3f}", "-t", f"{be - bs:.3f}", "-i", full, "-filter_complex", fc,
                            "-map", "[v]", "-r", str(FPS), *VP9A, "-crf", "18", "-b:v", "0", "-g", str(FPS), "-an", tmp], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("bake failed: " + r.stderr[-400:])
        os.replace(tmp, out)
        return
    tmp = out + ".part.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{bs:.3f}", "-t", f"{be - bs:.3f}", "-i", os.path.join(proj, src),
           "-vf", color_chain(proj, col) + ",format=yuv420p", "-r", str(FPS), "-c:v", "libx264", "-crf", "14", "-preset", "veryfast",
           "-g", str(FPS), "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("bake failed: " + r.stderr[-400:])
    os.replace(tmp, out)


# ------------------------------------------------------------------ keyframe runtime (inlined into index.html)
RUNTIME = r"""<script id="tn-fx-runtime">
/* timeline: Motion/Opacity keyframes stored in data-tn-fx (times relative to the clip start). */
(function(){
  var tl = window.__timelines && window.__timelines.main; if (!tl) return;
  var root = document.querySelector('[data-composition-id="main"]') || document.body;
  var W = parseFloat(root.getAttribute('data-width')) || 1080, H = parseFloat(root.getAttribute('data-height')) || 1920;
  var reg = {};
  function vars(p, v){
    if (p === 'pos') return {x: v[0] - W / 2, y: v[1] - H / 2};
    if (p === 'scale') return {scale: v[0] / 100};
    if (p === 'rot') return {rotation: v[0]};
    return {opacity: v[0] / 100};
  }
  function apply(id, fx, start){
    (reg[id] || []).forEach(function(t){ t.kill(); }); reg[id] = [];
    var el = document.getElementById(id); if (!el || !fx) return;
    var s = start != null ? start : (parseFloat(el.getAttribute('data-start')) || 0);
    var add = function(t){ reg[id].push(t); };
    ['pos', 'scale', 'rot', 'opacity'].forEach(function(p){
      var o = fx[p]; if (!o) return;
      var kf = (o.kf || []).slice().sort(function(a, b){ return a[0] - b[0]; });
      if (!kf.length) { add(tl.set(el, vars(p, o.v), s)); return; }
      add(tl.set(el, vars(p, kf[0].slice(1)), s));
      for (var i = 0; i < kf.length - 1; i++) {
        var a = kf[i], b = kf[i + 1], to = vars(p, b.slice(1));
        to.duration = Math.max(0.001, b[0] - a[0]); to.ease = o.ease ? 'power1.inOut' : 'none'; to.immediateRender = false;
        add(tl.fromTo(el, vars(p, a.slice(1)), to, s + a[0]));
      }
    });
  }
  document.querySelectorAll('[data-tn-fx]').forEach(function(el){
    try { apply(el.id, JSON.parse(el.getAttribute('data-tn-fx'))); } catch (e) {}
  });
  window.__tnfx = {apply: apply};
})();
</script>"""


def put_runtime(src):
    src = re.sub(r'\s*<script id="tn-fx-runtime">.*?</script>', "", src, flags=re.S)
    if "data-tn-fx" not in src:
        return src
    i = src.rfind("</body>")
    return src[:i] + RUNTIME + "\n  " + src[i:] if i >= 0 else src + RUNTIME


# ------------------------------------------------------------------ write
def write_project(proj, state):
    path = os.path.join(proj, "index.html")
    with LOCK:
        src = open(path, encoding="utf-8").read()
        if state.get("rev") and not state.get("force") and hashlib.md5(src.encode("utf-8")).hexdigest()[:12] != state["rev"]:
            return {"ok": False, "conflict": True, "error": "File đã bị thay đổi ở chỗ khác. Tải lại trang để lấy bản mới."}
        bdir = os.path.join(proj, ".ung-timeline", "backups")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(path, os.path.join(bdir, time.strftime("index-%Y%m%d-%H%M%S.html")))
        clips = state["clips"]
        keep = {c["id"] for c in clips}
        existing = {c["id"] for c in read_project(proj)["clips"]}
        backups = sorted(os.listdir(bdir), reverse=True)
        rm = root_open(src)

        def insert_top(el):
            nonlocal src
            r = root_open(src)
            at = r.end() if r else 0
            src = src[:at] + "\n      " + el + src[at:]

        def from_backups(eid):
            for b in backups:
                old = open(os.path.join(bdir, b), encoding="utf-8").read()
                sp = element_span(old, eid)
                if sp:
                    return old[sp[0]:sp[2]]
            return None

        # 0) brand-new elements (unlinked audio)
        for c in clips:
            if c["id"] in existing or not c.get("create"):
                continue
            el = (f'<audio id="{c["id"]}" class="clip" src="{html.escape(c["src"], quote=True)}" data-start="{fmt(c["start"])}" '
                  f'data-duration="{fmt(c["duration"])}" data-media-start="{fmt(c.get("mediaStart", 0))}" '
                  f'data-track-index="{c["trackIndex"]}" data-volume="{fmt(c.get("volume", 1))}"></audio>')
            insert_top(el)
            existing.add(c["id"])
        # 1) clips that came back (undo of a delete)
        for c in clips:
            if c["id"] in existing or c.get("cloneOf"):
                continue
            el = from_backups(c["id"])
            if el:
                insert_top(el)
                existing.add(c["id"])
        # 2) split pieces: clone their source element
        for c in clips:
            if c["id"] in existing or not c.get("cloneOf"):
                continue
            sp = element_span(src, c["cloneOf"])
            el = src[sp[0]:sp[2]] if sp else from_backups(c["cloneOf"])
            if not el:
                continue
            el = re.sub(r'(\sid=")[^"]*(")', lambda m: m.group(1) + c["id"] + m.group(2), el, count=1)
            if sp:
                ls = src.rfind("\n", 0, sp[0]) + 1
                indent = src[ls:sp[0]] if src[ls:sp[0]].strip() == "" else ""
                src = src[:sp[2]] + "\n" + indent + el + src[sp[2]:]
            else:
                insert_top(el)
            existing.add(c["id"])
        # 3) deletions
        for cid in set(existing) - keep:
            sp = element_span(src, cid)
            if sp:
                a, _, e = sp
                ls = src.rfind("\n", 0, a) + 1
                if src[ls:a].strip() == "":
                    a = ls
                    if e < len(src) and src[e] == "\n":
                        e += 1
                src = src[:a] + src[e:]
        # 4) colour bakes needed (parallel)
        jobs = []
        for c in clips:
            col = (c.get("fx") or {}).get("color")
            if c["kind"] != "video" or not color_active(col):
                continue
            sp = element_span(src, c["id"])
            if not sp:
                continue
            a = attrs_of(src[sp[0]:sp[1]])
            ms, d = float(c.get("mediaStart", 0)), float(c["duration"])
            key = color_key(proj, c["src"], col)
            bs0, be0 = float(a.get("data-tn-bs", -1)), float(a.get("data-tn-be", -1))
            if a.get("data-tn-key") == key and bs0 <= ms + 1e-3 and be0 >= ms + d - 1e-3 and os.path.exists(os.path.join(proj, a.get("src", ""))):
                c["_bake"] = (a["src"], bs0, be0, key)
                continue
            L = probe_len(os.path.join(proj, c["src"])) or (ms + d + 2)
            bs, be = max(0.0, ms - 2), min(L, ms + d + 2)
            rel = f"assets/graded/{re.sub(r'[^A-Za-z0-9_-]', '_', c['id'])}-{key}-{int(bs * 1000)}{'.webm' if c['src'].endswith('.webm') else '.mp4'}"
            c["_bake"] = (rel, bs, be, key)
            if not os.path.exists(os.path.join(proj, rel)):
                jobs.append((c["src"], bs, be, col, os.path.join(proj, rel)))
        if jobs:
            os.makedirs(os.path.join(proj, "assets", "graded"), exist_ok=True)
            STATUS["bake"] = {"done": 0, "total": len(jobs)}

            def run(j):
                bake(proj, *j)
                STATUS["bake"]["done"] += 1
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(run, jobs))
            STATUS["bake"] = None
        # 5) attributes
        for c in clips:
            sp = element_span(src, c["id"])
            if not sp:
                continue
            a, oe, _ = sp
            t = src[a:oe]
            t = set_attr(t, "data-start", fmt(c["start"]))
            if c.get("duration") is not None:
                t = set_attr(t, "data-duration", fmt(c["duration"]))
            if c["kind"] in ("video", "audio"):
                ms = c.get("mediaStart", 0)
                if c.get("_bake"):
                    rel, bs, be, key = c["_bake"]
                    t = set_attr(t, "src", rel)
                    t = set_attr(t, "data-media-start", fmt(ms - bs))
                    for k, v in (("data-tn-src", c["src"]), ("data-tn-ms", fmt(ms)), ("data-tn-bs", fmt(bs)), ("data-tn-be", fmt(be)), ("data-tn-key", key)):
                        t = set_attr(t, k, v)
                else:
                    if re.search(r'\sdata-tn-src="', t):
                        t = set_attr(t, "src", c["src"])
                        for k in ("data-tn-src", "data-tn-ms", "data-tn-bs", "data-tn-be", "data-tn-key"):
                            t = del_attr(t, k)
                    if ms or re.search(r"data-media-start", t):
                        t = set_attr(t, "data-media-start", fmt(ms))
            if c["kind"] == "video":
                if c.get("hasAudio"):
                    t = set_attr(t, "data-has-audio", "true")
                    t = set_bool(t, "muted", False)
                else:
                    t = del_attr(t, "data-has-audio")
                    t = set_bool(t, "muted", True)
            if c["kind"] == "audio" or c.get("hasAudio"):
                t = set_attr(t, "data-volume", fmt(c.get("volume", 1)))
            t = set_attr(t, "data-track-index", str(c["trackIndex"]))
            if c.get("label"):
                t = set_attr(t, "data-label", c["label"])
            if c["kind"] != "audio" and c.get("z") is not None:
                t = set_z(t, c["z"])
            for k in ("layer", "group"):
                if k in c:
                    t = set_attr(t, "data-tn-" + k, c[k]) if c[k] else del_attr(t, "data-tn-" + k)
            fx = {k: v for k, v in (c.get("fx") or {}).items() if v}
            if fx.get("color") and not color_active(fx["color"]):
                fx.pop("color")
            t = set_attr(t, "data-tn-fx", json.dumps(fx, separators=(",", ":"))) if fx else del_attr(t, "data-tn-fx")
            src = src[:a] + t + src[oe:]
        # 6) root duration covers every clip; keyframe runtime
        end = max([c["start"] + (c.get("duration") or 0) for c in clips] + [0])
        rm = root_open(src)
        if rm:
            src = src[:rm.start()] + set_attr(rm.group(0), "data-duration", fmt(round(end, 3))) + src[rm.end():]
        src = put_runtime(src)
        if isinstance(state.get("camera"), list):
            keys = [{"t": round(float(k["t"]), 3), "z": float(k.get("z", 0)), "x": float(k.get("x", 0)), "y": float(k.get("y", 0)),
                     "e": k.get("e") if k.get("e") in ("io", "out", "in", "sine", "lin") else "io"} for k in state["camera"]]
            keys.sort(key=lambda k: k["t"])
            src = CAM_RE.sub(lambda m: m.group(1) + json.dumps(keys, separators=(",", ":")) + m.group(3), src, count=1)
        tmp = path + ".tmp"
        open(tmp, "w", encoding="utf-8").write(src)
        os.replace(tmp, path)
        return {"ok": True, "duration": round(end, 3), "rev": rev_of(proj)}


# ------------------------------------------------------------------ media helpers (cached)
def media_srcs(proj):
    src = open(os.path.join(proj, "index.html"), encoding="utf-8").read()
    out = set()
    for m in TAG_RE.finditer(src):
        if m.group(1) in ("video", "audio"):
            a = attrs_of(m.group(2))
            if a.get("src") and not a["src"].startswith(("http:", "https:", "data:")):
                out.add(a["src"])
    return out


def build_previews(proj):
    """Light proxies for the monitor of every media file over PREVIEW_LIMIT (cached across sessions)."""
    todo = []
    for rel in media_srcs(proj):
        full = os.path.join(proj, rel)
        if rel in PREVIEW or not os.path.isfile(full) or os.path.getsize(full) <= PREVIEW_LIMIT:
            continue
        todo.append(rel)
    STATUS["preview"]["pending"] = len(todo)
    for rel in todo:
        full = os.path.join(proj, rel)
        try:
            dur = probe_len(full) or 60
            has_v = "video" in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", full],
                                              capture_output=True, text=True).stdout
            key = hashlib.md5(f"{full}|{os.path.getmtime(full)}|{os.path.getsize(full)}|v2".encode()).hexdigest()[:16]
            d = os.path.join(cache_dir(proj), "preview")
            os.makedirs(d, exist_ok=True)
            alpha = has_v and has_alpha(full)
            out = os.path.join(d, key + (".webm" if alpha else ".mp4" if has_v else ".m4a"))
            if alpha and not os.path.exists(out):
                vb = int(max(250, min(1800, PREVIEW_LIMIT * 0.8 * 8 / dur / 1000)))
                tmp = out + ".part.webm"
                r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-i", full, "-vf", "scale=540:-2", *VP9A, "-b:v", f"{vb}k", "-g", "12", "-an", tmp],
                                   capture_output=True, text=True)
                if r.returncode != 0:
                    raise RuntimeError(r.stderr[-300:])
                os.replace(tmp, out)
            if not os.path.exists(out):
                budget = PREVIEW_LIMIT * 0.9 * 8 / dur / 1000  # kbit/s for everything
                cmd = ["ffmpeg", "-v", "error", "-y", "-i", full]
                if has_v:
                    vb = int(max(250, min(2500, budget - 112)))
                    cmd += ["-vf", "scale=540:-2", "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{vb}k", "-maxrate", f"{int(vb * 1.2)}k",
                            "-bufsize", f"{vb * 2}k", "-g", "12", "-keyint_min", "12", "-sc_threshold", "0", "-c:a", "aac", "-b:a", "96k"]
                else:
                    cmd += ["-vn", "-c:a", "aac", "-b:a", f"{int(max(64, min(192, budget)))}k"]
                tmp = out + ".part" + os.path.splitext(out)[1]
                r = subprocess.run(cmd + ["-movflags", "+faststart", tmp], capture_output=True, text=True)
                if r.returncode != 0 or not os.path.exists(tmp):
                    raise RuntimeError(r.stderr[-300:])
                os.replace(tmp, out)
            if os.path.getsize(out) <= 32 * 1024 * 1024:
                PREVIEW[rel] = out
        except Exception as e:  # noqa
            print("preview proxy failed for", rel, e, file=sys.stderr, flush=True)
        STATUS["preview"]["pending"] -= 1


def cache_dir(proj):
    d = os.path.join(proj, ".ung-timeline", "cache")
    os.makedirs(d, exist_ok=True)
    return d


def thumb(proj, src, t):
    full = os.path.join(proj, src)
    key = hashlib.md5(f"{full}|{os.path.getmtime(full)}|{round(t, 1)}".encode()).hexdigest()
    out = os.path.join(cache_dir(proj), key + ".jpg")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0, t)), "-i", full, "-frames:v", "1",
                        "-vf", "scale=-2:96", "-q:v", "5", out], timeout=60)
    return out if os.path.exists(out) else None


def grade_frame(proj, src, t, col):
    full = os.path.join(proj, src)
    key = hashlib.md5(f"{full}|{round(t, 2)}|{json.dumps(col, sort_keys=True)}".encode()).hexdigest()
    out = os.path.join(cache_dir(proj), "g_" + key + ".jpg")
    if not os.path.exists(out):
        chain = color_chain(proj, col) if color_active(col) else "null"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", full, "-frames:v", "1",
                            "-vf", chain + ",scale=720:-2", "-q:v", "3", out], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-300:])
    return out


def peaks(proj, src, rate=100):
    full = os.path.join(proj, src)
    key = hashlib.md5(f"{full}|{os.path.getmtime(full)}|{rate}".encode()).hexdigest()
    out = os.path.join(cache_dir(proj), key + ".peaks")
    if not os.path.exists(out):
        sr = rate * 40
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", full, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                             capture_output=True, timeout=300).stdout
        import array
        a = array.array("h"); a.frombytes(raw[: len(raw) // 2 * 2])
        vals = bytearray()
        for i in range(0, len(a), 40):
            m = max((abs(x) for x in a[i:i + 40]), default=0)
            vals.append(min(255, int((m / 32768) ** 0.6 * 255)))
        open(out, "wb").write(bytes(vals))
    return base64.b64encode(open(out, "rb").read()).decode()


def list_luts(proj):
    names = set()
    for d in (os.path.join(proj, "luts"), LUTLIB):
        if os.path.isdir(d):
            names |= {f for f in os.listdir(d) if f.lower().endswith(".cube")}
    return sorted(names)


# ------------------------------------------------------------------ export
def export_job(proj, name):
    st = STATUS["export"] = {"state": "render", "pct": 0, "msg": "Đang dựng video…", "started": time.time()}
    try:
        os.makedirs(os.path.join(proj, "renders"), exist_ok=True)
        tmp = os.path.join(proj, "renders", "_export.mp4")
        p = subprocess.Popen([*hf_cmd(), "render", "--fps", str(FPS), "--quality", "delivery", "-o", tmp],
                             cwd=proj, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        st["pid"] = p.pid
        tail = []
        for line in p.stdout:
            tail = (tail + [line.rstrip()])[-25:]
            m = re.findall(r"(\d{1,3}(?:\.\d+)?)\s*%", line)
            if m:
                st["pct"] = min(99.0, float(m[-1]))
            else:
                f = re.search(r"(\d+)\s*/\s*(\d+)\s*frames?", line) or re.search(r"frames?\D+(\d+)\s*/\s*(\d+)", line)
                if f and int(f.group(2)):
                    st["pct"] = min(99.0, 100.0 * int(f.group(1)) / int(f.group(2)))
        if p.wait() != 0 or not os.path.exists(tmp):
            raise RuntimeError("Render lỗi:\n" + "\n".join(tail[-8:]))
        st.update(state="audio", msg="Đang cân âm lượng (−14 LUFS)…", pct=99)
        os.makedirs(EXPORT_DIR, exist_ok=True)
        base = re.sub(r'[/\\:]', "-", name).strip() or "video"
        if not base.lower().endswith(".mp4"):
            base += ".mp4"
        out = os.path.join(EXPORT_DIR, base)
        k = 2
        while os.path.exists(out):
            out = os.path.join(EXPORT_DIR, base[:-4] + f" ({k}).mp4"); k += 1
        af = "loudnorm=I=-14:TP=-1.5:LRA=11"
        meas = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", tmp, "-af", af + ":print_format=json", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
        mj = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", meas)
        if mj:
            m = json.loads(mj.group(0))
            af += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                   f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-c:v", "copy", "-af", af,
                            "-ar", "48000", "-c:a", "aac", "-b:a", "256k", out], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-400:])
        STATUS["export"] = {"state": "done", "pct": 100, "out": out, "msg": "Xong", "secs": round(time.time() - st["started"])}
    except Exception as e:  # noqa
        STATUS["export"] = {"state": "error", "msg": str(e)}


# ------------------------------------------------------------------ server
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def _mine(self):
        h = self.headers.get("Host", ""); o = self.headers.get("Origin"); me = f"127.0.0.1:{self.server.server_port}"
        return h == me and (not o or o == "http://" + me)

    def do_GET(self):
        if not self._mine():
            return self._send(403, {"error": "forbidden"})
        u = urlparse(self.path)
        p = u.path
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        P = self.server.proj
        try:
            if p in ("/", "/index.html"):
                return self._file(os.path.join(UI, "index.html"))
            if p.startswith("/ui/"):
                f = os.path.normpath(os.path.join(UI, unquote(p[4:])))
                if not f.startswith(UI):
                    return self._send(403, {"error": "forbidden"})
                return self._file(f)
            if p == "/api/ping":
                ex = {k: v for k, v in STATUS["export"].items() if k != "pid"}
                return self._send(200, {"ok": True, "rev": rev_of(P), "bake": STATUS["bake"], "export": ex, "preview": STATUS["preview"]})
            if p == "/api/project":
                d = read_project(P)
                d["playerReady"] = self.server.player_port is not None
                d["exportDir"] = EXPORT_DIR
                return self._send(200, d)
            if p == "/api/luts":
                return self._send(200, {"luts": list_luts(P)})
            if p == "/api/thumb":
                f = thumb(P, q["src"], float(q.get("t", 0)))
                return self._file(f) if f else self._send(404, {"error": "no thumb"})
            if p == "/api/peaks":
                return self._send(200, {"rate": 100, "data": peaks(P, q["src"])})
            if p == "/api/gradeframe":
                f = grade_frame(P, q["src"], float(q.get("t", 0)), json.loads(q.get("color") or "{}"))
                return self._file(f)
        except Exception as e:  # noqa
            return self._send(500, {"error": str(e)})
        if p.startswith("/composition/"):
            rel = unquote(p[len("/composition/"):])
            if rel in PREVIEW and os.path.isfile(PREVIEW[rel]):
                return self._range_file(PREVIEW[rel])
        return self._proxy()

    def _range_file(self, f):
        size = os.path.getsize(f)
        etag = '"%x-%x"' % (int(os.path.getmtime(f)), size)
        ct = "video/webm" if f.endswith(".webm") else "video/mp4" if f.endswith(".mp4") else "audio/mp4"
        rng = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        a, b = 0, size - 1
        if rng and (rng.group(1) or rng.group(2)):
            if rng.group(1):
                a = int(rng.group(1)); b = int(rng.group(2)) if rng.group(2) else size - 1
            else:
                a = max(0, size - int(rng.group(2)))
            b = min(b, size - 1)
            if a > b:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.send_header("Content-Length", "0"); self.end_headers(); return
            self.send_response(206); self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("ETag", etag)
        self.send_header("Cache-Control", "private, max-age=3600")
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(f, "rb") as fh:
                fh.seek(a); left = b - a + 1
                while left > 0:
                    chunk = fh.read(min(512 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk); left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        if not self._mine():
            return self._send(403, {"error": "forbidden"})
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n) if n else b""
        P = self.server.proj
        try:
            if u.path == "/api/save":
                r = write_project(P, json.loads(raw or b"{}"))
                if r.get("ok") and STATUS["preview"]["pending"] <= 0:
                    threading.Thread(target=build_previews, args=(P,), daemon=True).start()
                return self._send(200 if r.get("ok") else 409, r)
            if u.path == "/api/lut":
                name = re.sub(r"[^\w .()-]", "_", os.path.basename(q.get("name", "lut.cube")))
                if not name.lower().endswith(".cube"):
                    return self._send(400, {"error": "Chỉ nhận file .cube"})
                for d in (os.path.join(P, "luts"), LUTLIB):
                    os.makedirs(d, exist_ok=True)
                    open(os.path.join(d, name), "wb").write(raw)
                return self._send(200, {"ok": True, "lut": "luts/" + name})
            if u.path == "/api/export":
                if STATUS["export"].get("state") in ("render", "audio"):
                    return self._send(409, {"error": "Đang xuất một video khác"})
                name = json.loads(raw or b"{}").get("name") or "video"
                threading.Thread(target=export_job, args=(P, name), daemon=True).start()
                return self._send(200, {"ok": True})
            if u.path == "/api/export/cancel":
                pid = STATUS["export"].get("pid")
                if pid:
                    try:
                        os.kill(pid, signal.SIGTERM)
                    except Exception:
                        pass
                STATUS["export"] = {"state": "idle"}
                return self._send(200, {"ok": True})
            if u.path == "/api/reveal":
                out = STATUS["export"].get("out")
                if out and os.path.exists(out):
                    subprocess.Popen(["explorer", "/select,", os.path.normpath(out)] if WIN else ["open", "-R", out])
                return self._send(200, {"ok": True})
        except Exception as e:  # noqa
            return self._send(500, {"error": str(e)})
        self._send(404, {"error": "not found"})

    def _file(self, f):
        if not os.path.isfile(f):
            return self._send(404, {"error": "missing"})
        ext = os.path.splitext(f)[1].lower()
        ct = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg",
              ".png": "image/png", ".svg": "image/svg+xml"}.get(ext, "application/octet-stream")
        self._send(200, open(f, "rb").read(), ct)

    def _proxy(self):
        port = self.server.player_port
        t0 = time.time()
        while not port and time.time() - t0 < 40:
            time.sleep(0.2); port = self.server.player_port
        if not port:
            return self._send(503, {"error": "player not ready"})
        hdr = {k: v for k, v in self.headers.items() if k.lower() in (
            "range", "accept", "if-none-match", "if-modified-since", "sec-fetch-site", "sec-fetch-mode", "sec-fetch-dest")}
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
            c.request(self.command, self.path, headers=hdr)
            r = c.getresponse()
            self.send_response(r.status)
            length = r.getheader("Content-Length")
            for k, v in r.getheaders():
                if k.lower() in ("content-type", "content-length", "content-range", "accept-ranges", "etag", "last-modified"):
                    self.send_header(k, v)
            self.send_header("Cache-Control", "no-store")
            if length is None:
                self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            if self.command == "HEAD":
                return
            while True:
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                if length is None:
                    self.wfile.write(b"%x\r\n" % len(chunk) + chunk + b"\r\n")
                else:
                    self.wfile.write(chunk)
            if length is None:
                self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # noqa
            try:
                self._send(502, {"error": str(e)})
            except Exception:
                pass


def free_port(start, avoid=()):
    for p in range(start, start + 50):
        if p in avoid:
            continue
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    raise SystemExit("no free port")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--port", type=int, default=4100)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    if not os.path.isfile(os.path.join(proj, "index.html")):
        raise SystemExit(f"no index.html in {proj}")
    port = free_port(a.port)
    pport = free_port(port + 1, avoid=(3002,))
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.daemon_threads = True
    srv.proj = proj
    srv.player_port = None
    log = open(os.path.join(cache_dir(proj), "player.log"), "w")
    args = ["play", proj, "--no-open", "--port", str(pport)]
    player = subprocess.Popen([*hf_cmd(), *args], stdout=log, stderr=log, start_new_session=not WIN)

    def wait_player():
        for _ in range(120):
            try:
                c = http.client.HTTPConnection("127.0.0.1", pport, timeout=2)
                c.request("GET", "/")
                if c.getresponse().status == 200:
                    srv.player_port = pport
                    return
            except Exception:
                pass
            time.sleep(0.5)
    threading.Thread(target=wait_player, daemon=True).start()
    threading.Thread(target=build_previews, args=(proj,), daemon=True).start()

    def stop(*_):
        try:
            kill_tree(player.pid)
        except Exception:
            pass
        pid = STATUS["export"].get("pid")
        if pid:
            try:
                os.kill(pid, signal.SIGTERM)
            except Exception:
                pass
        os._exit(0)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    url = f"http://127.0.0.1:{port}/"
    print(json.dumps({"url": url, "project": proj, "playerPort": pport, "pid": os.getpid()}), flush=True)
    if not a.no_open:
        __import__("webbrowser").open(url)
    try:
        srv.serve_forever()
    finally:
        stop()


if __name__ == "__main__":
    main()
