#!/usr/bin/env python3
"""Measure each SFX file's length and the time of its loudest 10 ms, for the PEAK/LEN tables.
A sound's start = visual_time + 0.04 - peak, so the hit lands on the frame it belongs to.
Usage: sfx_peaks.py assets/sfx/*.mp3"""
import subprocess, sys, re, os
for f in sys.argv[1:]:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af",
        "asetnsamples=n=441,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.Peak_level",
        "-f", "null", "-"], capture_output=True, text=True).stderr
    lv = [float(v) if v not in ("-inf", "inf") else -200 for v in re.findall(r"Peak_level=(-?[\d.inf]+)", out)]
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                         capture_output=True, text=True).stdout.strip()
    if lv:
        i = max(range(len(lv)), key=lambda k: lv[k])
        print(f'"{os.path.splitext(os.path.basename(f))[0]}": peak {i*0.01:.3f}  len {float(dur):.3f}')
