#!/usr/bin/env python3
"""transcribe.py <audio or video> <transcript.json> [--lang vi] [--prompt "names, brands"] : word-level transcript [{text,start,end}] with the speech model that ships with the app."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ung import ff, probe
def opt(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def words(segs):
    out = []
    for s in segs:
        for t in s.get("tokens", []):
            x = t["text"]
            if x.startswith("[_") or x.startswith("<|"): continue
            a, b = t["offsets"]["from"] / 1000, t["offsets"]["to"] / 1000
            if x.startswith(" ") or not out: out.append({"text": x.strip(), "start": round(a, 3), "end": round(b, 3)})
            else: out[-1]["text"] += x; out[-1]["end"] = round(max(b, out[-1]["end"]), 3)
    return [w for w in out if w["text"]]
def main():
    src, dst = sys.argv[1], sys.argv[2]
    if not probe(src)["audio"]:
        json.dump([], open(dst, "w")); print("no sound in this file: empty transcript"); return
    cli, model = os.environ["HYPERFRAMES_WHISPER_PATH"], os.environ["UNG_WHISPER_MODEL"]
    with tempfile.TemporaryDirectory() as t:
        wav = os.path.join(t, "a.wav"); ff("-i", src, "-vn", "-ac", 1, "-ar", 16000, wav)
        cmd = [cli, "-m", model, "-f", wav, "-l", opt("--lang", "vi"), "-ojf", "-of", os.path.join(t, "o"), "-np", "-sns"]
        if opt("--prompt", ""): cmd += ["--prompt", opt("--prompt", "")]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode: sys.exit("transcribe failed: " + r.stderr[-600:])
        d = json.loads(open(os.path.join(t, "o.json"), "rb").read().decode("utf-8", "ignore"))
    w = words(d["transcription"]); json.dump(w, open(dst, "w", encoding="utf-8"), ensure_ascii=False); print(f"{len(w)} words -> {dst}")
if __name__ == "__main__": main()
