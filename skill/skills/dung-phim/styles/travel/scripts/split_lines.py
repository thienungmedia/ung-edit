#!/usr/bin/env python3
"""Split every two-line kinetic text block (small white line `<id>-s` + big yellow line `<id>-b`) of an
editable HyperFrames project into two layers, so each line has its own clip on the timeline.

    python3 split_lines.py <project>

Works in place and keeps the user's timeline edits (host start/duration/track stay as they are; the new
yellow-line host copies them). Each layer keeps the other line's box (visibility:hidden) so nothing
moves on screen. SFX inside the block go to the line whose entrance they belong to.
Idempotent: blocks already split are skipped.
"""
import os, re, sys, html as H, shutil, time

P = os.path.abspath(sys.argv[1])
IDX = os.path.join(P, "index.html")
src = open(IDX, encoding="utf-8").read()
bdir = os.path.join(P, ".ung-timeline", "backups"); os.makedirs(bdir, exist_ok=True)
shutil.copy2(IDX, os.path.join(bdir, time.strftime("index-%Y%m%d-%H%M%S-presplit.html")))

def host_tag(cid):
    m = re.search(r'<div\b[^>]*\sid="%s"[^>]*></div>' % re.escape(cid), src)
    return m

def attr(tag, k):
    m = re.search(r'\s%s="([^"]*)"' % re.escape(k), tag); return m.group(1) if m else None

def text_of(h):
    t = re.sub(r"<[^>]+>", " ", h); return re.sub(r"\s+", " ", H.unescape(t)).strip()

def elem_html(doc, eid):
    """outer html of the element with id (balanced div/span)."""
    m = re.search(r'<(div|span)\b[^>]*\sid="%s"[^>]*>' % re.escape(eid), doc)
    if not m: return None, None
    tag = m.group(1); depth = 0; i = m.start()
    for t in re.finditer(r'<(/?)(%s)\b[^>]*>' % tag, doc[m.start():]):
        depth += -1 if t.group(1) else 1
        if depth == 0: return m.start(), m.start() + t.end()
    return None, None

def hide(doc, eid):
    a, _ = elem_html(doc, eid)
    if a is None: return doc
    m = re.compile(r'<(div|span)\b[^>]*>').match(doc, a)
    tag = m.group(0)
    if ' style="' in tag: new = tag.replace(' style="', ' style="visibility:hidden !important;', 1)
    else: new = tag[:-1] + ' style="visibility:hidden !important">'
    return doc[:a] + new + doc[m.end():]

all_hosts = [(m.group(0), attr(m.group(0), "id")) for m in re.finditer(r'<div\b[^>]*data-composition-src="[^"]*"[^>]*></div>', src)]
def span(tag):
    s = float(attr(tag, "data-start")); return s, s + float(attr(tag, "data-duration"))
def zof(tag):
    m = re.search(r"z-index:\s*(\d+)", tag); return int(m.group(1)) if m else int(attr(tag, "data-track-index") or 1) + 1

