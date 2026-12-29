#!/usr/bin/env python3
"""build-skill.py --source <thienung-editor> --hf <folder with hyperframes skills> --out <plugin folder> [--private private.json]
Makes the clean public copy of the skill. private.json (never shipped): {"swap": [[from, to]…], "leak": "regex"}. Stops when a private detail is left."""
import argparse, json, os, re, shutil, sys
ap = argparse.ArgumentParser(); [ap.add_argument(x) for x in ("--source", "--hf", "--out")]; ap.add_argument("--private"); ap.add_argument("--rules"); a = ap.parse_args()
E = lambda p: os.path.expanduser(p); SRC, HF, OUT = E(a.source), E(a.hf), E(a.out); HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(E(a.private), encoding="utf-8")) if a.private else {}
SWAP = [tuple(x) for x in P.get("swap", [])]
LEAK = r"/Users/(?!me\b)|/private/tmp|@gmail\.com|\b0(?!909 000 000)\d{2,3}[ .]\d{3}[ .]\d{3,4}\b" + ("|" + P["leak"] if P.get("leak") else "")
DROP = {"pack.py", "SKILL.md", "timeline/luts", "engine/references/lessons.md", "styles/travel/references/lessons.md", "styles/travel/templates/examples", "styles/travel/assets", "timeline/ui/replay.js",
        "engine/raw/voice_edl.py", "engine/raw/video_edl.py", "engine/raw/proxies.sh", "engine/raw/retime.py", "engine/scripts/do_vap.py", "engine/scripts/sfx.py", "engine/assets/sfx",
        "engine/templates/build_vf8_raw_example.py", "styles/travel/scripts/broll_search.py", "styles/travel/scripts/broll_fetch.py", "styles/travel/scripts/loop.py"}
