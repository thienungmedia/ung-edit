#!/usr/bin/env python3
"""Align a separate recording of the asker (phone / second lav) to the main camera audio.

Usage: sync_asker.py <main_audio_or_video> <asker_audio_or_video> <out_dir>
Finds the offset by cross-correlating 1 kHz loudness envelopes (both mics hear both people), then
writes <out_dir>/asker_aligned.wav (48 kHz mono, same length as main, silence-padded/trimmed) and
prints the offset. Positive offset = the asker file started later than the main file."""
import subprocess, sys, os
import numpy as np
SR = 8000
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def env(x, hop=8):  # 1 kHz envelope
    n = len(x) // hop; e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-9)
    e = np.log(e); return (e - e.mean()) / (e.std() + 1e-9)
main, ask, od = sys.argv[1], sys.argv[2], sys.argv[3]
a, b = env(load(main)), env(load(ask))
n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
lag = int(np.argmax(c)); lag = lag - n if lag > n // 2 else lag
off = lag / 1000.0  # seconds: asker sample 0 sits at main time `off`
peak = c.max() / (np.sqrt((a ** 2).sum() * (b ** 2).sum()) + 1e-9)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", main],
                           capture_output=True, text=True).stdout)
os.makedirs(od, exist_ok=True); out = os.path.join(od, "asker_aligned.wav")
if off >= 0: af = f"adelay={int(off*1000)},apad,atrim=0:{dur:.3f}"
else: af = f"atrim=start={-off:.3f},asetpts=PTS-STARTPTS,apad,atrim=0:{dur:.3f}"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ask, "-vn", "-ac", "1", "-ar", "48000", "-af", af, "-c:a", "pcm_s16le", out], check=True)
print(f"offset {off:+.3f} s  match {peak:.2f}  (under ~0.15 = unsure: check by ear at a hard consonant)")
print(out)
