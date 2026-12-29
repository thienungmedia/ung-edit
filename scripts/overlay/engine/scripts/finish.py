#!/usr/bin/env python3
"""finish.py <project> <render_name> <out.mp4> : render at 25 fps and level the sound. Inside Ưng Edit the app renders by itself: use this only when asked."""
import os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from ung import hf
p, n, o = sys.argv[1:4]; os.makedirs(p + "/renders", exist_ok=True); t = f"renders/{n}.mp4"
if hf("render", "--fps", 25, "--quality", "delivery", "-o", t, "--quiet", cwd=p).returncode: sys.exit("render failed")
subprocess.run([sys.executable, H + "/loudness.py", os.path.join(p, t), o], check=True); print(o)
