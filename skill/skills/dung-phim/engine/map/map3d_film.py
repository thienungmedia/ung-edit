"""Real-estate film with NO footage: tilted satellite flight + exact outline + routes + pins + price cards + closing question.
Every element is its own root clip, so timeline can move, trim and mute it. Usage: see styles/bds/khong-can-quay.md"""
import html as H, json, os, re, shutil, sys, urllib.request, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ENG = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ENG, "text"), os.path.join(ENG, "depth")]
import lockup as LK
from film import LIB, PEAK, LEN, VOL
LIVE = open(os.path.join(HERE, "map3d_live.js")).read()
ICON = {"road": '<path d="M9 21 L12 3 M23 21 L20 3 M16 4v3 M16 11v3 M16 18v3"/>', "tree": '<path d="M16 22v-6 M16 3a7 7 0 0 1 4 13h-8a7 7 0 0 1 4-13z"/>', "school": '<path d="M4 10l12-5 12 5-12 5z M9 13v5c4 3 10 3 14 0v-5"/>',
        "shop": '<path d="M5 5h4l3 11h11l3-8H10"/><circle cx="14" cy="20" r="1.6"/><circle cx="22" cy="20" r="1.6"/>', "home": '<path d="M5 12L16 4l11 8 M8 11v10h16V11"/>', "star": '<path d="M16 3l4 7 8 1-6 5 2 8-8-4-8 4 2-8-6-5 8-1z"/>'}
CSS = LK.FONTS + """
#root{position:absolute;inset:0;font-family:'BVP',sans-serif;color:#fff;-webkit-font-smoothing:antialiased}#root *{box-sizing:border-box}canvas{position:absolute;left:0;top:0}.h{opacity:0}
.pin{position:absolute;left:0;top:0;width:0;height:0}.card{position:relative;white-space:nowrap;text-align:center;padding:12px 26px 14px;border-radius:12px;background:linear-gradient(165deg,#0B2E7E,#1A5CF2);border:2px solid rgba(160,200,255,.75);box-shadow:0 18px 40px rgba(0,8,30,.55)}
.k{display:block;font-weight:600;font-size:28px;line-height:1.35;opacity:.92}.n{display:block;font-weight:800;font-size:40px;line-height:1.28}.dist{position:absolute;right:-2px;top:-58px;padding:5px 16px 7px;border-radius:10px;font-weight:800;font-size:30px;line-height:1.3;background:#1A5CF2;border:2px solid rgba(160,200,255,.75)}
.drop{position:absolute;left:-36px;top:-104px;width:72px;height:96px}.zl{position:absolute;white-space:nowrap;text-align:center;transform:translate(-50%,-50%) rotate(var(--r,0deg));text-shadow:0 4px 14px rgba(0,20,30,.8)}
.price{position:absolute;left:80px;width:920px;padding:22px 34px 26px;border-radius:14px;background:linear-gradient(100deg,rgba(8,30,92,.94),rgba(26,92,242,.92));border:2px solid rgba(160,200,255,.6);box-shadow:0 22px 50px rgba(0,8,30,.5)}
.price i{position:absolute;left:0;top:18px;bottom:18px;width:7px;background:#fff;border-radius:4px}.price .v{font-weight:800;font-size:58px;line-height:1.25;letter-spacing:-.02em}.price .no{position:absolute;right:34px;top:26px;text-align:right;font-weight:600;font-size:28px;line-height:1.35;max-width:380px}
"""
def km(m): return f"{round(m/10)*10:.0f} m" if m < 1000 else f"{m/1000:.1f} km".replace(".", ",")
def clouds(out, n=640, seed=5):
    """Soft cloud sprite (white + alpha) from layered noise. Generated once per project."""
    import numpy as np, subprocess
    if os.path.exists(out): return
    r = np.random.default_rng(seed); a = np.zeros((n, n)); amp = 1.0; tot = 0
    for o in (4, 8, 16, 32, 64, 128):
        g = r.random((o + 1, o + 1)); t = np.linspace(0, o, n, endpoint=False); i = t.astype(int); u = t - i; u = u*u*(3 - 2*u)
        top = g[np.ix_(i, i)]*(1-u) + g[np.ix_(i, i+1)]*u; bot = g[np.ix_(i+1, i)]*(1-u) + g[np.ix_(i+1, i+1)]*u; a += amp*(top*(1-u[:, None]) + bot*u[:, None]); tot += amp; amp *= .56
    y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]; m = np.clip(1 - np.sqrt((x/.95)**2 + (y/.72)**2), 0, 1)**.8; al = np.clip((a/tot + m*.62 - .72)*3.0, 0, 1)**1.3*.95
    sh = 205 + 50*np.clip(a/tot*1.5 - y*.12, 0, 1); im = np.dstack([sh, sh + 1, np.minimum(255, sh + 5), al*255]).clip(0, 255).astype(np.uint8); os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{n}x{n}", "-i", "-", "-frames:v", "1", out], input=im.tobytes(), check=True)
