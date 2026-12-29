#!/usr/bin/env python3
"""Tạo bộ hiệu ứng âm thanh riêng của Ưng Edit (tổng hợp bằng máy, không lấy file của ai). make_sfx.py <thư mục>
Đỉnh âm đặt đúng vị trí PEAK mà engine/depth/film.py đang dùng."""
import numpy as np, os, subprocess, sys
SR = 48000; out = sys.argv[1]; os.makedirs(out, exist_ok=True); rng = np.random.default_rng(7)
t = lambda d: np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))
def bp(x, f, q):   # state-variable band-pass, f may move
    f = np.broadcast_to(f, x.shape); y = np.empty_like(x); lo = bd = 0.0; g = 2 * np.sin(np.pi * np.minimum(f, SR / 7) / SR)
    for i in range(len(x)): lo += g[i] * bd; hi = x[i] - lo - q * bd; bd += g[i] * hi; y[i] = bd
    return y
def bump(T, pk, up, dn): return np.where(T < pk, np.exp(-((T - pk) / up) ** 2), np.exp(-(T - pk) / dn))
def save(n, x, fade=.02):
    k = int(fade * SR); x = x.copy(); x[-k:] *= np.linspace(1, 0, k); x[:48] *= np.linspace(0, 1, 48); x = x / np.abs(x).max() * .7
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ac", "2", "-b:a", "192k", f"{out}/{n}.mp3"], input=x.astype(np.float32).tobytes(), check=True)
def whoosh(d, pk, f0, f1): T = t(d); return bp(noise(d), f0 + (f1 - f0) * np.exp(-((T - pk) / (pk * .8)) ** 2), .7) * bump(T, pk, pk * .45, .11)
def pop(d, pk, f): T = t(d); u = np.maximum(T - pk + .012, 0); return np.sin(2 * np.pi * (f * u + f * .035 * (1 - np.exp(-u / .02)))) * (T > pk - .012) * np.minimum(u / .012, 1) * np.exp(-u / .035)
def bell(d, pk, fs, dec): T = t(d); u = np.maximum(T - pk, 0); return sum(np.sin(2 * np.pi * f * u) * np.exp(-u / (dec / (1 + .5 * i))) / (1 + i) for i, f in enumerate(fs)) * (T >= pk)
def tick(d, pk, f, dec): T = t(d); u = np.maximum(T - pk, 0); return (np.sin(2 * np.pi * f * u) + .5 * bp(noise(d), f * 1.6, .6)) * np.exp(-u / dec) * (T >= pk)
def impact(d, pk, f): T = t(d); u = np.maximum(T - pk, 0); return (np.sin(2 * np.pi * (f * u + f * .06 * (1 - np.exp(-u / .05)))) * np.exp(-u / .45) + .35 * bp(noise(d), 900 * np.exp(-u / .08) + 80, .9) * np.exp(-u / .09)) * (T >= pk)
save("whoosh", whoosh(.575, .162, 500, 3200)); save("whoosh-low", whoosh(.70, .198, 220, 1300))
save("pop", pop(.72, .12, 520)); save("pop-high", pop(.61, .10, 800)); save("pop-low", pop(.80, .133, 330))
save("click-soft", tick(.366, .073, 1900, .012)); save("key-press", tick(.40, .076, 900, .018))
save("ping", bell(1.32, .32, [1318, 2637, 3951], .38)); save("notification", bell(1.0, .05, [880, 1760], .25) + bell(1.0, .17, [1318, 2637], .3))
save("impact-bass-1", impact(2.12, .073, 52)); save("impact-bass-2", impact(1.8, .06, 41))
save("sparkle", sum(bell(1.8, .02 + i * .055, [f, f * 2.01], .3) * .85 ** i for i, f in enumerate([2093, 2637, 3136, 3951, 4186, 5274])))
T = t(4.4); save("riser", (bp(noise(4.4), 200 * 18 ** (T / 4.4), .5) + .4 * np.sin(2 * np.pi * np.cumsum(110 * 4 ** (T / 4.4)) / SR)) * (T / 4.3) ** 2.2 * (T < 4.32), .05)
k = int(.5 * SR / 25); sq = np.sign(np.sin(2 * np.pi * np.repeat(rng.uniform(200, 2400, 25), k) * t(.5))) * np.repeat(rng.random(25) > .4, k); save("glitch-3", (sq + .2 * noise(.5)) * np.exp(-t(.5) / .2))
open(f"{out}/CREDITS.md", "w").write("Tổng hợp bằng scripts/make_sfx.py của Ưng Edit. Dùng tự do trong video và trong app.\n")
