"""Travel-consultation graphics in the TALKINGHEAD design (user, 2026-12-17: learn only the caption
RHYTHM from the reference reels - their white/yellow condensed type is ugly; the look is talkinghead's).

Paste into a copy of S/engine/templates/build_flat_example.py: keep its
FONTS / BASE_CSS / TEXT_PRESETS / helpers() / sfx_tags() / AUTO TONE / WRITE, add TRAVEL_CSS to
BASE_CSS, build scenes with these functions.
- Kinetic text on the footage uses talkinghead classes: `.l1` (context line), `.key` (point, gradient +
  preset shadow), `.serif` (soft accent), wrapped in `<div class="ab kt" style="top:…">` so the
  text-style preset (deep / shadow / difference) and AUTO TONE reach it.
- Cards use `.glass` / `.pill` / `.lab` / `.num` / `.blue` exactly as talkinghead does.
Every function returns (html, js). Times are ABSOLUTE film seconds (L() converts). Anchor `t` to the
start of the spoken word, `t_out` to the end of the sentence. Ids must be unique per scene.
"""

TRAVEL_CSS = """
.key.mid{font-size:92px;line-height:1.3}
.key.big{font-size:150px}
.qpill{display:inline-flex;align-items:center;gap:22px;max-width:940px;text-align:left;font-size:46px;line-height:1.3;padding:22px 40px 22px 26px}
.qpill .qi{flex:none;width:70px;height:70px;border-radius:50%;background:#1A5CF2;display:flex;align-items:center;justify-content:center;
  font-family:'AntonVN';font-size:46px;color:#fff}
.tick{display:flex;align-items:center;gap:22px;font-weight:800;font-size:44px;line-height:1.3;color:#fff;margin:16px 0}
"""

# icons in the talkinghead palette (blue #4F97FF / #1A5CF2, navy #0A1A3A)
STAR = ('<svg class="{cls}" width="70" height="70" viewBox="0 0 24 24"><defs><linearGradient id="sg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#BFE0FF"/><stop offset="1" stop-color="#2F7BFF"/></linearGradient></defs>'
        '<path d="M12 2l3 6.9 7.5.7-5.7 5 1.7 7.4L12 18.3 5.5 22l1.7-7.4-5.7-5 7.5-.7z" fill="url(#sg)"/></svg>')
PLANE = '<svg width="64" height="64" viewBox="0 0 24 24"><path fill="#4F97FF" d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/></svg>'
THUMB = ('<svg width="120" height="120" viewBox="0 0 24 24"><path fill="#1A5CF2" d="M2 21h4V9H2v12zm20-11a2 2 0 0 0-2-2h-6.3l1-4.6v-.3'
         'c0-.4-.2-.8-.4-1.1L13.2 1 6.6 7.6C6.2 8 6 8.5 6 9v10a2 2 0 0 0 2 2h9c.8 0 1.5-.5 1.8-1.2l3-7.1.2-.7v-2z"/></svg>')
