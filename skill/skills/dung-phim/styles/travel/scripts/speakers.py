#!/usr/bin/env python3
"""Tag every transcribed word as Q (asker) or A (consultant) and print the dialogue as turns.

Usage: speakers.py <transcript.json> <consultant.wav> [asker_aligned.wav] [--flip]
- With the asker's own track: a word belongs to whoever's mic is louder (dB) during it.
- Without it: louder/closer voice = consultant (lav on camera); quieter off-mic voice = asker.
  This guess is weak - read the turns and fix by hand (the script's spelling + logic beat it).
Writes <transcript dir>/turns.json: [{"who":"Q|A","start","end","text","words":[...]}]."""
import json, os, subprocess, sys
import numpy as np
args = [x for x in sys.argv[1:] if not x.startswith("--")]; flip = "--flip" in sys.argv
T, C = args[0], args[1]; Ask = args[2] if len(args) > 2 else None
SR = 16000
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def db(x, a, b):
    s = x[int(a * SR):max(int(a * SR) + 1, int(b * SR))]
    return 10 * np.log10((s ** 2).mean() + 1e-10) if len(s) else -100
tj = json.load(open(T))
words = tj if isinstance(tj, list) else tj.get("words") or [w for s in tj.get("segments", []) for w in s.get("words", [])]
W = [dict(text=(w.get("text") or w.get("word", "")).strip(), start=float(w["start"]), end=float(w["end"])) for w in words]
c = load(C); q = load(Ask) if Ask else None
lv = [db(c, w["start"], w["end"]) for w in W]
if q is not None:
    for w, l in zip(W, lv): w["who"] = "Q" if db(q, w["start"], w["end"]) > l + 3 else "A"
else:
    th = np.percentile(lv, 35) - 4  # well below the consultant's typical level
    for w, l in zip(W, lv): w["who"] = "Q" if l < th else "A"
if flip:
    for w in W: w["who"] = "A" if w["who"] == "Q" else "Q"
# smooth: a lone word inside the other speaker's run joins the run
for i in range(1, len(W) - 1):
    if W[i - 1]["who"] == W[i + 1]["who"] != W[i]["who"] and W[i + 1]["start"] - W[i - 1]["end"] < 0.8:
        W[i]["who"] = W[i - 1]["who"]
turns = []
for w in W:
    if turns and turns[-1]["who"] == w["who"] and w["start"] - turns[-1]["end"] < 1.2:
        t = turns[-1]; t["end"] = w["end"]; t["text"] += " " + w["text"]; t["words"].append(w)
    else:
        turns.append(dict(who=w["who"], start=w["start"], end=w["end"], text=w["text"], words=[w]))
json.dump(turns, open(os.path.join(os.path.dirname(T) or ".", "turns.json"), "w"), ensure_ascii=False, indent=1)
for t in turns: print(f"[{t['who']}] {t['start']:7.2f}-{t['end']:7.2f}  {t['text']}")
