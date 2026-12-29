"""Title lockups: 12 ways for a title to appear, learned from the preset clip of 2026-12-23. House fonts and colours.
  from lockup import CSS, JS, html, PRESETS
  html("t1", "nang-len", small="Lễ khai trương", key="Thương hiệu Mây Coffee", sub="14.10.2026", size=150) -> markup (place it yourself)
  JS (once) + LOCKUP(tl, document.getElementById("t1"), at, out)
key_at = seconds after `at` when the key word must land (the moment it is spoken); support lines follow it."""
import html as _h, os
HERE = os.path.dirname(os.path.abspath(__file__))
JS = open(os.path.join(HERE, "lockup.js")).read()
# name: (what it is, small, key, sub)
PRESETS = {
    "but-ky":     ("viết tay, chữ chính sáng dần", "write", "bloom", "chars"),
    "nang-len":   ("trồi lên từ mép che", "rise", "rise", "rise"),
    "tha-xuong":  ("chữ chính rơi xuống (giá, số tiền)", "write", "drop", "rise"),
    "luot-ngang": ("trượt ngang có nhòe chuyển động", "rise", "left", "right"),
    "gian-chu":   ("chữ giãn rồi khép lại", "flare", "track", "rise"),
    "quet-sang":  ("đốm sáng quét qua, chữ hiện theo", "write", "sweep", "right"),
    "loe-sang":   ("lóe sáng ngang rồi rõ nét", "rise", "flare", "chars"),
    "nay-chu":    ("từng chữ cái nảy ra", "pop", "pop", "pop"),
    "ghep-doi":   ("hai nửa chữ ghép lại", "write", "split", "rise"),
    "so-lon":     ("số to dập xuống, chữ trượt ra sau số", "left", "left", "bar"),
    "nhan-tem":   ("câu phụ nằm trên thanh màu", "rise", "right", "bar"),
    "ve-icon":    ("icon tự vẽ, chữ hiện sau", "rise", "rise", "chars"),
}
# vertical gradients (each letter carries its own copy), glow, bar
TONES = {
    "xanh":  ("#EAF6FF", "#8CC4FF", "#3D8BFF", "61,139,255", "#1A5CF2", "#0B3FC4"),
    "vang":  ("#FFF6D8", "#F6D47A", "#D79A2B", "240,180,70", "#D9A441", "#9A6516"),
    "trang": ("#FFFFFF", "#FFFFFF", "#D5DEEA", "255,255,255", "#FFFFFF", "#D5DEEA"),
    "cam":   ("#FFE3C2", "#FF9D45", "#F2600C", "255,130,40", "#F2700C", "#C94A00"),
    "ngoc":  ("#E6FFFB", "#6FF0E0", "#19BDB0", "40,220,205", "#12A89C", "#0A7A74"),
}
ICONS = {"nha": '<path d="M8 40 L40 12 L72 40"/><path d="M16 34 V70 H64 V34"/><path d="M33 70 V50 H47 V70"/>',
         "ghim": '<path d="M40 72 C20 48 14 40 14 30 A26 26 0 0 1 66 30 C66 40 60 48 40 72 Z"/><circle cx="40" cy="30" r="9"/>',
         "lich": '<rect x="10" y="16" width="60" height="54" rx="6"/><path d="M10 32 H70"/><path d="M26 8 V22"/><path d="M54 8 V22"/>'}
def fit(key, size, avail, font="heavy", num=""):
    """Largest size <= `size` that keeps the key word inside `avail` px (capitals count wider)."""
    import re; k = re.sub("<.*?>", "", f"{num} {key}" if num else str(key)); f = {"heavy": .67, "serif": .60, "anton": .49}[font]
    w = sum(f * (1.22 if c.isupper() else .45 if c in " .,il1'" else 1) for c in k); return min(size, int(avail / max(w, .1)))
