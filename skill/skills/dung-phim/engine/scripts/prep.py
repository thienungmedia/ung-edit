#!/usr/bin/env python3
"""prep.py <source> <project_dir> [--size 1080x1920] [--fit cover|contain] : proxy without sound (keyframe every second), voice track,
fonts, SFX, word-level transcript, shot cuts, first-frame check. Works for vertical, horizontal and silent clips."""
import os, re, shutil, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from ung import ff, hf, probe
SKILL = os.path.dirname(H)
def opt(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def main():
    src, proj = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); W, Hh = map(int, opt("--size", "1080x1920").split("x"))
    if not os.path.isfile(os.path.join(proj, "index.html")):
        os.makedirs(os.path.dirname(proj), exist_ok=True)
        r = hf("init", os.path.basename(proj), "--non-interactive", "--skip-skills", "--skill=hyperframes", cwd=os.path.dirname(proj), capture_output=True, text=True)
        if r.returncode and not os.path.isfile(os.path.join(proj, "index.html")): os.makedirs(proj, exist_ok=True); print("init:", (r.stderr or r.stdout)[-300:])
    for d in ("video", "audio", "fonts", "sfx"): os.makedirs(f"{proj}/assets/{d}", exist_ok=True)
    for d in ("fonts", "sfx"):
        for f in os.listdir(f"{SKILL}/assets/{d}"):
            if not os.path.exists(f"{proj}/assets/{d}/{f}"): shutil.copy(f"{SKILL}/assets/{d}/{f}", f"{proj}/assets/{d}/{f}")
    p = probe(src); print(f"source: {p['w']}x{p['h']} fps={p['fps']} dur={p['dur']:.3f} sound={'yes' if p['audio'] else 'NO'}")
    vf = f"scale={W}:{Hh}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{Hh}" if opt("--fit", "cover") == "cover" else f"scale={W}:{Hh}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{Hh}:-1:-1"
    if abs(p["w"] / max(p["h"], 1) - W / Hh) > .02: print(f"NOTE: the shape differs from {W}x{Hh}; centre-cropped. Check that nobody is cut off (or reframe / --fit contain).")
    V = f"{proj}/assets/video/main.mp4"
    ff("-i", src, "-vf", vf + ",setsar=1", "-r", 25, "-c:v", "libx264", "-crf", 16, "-preset", "fast", "-g", 25, "-pix_fmt", "yuv420p", "-an", V)
    e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", V, "-frames:v", "1", "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    y = re.search(r"YAVG=([\d.]+)", e); print(f"first-frame luma: {y[1] if y else '?'}  (under ~20 = black: set MEDIA_START to one frame, 0.04 at 25 fps, and DUR = dur - that)")
    e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", V, "-vf", "select='gt(scene,0.25)',showinfo", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    print("cuts:", " ".join(f"{float(x):.2f}" for x in re.findall(r"pts_time:([\d.]+)", e)) or "none")
    if not p["audio"]: print("no sound: no voice.wav, no transcript"); return
    ff("-i", src, "-vn", "-c:a", "pcm_s16le", "-ar", 48000, f"{proj}/assets/audio/voice.wav"); T = f"{proj}/assets/audio/transcript.json"
    if subprocess.run([sys.executable, f"{H}/transcribe.py", f"{proj}/assets/audio/voice.wav", T, "--prompt", opt("--prompt", "")]).returncode == 0: subprocess.run([sys.executable, f"{H}/words.py", T])
if __name__ == "__main__": main()
