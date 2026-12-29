"""Helpers shared by the scripts: run HyperFrames, ffmpeg, ffprobe the same way on macOS and Windows."""
import json, os, re, shutil, subprocess, sys
def hf_cmd():
    n, j = os.environ.get("UNG_NODE"), os.environ.get("UNG_HF_JS")
    if n and j: return [n, j]
    h = shutil.which("hf")
    if not h: sys.exit("Không thấy bộ dựng hình (hf). Hãy chạy trong Ưng Edit.")
    return [h]
def hf(*a, **k): return subprocess.run([*hf_cmd(), *map(str, a)], **k)
def ff(*a, **k): return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], check=True, **k)
def probe(p):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    w = h = 0; fps = 0.0
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = next((abs(int(x["rotation"])) for x in v.get("side_data_list", []) if "rotation" in x), 0)
        if rot in (90, 270): w, h = h, w
        n, m = (v.get("avg_frame_rate") or v["r_frame_rate"]).split("/"); fps = float(n) / float(m or 1) if float(m or 1) else 0
    return dict(w=w, h=h, fps=round(fps, 3), dur=float(d["format"].get("duration") or 0), video=bool(v), audio=bool(a))