def CHECK(id): return ('<svg width="56" height="56" viewBox="0 0 64 64" style="flex:none"><circle cx="32" cy="32" r="29" fill="#1A5CF2"/>'
                       f'<path id="{id}" d="M18 33 L28 43 L46 23" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
def CROSS(id): return ('<svg width="56" height="56" viewBox="0 0 64 64" style="flex:none"><circle cx="32" cy="32" r="29" fill="#FF3B4E"/>'
                       f'<path id="{id}" d="M22 22 L42 42 M42 22 L22 42" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"/></svg>')

def _letters(word, cls):
    return "".join(f'<span class="ib h {cls}">{c}</span>' if c != " " else '<span class="ib" style="width:.28em"></span>' for c in word)

def answer(id, line1, key, t1, tk, t_out, top=330, size="mid", move="wipe", out=(0, -50)):
    """Consultant's key point: small context line + blue key words (talkinghead kinetic text).
    Key stays on ONE line (auto font-size); if it would drop under ~70 px, move words into line1.
    line1 may be '' (key alone). move: wipe | rise | left | right | drop (drop = short words only).
    Default top band (y 330) on medium shots above the head; on wide desk shots use the empty wall,
    on b-roll the calm sky/ground band - look at the frame."""
    l1 = f'<span id="{id}-l" class="l1 h">{line1}</span>' if line1 else ""
    kc = f"key {size}" if size else "key"
    # one line, always: shrink the key to fit 880 px (BVP Black Italic caps ~0.62 em per char)
    base = {"mid": 92, "big": 150}.get(size, 110)
    fs = min(base, int(880 / (0.62 * max(1, len(key)))))
    fit = f' style="font-size:{fs}px;white-space:nowrap"'
    body = _letters(key, f"{id}-k") if move == "drop" else key
    html = f'<div id="{id}" class="ab kt" style="top:{top}px">{l1}<span id="{id}-k" class="{kc}{"" if move == "drop" else " h"}"{fit}>{body}</span></div>'
    js = f"RISE('#{id}-l',{t1});" if line1 else ""
    js += {"wipe": f"WIPE('#{id}-k',{tk},0.42);", "rise": f"RISE('#{id}-k',{tk},0.5);",
           "left": f"IN('#{id}-k',{tk},{{x:-180}});", "right": f"IN('#{id}-k',{tk},{{x:180}});",
           "drop": f"DROP('.{id}-k',{tk},0.05);"}[move]
    js += f"OUT('#{id}',{t_out},{{x:{out[0]},y:{out[1]}}});"
    return html, js

def question(id, text, t, t_out, top=1240, side="left"):
    """Asker's question (off camera): dark glass pill with a blue '?' badge - reads as 'someone else
    is talking'. Text = the question shortened to its point, on the asker's own words."""
    html = (f'<div id="{id}" class="ab row" style="top:{top}px"><div id="{id}-p" class="pill qpill h">'
            f'<span class="qi">?</span><span>{text}</span></div></div>')
    dx = -220 if side == "left" else 220
    js = f"IN('#{id}-p',{t},{{x:{dx},d:0.45,e:'back.out(1.4)'}});OUT('#{id}-p',{t_out},{{x:{-dx}}});"
    return html, js

def place(id, name, t, t_out, sub=None, t_sub=None, top=760):
    """Place / experience name on b-roll: letters drop (key gradient), serif sub-line rises."""
    s = f'<span id="{id}-s" class="serif h" style="display:block;font-size:72px;margin-top:-10px;filter:__SH_L1__">{sub}</span>' if sub else ""
    html = f'<div id="{id}" class="ab kt" style="top:{top}px"><span class="key">{_letters(name, id + "-l")}</span>{s}</div>'
    js = f"DROP('.{id}-l',{t},0.05);"
    if sub: js += f"RISE('#{id}-s',{t_sub or t + 0.45});"
    js += f"OUT('#{id}',{t_out},{{y:50}});"
    return html, js

def title_stack(id, top_word, country, sub, ta, tb, tc, t_out, top=520):
    """Hook title - the peak moment: 'TOUR' (l1) / 'HÀN QUỐC' (big key, impact + shine) / 'sắp tới' (serif).
    Pair with a riser cresting on tb, impact-bass-1 on tb, sparkle on the shine, a camera punch-in."""
    html = (f'<div id="{id}" class="ab kt" style="top:{top}px"><span id="{id}-a" class="l1 h" style="font-size:72px">{top_word}</span>'
            f'<span id="{id}-b" class="key big h" style="background-size:100% 220%">{country}</span>'
            f'<span id="{id}-c" class="serif h" style="display:block;font-size:110px;margin-top:-24px;color:#0A1A3A;filter:__SH_L1__">{sub}</span></div>')
    js = (f"IN('#{id}-a',{ta},{{y:-60,d:0.4}});STAMP('#{id}-b',{tb},0);"
          f"tl.fromTo('#{id}-b',{{backgroundPosition:'0% 100%'}},{{backgroundPosition:'0% 0%',duration:0.9,ease:'power2.out',immediateRender:false}},L({tb}+0.2));"
          f"RISE('#{id}-c',{tc});OUT('#{id}',{t_out},{{y:-90}});")
    return html, js

def check_tour(id, t, t_out, top=1180):
    """'CHECK TOUR' stamp over the agency shot: navy pill button + blue thumb, stamped, then a pulse."""
    html = (f'<div id="{id}" class="ab row" style="top:{top}px"><div id="{id}-p" class="pill navy h" '
            f'style="font-size:76px;font-weight:900;font-style:italic;padding:22px 30px 22px 56px;letter-spacing:.01em">CHECK TOUR {THUMB}</div></div>')
    js = (f"STAMP('#{id}-p',{t},-4);tl.to('#{id}-p',{{scale:1.06,duration:0.18,yoyo:true,repeat:1,ease:'power1.inOut'}},L({t}+0.6));"
          f"OUT('#{id}-p',{t_out},{{x:-320}});")
    return html, js

def price_card(id, label, amount, unit, t_label, t_amount, t_out, top=1150, count_to=None):
    """Price: glass card, label (e.g. '5 NGÀY 4 ĐÊM') + Anton count-up + blue unit. Spoken price only.
    count_to: integer to count to (13990 -> '13.990')."""
    html = (f'<div id="{id}" class="glass h" style="left:140px;right:140px;top:{top}px;padding:30px 40px 34px;text-align:center">'
            f'<div id="{id}-l" class="lab h">{label}</div>'
            f'<div><span id="{id}-n" class="num" style="font-size:170px">{amount}</span>'
            f'<span class="num blue" style="font-size:90px;margin-left:10px">{unit}</span></div></div>')
    js = f"IN('#{id}',{t_label},{{y:90,d:0.5}});RISE('#{id}-l',{t_label}+0.1);"
    if count_to:
        js += (f"{{const el=$('#{id}-n');const o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{count_to},duration:0.9,ease:'power3.out',"
               f"onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString('de-DE')}}}},L({t_amount}));}}")
    js += f"OUT('#{id}',{t_out},{{x:260}});"
    return html, js

def stars(id, label, n, t, t_out, top=1180):
    """Hotel class: pill label + n blue stars popping one by one (key-press SFX per star)."""
    s = "".join(STAR.format(cls=f"{id}-s h") for _ in range(n))
    html = (f'<div id="{id}" class="ab col" style="top:{top}px"><div id="{id}-p" class="pill h">{label}</div>'
            f'<div class="row" style="gap:8px">{s}</div></div>')
    js = (f"IN('#{id}-p',{t},{{y:50}});tl.fromTo('.{id}-s',{{autoAlpha:0,scale:0,rotation:-40}},"
          f"{{autoAlpha:1,scale:1,rotation:0,duration:0.3,ease:'back.out(2.2)',stagger:0.09}},L({t}+0.3));OUT('#{id}',{t_out},{{y:60}});")
    return html, js

def tick_list(id, title, items, t_out, top=900, left=90):
    """Included / tự túc / visa documents. items: [(text, t, ok)] - each row on its own spoken word,
    drawn check (ok) or red cross (excluded). Alternate slide sides."""
    rows = "".join(f'<div id="{id}-{k}" class="tick h">{CHECK(f"{id}-c{k}") if ok else CROSS(f"{id}-c{k}")}<span>{txt}</span></div>'
                   for k, (txt, _, ok) in enumerate(items))
    html = (f'<div id="{id}" class="glass h" style="top:{top}px;left:{left}px;right:{left}px;padding:34px 46px 30px">'
            f'<div class="lab" style="margin-bottom:6px">{title}</div>{rows}</div>')
    js = f"IN('#{id}',{items[0][1]}-0.08,{{x:-180,d:0.45}});"
    js += "".join(f"IN('#{id}-{k}',{t},{{x:{-90 if k % 2 else 90},d:0.35}});DRAW('#{id}-c{k}',{t}+0.12,0.3);"
                  for k, (_, t, _) in enumerate(items))
    js += f"OUT('#{id}',{t_out},{{x:200}});"
    return html, js

def flight(id, label, value, t, t_value, t_out, top=1180):
    """Flight line ('BAY' / 'Vietnam Airlines', 'ĐÁP VIỆT NAM' / '21H'): glass card, plane glides in."""
    html = (f'<div id="{id}" class="glass h" style="left:150px;right:150px;top:{top}px;padding:26px 40px;display:flex;align-items:center;gap:28px">'
            f'<span id="{id}-pl" class="ib">{PLANE}</span><div><div id="{id}-l" class="lab h">{label}</div>'
            f'<div id="{id}-v" class="h" style="font-weight:900;font-style:italic;font-size:64px;line-height:1.25">{value}</div></div></div>')
    js = (f"IN('#{id}',{t},{{x:-260,d:0.45}});tl.fromTo('#{id}-pl',{{x:-140,y:40,rotation:25}},{{x:0,y:0,rotation:0,duration:0.6,ease:'power3.out',immediateRender:false}},L({t}));"
          f"RISE('#{id}-l',{t}+0.1);WIPE('#{id}-v',{t_value},0.4);OUT('#{id}',{t_out},{{x:260}});")
    return html, js

def money_rain(id, t, dur=1.6, n=14):
    """Banknotes falling (own SVG) for 'mọi ngân sách', 'tiết kiệm', 'trợ giá'. Hidden when done."""
    import random
    rnd = random.Random(id)
    notes = "".join(
        f'<svg class="{id}-n" style="position:absolute;left:{rnd.randint(-40,980)}px;top:-200px" width="150" height="80" viewBox="0 0 150 80">'
        f'<rect width="150" height="80" rx="8" fill="#9BD48A" stroke="#4E8F3A" stroke-width="4"/><circle cx="75" cy="40" r="20" fill="#6DB35A"/></svg>'
        for _ in range(n))
    html = f'<div id="{id}" style="position:absolute;inset:0;pointer-events:none">{notes}</div>'
    js = "".join(
        f"tl.fromTo('#{id} .{id}-n:nth-child({k+1})',{{y:0,rotation:{rnd.randint(-60,60)}}},{{y:{rnd.randint(2250,2500)},rotation:{rnd.randint(-200,200)},"
        f"duration:{dur:.2f},ease:'power1.in'}},L({t}+{k*0.06:.2f}));" for k in range(n))
    js += f"tl.set('#{id}',{{autoAlpha:0}},L({t}+{dur + n*0.06 + 0.05:.2f}));"
    return html, js
