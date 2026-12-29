#!/usr/bin/env python3
"""reframe.py <in> <out.mp4> <in_s> <dur_s> [crop_x|center] [zoom] : clean 1080x1920 25 fps b-roll piece, no sound. crop_x in source px (wm_check.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../engine/scripts")); from ung import ff, probe
i, o, ss, d = sys.argv[1:5]; cx = sys.argv[5] if len(sys.argv) > 5 else "center"; z = float(sys.argv[6]) if len(sys.argv) > 6 else 1; p = probe(i); f = []
if p["w"] > p["h"]: cw = round(p["h"] * 9 / 16 / 2) * 2; f.append(f"crop={cw}:{p['h']}:{'(iw-%d)/2' % cw if cx == 'center' else cx}:0")
if z != 1: f.append(f"crop=iw/{z}:ih/{z}")
ff("-ss", ss, "-t", d, "-i", i, "-vf", ",".join(f + ["scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos", "crop=1080:1920", "fps=25", "eq=contrast=1.04:saturation=1.06", "format=yuv420p", "setsar=1"]), "-c:v", "libx264", "-crf", 16, "-preset", "medium", "-g", 25, "-an", o); print(o)
