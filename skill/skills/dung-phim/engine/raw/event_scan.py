#!/usr/bin/env python3
"""Look through a folder of event footage fast: event_scan.py <folder> <work> [--lut file.cube] [--jobs 3]
Writes <work>/scan.json (per clip: duration, fps, size, best steady windows, brightness), <work>/sheetN.jpg (3 frames a clip, numbered) and lists files that do not open.
Originals are only read."""
import sys, os, json, subprocess as sp, concurrent.futures as cf, re
import numpy as np
W, H, FPS = 256, 144, 10
def probe(p):
    r = sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration:stream_side_data=rotation", "-of", "json", p], capture_output=True, text=True)
    try: j = json.loads(r.stdout); s = j["streams"][0]; a, b = map(int, s["r_frame_rate"].split("/")); return dict(w=s["width"], h=s["height"], fps=round(a/b, 2), dur=float(j["format"]["duration"]))
    except Exception: return None
def scan(a):
    i, p, work, lut = a; m = probe(p)
    if not m: return dict(i=i, file=p, bad=True)
    def dec(gpu):   # gpu = the pixel format the hardware decoder hands over (4:2:2 10-bit, 4:2:0 10-bit, 8-bit)
        v = f"fps={FPS},scale_vt=w={W}:h={H},hwdownload,format={gpu},format=gray" if gpu else f"fps={FPS},scale={W}:{H}:flags=fast_bilinear,format=gray"
        return sp.run(["ffmpeg", "-v", "error", "-hwaccel", "auto", *(["-hwaccel_output_format", "videotoolbox_vld"] if gpu else []), "-i", p, "-an", "-vf", v, "-f", "rawvideo", "-"], capture_output=True).stdout
    raw = dec("")
    f = np.frombuffer(raw, np.uint8); n = len(f)//(W*H)
    if n < 4: return dict(i=i, file=p, bad=True, **m)
    f = f[:n*W*H].reshape(n, H, W).astype(np.float32); st = FPS
    # global shift between neighbours (phase correlation) = camera move; jitter of that shift = shake
    w = np.hanning(H)[:, None]*np.hanning(W)[None]; g = (f - f.mean((1, 2), keepdims=True))*w; F = np.fft.rfft2(g); R = F[1:]*np.conj(F[:-1]); R /= abs(R)**.7 + 1e-3; c = np.fft.irfft2(R, s=(H, W)); m1 = np.arange(n-1)
    y, x = np.divmod(c.reshape(n-1, -1).argmax(1), W); q = lambda a, b, e: (a - e)/(2*(a - 2*b + e) - 1e-9)   # parabola: sub-pixel peak
    dy = y + q(c[m1, y-1, x], c[m1, y, x], c[m1, (y+1) % H, x]); dx = x + q(c[m1, y, x-1], c[m1, y, x], c[m1, y, (x+1) % W])
    dy = np.where(dy > H/2, dy-H, dy); dx = np.where(dx > W/2, dx-W, dx)
    d = np.stack([dx, dy], 1).astype(float); jit = np.r_[np.hypot(*np.diff(d, axis=0).T), 0]; mv = np.hypot(*d.T); act = np.abs(np.diff(f, axis=0)).mean((1, 2)); sharp = np.abs(np.diff(f, axis=2)).mean((1, 2))[1:]
    L = max(4, int(1.6*st)); best = []
    if n-1 > L:
        k1 = np.ones(L)/L; sc = np.convolve(sharp, k1, "valid")/(np.median(sharp)+1e-3) - 1.6*np.convolve(jit, k1, "valid") - .12*np.maximum(0, np.convolve(mv, k1, "valid") - 3) + .03*np.minimum(8, np.convolve(act, k1, "valid"))
        s = sc.copy()
        for _ in range(3):
            j = int(s.argmax())
            if s[j] < -50: break
            best.append([round(j/st, 2), round(float(sc[j]), 2)]); s[max(0, j-L):j+L] = -99
    else: best = [[0, 0]]
    T = [min(m["dur"]-.1, b[0]+.8) for b in sorted(best)][:3]; T += [m["dur"]*.5]*(3-len(T)); th = []
    for q, t in enumerate(T):
        o = f"{work}/th/{i:03d}_{q}.jpg"; os.path.exists(o) or sp.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "auto", "-ss", f"{max(0, t):.2f}", "-i", p, "-frames:v", "1", "-vf", "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:-1:-1" + (f",format=rgb24,lut3d='{lut}'" if lut else ""), o]); th.append(o)
    return dict(i=i, file=p, **m, best=best, light=round(float(f.mean()), 1), move=round(float(np.median(mv)), 2), shake=round(float(np.median(jit)), 2))
if __name__ == "__main__":
    a = sys.argv; src, work = a[1], a[2]; lut = a[a.index("--lut")+1] if "--lut" in a else None; os.makedirs(work + "/th", exist_ok=True)
    fs = sorted(os.path.join(d, f) for d, _, g in os.walk(src) for f in g if re.search(r"\.(mp4|mov|mxf|mts)$", f, re.I) and not f.startswith("."))
    with cf.ThreadPoolExecutor(int(a[a.index("--jobs")+1]) if "--jobs" in a else 3) as ex: R = list(ex.map(scan, [(i, p, work, lut) for i, p in enumerate(fs)]))
    json.dump(R, open(work + "/scan.json", "w"), ensure_ascii=False, indent=0); ok = [r for r in R if not r.get("bad")]
    # sheets: 3 thumbs a clip, 4 clips a row, 10 rows; read order = clip index order (list printed per sheet)
    for s in range(0, len(ok), 40):
        part = ok[s:s+40]; lst = f"{work}/l.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(work)}/th/{r['i']:03d}_{q}.jpg'\n" for r in part for q in range(3) if os.path.exists(f"{work}/th/{r['i']:03d}_{q}.jpg")))
        sp.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "scale=160:90,tile=12x10:padding=2:color=red", "-frames:v", "1", "-q:v", "3", f"{work}/sheet{s//40+1}.jpg"]); print(f"sheet{s//40+1}.jpg: hàng 4 clip, số", part[0]["i"], "→", part[-1]["i"])
    print(len(ok), "clip,", round(sum(r["dur"] for r in ok)/60, 1), "phút; không mở được:", [os.path.basename(r["file"]) for r in R if r.get("bad")])