def road(a, b, profile="driving"):
    """Real road between two [lng,lat] points (OSRM): path, metres. Travel time is NOT returned on purpose: it ignores traffic."""
    u = f"https://router.project-osrm.org/route/v1/{profile}/{a[0]},{a[1]};{b[0]},{b[1]}?overview=full&geometries=geojson"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "map-outline/1.0"}), timeout=30))["routes"][0]
    return r["geometry"]["coordinates"], r["distance"]
def thin(ring, n=160): k = max(1, len(ring)//n); return ring[::k]

class MapFilm:
    def __init__(self, proj, dur, tone="xanh", voice=None, bgm=None, bgm_vol=.16, model=None, credit="Ảnh vệ tinh © Esri · Dữ liệu © OpenStreetMap contributors"):
        """model: None (no tower) | "ban-ve" (from the user's drawings/renders) | "tu-dung" (made up by us): the on-screen note follows."""
        if model: credit = {"ban-ve": "Mô hình 3D dựng theo bản vẽ, mang tính minh họa", "tu-dung": "Mô hình 3D minh họa, không phải thiết kế thật"}[model] + " · " + credit
        self.p, self.dur, self.tone, self.voice, self.bgm, self.bgm_vol, self.credit = proj, dur, tone, voice, bgm, bgm_vol, credit
        self.b, self.cues, self.n = [], [], 0; shutil.rmtree(f"{proj}/compositions", ignore_errors=True); os.makedirs(f"{proj}/compositions")
        for d in ("fonts", "sfx"): shutil.copytree(f"{ENG}/assets/{d}", f"{proj}/assets/{d}", dirs_exist_ok=True)
    def sfx(self, t, n, v=None): self.cues.append((t, n, v))
    def block(self, kind, label, s, e, body, js, track, extra=""):
        self.n += 1; i = f"{kind}{self.n}"; d = round(e - s, 3)
        doc = f'<template>\n<style>{CSS}{extra}</style>\n<div id="root" data-composition-id="{i}" data-width="1080" data-height="1920">{body}</div>\n<script>(function(){{\n{LIB}\n{js}\nwindow.__timelines=window.__timelines||{{}};window.__timelines["{i}"]=tl;}})();</script>\n</template>\n'
        open(f"{self.p}/compositions/{i}.html", "w").write(doc.replace("__ID__", i).replace("__D__", str(d))); self.b.append((i, label, round(s, 3), d, track, kind)); return i
    def _live(self, kind, cfg): return f'{LIVE}\nLIVE(tl,$("#root"),"__ID__",D,"{kind}",{json.dumps(cfg, ensure_ascii=False)});'
    # ---- on the ground
    def zone(self, s, e, ring, name="", kicker="", color="#2BE4DC", style="lop", label_at=None, rotate=0, size=64, layers=5):
        lab = f'<div class="pin" data-pin><div class="zl h" id="l" style="--r:{rotate}deg"><span class="k" style="letter-spacing:.3em;color:{color};font-size:{size*.45:.0f}px">{kicker}</span><span class="n" style="font-size:{size}px">{name}</span></div></div>' if name else ""
        js = self._live("zone", dict(ring=thin(ring), color=color, style=style, label_at=label_at, layers=layers)) + ("tl.fromTo('#l',{opacity:0,filter:'blur(8px)'},{opacity:1,filter:'blur(0px)',duration:.4,ease:'power2.out'},.75);tl.to('#l',{opacity:0,duration:.25,ease:'none'},D-.45);" if name else "")
        self.sfx(s, "whoosh-low", .28); self.sfx(s + (.45 if style == "lop" else 1.05), "impact-bass-1" if style != "lop" else "sparkle", .3)
        return self.block("zone", f"Khoanh {name or 'ranh'}", s, e, f'<canvas width="1080" height="1920"></canvas>{lab}', js, 10)
    def route(self, s, e, path, color="#FFC24A", draw=1.2, label="Đường đi"):
        self.sfx(s, "whoosh", .2); return self.block("route", label, s, e, '<canvas width="1080" height="1920"></canvas>', self._live("route", dict(path=thin(path, 260), color=color, draw=draw)), 12)
    def pin(self, s, e, at, name, kicker="", dist="", icon="star", side="up", dx=0, color="#8CC4FF"):
        """side: up/down = card above or below the marker. dx shifts the card (px) to clear neighbours."""
        y = "bottom:118px" if side == "up" else "top:44px"
        body = (f'<canvas width="1080" height="1920"></canvas><div class="pin" data-pin><div id="d" class="drop h"><svg width="72" height="96" viewBox="0 0 72 96"><path d="M36 94C18 66 4 52 4 34a32 32 0 0 1 64 0c0 18-14 32-32 60z" fill="#1A5CF2" stroke="#fff" stroke-width="4"/>'
                f'<g transform="translate(14 20) scale(1.36)" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{ICON.get(icon, ICON["star"])}</g></svg></div>'
                f'<div data-card data-dx="{dx}" style="position:absolute;left:{dx}px;{y};transform:translateX(-50%)"><div id="c" class="card h">{f"<span class=k>{kicker}</span>" if kicker else ""}<span class="n">{name}</span>{f"<span id=m class=dist>{dist}</span>" if dist else ""}</div></div></div>')
        js = self._live("pin", dict(at=at, color=color)) + "tl.fromTo('#d',{y:-90,opacity:0},{y:0,opacity:1,duration:.38,ease:'bounce.out'},0);tl.fromTo('#c',{scaleX:.2,opacity:0},{scaleX:1,opacity:1,duration:.4,ease:'expo.out'},.18);" + ("tl.fromTo('#m',{y:20,opacity:0},{y:0,opacity:1,duration:.3,ease:'expo.out'},.42);" if dist else "") + "tl.to(['#d','#c'],{opacity:0,duration:.25,ease:'none'},D-.35);"
        self.sfx(s + .2, "pop", .35); return self.block("pin", name, s, e, body, js, 14)
    # ---- on the screen
    def title(self, s, e, preset, small="", key="", sub="", top=210, size=112, **k):
        self.sfx(s + .15, "whoosh", .26); size = LK.fit(key, size, 940, k.get("font", "heavy"), k.get("num", "")); u = f"t{self.n}"
        return self.block("title", key, s, e, f'<div style="position:absolute;left:80px;top:{top}px">{LK.html(u, preset, small, key, sub, size=size, **k)}</div>', f'{LK.JS}\nLOCKUP(tl,document.getElementById("{u}"),0,D);', 20, LK.css(self.tone))
    def price(self, s, e, rows, top=640, gap=22):
        """rows: [(film time, small line, value, note)]: cards stack up as they are spoken."""
        body = js = ""; y = top
        for i, (t, k, v, note) in enumerate(rows):
            body += f'<div id="p{i}" class="price h" style="top:{y}px"><i></i><span class="k">{k}</span><span class="v">{v}</span><span class="no">{note}</span></div>'; y += 158 + gap
            js += f"IN('#p{i}',{t-s:.3f},{{x:{-160 if i%2 else 160},d:.5}});OUT('#p{i}',{{x:{160 if i%2 else -160},lead:{.04*i:.2f}}});"; self.sfx(t, "pop-low", .35)
        return self.block("price", "Bảng thông tin", s, e, body, js, 18)
    def shade(self, s, e, a=.55):
        return self.block("shade", "Làm tối nền", s, e, f'<div id="q" class="h" style="position:absolute;inset:0;background:rgba(3,8,22,{a})"></div>', "tl.to('#q',{opacity:1,duration:.4,ease:'none'},0);tl.to('#q',{opacity:0,duration:.35,ease:'none'},D-.35);", 16)
    def plane(self, s, e, text):
        """Opening: a plane carrying the project name crosses the map, clouds part."""
        clouds(f"{self.p}/assets/map/may.png")
        cl = "".join(f'<img class="cl" data-dx="{dx}" src="assets/map/may.png" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;{fl}">' for x, y, w, dx, fl in
                     [(-330, 60, 900, -900, ""), (520, 420, 860, 900, "rotate:180deg"), (-420, 900, 960, -950, "scale:1 -1"), (430, 1330, 980, 950, ""), (-260, 1560, 820, -800, "rotate:180deg")])
        svg = ('<svg width="620" height="700" viewBox="-310 -350 620 700"><defs><linearGradient id="__ID__f" x1="0" x2="1"><stop offset="0" stop-color="#C5CEDC"/><stop offset=".45" stop-color="#fff"/><stop offset="1" stop-color="#AEB9CA"/></linearGradient><linearGradient id="__ID__w" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7FAFF"/><stop offset="1" stop-color="#A9B5C8"/></linearGradient></defs>'
               '<path d="M-26 -70L-296 96L-296 128L-26 62ZM26 -70L296 96L296 128L26 62Z" fill="url(#__ID__w)"/><path d="M-18 246L-112 304L-112 324L-14 298ZM18 246L112 304L112 324L14 298Z" fill="url(#__ID__w)"/>'
               '<rect x="-150" y="-26" width="34" height="78" rx="16" fill="url(#__ID__f)"/><rect x="116" y="-26" width="34" height="78" rx="16" fill="url(#__ID__f)"/><path d="M0 -340C28 -326 38 -286 38 -236L36 190C32 260 12 326 0 340C-12 326 -32 260 -36 190L-38 -236C-38 -286 -28 -326 0 -340Z" fill="url(#__ID__f)"/><path d="M-22 -292C-10 -304 10 -304 22 -292L17 -278H-17Z" fill="#17233B"/>'
               f'<text transform="rotate(-90)" x="0" y="15" text-anchor="middle" font-family="BVP" font-weight="800" font-size="{min(46, 640/max(8,len(text))):.0f}" fill="#0B2358">{H.escape(text)}</text></svg>')
        body = f'{cl}<div id="pl" style="position:absolute;left:230px;top:610px;filter:drop-shadow(-60px 90px 26px rgba(0,0,0,.45))">{svg}</div>'
        js = "document.querySelectorAll('.cl').forEach((c,i)=>{tl.fromTo(c,{x:0,scale:1,opacity:.95},{x:+c.dataset.dx,scale:1.7,opacity:0,duration:D*.8,ease:'power2.in'},i*.05);});tl.fromTo('#pl',{x:-760,y:1150,rotation:33,scale:.72},{x:820,y:-1500,rotation:33,scale:1.12,duration:D,ease:'sine.inOut'},0);"
        self.sfx(s + (e-s)*.45, "whoosh-low", .4); return self.block("plane", "Máy bay mở đầu", s, e, body, js, 15)
    def write(self):
        esc = lambda x: H.escape(str(x), quote=True); L = {}; v = []
        for i, lab, s, d, tr, kind in sorted(self.b, key=lambda b: b[2]):
            u = L.setdefault(tr, []); k = next((k for k, e in enumerate(u) if e <= s + 1e-6), len(u))
            if k == len(u): u.append(0)
            u[k] = s + d; z = tr * 10 + k
            v.append(f'<div id="{i}" data-label="{esc(lab)}" data-tn-layer="{"text" if kind == "title" else "ui"}" data-composition-id="{i}" data-composition-src="compositions/{i}.html" data-start="{s}" data-duration="{d}" data-track-index="{z}" data-track-kind="graphics" data-width="1080" data-height="1920" data-layout-allow-overflow data-layout-allow-overlap style="z-index:{z}"></div>')
        if self.voice: v.append(f'<audio id="voice1" data-label="Giọng đọc" data-tn-layer="voice" class="clip" src="{self.voice}" data-start="0" data-duration="{self.dur}" data-track-index="301" data-volume="1"></audio>')
        if self.bgm: v.append(f'<audio id="bgm" data-label="Nhạc nền" data-tn-layer="music" class="clip" src="{self.bgm}" data-start="0" data-duration="{self.dur}" data-track-index="302" data-volume="{self.bgm_vol}"></audio>')
        lib = f"{self.p}/assets/sfx/sfx.json"
        for n, (pk, ln) in (json.load(open(lib)) if os.path.exists(lib) else {}).items(): PEAK.setdefault(n, pk); LEN.setdefault(n, ln); VOL.setdefault(n, .3)
        lanes = []
        for j, (s, n, vol, ln) in enumerate(sorted((max(0, round(t + .04 - PEAK[n], 3)), n, vol or VOL[n], LEN[n]) for t, n, vol in self.cues)):
            ln = min(ln, self.dur - s)
            if ln <= .05: continue
            k = next((k for k, e in enumerate(lanes) if e <= s), None)
            if k is None: lanes.append(0); k = len(lanes) - 1
            lanes[k] = s + ln; v.append(f'<audio id="sfx{j+1:02d}" data-label="{n}" data-tn-layer="sfx" class="clip" src="assets/sfx/{n}.mp3" data-start="{s}" data-duration="{round(ln,3)}" data-track-index="{303+k}" data-volume="{vol}"></audio>')
        nl = "\n"
        open(f"{self.p}/index.html", "w").write(f"""<!doctype html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920"><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><script src="assets/map/track.js"></script>
<style>{LK.FONTS}*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:1080px;height:1920px;overflow:hidden;background:#05070d}}#root{{position:relative;width:1080px;height:1920px;overflow:hidden}}#root>video,#root>div{{position:absolute;left:0;top:0;width:1080px;height:1920px}}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{self.dur}" data-width="1080" data-height="1920">
<video id="fly" data-label="Bản đồ bay" data-tn-layer="video" class="clip" src="assets/map/fly.mp4" data-start="0" data-duration="{self.dur}" data-media-start="0" data-track-index="0" style="z-index:1" muted playsinline></video>
<div style="z-index:2;background:linear-gradient(180deg,rgba(2,6,18,.82),rgba(2,6,18,0) 34%,rgba(2,6,18,0) 72%,rgba(2,6,18,.6));pointer-events:none"></div>
{nl.join(v)}
<div data-layout-ignore style="z-index:899;top:1740px;height:180px;background:linear-gradient(180deg,rgba(2,6,18,0),rgba(2,6,18,.75))"></div>
<div data-layout-ignore style="z-index:900;top:1846px;height:40px;text-align:center;font:600 20px 'BVP';color:rgba(255,255,255,.8);text-shadow:0 1px 4px #000">{esc(self.credit)}</div>
</div><script>window.__timelines=window.__timelines||{{}};window.__timelines["main"]=gsap.timeline({{paused:true}});</script></body></html>""")
        print(f"{len(self.b)} khối, {len(self.cues)} tiếng động")
