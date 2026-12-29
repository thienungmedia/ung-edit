#!/usr/bin/env python3
"""J-CUT / L-CUT VERSION of assemble.py (sample client Tây Ninh, 2026-12-25). Before reuse on another shoot edit the
project-specific constants below the docstring: RNG (graded proxy ranges), loc(), VOICE (one mic per speaker), OV.

Cut the consultation into a rough film: A-roll segments in order (master clock), b-roll replacing
the picture over chosen film-clock ranges, voice from a master-clock mix, long pauses tightened.

Usage: assemble.py <plan.json> <out.mp4>
plan.json (paths relative to the plan file):
{
  "sources": {"sony": {"file": "proxy/sony.mp4", "offset": 0},          // source_t = master_t + offset
              "pocket": {"file": "proxy/dji.mp4", "offset": -0.807}},  // offset from sync_asker.py (negated)
  "voice": "work/voice_master.wav",      // master-clock voice mix (both lavs). If absent, audio comes from
                                          // each A-roll source file (+ "asker" tracks, old behaviour)
  "vad": ["work/sony_L.wav", "work/sony_R.wav"],   // mics used to find pauses (each normalised)
  "tighten": 0.40,                        // pauses longer than this inside a segment are cut to `keep`
  "keep": 0.18,
  "lut": null,                            // optional .cube applied to A-roll pictures (raw sources)
                                          // a source can carry its own "lut" too (applied after the global one)
  "hold_picture": ["H"],                  // pieces whose "who" is listed keep ONE continuous picture while
                                          // their audio is tightened (asker talking, consultant listening:
                                          // no lips to sync, so no jump cuts)
  "angle": [{"t0": 11.06, "t1": 16.64, "src": "sony"}],   // film-clock ranges shown from another camera
                                          // (same master time, so lips stay in sync) - e.g. a shaky stretch
  "jump_zoom": 1.1, "face": {"sony": [610, 560], "pocket": [550, 760]},
                                          // a cut inside the same angle that b-roll doesn't hide toggles a
                                          // zoom of jump_zoom around that angle's face (1080x1920 px), so a
                                          // jump cut reads as a cut-in, never as a shake
  "aroll": [ {"src": "pocket", "in": 3.81, "out": 15.40, "id": "B1"}, ... ],   // master seconds
  "broll": [ {"t0": 0.00, "t1": 1.10, "file": "assets/broll/x.mp4", "in": 0.0}, ... ]  // film clock
}
Pass 1: no "broll" -> transcribe out.mp4 -> pick b-roll on the film clock -> pass 2 with "broll"
(A-roll list unchanged, so the clock doesn't move). Writes <out>_segs.json (film <-> master map).
Every b-roll file must already be a clean 1080x1920 proxy (reframe.py) that passed wm_check.py."""
import json, os, subprocess, sys
import numpy as np
PL = sys.argv[1]; OUT = sys.argv[2]; R = os.path.dirname(os.path.abspath(PL))
P = json.load(open(PL)); FPS = 25; H = 0.10
ab = lambda p: p if os.path.isabs(p) else os.path.join(R, p)
fr = lambda t: round(t * FPS) / FPS
SRC = {}; SLUT = {}
RNG=[(0,42),(50,84),(150,185),(195,240),(240,288),(300,312),(441,463),(474,498),(544,558),(693,717)]
def loc(c,t):
    if not any(x[0]<=t+1e-3<x[1] for x in RNG): raise SystemExit(f'outside proxies {c} {t}')
    a=[x for x in RNG if x[0]<=t+1e-3<x[1]][0][0]; return ab(f"px/{c}_{a}.mp4"),-a
for k, v in P.get("sources",{}).items():
    SRC[k] = (ab(v), 0.0) if isinstance(v, str) else (ab(v["file"]), float(v.get("offset", 0)))
    if isinstance(v, dict) and v.get("lut"): SLUT[k] = ab(v["lut"])
HOLD = set(P.get("hold_picture", [])); JZ = float(P.get("jump_zoom", 0) or 0); FACE = P.get("face", {})
ASK = {k: ab(v) for k, v in (P.get("asker") or {}).items()}
LUT = ab(P["lut"]) if P.get("lut") else None
VOICE = {k: ab(v) for k,v in P["voices"].items()}

# ---- pause map (master clock) from the vad mics
QUIET = None
if P.get("vad") and P.get("tighten"):
    def env(f):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", ab(f), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                          capture_output=True).stdout, np.int16).astype(np.float32) / 32768
        n = len(x) // 160; e = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9)
        return e - np.percentile(e, 90)
    E = [env(f) for f in P["vad"]]; n = min(len(e) for e in E)
    QUIET = np.max([e[:n] for e in E], 0) < P.get("vad_db", -24)

