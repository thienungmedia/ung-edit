#!/usr/bin/env python3
"""OPTIONAL extra clip for posting: the project's own timeline being built by "Claude" cursors, next to raw and finished picture.
Usage: timeline_video.py <project> <finished.mp4> <out.mp4> [--comment "…"] [--who "người xem"] [--name project_name] [--no-render]
Every block, time and colour comes from the project's index.html. Same motion as "Xem Claude dựng" in the timeline editor (timeline/ui/replay.js)."""
import argparse, array, glob, html, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TL = os.path.dirname(ENGINE) + "/timeline"
sys.path.insert(0, TL + "/scripts")
import timeline_server as TS  # noqa: E402

NAMES = {"text3d": ("CHỮ 3D", "3d"), "text": ("CHỮ", "chữ"), "text-front": ("CHỮ", "chữ"), "ui": ("UI", "ui"), "photo": ("ẢNH", "ảnh"), "photo-front": ("ẢNH", "ảnh"),
         "fx": ("FX", "fx"), "fx-front": ("FX", "fx"), "matte": ("NGƯỜI", "người"), "video": ("VIDEO", "video"), "voice": ("GIỌNG", "giọng"), "music": ("NHẠC", "nhạc"), "sfx": ("SFX", "sfx")}


def layer(c):
    if c.get("layer") in NAMES: return c["layer"]
    n = (c["id"] + str(c.get("src"))).lower()
    return {"video": "video", "image": "photo", "graphic": "text"}.get(c["kind"]) or ("sfx" if "sfx" in n else "music" if any(k in n for k in ("bgm", "music", "nhac")) else "voice")


