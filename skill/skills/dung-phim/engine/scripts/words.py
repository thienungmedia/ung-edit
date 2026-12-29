#!/usr/bin/env python3
"""Print the word-level transcript as timed lines, so every graphic can be anchored to the START
of its spoken word. Usage: words.py transcript.json [--gap 0.35]"""
import json, sys
p = sys.argv[1]
gap = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.35
w = json.load(open(p))
if isinstance(w, dict):
    w = w.get("words") or [x for s in w.get("segments", []) for x in s.get("words", [])]
line, t0, prev = [], None, None
for x in w:
    if prev is not None and x["start"] - prev > gap and line:
        print(f"{t0:6.2f}  " + " ".join(line)); line = []
    if not line: t0 = x["start"]
    line.append(f'{x["text"].strip()}@{x["start"]:.2f}')
    prev = x["end"]
if line: print(f"{t0:6.2f}  " + " ".join(line))
