#!/usr/bin/env python3
"""Find logos / watermarks / burned-in text in a downloaded b-roll clip and pick a clean 9:16 crop.

Usage: wm_check.py <clip.mp4> [--in S] [--out S] [--sheet out.jpg]

How: sample ~30 frames at 384 px width, take the per-pixel temporal median and std. A watermark is
texture that stays put while the picture moves: strong edges in the median frame + low std over time.
Connected blobs of such pixels are reported as boxes (in source pixels). Then the widest 9:16 window
that avoids every box is suggested (for landscape sources; a vertical source can only be cropped by
zooming). Verdict:
  clean   - nothing static found
  crop    - boxes found, but a 9:16 window (x=...) avoids them -> use reframe.py with that x
  reject  - boxes inside every possible window, or the shot itself is static (can't tell) -> look by eye
ALWAYS also look at the sheet: this is a filter, not a guarantee (a moving TikTok username or an
animated logo is not static and will not be found here)."""
import json, subprocess, sys, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("--in", dest="t0", type=float, default=None)
ap.add_argument("--out", dest="t1", type=float, default=None); ap.add_argument("--sheet", default=None)
ap.add_argument("--n", type=int, default=30)
a = ap.parse_args()

pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
      "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", a.clip],
      capture_output=True, text=True).stdout)
st = pr["streams"][0]; W, H = st["width"], st["height"]
rot = 0
for sd in st.get("side_data_list", []) or []:
    rot = int(sd.get("rotation", 0) or 0)
if abs(rot) == 90: W, H = H, W
dur = float(pr["format"]["duration"])
t0 = a.t0 or 0.0; t1 = a.t1 or dur
w = 384; h = int(round(H * w / W / 2) * 2)
fps = a.n / max(0.5, (t1 - t0))
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0}", "-t", f"{t1-t0}", "-i", a.clip, "-vf",
       f"fps={fps:.4f},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
if len(F) < 6:
    print(json.dumps({"verdict": "reject", "why": "too few frames"})); sys.exit()
med = np.median(F, 0); std = F.std(0)
gy, gx = np.gradient(med); edge = np.hypot(gx, gy)
motion = float(np.median(std))
static = (std < max(4.0, motion * 0.25)) & (edge > 18)
# ignore letterbox bars (flat) and keep only the outer frame zone where bugs live (+ bottom 30% for subs)
zone = np.zeros_like(static)
bx, by = int(w * .30), int(h * .22)
zone[:by, :] = 1; zone[-int(h * .30):, :] = 1; zone[:, :bx] = 1; zone[:, -bx:] = 1
m = static & (zone > 0)
# dilate a bit, then label connected blobs (simple flood fill, small image)
k = 3
pad = np.pad(m, k)
dil = np.zeros_like(m)
for dy in range(-k, k + 1):
    for dx in range(-k, k + 1):
        dil |= pad[k + dy:k + dy + h, k + dx:k + dx + w]
lab = np.zeros((h, w), np.int32); boxes = []; n = 0
for y in range(h):
    for x in range(w):
        if dil[y, x] and not lab[y, x]:
            n += 1; stack = [(y, x)]; lab[y, x] = n; ys = []; xs = []
            while stack:
                cy, cx = stack.pop(); ys.append(cy); xs.append(cx)
                for ny, nx in ((cy+1, cx), (cy-1, cx), (cy, cx+1), (cy, cx-1)):
                    if 0 <= ny < h and 0 <= nx < w and dil[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; stack.append((ny, nx))
            core = int(m[min(ys):max(ys)+1, min(xs):max(xs)+1].sum())
            if core >= 25:  # ignore specks
                s = W / w
                boxes.append([int(min(xs)*s), int(min(ys)*s), int((max(xs)+1)*s), int((max(ys)+1)*s), core])
boxes.sort(key=lambda b: -b[4])
static_shot = motion < 3.0
out = {"clip": a.clip, "size": [W, H], "motion": round(motion, 2), "boxes": [b[:4] for b in boxes[:8]]}
if static_shot:
    out.update(verdict="reject", why="locked-off / near-still shot: static test can't tell logo from scene - check the sheet by eye")
elif not boxes:
    out.update(verdict="clean")
else:
    cw = int(round(H * 9 / 16))
    if W > cw:
        best = None
        for x in range(0, W - cw + 1, 8):
            if all(b[2] <= x or b[0] >= x + cw or b[3] < H * .02 for b in boxes):  # box fully outside window
                c = abs((x + cw / 2) - W / 2)
                if best is None or c < best[0]: best = (c, x)
        if best is not None:
            out.update(verdict="crop", crop_x=best[1], crop_w=cw)
        else:
            out.update(verdict="reject", why="a static mark sits inside every 9:16 window")
    else:
        out.update(verdict="reject", why="vertical source with a static mark")
if a.sheet:
    draw = ",".join(f"drawbox=x={b[0]}:y={b[1]}:w={b[2]-b[0]}:h={b[3]-b[1]}:color=red@0.9:t=6" for b in boxes[:8])
    if out.get("crop_x") is not None:
        draw = (draw + "," if draw else "") + f"drawbox=x={out['crop_x']}:y=0:w={out['crop_w']}:h={H}:color=lime@0.9:t=8"
    vf = f"fps={6/max(0.5,(t1-t0)):.4f}" + ("," + draw if draw else "") + ",scale=-2:360,tile=6x1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0}", "-t", f"{t1-t0}", "-i", a.clip, "-vf", vf,
                    "-frames:v", "1", a.sheet])
    out["sheet"] = a.sheet
print(json.dumps(out, ensure_ascii=False))