TEXT = (".md", ".py", ".mjs", ".js", ".json", ".html", ".css")
shutil.rmtree(OUT, ignore_errors=True); D = OUT + "/skills/dung-phim"
def ig(d, ns): return [n for n in ns if n in ("__pycache__", ".DS_Store") or n.endswith(".sh") or os.path.relpath(os.path.join(d, n), SRC).replace(os.sep, "/") in DROP]
shutil.copytree(SRC, D, ignore=ig); shutil.copytree(HERE + "/overlay", D, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")); os.makedirs(D + "/timeline/luts", exist_ok=True); open(D + "/timeline/luts/.keep", "w").close()
if os.path.exists(D + "/engine/templates/build_vf8_example.py"): os.rename(D + "/engine/templates/build_vf8_example.py", D + "/engine/templates/build_flat_example.py")
src_pack = open(SRC + "/pack.py", encoding="utf-8").read(); rules = re.search(r'RULES = """(.*?)"""', src_pack, re.S)[1].split("## Learned from this user")[0]
extra = E(a.rules) if a.rules else HERE + "/public-rules.md"
EXTRA = open(extra, encoding="utf-8").read() if os.path.exists(extra) else ""
for x, y in SWAP: EXTRA = EXTRA.replace(x, y)
open(D + "/engine/references/rules.md", "w", encoding="utf-8").write(rules + EXTRA)
def sub(s, *r):
    for x, y in r: s = s.replace(x, y)
    return s
def clean(rel, s):
    md = rel.endswith(".md")
    if md:
        s = re.sub(r"[^\n]*`\$TD/references/lessons\.md`[^\n]*\n", "", s); s = s.replace("`references/lessons.md` (travel-specific corrections; they outrank defaults here)", "")
        s = s.replace("references/lessons.md", "references/rules.md")
        if rel.endswith("raw.md"): s = re.sub(r"Worked example.*?at the top\.\n", "", s, flags=re.S); s = sub(s, ("`engine/raw/voice_edl.py`:", "Make a cut list:"), ("`engine/raw/video_edl.py`:", "Make a second list for the picture:"), ("`engine/raw/proxies.sh` makes graded", "Then make graded")); s = re.sub(r"When the script\s+is the same as an earlier video.*", "", s, flags=re.S)
        if rel.endswith("sound.md"): s = re.sub(r"### The big library.*?(?=\nTiming:)", "Vary between projects: don't use the same whoosh and pop every time.\n", s, flags=re.S); s = s.replace("Pixabay licence", "made for this app, free to use"); s = re.sub(r"Catalog via.*?Loop on downbeats", "Use the music file the user added. None: `python3 S/engine/scripts/music.py <mood> <seconds> <out.wav>` makes a simple bed (vui, nhe, sang, am). Loop on downbeats", s, flags=re.S)
        if "travel" in rel: s = re.sub(r"6\. \*\*Source b-roll\*\*.*?(?=\n7\. )", "6. **Source b-roll**: the user's own footage first. Something missing: list the shots needed and ask the user to add them, or use free-licence stock (Pexels, Pixabay, Wikimedia) and log link + licence in `broll_sources.csv`. Never take clips from YouTube, TikTok or another creator.", s, flags=re.S); s = re.sub(r"^\|[^\n]*broll_search[^\n]*\n", "| Watermark check / 9:16 reframe | `scripts/wm_check.py`, `reframe.py` |\n", s, flags=re.M); s = re.sub(r"^\|[^\n]*templates/examples/[^\n]*\n", "", s, flags=re.M)
        if rel.endswith("broll.md"): s = re.sub(r"2\. \*\*YouTube\*\*.*?(?=\n## |\Z)", "Only the user's footage and free-licence stock. Log link and licence of every clip.\n", s, count=1, flags=re.S); s = "".join(l for l in s.splitlines(True) if "broll_fetch" not in l and "broll_search" not in l)
        s = re.sub(r"## Training\n.*?(?=\n## |\Z)", "", s, flags=re.S); s = re.sub(r"^> ?.*2026.*\n", "", s, flags=re.M)
        s = re.sub(r"^The user( \(20\d\d-\d\d-\d\d\))?: \".*?\"\.?\n?", "", s, flags=re.M | re.S); s = re.sub(r"^Learned 20\d\d-\d\d-\d\d from [^\n]*?\. ", "", s, flags=re.M); s = re.sub(r"^The user has not yet reviewed[^\n]*\n", "", s, flags=re.M)
        s = re.sub(r" ?\((?:added |redesigned )?20\d\d-\d\d-\d\d[^)\n]*\)", "", s); s = re.sub(r",? ?(?:since |always on, )?20\d\d-\d\d-\d\d(?: lesson)?", "", s)
        s = re.sub(r"^Reference: the \"claude studio\" clip.*\n", "", s, flags=re.M)
        s = re.sub(r"   - Use `styles/travel/templates/examples/build_tl\.py`.*?(?=   - Put every root clip)", "   - Split the video per shot, make each text its own sub-composition with its own sound.\n", s, flags=re.S)
        s = re.sub(r"\b(prep|finish|loudness|bgm_loop|reframe)\.sh\b", r"\1.py", s); s = re.sub(r"`((?:\$T[HD]/|engine/)?scripts/\w+\.py)", r"`python3 \1", s)
        s = "".join(l for l in s.splitlines(True) if "timeline_video.py" not in l or rel.startswith("engine/"))
    else: s = re.sub(r",? approved by the user[^)\n]*", "", s); s = re.sub(r"\b(prep|finish|loudness|bgm_loop|reframe)\.sh\b", r"\1.py", s); s = s.replace("references/lessons.md", "references/rules.md").replace("sounds added with scripts/sfx.py use", "extra sounds")
    if rel == "timeline/GUIDE.md": s = "".join(l for l in s.splitlines(True) if "Xem Claude dựng" not in l and "Shared motion for the replay" not in l).replace(", `ui/replay.js`", "")
    if rel.startswith("timeline/ui/"): s = patch_ui(rel, s)
    if rel.endswith(".py"):
        s = s.replace('"-hwaccel", "videotoolbox"', '"-hwaccel", "auto"').replace("'-hwaccel','videotoolbox'", "'-hwaccel','auto'")
        if rel.endswith("event_scan.py"): s = s.replace('raw = dec("p210le") or dec("p010le") or dec("nv12") or dec("")', 'raw = dec("")')
        if rel.endswith("matte.py"): s = sub(s, ('CLI = os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs")', 'sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../scripts")); from ung import hf_cmd'), ('["node", CLI, ', '[*hf_cmd(), '))
        if rel.endswith("timeline_server.py"): s = patch_server(s)
    s = s.replace("node ~/.claude/skills/hyperframes/scripts/plugin-cli.mjs", "hf"); s = re.sub(r'`?hf\(\)\{ ?hf "\$@"; \}`?', "`hf`", s)
    for x, y in SWAP: s = s.replace(x, y)
    s = sub(s, ("~/.claude/skills/thienung-editor", "S"), (".thienung-timeline", ".ung-timeline"), ("thienung-timeline", "timeline"), ("thienung <i>studio</i>", "Ưng Edit"), ("thienung <span>studio</span>", "Ưng <span>Edit</span>"), ("thienung studio", "Ưng Edit"), ("thienung depth", "depth"), ("thienung virtual", "Virtual"), ("Desktop/PHIM XONG", "Movies/Ung Edit"), ("thienung-editor", "dung-phim"), ("thienung-talkinghead", "the shared engine"), ("thienung-gioithieu-dulich", "the travel style"))
    return s
def patch_ui(rel, s):
    # the app's timeline: one monitor (the film), no source monitor, no replay show, export and name live in the app's own bar
    def r(x, y):
        nonlocal s
        if x not in s: sys.exit(rel + " changed, patch not found: " + x[:70])
        s = s.replace(x, y)
    if rel.endswith("index.html"):
        s, n = re.subn(r'\s*<section id="source".*?</section>\s*<div class="vsplit" data-split="source"></div>', "", s, flags=re.S); m = re.subn(r'\s*<button id="btn-replay".*?</button>', "", s, flags=re.S); s = m[0]
        if n != 1 or m[1] != 1: sys.exit("timeline index.html changed")
        r('<script src="/player.js"></script>', '<script async src="/player.js"></script>')
        r('<b class="tag after">ĐÃ DỰNG</b>', ""); r("THÀNH PHẨM <span", "XEM TRƯỚC <span"); s = s.replace('<script src="/ui/replay.js"></script>', "")
    elif rel.endswith("app.js"):
        s, n = re.subn(r"// -+ replay: watch the edit being built.*?(?=// -+ menus)", "", s, flags=re.S)
        if n != 1: sys.exit("timeline app.js changed")
        r(" stopReplay();", ""); r(" if (replaying) replayFrame();", ""); r(", ['Xem Claude dựng lại', startReplay]", ""); r(", replaying = false;", ";"); r(" + (replaying ? ' replay' : '')", ""); r("(playing || replaying)", "playing")
        r("function showConflict(msg) {", "// app hỏi lưu nốt trước khi đóng timeline\naddEventListener('message', async (e) => { if (e.data !== 'ung-save' || e.source !== window.parent) return; clearTimeout(saveTimer); for (let i = 0; i < 30 && (dirty || saving) && !conflict; i++) { if (!saving) await save(true); if (dirty || saving) await new Promise((r) => setTimeout(r, 100)); } e.source.postMessage('ung-saved', '*'); });\nfunction showConflict(msg) {")
        r("function zoomFit() {", "let zoomed = false;\nnew ResizeObserver(() => { if (!zoomed && clips.length && $('#tl-scroll').clientWidth) { zoomFit(); render(); } }).observe($('#tl-scroll'));\nfunction zoomFit() {"); s, n = re.subn(r"(function setZoom\([^)]*\) \{)", r"\1 zoomed = true;", s)
        s = re.sub(r"\nwindow\.__tl = \{[^\n]*", "", s)
        if n != 1 or "replay" in s.lower().replace("replaystate", ""): sys.exit("timeline app.js: replay code left")
    elif rel.endswith("app.css"): s = "\n".join(l for l in s.split("\n") if "replay" not in l) +  "\n/* Ưng Edit */\n:root{--coral:#5fd0a0!important}.brand,#proj-name,#btn-export,#live{display:none!important}#program{flex:1}\n"
    return s
def patch_server(s):
    def r(x, y):
        nonlocal s
        if x not in s: sys.exit("timeline_server.py changed, patch not found: " + x[:70])
        s = s.replace(x, y)
    r('HF_CLI = os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs")', 'sys.path.insert(0, os.path.join(os.path.dirname(SKILL), "engine", "scripts")) if os.path.isdir(os.path.join(os.path.dirname(SKILL), "engine")) else None\nfrom ung import hf_cmd\nWIN = os.name == "nt"\n\n\ndef kill_tree(pid):\n    if WIN: subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)\n    else: os.killpg(os.getpgid(pid), signal.SIGTERM)\n')
    s = re.sub(r"def local_hf\(\):.*?(?=def export_job)", "", s, flags=re.S)
    r('player = subprocess.Popen(["node", HF_CLI, *args], stdout=log, stderr=log, start_new_session=True)', 'player = subprocess.Popen([*hf_cmd(), *args], stdout=log, stderr=log, start_new_session=not WIN)')
    s = re.sub(r"        local = local_hf\(\)\n", "", s); s = re.sub(r"            if player\.poll\(\) is not None and local:.*?start_new_session=True\)\n", "", s, flags=re.S); r("        nonlocal player\n", "")
    r("os.killpg(player.pid, signal.SIGTERM)", "kill_tree(player.pid)"); r('subprocess.Popen(["open", "-R", out])', 'subprocess.Popen(["explorer", "/select,", os.path.normpath(out)] if WIN else ["open", "-R", out])'); r('        subprocess.Popen(["open", url])', '        __import__("webbrowser").open(url)')
    r('        if not port:\n            return self._send(503', '        t0 = time.time()\n        while not port and time.time() - t0 < 40:\n            time.sleep(0.2); port = self.server.player_port\n        if not port:\n            return self._send(503')
    # only the app's own page may talk to the server
    r("    def do_GET(self):\n", "    def _mine(self):\n        h = self.headers.get(\"Host\", \"\"); o = self.headers.get(\"Origin\"); me = f\"127.0.0.1:{self.server.server_port}\"\n        return h == me and (not o or o == \"http://\" + me)\n\n    def do_GET(self):\n        if not self._mine():\n            return self._send(403, {\"error\": \"forbidden\"})\n")
    r("    def do_POST(self):\n", "    def do_POST(self):\n        if not self._mine():\n            return self._send(403, {\"error\": \"forbidden\"})\n")
    return s
def walk(root, fn):
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            if f.endswith(TEXT): fn(p, os.path.relpath(p, root).replace(os.sep, "/"))
def rw(fn):
    def g(p, rel):
        s = open(p, encoding="utf-8").read(); t = fn(rel, s)
        if s != t: open(p, "w", encoding="utf-8", newline="\n").write(t)
    return g
walk(D, rw(clean))
# HyperFrames skills (Apache-2.0), CLI = `hf`, without account and usage-note steps
for k in ("hyperframes", "hyperframes-cli", "hyperframes-registry", "media-use"):
    T = f"{OUT}/skills/{k}"; shutil.copytree(f"{HF}/{k}", T, ignore=shutil.ignore_patterns("*.test.mjs", "__pycache__", ".DS_Store"))
    def hfc(rel, s):
        if rel.endswith(".md"): s = re.sub(r"^\*\*(Running the CLI|Usage note):\*\*.*\n", "", s, flags=re.M); s = s.replace("npx hyperframes", "hf"); s = re.sub(r"## The HyperFrames desktop app\n.*?(?=\n## )", "", s, flags=re.S)
        return s
    walk(T, rw(hfc))
os.makedirs(OUT + "/.claude-plugin", exist_ok=True); json.dump({"name": "ung-edit", "version": "1.0.0", "description": "Skill dựng phim của Ưng Edit"}, open(OUT + "/.claude-plugin/plugin.json", "w"), ensure_ascii=False)
open(OUT + "/NOTICE.md", "w").write("skills/hyperframes, hyperframes-cli, hyperframes-registry and media-use come from HyperFrames (https://github.com/heygen-com/hyperframes, Apache-2.0) and were modified for Ưng Edit: the command is `hf`; notes about accounts, usage notes and the desktop app were removed.\nFonts in dung-phim/engine/assets/fonts: SIL Open Font License 1.1.\n")
bad = []
def scan(p, rel):
    for i, l in enumerate(open(p, encoding="utf-8"), 1):
        m = re.search(LEAK, l, re.I)
        if m: bad.append(f"{rel}:{i}: {m[0]}")
walk(D, scan)
dang = []
walk(D, lambda p, rel: rel.endswith("three-logo.min.js") or dang.extend(f"{rel}: {m}" for m in re.findall(r"(?:lessons\.md|\w+\.sh\b|(?<!_)sfx\.py|do_vap|broll_(?:search|fetch)|plugin-cli|local_hf|HF_CLI)", open(p, encoding="utf-8").read())))
if dang: print("CÒN TRỎ TỚI FILE ĐÃ BỎ:\n " + "\n ".join(sorted(set(dang))))
if bad: shutil.rmtree(OUT); sys.exit("DỪNG, còn dữ liệu riêng:\n" + "\n".join(bad[:60]))
print("skill sạch:", OUT)