def bars(f, start, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", f, "-vn", "-ac", "1", "-ar", "4000", "-f", "s16le", "-"], capture_output=True).stdout
    a = array.array("h"); a.frombytes(raw[:len(raw) // 2 * 2]); n = 100   # one bar per 25 ms
    v = [max((abs(x) for x in a[i:i + n]), default=0) for i in range(0, len(a), n)]; top = max(v, default=1) or 1
    return [round((x / top) ** .7, 2) for x in v]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("finished"); ap.add_argument("out")
    ap.add_argument("--comment", default="AI thì biết gì mà edit video?"); ap.add_argument("--who", default="người xem"); ap.add_argument("--name"); ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args(); P = os.path.abspath(a.project); W = P.rstrip("/") + "_timeline_video"
    if os.path.exists(a.out) and not a.no_render: sys.exit(f"{a.out} exists: pick a new name")
    D = TS.read_project(P); dur = round(float(D["duration"]), 3); clips = D["clips"]; cam = D.get("camera") or []
    os.makedirs(W + "/assets/fonts", exist_ok=True)
    shutil.copy(P + "/hyperframes.json", W)
    for f in glob.glob(ENGINE + "/assets/fonts/BeVietnamPro-*.ttf"): shutil.copy(f, W + "/assets/fonts")
    enc = ["-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-g", "12", "-pix_fmt", "yuv420p"]
    jobs = [(["ffmpeg", "-v", "error", "-y", "-i", a.finished, "-vf", "scale=720:1280:flags=lanczos", *enc, "-an", W + "/assets/after.mp4"]),
            (["ffmpeg", "-v", "error", "-y", "-i", a.finished, "-vn", "-c:a", "pcm_s16le", "-ar", "48000", W + "/assets/mix.wav"])]
    srcs = {}
    for c in clips:
        if c["kind"] == "video" and layer(c) == "video" and c["src"] not in srcs:
            srcs[c["src"]] = f"raw{len(srcs)}.mp4"
            jobs.append((["ffmpeg", "-v", "error", "-y", "-i", os.path.join(P, c["src"]), "-vf", "scale=360:640:force_original_aspect_ratio=increase,crop=360:640,hue=s=0", *enc, "-an", W + "/assets/" + srcs[c["src"]]]))
    with ThreadPoolExecutor(3) as ex:
        if any(ex.map(subprocess.call, jobs)): sys.exit("ffmpeg failed (the finished file needs picture and sound)")

    # rows: picture tracks top-down as drawn, camera, then sound
    vis = [c for c in clips if c["kind"] != "audio"]; aud = [c for c in clips if c["kind"] == "audio"]
    base = lambda c: layer(c).replace("-front", "")
    rows = []
    for L in ("text3d", "text", "ui", "photo", "fx", "matte", "video"):
        r, seen = [], set()
        for c in sorted((c for c in vis if base(c) == L), key=lambda c: c["start"]):
            g = (c.get("group") or c["id"], c["start"])   # front + back half of one effect = one block here
            if g in seen: continue
            seen.add(g); r.append(dict(c, layer=L))
        for x, y in zip(r, r[1:]): x["duration"] = max(.12, min(x["duration"], y["start"] - x["start"]))   # overlaps are shown side by side
        rows.append(r)
    if cam: rows.append("cam")
    rows.append([{"id": "mix_row", "kind": "audio", "layer": "voice", "label": "", "start": 0, "duration": dur, "src": W + "/assets/mix.wav", "mediaStart": 0}])
    rows = [r for r in rows if r]
    top, H = 1354, 1764 - 1354 - 36; rh = min(46, H / len(rows))
    pps = 880 / min(dur, 12); J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    E = lambda s: html.escape(str(s), quote=True); R = []; rowdata = []
    for i, r in enumerate(rows):
        y = round(i * rh, 1); L = "cam" if r == "cam" else layer(r[0]); inner = ""
        if r == "cam":
            inner = "".join(f'<i class="kf" data-t="{k["t"]}" style="left:{k["t"]*pps:.1f}px"></i>' for k in cam)
        else:
            r.sort(key=lambda c: c["start"]); item = []
            for c in r:
                w = c["duration"] * pps; body = ""
                if c["kind"] == "audio":
                    b = bars(os.path.join(P, c["src"]), c.get("mediaStart") or 0, c["duration"]); n = max(1, round(.025 * 0 + 5 / pps / .025)); b = [max(b[k:k + n]) for k in range(0, len(b), n)]
                    st = w / max(1, len(b)); h = rh - 6
                    body = f'<svg width="{w:.1f}" height="{h:.1f}"><path d="' + "".join(f"M{k*st+1:.1f} {h/2-max(1,v*h*.46):.1f}V{h/2+max(1,v*h*.46):.1f}" for k, v in enumerate(b)) + '"/></svg>'
                elif w > 40: body = f'<b>{E(c["label"].replace(" (trước)", "").replace(" (sau)", ""))}</b>'
                inner += f'<div class="ck {"au" if c["kind"]=="audio" else ""} L-{layer(c)}" data-id="{E(c["id"])}" style="left:{c["start"]*pps:.1f}px;width:{max(2,w-2):.1f}px">{body}</div>'
                item.append({"id": c["id"], "start": c["start"], "duration": c["duration"], "layer": layer(c)})
            rowdata.append({"y": y, "list": item, "name": "tiếng" if L == "voice" else NAMES[L][1], "layer": L})
        R.append(f'<div class="rw" style="top:{y}px;height:{rh:.1f}px"><span class="rh">{"CAMERA" if L=="cam" else "TIẾNG" if L=="voice" else NAMES[L][0]}</span><div class="ln"><div class="sc">{inner}</div></div></div>')
    seen, log = set(), []
    for c in sorted(vis, key=lambda c: c["start"]):
        if layer(c) in ("video", "matte"): continue
        g = (c.get("group") or c["id"], c["start"])
        if g in seen: continue
        seen.add(g); log.append((c["start"], layer(c), NAMES[layer(c)][1], c["label"].replace(" (trước)", "").replace(" (sau)", "")))
    for i, k in enumerate(cam): log.append((k["t"], "cam", "cam", "Camera mở đầu" if not i else "Camera tiến vào" if k["z"] > cam[i-1]["z"] + 15 else "Camera lùi ra" if k["z"] < cam[i-1]["z"] - 15 else "Camera đổi góc"))
    log.sort(key=lambda x: x[0])
    tc = lambda t: f"{int(t//60)}:{int(t%60):02d}"
    logh = "".join(f'<div class="li" data-t="{t}"><time>{tc(t)}</time><span class="chip L-{L}">{n}</span><span class="lt">{E(x)}</span></div>' for t, L, n, x in log)
    step = 1 if dur <= 14 else 5
    ticks = "".join(f'<span style="left:{t*pps:.0f}px">{tc(t)}</span>' for t in range(0, int(dur) + 1, step))
    raws = "".join(f'<video id="raw{i}" class="clip raw" src="assets/{srcs[c["src"]]}" data-start="{c["start"]}" data-duration="{c["duration"]}" data-media-start="{c.get("mediaStart") or 0}" data-track-index="1" muted playsinline></video>\n'
                   for i, c in enumerate(sorted((c for c in vis if layer(c) == "video"), key=lambda c: c["start"])))
    name = a.name or os.path.splitext(os.path.basename(a.finished))[0]
    star = '<svg viewBox="0 0 24 24"><path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.800L2 12l7.800-2.200z"/></svg>'
    doc = f'''<!doctype html>
<html lang="vi"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
@font-face{{font-family:BVN;font-weight:600;src:url(assets/fonts/BeVietnamPro-SemiBold.ttf)}}@font-face{{font-family:BVN;font-weight:800;src:url(assets/fonts/BeVietnamPro-ExtraBold.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:1080px;height:1920px;overflow:hidden;background:#050608}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font:600 20px BVN,sans-serif;color:#e6e8ec;
background:radial-gradient(60% 34% at 80% 100%,rgba(74,98,190,.6),transparent 70%),radial-gradient(46% 30% at 6% 4%,rgba(165,182,222,.6),transparent 70%),repeating-linear-gradient(90deg,rgba(255,255,255,.1) 0,rgba(255,255,255,.015) 62px,rgba(0,0,0,.6) 84px,rgba(0,0,0,.6) 90px),#07090c}}
.abs{{position:absolute}}.pan{{position:absolute;background:#101216;border:1px solid #242830;border-radius:14px;overflow:hidden}}.hd{{height:50px;padding:0 18px;display:flex;align-items:center;gap:10px;border-bottom:1px solid #22262d;font-weight:800;font-size:19px;color:#fff;white-space:nowrap}}
.mono{{font:600 18px ui-monospace,Menlo,monospace;color:#8b919c}}.sp{{flex:1}}.co{{color:#ee7e5b}}svg{{display:block}}
#cm{{left:150px;top:150px;width:780px;height:138px;background:rgba(17,19,23,.94);border:2px solid #8d939e;border-radius:26px;padding:15px 24px;display:flex;gap:18px}}
#cm .av{{width:58px;height:58px;border-radius:50%;background:#b8bcc5;flex:none;display:flex;align-items:center;justify-content:center}}#cm .tx{{font-size:30px;color:#fff;line-height:1.3;white-space:nowrap}}#cm .wh{{font-size:20px;color:#aeb3bd}}
#win{{left:28px;top:318px;width:1024px;height:1446px;background:rgba(10,11,14,.97);border:1px solid #2a2f38;border-radius:22px}}
#bar{{left:28px;top:318px;width:1024px;height:62px;padding:0 22px;display:flex;align-items:center;gap:18px;font-size:19px;color:#c6cad2}}#bar svg{{width:26px;height:26px;fill:#ee7e5b}}#bar .br{{font-size:26px;color:#fff;font-weight:800;margin:0 6px 0 -8px}}#bar .br i{{font-style:normal;color:#8b919c;font-weight:600}}
.pill{{background:#2a140d;border:1px solid #6b3524;color:#ff9d7f;border-radius:10px;padding:6px 14px;font-weight:800;font-size:18px}}
#logv{{position:absolute;left:0;right:0;top:51px;bottom:0;overflow:hidden}}#logs{{padding:12px 14px;will-change:transform}}.li{{height:40px;display:flex;align-items:center;gap:11px}}.li time{{font:600 17px ui-monospace,Menlo,monospace;color:#7d8390;width:44px}}.chip{{width:66px;text-align:center;border-radius:6px;font-weight:800;font-size:16px;line-height:26px;color:#0b0d10;background:var(--c);flex:none}}.lt{{font-size:18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.raw,#after{{position:absolute;object-fit:cover;border-radius:12px}}.raw{{left:131px;top:862px;width:216px;height:384px}}#after{{left:517px;top:448px;width:452px;height:803px}}
.tag{{position:absolute;font-size:19px;letter-spacing:.04em;font-weight:800;border-radius:6px;padding:3px 10px}}
.L-text3d{{--c:#6fbaff}}.L-text,.L-text-front{{--c:#f1cf45}}.L-ui{{--c:#45dd7c}}.L-photo,.L-photo-front{{--c:#fff}}.L-fx,.L-fx-front{{--c:#a78bff}}.L-matte{{--c:#e4e6ea}}.L-video{{--c:#f4b19c}}.L-cam{{--c:#5fa8ff}}.L-voice{{--c:#45dd7c}}.L-music{{--c:#8f7bff}}.L-sfx{{--c:#5fb4ff}}
#rul{{left:158px;top:1324px;width:880px;height:28px;overflow:hidden}}#rul span{{position:absolute;font:600 16px ui-monospace,Menlo,monospace;color:#7d8390;border-left:1px solid #4a515d;padding-left:6px}}
#tl{{left:28px;top:{top}px;width:1024px;height:{H+34}px;overflow:hidden}}.rw{{position:absolute;left:0;width:1024px}}.rh{{position:absolute;left:18px;top:50%;transform:translateY(-50%);font-size:16px;color:#c3c8d1}}.ln{{position:absolute;left:130px;right:14px;top:0;bottom:0;overflow:hidden}}.sc{{position:absolute;inset:0;will-change:transform}}
.ck{{position:absolute;top:3px;bottom:3px;border-radius:8px;background:var(--c);overflow:hidden;color:#0d0f12}}.ck b{{position:absolute;left:11px;right:6px;overflow:hidden;text-overflow:ellipsis;line-height:1.35;top:50%;transform:translateY(-50%);font-size:17px;font-weight:800;white-space:nowrap}}.ck.au{{background:color-mix(in srgb,var(--c) 10%,transparent)}}.ck path{{stroke:var(--c);stroke-width:3;fill:none}}
.kf{{position:absolute;top:50%;width:18px;height:18px;margin:-9px;background:#5fa8ff;border-radius:3px;transform:rotate(45deg)}}
#ph{{left:158px;top:1320px;width:3px;height:{H+36}px;background:#fff;box-shadow:0 0 16px rgba(255,255,255,.8)}}#ph::before{{content:"";position:absolute;left:-8px;top:-2px;width:19px;height:15px;background:#fff;clip-path:polygon(0 0,100% 0,100% 55%,50% 100%,0 55%)}}
.cu{{position:absolute;left:0;top:0;will-change:transform}}.cu svg{{width:26px;height:29px;fill:var(--c);stroke:#0a0c0f;stroke-width:1.6}}.cu b{{position:absolute;left:21px;top:22px;background:var(--c);color:#0b0d10;font-size:16px;font-weight:800;border-radius:7px;padding:3px 10px;white-space:nowrap;box-shadow:0 5px 12px rgba(0,0,0,.5)}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080" data-height="1920">
<div id="cm" class="abs"><div class="av"><svg width="30" height="30" viewBox="0 0 24 24" fill="#23262c"><circle cx="12" cy="8" r="4.500"/><path d="M3 21c0-5 4-7.500 9-7.500s9 2.500 9 7.500z"/></svg></div><div><div class="wh">{E(a.who)}</div><div class="tx">{E(a.comment)}</div><div class="wh" style="font-size:18px">Trả lời</div></div><span class="sp"></span><svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#dfe2e8" stroke-width="1.800"><path d="M12 20s-7.500-4.600-7.500-10A4.200 4.200 0 0112 7.500 4.200 4.200 0 0119.500 10c0 5.400-7.500 10-7.500 10z"/></svg></div>
<div id="win" class="abs"></div>
<div id="bar" class="abs">{star}<span class="br">Ưng Edit</span><span>Tệp</span><span>Sửa</span><span>Clip</span><span>Xem</span><span class="sp"></span><span class="pill">● Claude đang dựng</span></div>
<div class="pan" style="left:40px;top:388px;width:398px;height:402px"><div class="hd"><span>CLAUDE</span><span class="sp"></span><span class="co" id="cnt" style="font-size:17px"></span></div><div id="logv"><div id="logs" data-layout-allow-overflow>{logh}</div></div></div>
<div class="pan" style="left:40px;top:798px;width:398px;height:462px"><div class="hd">CLIP GỐC<span class="sp"></span><span class="mono">raw.mp4</span></div></div>
<div class="pan" style="left:446px;top:388px;width:594px;height:872px"><div class="hd"><span>THÀNH PHẨM</span><span class="sp"></span><span class="mono" id="tc2"></span></div></div>
<div class="abs" style="left:46px;top:1272px;width:990px;height:42px;display:flex;align-items:center;gap:16px;white-space:nowrap"><span class="mono" id="tc" style="color:#ffd84d;font-size:32px;font-weight:700"></span><span class="mono">/ {tc(dur)}</span><span style="color:#fff;font-weight:800;font-size:18px">▶ ĐANG PHÁT · BẢN CUỐI</span></div>
{raws}<video id="after" class="clip" src="assets/after.mp4" data-start="0" data-duration="{dur}" data-track-index="2" muted playsinline></video>
<div class="tag" style="left:143px;top:874px;background:rgba(10,12,16,.82);color:#fff">TRƯỚC</div><div class="tag" style="left:531px;top:462px;background:#ee7e5b;color:#1b0d07">SAU</div>
<div id="rul" class="abs" data-layout-allow-overflow><div class="sc">{ticks}</div></div>
<div id="tl" class="abs" data-layout-allow-overflow data-layout-allow-overlap>{"".join(R)}<div id="cus" class="abs" style="left:0;top:0;width:1024px;height:{H}px"></div></div>
<div id="ph" class="abs"></div>
<audio id="mix" class="clip" src="assets/mix.wav" data-start="0" data-duration="{dur}" data-track-index="10" data-volume="1"></audio>
</div>
<script>{open(TL + "/ui/replay.js").read()}</script>
<script>
(function(){{
const D={dur},P={pps:.4f},RW={J(rowdata)},$=(s)=>document.querySelector(s),all=(s)=>[...document.querySelectorAll(s)];
const el={{}};all('.ck').forEach(e=>el[e.dataset.id]=e);const lis=all('.li').map(e=>[+e.dataset.t,e]),kfs=all('.kf').map(e=>[+e.dataset.t,e]),scs=all('.sc');
const cu=RW.map(r=>{{const d=document.createElement('div');d.className='cu L-'+r.layer;d.innerHTML='<svg viewBox="0 0 20 22"><path d="M2 1l15 11-7 1.2-3.5 7z"/></svg><b>Claude · '+r.name+'</b>';$('#cus').appendChild(d);return d;}});
const p2=(n)=>String(Math.floor(n)).padStart(2,'0');
function draw(T){{const Tl=T>D-.7?D+1:T;
  const sx=Math.max(0,Math.min(T-4.5,D-12))*P,sm=D>12?sx:0;scs.forEach(e=>e.style.transform='translateX('+(-sm)+'px)');
  RW.forEach((r,i)=>{{r.list.forEach(c=>{{const f=TNReplay.clip(c,T),e=el[c.id];e.style.opacity=f.p;e.style.transform='translate('+f.dx+'px,'+f.dy+'px)';e.style.clipPath=f.w<c.duration?'inset(0 '+(100*(1-f.w/c.duration))+'% 0 0)':'none';}});
    const q=TNReplay.cursor(r.list,T,i),X=130+q.t*P+q.dx-sm;cu[i].style.opacity=X>120&&X<1010?q.show:0;cu[i].style.transform='translate('+Math.min(X,848)+'px,'+(r.y+{rh:.1f}*.45)+'px)';}});
  kfs.forEach(([t,e])=>e.style.opacity=t<=T+.5?1:0);
  let n=0;lis.forEach(([t,e])=>{{const u=Math.max(0,Math.min(1,(Tl-t+.1)/.25));if(t<=Tl+.1)n++;e.style.opacity=u;}});
  const nf=lis.reduce((s,[t])=>s+Math.max(0,Math.min(1,(Tl-t+.1)/.25)),0);$('#logs').style.transform='translateY('+(-Math.max(0,nf-8.6)*40)+'px)';
  $('#cnt').textContent=(n<lis.length?'đang dựng ':'xong ')+n+'/'+lis.length;$('#tc2').textContent=$('#tc').textContent=p2(T/60)+':'+p2(T%60)+':'+p2((T%1)*25+1e-6);
  $('#ph').style.transform='translateX('+(T*P-sm)+'px)';
}}
draw(0);const o={{t:0}},tl=gsap.timeline({{paused:true}});tl.to(o,{{t:D,duration:D,ease:'none',onUpdate:()=>draw(o.t)}},0);
window.__timelines=window.__timelines||{{}};window.__timelines['main']=tl;
}})();
</script></body></html>'''
    doc = doc.replace("4.500", "4.5").replace("7.500", "7.5").replace("2.500", "2.5").replace("7.800", "7.8").replace("2.200", "2.2").replace("1.800", "1.8").replace("4.600", "4.6").replace("4.200", "4.2").replace("5.400", "5.4").replace("19.500", "19.5")
    open(W + "/index.html", "w").write(doc); print(f"{W}: {len(rows)} rows, {len(clips)} clips, {len(log)} steps, {dur}s")
    if a.no_render: return
    cli = TS.hf_cmd(); tmp = W + "/render.mp4"
    r = subprocess.run([*cli, "render", "--fps", "25", "--quality", "delivery", "-o", tmp, "--quiet"], cwd=W, capture_output=True, text=True)
    if r.returncode or not os.path.exists(tmp): sys.exit("render failed\n" + (r.stdout + r.stderr)[-1500:])
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", tmp, "-i", a.finished, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", "-shortest", a.out], check=True); print("done:", a.out)


main()
