#!/usr/bin/env python3
"""Event recap from a cut list. event_cut.py <project>/cut.json  ->  assets/video/main.mp4 + index.html (titles, music, sounds stay editable in the timeline)
cut.json: {"scan":"<work>/scan.json", "size":[1920,1080], "lut":"file.cube", "drone_lut":"file.cube"|null, "bgm":"assets/audio/bgm.wav", "bgm_vol":0.8, "tone":"xanh",
 "grade":"ffmpeg filters after the LUT, camera only, e.g. colorbalance=gm=-.04,eq=saturation=1.12",
 "shots":[{"i":12,"t":3.4,"d":1.5,"speed":0.5,"x":0.5,"live":0.3}],   i = number in scan.json; t = second in the source, or "w":0|1|2 = centre it on that thumbnail of the sheet (what you SAW); d = seconds on screen; x = crop centre for 9:16; live = keep its own sound at this volume
 "titles":[{"at":0.6,"end":3.4,"preset":"nang-len","small":"","key":"","sub":"","size":130,"left":110,"top":700}], "sfx":[[time,"impact-bass-1",0.5]], "fade_out":1.0}
Originals are only read."""
import json, os, re, shutil, subprocess as sp, sys, concurrent.futures as cf, html as H
HERE = os.path.dirname(os.path.abspath(__file__)); ENG = os.path.dirname(HERE); sys.path[:0] = [ENG + "/text", ENG + "/depth"]
import lockup as LK
from film import LIB, PEAK, LEN, VOL
cp = os.path.abspath(sys.argv[1]); P = os.path.dirname(cp); C = json.load(open(cp)); W, HH = C.get("size", [1920, 1080]); FPS = 25
scan = C["scan"] if os.path.isabs(C["scan"]) else os.path.join(P, C["scan"]); SC = {r["i"]: r for r in json.load(open(scan))}
for d in ("assets/video/s", "assets/audio", "compositions"): os.makedirs(f"{P}/{d}", exist_ok=True)
for d in ("fonts", "sfx"): shutil.copytree(f"{ENG}/assets/{d}", f"{P}/assets/{d}", dirs_exist_ok=True)
t = 0; S = []; err = []
for k, s in enumerate(C["shots"]):
    a = round(t*FPS); t += s["d"]; n = round(t*FPS) - a; r = SC[s["i"]]; sp_ = s.get("speed", 1)
    if "t" not in s:
        T = [min(r["dur"]-.1, b[0]+.8) for b in sorted(r["best"])][:3]; T += [r["dur"]*.5]*(3-len(T)); s["t"] = round(max(0, min(T[s.get("w", 1)] - s["d"]*sp_/2, r["dur"] - s["d"]*sp_ - .02)), 2)
    if r.get("bad") or s["t"] + s["d"]*sp_ > r["dur"] + .02: err.append(f"cảnh {k+1} (clip {s['i']}): cần tới giây {s['t'] + s['d']*sp_:.2f}, clip dài {r.get('dur')}")
    if sp_ < 1 and r.get("fps", 25)*sp_ < 23.9: err.append(f"cảnh {k+1}: {r['fps']} hình/giây không đủ để chậm {sp_}")
    S.append((k, s, r, a, n))
if err: sys.exit("\n".join(err))
D = round(t*FPS)/FPS
def cut(a):
    k, s, r, st, n = a; o = f"{P}/assets/video/s/{k:03d}.mp4"; key = json.dumps([s, r["file"], n, W, HH, C.get("lut"), C.get("drone_lut"), C.get("grade"), 3]); m = o + ".key"
    if os.path.exists(o) and os.path.exists(m) and open(m).read() == key: return None
    lut = C.get("drone_lut") if re.search(r"dji|fly|drone", r["file"], re.I) else C.get("lut")
    v = f"setpts=(PTS-STARTPTS)/{s.get('speed', 1)},fps={FPS},scale={W}:{HH}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{HH}:(iw-ow)*{s.get('x', .5)}:(ih-oh)/2" + (f",format=rgb48le,lut3d='{lut}'" if lut else "") + (f",{g}" if (g := s.get("grade", "" if re.search(r"dji|fly|drone", r["file"], re.I) else C.get("grade", ""))) else "") + ",scale=out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p"
    q = sp.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["t"]), "-t", str(s["d"]*s.get("speed", 1) + .4), "-hwaccel", "auto", "-i", r["file"], "-an", "-vf", v, "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-g", "25", "-bf", "0", "-video_track_timescale", "12800", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", o], capture_output=True, text=True)
    if q.returncode: return f"cảnh {k+1}: {q.stderr[-300:]}"
    got = int(sp.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", o], capture_output=True, text=True).stdout.strip().strip(",") or 0)
    if got != n: return f"cảnh {k+1}: {got}/{n} khung"
    open(m, "w").write(key)
with cf.ThreadPoolExecutor(3) as ex: bad = [e for e in ex.map(cut, S) if e]
if bad: sys.exit("\n".join(bad))
open(f"{P}/assets/video/l.txt", "w").write("".join(f"file 's/{k:03d}.mp4'\n" for k, *_ in S))
sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{P}/assets/video/l.txt", "-c", "copy", "-movflags", "+faststart", f"{P}/assets/video/main.mp4"], check=True)
got = int(sp.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f"{P}/assets/video/main.mp4"], capture_output=True, text=True).stdout.strip().strip(","))
if got != round(D*FPS): sys.exit(f"main.mp4 có {got} khung, cần {round(D*FPS)}")
esc = lambda x: H.escape(str(x), quote=True); v = []; cues = [tuple(x) for x in C.get("sfx", [])]
for j, q in enumerate(C.get("titles", [])):
    i = f"title{j+1}"; d = round(q["end"] - q["at"], 3); opt = {k: q[k] for k in ("size", "font", "align", "num", "icon", "small_size", "sub_size", "key_at") if k in q}
    if opt.get("align") == "center": opt["align"] = "c"
    opt["size"] = LK.fit(q["key"], q.get("size", 130), W*.86, q.get("font", "heavy"), q.get("num", ""))
    pos = f"left:{q.get('left', 110)}px;top:{q.get('top', HH*.62):.0f}px" if q.get("align") != "center" else f"left:0;width:{W}px;top:{q.get('top', HH*.36):.0f}px;display:flex;justify-content:center"
    open(f"{P}/compositions/{i}.html", "w").write(f'<template>\n<style>{LK.FONTS}{LK.css(q.get("tone", C.get("tone", "xanh")))}#root{{position:absolute;inset:0}}</style>\n<div id="root" data-composition-id="{i}" data-width="{W}" data-height="{HH}"><div style="position:absolute;{pos}">{LK.html(i + "x", q["preset"], q.get("small", ""), q["key"], q.get("sub", ""), **opt)}</div></div>\n<script>(function(){{\n{LIB.replace("__D__", str(d))}\n{LK.JS}\nLOCKUP(tl,document.getElementById("{i}x"),0,D);\nwindow.__timelines=window.__timelines||{{}};window.__timelines["{i}"]=tl;}})();</script>\n</template>\n')
    v.append(f'<div id="{i}" data-label="{esc(q["key"])}" data-tn-layer="text" data-composition-id="{i}" data-composition-src="compositions/{i}.html" data-start="{q["at"]}" data-duration="{d}" data-track-index="{20 + j % 2}" data-track-kind="graphics" data-width="{W}" data-height="{HH}" data-layout-allow-overflow style="z-index:20"></div>')