def css(tone="xanh"):
    a, b, c, g, b1, b2 = TONES[tone]
    dark = "#10203F" if tone in ("trang", "vang") else "#fff"
    return f"""
.lk{{position:relative;display:inline-flex;flex-direction:column;align-items:flex-start;color:#fff}}
.lk.c{{align-items:center}}
.lk .row{{display:flex;align-items:center}}
.lk .ln{{position:relative;visibility:hidden;white-space:nowrap;filter:drop-shadow(0 .03em .02em rgba(0,0,0,.4)) drop-shadow(0 .06em .22em rgba(0,10,30,.55))}}
.lk .in{{display:inline-block;opacity:0;transform-origin:50% 60%}}
.lk .half{{position:absolute;left:0;top:0}}
.lk .ch{{display:inline-block;white-space:pre}}
.lk .small .ch{{font-family:'PFD';font-style:italic;font-weight:500;line-height:1.36}}
.lk .sub .ch,.lk .bar .ch{{font-family:'BVP';font-weight:600;font-style:normal;line-height:1.42}}
.lk .key .ch,.lk .num .ch{{line-height:1.34;padding:.14em .2em .06em;margin:-.14em -.2em -.06em;-webkit-background-clip:text;background-clip:text;color:transparent;background-image:linear-gradient(180deg,{a} 22%,{b} 58%,{c} 96%)}}
.lk .heavy .ch{{font-family:'BVP';font-weight:800;font-style:normal;letter-spacing:-.03em}}
.lk .serif .ch{{font-family:'PFD';font-style:italic;font-weight:700}}
.lk .anton .ch{{font-family:'AntonVN';font-weight:400;font-style:normal}}
.lk.glow .key,.lk.glow .num{{filter:drop-shadow(0 0 .12em rgba({g},.55)) drop-shadow(0 .05em .16em rgba(0,10,30,.5))}}
.lk .bar{{padding:.16em .5em .2em}}
.lk .bar .bg{{position:absolute;inset:0;border-radius:.18em;background:linear-gradient(180deg,{b1},{b2});transform-origin:0 50%;overflow:hidden}}
.lk .bar .sh{{position:absolute;top:-20%;bottom:-20%;left:-30%;width:22%;transform:skewX(-20deg);background:linear-gradient(90deg,transparent,rgba(255,255,255,.55),transparent)}}
.lk .bar .in{{position:relative;color:{dark}}}
.lk .rule .in{{height:3px;width:100%;background:linear-gradient(90deg,transparent,{b},transparent)}}
.lk .icon svg{{display:block;fill:none;stroke:{b};stroke-width:4;stroke-linecap:round;stroke-linejoin:round;overflow:visible}}
.lk .rail{{position:absolute;inset:0;opacity:0;pointer-events:none}}
.lk .hd{{position:absolute;left:0;pointer-events:none}}
.lk .star{{top:50%;width:.7em;height:.7em;margin:-.35em;background:radial-gradient(closest-side,#fff,rgba(255,255,255,.5) 22%,transparent 70%);clip-path:polygon(50% 0,56% 44%,100% 50%,56% 56%,50% 100%,44% 56%,0 50%,44% 44%)}}
.lk .orb{{top:55%;width:1.5em;height:1.2em;margin:-.6em -.75em;background:radial-gradient(closest-side,rgba(255,255,255,.95),rgba({g},.6) 35%,transparent)}}
.lk .slit{{opacity:0;left:-12%;right:-12%;top:58%;height:.08em;background:linear-gradient(90deg,transparent,#fff 30%,rgba({g},1) 50%,#fff 70%,transparent)}}
"""
FONTS = """
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-SemiBold.ttf');font-weight:600}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-ExtraBold.ttf');font-weight:800}
@font-face{font-family:'PFD';src:url('assets/fonts/PlayfairDisplay-Italic.ttf');font-weight:400 900;font-style:italic}
@font-face{font-family:'AntonVN';src:url('assets/fonts/Anton-Regular.ttf');font-weight:400}
"""
CSS = css()
def _chars(s): return "".join(f'<span class="ch" data-layout-allow-occlusion>{_h.escape(c)}</span>' for c in s)
def _ln(role, text, move, t, px, extra="", style=""):
    inner = '<i class="bg"><i class="sh"></i></i>' if move == "bar" else ""
    return f'<div class="ln {role} {extra}" data-m="{move}" data-t="{t:.3f}" style="font-size:{px:.0f}px;{style}">{inner}<span class="in">{_chars(text)}</span></div>'
def html(id, preset, small="", key="", sub="", num="", icon="", size=150, font="heavy", align="", glow=True, key_at=None, small_size=None, sub_size=None):
    _, ms, mk, mb = PRESETS[preset]
    ka = (.24 if small or num or icon else 0) if key_at is None else key_at
    ss, bs = small_size or size * .46, sub_size or size * .34
    k = _ln("key", key, mk, ka, size, font)
    out = []
    if num:   # big number on the left, words slide out from behind it
        out.append(f'<div class="row">{_ln("num", num, "slam", 0, size*2.1, "anton", "z-index:2;margin-right:.06em;")}<div>{_ln("small", small, ms, ka*.8, ss, "", "margin-bottom:-.3em;") if small else ""}{k}</div></div>')
    else:
        s = _ln("small", small, ms, 0, ss, "", f"margin:0 0 {ss*.06 if font=='anton' else -ss*.22:.0f}px {0 if align=='c' else -ss*.1:.0f}px;z-index:2;") if small else ""
        if icon:
            i = f'<div class="ln icon" data-m="draw" data-t="0" style="margin-right:{size*.16:.0f}px"><span class="in"><svg width="{size*.8:.0f}" height="{size*.8:.0f}" viewBox="0 0 80 80">{ICONS[icon]}</svg></span></div>'
            s = f'<div class="row">{i}{s}</div>'
        out += [s, k]
    if sub: out.append(_ln("bar" if mb == "bar" else "sub", sub, mb, ka + .26, bs, "", f"margin-top:{size*.02:.0f}px;"))
    return f'<div id="{id}" class="lk {align} {"glow" if glow else ""}">' + "".join(out) + "</div>"
