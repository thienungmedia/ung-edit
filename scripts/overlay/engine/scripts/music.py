#!/usr/bin/env python3
"""music.py <vui|nhe|sang|am> <seconds> <out.wav> [--seed 1] : a simple royalty-free music bed made by code (chords, bass, drums). For when the user has no music file."""
import subprocess, sys
import numpy as np
SR = 48000
STY = {"vui": (112, [[0, 4, 7, 11], [9, 12, 16, 19], [5, 9, 12, 16], [7, 11, 14, 17]], 57, 1), "nhe": (76, [[0, 4, 7, 14], [5, 9, 12, 16], [9, 12, 16, 19], [7, 11, 14, 19]], 55, .35),
       "sang": (96, [[0, 3, 7, 10], [8, 12, 15, 19], [3, 7, 10, 14], [10, 14, 17, 20]], 56, .7), "am": (68, [[0, 4, 7, 12], [7, 11, 14, 19], [9, 12, 16, 21], [5, 9, 12, 17]], 53, .15)}
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def main():
    mood, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    bpm, prog, root, drums = STY[mood]; rng = np.random.default_rng(seed); beat = 60 / bpm; N = int(dur * SR); mix = np.zeros((N + SR * 6, 2))
    def add(x, at, pan=0, v=1):
        i = int(at * SR)
        if i < N: n = min(len(x), len(mix) - i); mix[i:i + n, 0] += x[:n] * v * (1 - max(0, pan)); mix[i:i + n, 1] += x[:n] * v * (1 + min(0, pan))
    def pad(f, d): T = np.arange(int((d + .6) * SR)) / SR; e = np.minimum(T / .35, 1) * np.minimum((d + .6 - T) / .6, 1); return sum(np.sin(2 * np.pi * f * k * T * (1 + dt)) / k ** 2 for k in (1, 2, 3) for dt in (-.0015, .0015)) * e
    def pluck(f, d=.9): T = np.arange(int(d * SR)) / SR; return sum(np.sin(2 * np.pi * f * k * T) / k ** 1.6 * np.exp(-T * (3 + 2.5 * k)) for k in (1, 2, 3, 4)) * np.minimum(T / .004, 1)
    def kick(): T = np.arange(int(.3 * SR)) / SR; return np.sin(2 * np.pi * (48 * T + 3.2 * (1 - np.exp(-T / .03)))) * np.exp(-T / .11)
    def hat(d): T = np.arange(int(.12 * SR)) / SR; return np.diff(rng.standard_normal(len(T) + 1)) * np.exp(-T / d)
    bar, pat = 0, None
    while bar * 4 * beat < dur:
        t0 = bar * 4 * beat; ch = prog[bar % 4]
        for i, n in enumerate(ch): add(pad(hz(root + n), 4 * beat), t0, (i - 1.5) * .3, .045)
        add(pad(hz(root + ch[0] % 12 - 12), 4 * beat), t0, 0, .09)
        if bar % 4 == 0: pat = rng.permutation([0, 1, 2, 3, 2, 1, 3, 0])
        for k in range(8): add(pluck(hz(root + 12 + ch[pat[k]])), t0 + k * beat / 2, .35 if k % 2 else -.35, .09 if k % 4 == 0 else .06)
        for b in range(4 if bar >= 2 else 0):
            if drums > .3: add(kick(), t0 + b * beat, 0, .32 * drums)
            add(hat(.025), t0 + (b + .5) * beat, .2, .05 * drums)
            if b % 2: add(hat(.06), t0 + b * beat, -.1, .09 * drums)
        bar += 1
    x = mix[:N]; k = int(min(2.3, dur / 3) * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; x *= .7 / max(1e-6, np.abs(x).max())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out], input=x.astype(np.float32).tobytes(), check=True); print(out, f"{dur}s {bpm}bpm, downbeat every {4 * beat:.3f}s from 0")
if __name__ == "__main__": main()