if C.get("bgm"): v.append(f'<audio id="bgm" data-label="Nhạc nền" data-tn-layer="music" class="clip" src="{C["bgm"]}" data-start="0" data-duration="{D}" data-track-index="302" data-volume="{C.get("bgm_vol", .8)}"></audio>')
for k, s, r, st, n in S:
    if s.get("live"):
        o = f"assets/audio/live{k:03d}.wav"; dd = n/FPS; sp.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["t"]), "-t", str(dd), "-i", r["file"], "-vn", "-af", f"afade=t=in:d=0.12,afade=t=out:st={max(0, dd-.2):.2f}:d=0.2", "-ar", "48000", f"{P}/{o}"], check=True)
        v.append(f'<audio id="live{k}" data-label="Tiếng hiện trường" data-tn-layer="voice" class="clip" src="{o}" data-start="{st/FPS}" data-duration="{dd}" data-track-index="{303 + k % 2}" data-volume="{s["live"]}"></audio>')
lanes = []
for j, (a, n, vol, ln) in enumerate(sorted((max(0, round(c[0] + .04 - PEAK[c[1]], 3)), c[1], c[2] if len(c) > 2 else VOL[c[1]], LEN[c[1]]) for c in cues)):
    ln = min(ln, D - a); k = next((k for k, e in enumerate(lanes) if e <= a), None)
    if k is None: lanes.append(0); k = len(lanes) - 1
    lanes[k] = a + ln; v.append(f'<audio id="sfx{j+1:02d}" data-label="{n}" data-tn-layer="sfx" class="clip" src="assets/sfx/{n}.mp3" data-start="{a}" data-duration="{round(ln, 3)}" data-track-index="{306 + k}" data-volume="{vol}"></audio>')
# the dark foot is there only while a title is: it would grey out white dresses and walls
shade = "".join(f"tl.to('#shade',{{opacity:1,duration:.4,ease:'none'}},{max(0, q['at'] - .1)});tl.to('#shade',{{opacity:0,duration:.4,ease:'none'}},{q['end'] - .3});" for q in C.get("titles", []))
fo = C.get("fade_out", 1.0); nl = "\n"
open(f"{P}/index.html", "w").write(f"""<!doctype html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width={W}, height={HH}"><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{W}px;height:{HH}px;overflow:hidden;background:#000}}#root{{position:relative;width:{W}px;height:{HH}px;overflow:hidden}}#root>video,#root>div{{position:absolute;left:0;top:0;width:{W}px;height:{HH}px}}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{D}" data-width="{W}" data-height="{HH}">
<video id="main1" data-label="Hình" data-tn-layer="video" class="clip" src="assets/video/main.mp4" data-start="0" data-duration="{D}" data-media-start="0" data-track-index="0" style="z-index:1" muted playsinline></video>
<div style="z-index:2;background:linear-gradient(0deg,rgba(0,0,0,.5),rgba(0,0,0,0) 38%);pointer-events:none;opacity:0" id="shade"></div>
{nl.join(v)}
<div id="black" data-layout-ignore style="z-index:90;background:#000"></div>
</div><script>const tl=gsap.timeline({{paused:true}});tl.fromTo('#black',{{opacity:1}},{{opacity:0,duration:.6,ease:'none'}},0);tl.to('#black',{{opacity:1,duration:{fo},ease:'none'}},{D - fo});{shade}window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;</script></body></html>""")
os.path.exists(f"{P}/hyperframes.json") or open(f"{P}/hyperframes.json", "w").write("{}")
ds = sorted(s["d"] for s in C["shots"]); print(f"{len(S)} cảnh, {D} giây, cảnh dài {ds[len(ds)//4]}/{ds[len(ds)//2]}/{ds[len(ds)*3//4]} (nhịp sự kiện 1.3/1.7/2.3), {len(C.get('titles', []))} tựa")
