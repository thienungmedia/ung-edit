#!/usr/bin/env python3
"""matte.py <project> [--seg a-b ...] : cut the presenter out of assets/video/main.mp4 (free, on this Mac).
Writes one assets/video/matte_<n>.webm per segment (whole clip if no --seg), a list in assets/matte.json, and the
smoothed head track assets/head.json = [[film_t, x_centre, y_top], ...] (px of the 1080x1920 frame)."""
import json, os, subprocess, sys
proj = sys.argv[1]
segs = [tuple(float(x) for x in a.split("-")) for i, a in enumerate(sys.argv) if sys.argv[i - 1] == "--seg"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scripts")); from ung import hf_cmd
V = os.path.join(proj, "assets/video/main.mp4")
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", V]))
segs = segs or [(0.0, dur)]
W, H, FPS = 108, 192, 25
out, track = [], []
for n, (a, b) in enumerate(segs):
    b = min(b, dur)
    rel = f"assets/video/matte_{n}.webm"; dst = os.path.join(proj, rel)
    if not os.path.exists(dst):
        src = V
        if len(segs) > 1 or a > 0:
            src = os.path.join(proj, f"assets/video/.seg_{n}.mp4")
            subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", V, "-c:v", "libx264", "-crf", "14",
                                   "-preset", "veryfast", "-pix_fmt", "yuv420p", src])
        subprocess.check_call([*hf_cmd(), "remove-background", src, "-o", dst, "--quality", "best", "--json"], stderr=subprocess.DEVNULL)
        if src != V: os.remove(src)
    out.append({"src": rel, "start": a, "end": b})
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", dst, "-vf", f"alphaextract,scale={W}:{H}",
                                   "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "gray", "-"])
    pts, last, cov = [], None, []
    for f in range(len(raw) // (W * H)):
        fr = raw[f * W * H:(f + 1) * W * H]; hit = None
        cov.append(sum(fr) / (W * H * 255))
        for y in range(H):                       # topmost solid run = the head
            row = fr[y * W:(y + 1) * W]
            xs = [x for x in range(W) if row[x] > 150]
            if len(xs) >= 4:
                band = [x for yy in range(y, min(H, y + 7)) for x in range(max(0, xs[0] - 8), min(W, xs[0] + 16)) if fr[yy * W + x] > 150]
                hit = (sum(band) / len(band) * 1080 / W, y * 1920 / H); break
        hit = hit or last
        if hit: pts.append((a + f / FPS, *hit)); last = hit
    gaps = [round(a + i / FPS, 2) for i, c in enumerate(cov) if c < 0.004]
    if gaps: print(f"WARNING {rel}: nobody found at", gaps[:12], "- do not put a matte there")
    k = 9                                        # moving average, 0.76 s: the text glides with the head, never jitters
    for i in range(0, len(pts), 3):
        w = pts[max(0, i - k):i + k + 1]
        track.append([round(pts[i][0], 2), round(sum(p[1] for p in w) / len(w)), round(sum(p[2] for p in w) / len(w))])
json.dump(out, open(os.path.join(proj, "assets/matte.json"), "w"))
json.dump(track, open(os.path.join(proj, "assets/head.json"), "w"))
print("mattes:", out); print("head:", track[::max(1, len(track) // 10)])
