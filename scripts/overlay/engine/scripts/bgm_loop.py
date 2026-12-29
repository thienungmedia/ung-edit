#!/usr/bin/env python3
"""bgm_loop.py <in> <out.wav> <seconds> <loop_start> <loop_end> [first_start] : loop music on its downbeats (`hf beats <file>`), 30 ms crossfades, short fade in, 2.3 s fade out."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ung import ff, probe
i, o = sys.argv[1:3]; T, LS, LE = map(float, sys.argv[3:6]); FS = float(sys.argv[6]) if len(sys.argv) > 6 else LS
n = max(1, 1 + math.ceil(max(0, T + .5 - (LE - FS)) / max(.5, LE - LS - .03)))
fc = f"[0:a]atrim={FS}:{LE},asetpts=PTS-STARTPTS[p0];" + "".join(f"[0:a]atrim={LS}:{LE},asetpts=PTS-STARTPTS[p{k}];" for k in range(1, n)); cur = "p0"
for k in range(1, n): fc += f"[{cur}][p{k}]acrossfade=d=0.03:c1=tri:c2=tri[x{k}];"; cur = f"x{k}"
ff("-i", i, "-filter_complex", fc + f"[{cur}]atrim=0:{T},afade=t=in:st=0:d=0.15,afade=t=out:st={max(0, T - 2.28)}:d=2.28[o]", "-map", "[o]", "-ar", 48000, "-ac", 2, o); print(o, round(probe(o)["dur"], 2), "s")