done = 0
for tag, cid in all_hosts:
    if not cid or (cid.endswith("_b2") and any(i == cid[:-3] for _, i in all_hosts)): continue
    b = cid[3:] if cid.startswith("fx_") else None
    f = os.path.join(P, attr(tag, "data-composition-src"))
    if not b or not os.path.isfile(f): continue
    doc = open(f, encoding="utf-8").read()
    if f'id="{b}-s"' not in doc or f'id="{b}-b"' not in doc: continue
    if f'id="fx_{b}_b2"' in src: continue
    js0, js1 = doc.index("\n", doc.index("const DRAW=")) + 1, doc.index("// When the clip")
    lines = doc[js0:js1].split("\n")
    ra, rb = elem_html(doc, f"{b}-b")
    bpart = doc[ra:rb]
    def side(l):
        sels = re.findall(r"'([#.][\w-]+)", l)
        if not sels: return "both"
        x = sels[0]
        if x == f"#{b}-s": return "s"
        if x == f"#{b}-b": return "b"
        if x == f"#{b}": return "both"
        if x.startswith("."):
            return "b" if f'{x[1:]}' in bpart else "s"
        return "both"
    sides = [side(l) for l in lines]
    tpos = lambda l: [float(eval(x, {}, {})) for x in re.findall(r"L\(([\d.+\- ]+)\)", l)] or [float(x) for x in re.findall(r",\s*([\d.]+)\s*(?:,|\))", l)[-1:]]
    S0 = float(re.search(r"const S=([\d.]+);", doc).group(1))
    tb = min([p for l, sd in zip(lines, sides) if sd == "b" for p in tpos(l)] or [S0])
    ts = min([p for l, sd in zip(lines, sides) if sd == "s" for p in tpos(l)] or [S0])
    # ---- yellow (b) layer: new composition
    nb = f"{b}_b2"; ncid = f"fx_{b}_b2"
    dB = doc
    keep = [l for l, sd in zip(lines, sides) if sd in ("b", "both")]
    dB = dB[:js0] + "\n".join(keep) + "\n" + dB[js1:]
    # audio: each sound goes to the line whose entrance it is closest to
    def split_audio(d, want_b):
        out = []
        for m in re.finditer(r'\s*<audio\b[^>]*></audio>', d):
            st = float(attr(m.group(0), "data-start")) + S0
            is_b = abs(st + 0.1 - tb) < abs(st + 0.1 - ts)
            if is_b != want_b: out.append(m)
        for m in reversed(out): d = d[:m.start()] + d[m.end():]
        return d
    dB = split_audio(dB, True)
    dB = hide(dB, f"{b}-s")
    for a_, b_ in [(f'id="{b}"', f'id="{nb}"'), (f'id="{b}-s"', f'id="{nb}-s"'), (f'id="{b}-b"', f'id="{nb}-b"'),
                   (f"'#{b}'", f"'#{nb}'"), (f"'#{b}-s", f"'#{nb}-s"), (f"'#{b}-b", f"'#{nb}-b"),
                   (f'"{cid}"', f'"{ncid}"'), (f'id="{cid}_sfx', f'id="{ncid}_sfx'), (f"{b}-c", f"{nb}-c")]:
        dB = dB.replace(a_, b_)
    open(os.path.join(os.path.dirname(f), f"{ncid}.html"), "w", encoding="utf-8").write(dB)
    # ---- white (s) layer: the original composition
    keep = [l for l, sd in zip(lines, sides) if sd in ("s", "both")]
    dS = doc[:js0] + "\n".join(keep) + "\n" + doc[js1:]
    dS = split_audio(dS, False)
    dS = hide(dS, f"{b}-b")
    open(f, "w", encoding="utf-8").write(dS)
    # ---- hosts: relabel the white one, add the yellow one on a free track above
    sa, sb = elem_html(doc, f"{b}-s")
    lab_s = text_of(doc[sa:sb]); lab_b = text_of(bpart)
    s0, s1 = span(tag); z = zof(tag) + 1
    while any(zof(t) == z and span(t)[0] < s1 and span(t)[1] > s0 for t, _ in all_hosts): z += 1
    newS = re.sub(r'\sdata-label="[^"]*"', f' data-label="{H.escape(lab_s, quote=True)}"', tag)
    newB = re.sub(r'\sid="[^"]*"', f' id="{ncid}"', tag, count=1)
    newB = re.sub(r'\sdata-composition-id="[^"]*"', f' data-composition-id="{ncid}"', newB)
    newB = re.sub(r'\sdata-composition-src="[^"]*"', f' data-composition-src="compositions/{ncid}.html"', newB)
    newB = re.sub(r'\sdata-label="[^"]*"', f' data-label="{H.escape(lab_b, quote=True)}"', newB)
    newB = re.sub(r"z-index:\s*\d+", f"z-index:{z}", newB)
    newB = re.sub(r'\sdata-track-index="[^"]*"', f' data-track-index="{z-1}"', newB)
    src = src.replace(tag, newS + "\n      " + newB, 1)
    all_hosts.append((newB, ncid))
    done += 1
open(IDX, "w", encoding="utf-8").write(src)
print("split", done, "blocks")
