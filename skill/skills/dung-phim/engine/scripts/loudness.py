#!/usr/bin/env python3
"""loudness.py <in.mp4> <out.mp4> : two-pass loudnorm to -14 LUFS / -1.5 dBTP, picture copied. A film without sound is copied as it is."""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ung import ff, probe
def chain(p):
    e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", p, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    d = json.loads(re.findall(r"\{[^{}]*\}", e)[-1])
    if "inf" in d["input_i"]: return None
    return "loudnorm=I=-14:TP=-1.5:LRA=11:" + ":".join(["measured_I=" + d["input_i"], "measured_TP=" + d["input_tp"], "measured_LRA=" + d["input_lra"], "measured_thresh=" + d["input_thresh"], "offset=" + d["target_offset"], "linear=true"])
if __name__ == "__main__":
    a, b = sys.argv[1:3]; c = chain(a) if probe(a)["audio"] else None
    if c: ff("-i", a, "-c:v", "copy", "-af", c, "-ar", 48000, "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", b)
    else: shutil.copy(a, b); print("no sound to level")