def pieces_of(a, b):
    """split [a,b] at internal pauses longer than `tighten`; keep `keep` s of each pause"""
    if QUIET is None: return [(a, b)]
    T, K = P["tighten"], P.get("keep", 0.18)
    i0, i1 = int(a * 100), int(b * 100); out = []; s = a; i = i0
    while i < i1:
        if QUIET[i]:
            j = i
            while j < i1 and QUIET[j]: j += 1
            if (j - i) / 100 > T and i > i0 and j < i1:
                out.append((s, i / 100 + K / 2)); s = j / 100 - K / 2
            i = j
        else: i += 1
    out.append((s, b)); return [(x, y) for x, y in out if y - x > 0.08]

segs, t = [], 0.0; v0 = None; last_held = None
for s in P["aroll"]:
    if not (s.get("who") in HOLD and last_held == s["src"]): v0 = None   # consecutive held pieces share one take
    last_held = s["src"] if s.get("who") in HOLD else None
    for k, (i, o) in enumerate(pieces_of(s["in"], s["out"])):
        i = max(0.0, i - (H if k == 0 else 0)); o = o + H
        d = fr(o - i); sg = dict(src=s["src"], i=round(i, 3), d=d, t=round(t, 3), id=s.get("id", ""), who=s["who"])
        if s.get("who") in HOLD:            # one continuous picture across the tightened audio
            if v0 is None: v0 = (i, t)
            sg["v"] = round(v0[0] + (t - v0[1]), 3)
        segs.append(sg); t += d
DUR = fr(t)
for s in segs: s.setdefault("v", s["i"])
BR = sorted([dict(t0=fr(b["t0"]), t1=fr(min(b["t1"], DUR)), f=ab(b["file"]), i=b.get("in", 0.0)) for b in P.get("broll", [])], key=lambda b: b["t0"])
hidden = lambda x: any(b["t0"] - 0.05 <= x <= b["t1"] + 0.05 for b in BR)
z, prev = 1.0, None                         # zoom toggles on visible same-angle jump cuts
for s in segs:
    if prev is None or prev["src"] != s["src"]: z = 1.0
    elif JZ and abs(prev["v"] + prev["d"] - s["v"]) > 0.05 and not hidden(s["t"]): z = JZ if z == 1.0 else 1.0
    s["z"] = z; prev = s
# ---- picture track with J / L cuts (voice track untouched)
PIC=[dict(t0=fr(s["t"]),t1=fr(s["t"]+s["d"]),src=s["src"],v=s["v"],z=s["z"],i=s["i"],who=s["who"]) for s in segs]
def glen(k,step):            # length of the same-camera run starting at k going step
    c=PIC[k]["src"]; n=0
    while 0<=k<len(PIC) and PIC[k]["src"]==c: n+=PIC[k]["t1"]-PIC[k]["t0"]; k+=step
    return n
JL=[]
for k in range(1,len(PIC)):
    p,q=PIC[k-1],PIC[k]
    if p["src"]==q["src"]: continue
    cont=abs(p["v"]+(p["t1"]-p["t0"])-q["i"])<.15
    if q["src"]=="dji":      # sale -> asker: asker is heard first, the sale is still on screen (J)
        d=fr(min(.60,.35*glen(k,1),q["t1"]-q["t0"]-.12)); mode="J"
    elif cont:               # asker -> sale, same moment on both cameras: his voice starts on the POV shot (J)
        d=fr(min(.52,.3*glen(k,1),q["t1"]-q["t0"]-.12)); mode="J"
    else:                    # asker -> sale after a trim: the sale is seen while the asker finishes (L)
        d=-fr(min(.44,.35*glen(k-1,-1),p["t1"]-p["t0"]-.12)); mode="L"
    rg=lambda t:next(x for x in RNG if x[0]<=t+1e-3<x[1])
    if d<0: d=-fr(max(0,min(-d,q["v"]-rg(q["v"])[0]-.02)))
    else: e=p["v"]+(p["t1"]-p["t0"]); d=fr(max(0,min(d,rg(p["v"])[1]-e-.1)))
    if abs(d)<.12: continue
    cut=round(p["t1"]+d,3); q["v"]=q["v"]+d; p["t1"]=cut; q["t0"]=cut; JL.append((cut,mode,round(d,2),q["src"]))
pieces=[]
cuts=sorted({x for p in PIC for x in (p["t0"],p["t1"])}|{b[k] for b in BR for k in("t0","t1")})
for a,b in zip(cuts,cuts[1:]):
    if b-a<.039: continue
    br=next((x for x in BR if x["t0"]<=a+1e-6 and b<=x["t1"]+1e-6),None)
    if br: pieces.append((a,b,br["f"],br["i"]+(a-br["t0"]),False)); continue
    p=next(x for x in PIC if x["t0"]<=a+1e-6 and b<=x["t1"]+1e-6); f,off=loc(p["src"],p["v"]+(a-p["t0"]))
    pieces.append((a,b,f,p["v"]+(a-p["t0"])+off,p))
