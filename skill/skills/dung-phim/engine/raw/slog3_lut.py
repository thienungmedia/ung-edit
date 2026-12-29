#!/usr/bin/env python3
"""Build a 33^3 .cube: Sony S-Log3 / S-Gamut3.Cine -> Rec.709 (display gamma 2.4) with a soft filmic
shoulder. Input RGB is ffmpeg's full-range expansion of limited-range video (0 = CV64, 1 = CV940).
Usage: slog3_lut.py out.cube [exposure_stops] [saturation]"""
import sys
out = sys.argv[1]
ev = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
sat = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
N = 33
M = [[1.6269474, -0.5401385, -0.0868089],
     [-0.1785190, 1.4179995, -0.2394805],
     [-0.0444361, -0.1959199, 1.2403560]]
def slog3_to_lin(x):
    cv = 64 + x * 876
    if cv >= 171.2102946929:
        return (10 ** ((cv - 420) / 261.5)) * 0.19 - 0.01
    return (cv - 95) * 0.01125 / (171.2102946929 - 95)
def tone(x):
    x = max(x, 0.0) * 0.72 * (2 ** ev)
    return min(1.0, (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))
lines = [f"TITLE \"SLog3 SGamut3Cine to Rec709 ev{ev} sat{sat}\"", f"LUT_3D_SIZE {N}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
for b in range(N):
    for g in range(N):
        for r in range(N):
            lin = [slog3_to_lin(v / (N - 1)) for v in (r, g, b)]
            rgb = [sum(M[i][j] * lin[j] for j in range(3)) for i in range(3)]
            y = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
            rgb = [y + (c - y) * sat for c in rgb]
            disp = [tone(c) ** (1 / 2.4) for c in rgb]
            lines.append(" ".join(f"{min(1,max(0,c)):.6f}" for c in disp))
open(out, "w").write("\n".join(lines) + "\n")
print("wrote", out)