json.dump(dict(pic=PIC,jl=JL),open(os.path.splitext(OUT)[0]+"_pic.json","w"))
print("J/L:"," ".join(f"{t:.2f}{m}{d:+}" for t,m,d,_ in JL))
if os.environ.get("AUD"):
    fc="";args=["ffmpeg","-v","error","-y"]
    for k,s in enumerate(segs):
        args+=["-ss",f"{s['i']:.3f}","-t",f"{s['d']:.3f}","-i",VOICE[s["who"]]]; fc+=f"[{k}:a]atrim=duration={s['d']:.3f},afade=t=in:d=0.015,afade=t=out:st={s['d']-.015:.3f}:d=0.015[a{k}];"
    subprocess.run(args+["-filter_complex",fc+"".join(f"[a{k}]" for k in range(len(segs)))+f"concat=n={len(segs)}:v=0:a=1[a]","-map","[a]","-ar","48000",OUT],check=True)
    json.dump(dict(dur=DUR, segs=segs), open(os.path.splitext(OUT)[0] + "_segs.json", "w"), indent=1); print("aud",DUR); sys.exit(0)
if os.environ.get("DRY"):                    # clock only: write the segs and stop
    json.dump(dict(dur=DUR, segs=segs), open(os.path.splitext(OUT)[0] + "_segs.json", "w"), indent=1); print("dry", DUR); sys.exit(0)
args = ["ffmpeg", "-loglevel", "error", "-y"]; fc = ""; n = 0
for k, (a, b, f, si, is_a) in enumerate(pieces):
    args += ["-ss", f"{max(0, si):.3f}", "-t", f"{b-a+0.2:.3f}", "-i", f]
    luts = ([LUT] if LUT else []) + ([SLUT[is_a["src"]]] if is_a and is_a["src"] in SLUT else []) if is_a else []
    g = "".join(f",format=rgb48le,lut3d='{l}'" for l in luts)
    zm = ""
    if is_a and is_a.get("z", 1.0) != 1.0:
        Z = is_a["z"]; w, h = 1080 / Z, 1920 / Z; cx, cy = FACE.get(is_a["src"], (540, 960))
        x0 = min(max(cx - w / 2, 0), 1080 - w); y0 = min(max(cy - h / 2, 0), 1920 - h)
        zm = f",crop={w:.0f}:{h:.0f}:{x0:.0f}:{y0:.0f},scale=1080:1920:flags=lanczos"
    nf = round((b - a) * FPS)                # exact frame count: picture never drifts from the voice
    fc += (f"[{n}:v]setpts=PTS-STARTPTS,fps={FPS},tpad=stop_mode=clone:stop_duration=0.2,trim=end_frame={nf},setpts=PTS-STARTPTS{g},"
           f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920{zm},format=yuv420p,setsar=1,settb=1/{FPS},setpts=N[v{k}];")
    n += 1
fc += "".join(f"[v{k}]" for k in range(len(pieces))) + f"concat=n={len(pieces)}:v=1:a=0,settb=1/{FPS},setpts=N[v];"
alab = []
for k, s in enumerate(segs):
    if VOICE:
        args += ["-ss", f"{s['i']:.3f}", "-t", f"{s['d']:.3f}", "-i", VOICE[s["who"]]]; m = n; n += 1
        fc += f"[{m}:a]aformat=sample_rates=48000:channel_layouts=mono,"
    else:
        f, off = SRC[s["src"]]
        args += ["-ss", f"{s['i'] + off:.3f}", "-t", f"{s['d']:.3f}", "-i", f]; m = n; n += 1
        ch = f"[{m}:a]aformat=sample_rates=48000:channel_layouts=mono"
        if s["src"] in ASK:
            args += ["-ss", f"{s['i'] + off:.3f}", "-t", f"{s['d']:.3f}", "-i", ASK[s["src"]]]; q = n; n += 1
            fc += (f"{ch}[c{k}];[{q}:a]aformat=sample_rates=48000:channel_layouts=mono,volume={P.get('asker_gain_db',0)}dB[q{k}];"
                   f"[c{k}][q{k}]amix=inputs=2:normalize=0,")
        else: fc += f"{ch},"
    fc += f"atrim=duration={s['d']:.3f},afade=t=in:d=0.015,afade=t=out:st={s['d']-0.015:.3f}:d=0.015[a{k}];"
    alab.append(f"[a{k}]")
fc += "".join(alab) + f"concat=n={len(alab)}:v=0:a=1[a]"
args += ["-filter_complex", fc, "-fps_mode", "passthrough", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "15", "-preset", "medium",
         "-g", "25", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", OUT]
subprocess.run(args, check=True)
json.dump(dict(dur=DUR, segs=segs), open(os.path.splitext(OUT)[0] + "_segs.json", "w"), indent=1)
last = None
for s in segs:
    if s["id"] != last: print(f"{s['t']:7.2f}  {s['id']:<6} {s['src']:<7} master {s['i']:.2f}{'  (held picture)' if s['v'] != s['i'] else ''}"); last = s["id"]
print("zoom toggles at:", ", ".join(f"{b['t']:.2f}" for a, b in zip(segs, segs[1:]) if a["src"] == b["src"] and a["z"] != b["z"]) or "none")
print(f"pieces {len(pieces)}  dur {DUR:.2f}s -> {OUT}")
