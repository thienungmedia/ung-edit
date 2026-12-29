#!/usr/bin/env python3
"""WORKED EXAMPLE (Thương hiệu Sản phẩm, 71.88 s).
Copy this file to the project, keep FONTS/BASE_CSS/helpers/sfx_tags/WRITE, and rewrite DUR, VIDEO,
scenes, PUNCH and CUES for the new video.

MẪU v2: every element anchored to its spoken word, varied motion (slides, wipes, rises, drops,
stamps), camera punch-ins on the footage, riser+impact on the MẪU title. Times in JS are ABSOLUTE
seconds on the film; helpers convert them to the scene's local clock."""
import os, sys, json

PROJ = sys.argv[1]
DUR = 71.88
TEXT_STYLE = "deep"   # deep | shadow | difference  (see references/text-styles.md)
VIDEO = "assets/video/main.mp4"   # 1080x1920 proxy made by scripts/prep.py
MEDIA_START = 0.04              # skip a black first frame from Premiere; 0 if none

FONTS = """
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-SemiBold.ttf');font-weight:600;font-style:normal}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-ExtraBold.ttf');font-weight:800;font-style:normal}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-Black.ttf');font-weight:900;font-style:normal}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-BlackItalic.ttf');font-weight:900;font-style:italic}
@font-face{font-family:'PFD';src:url('assets/fonts/PlayfairDisplay-Italic.ttf');font-weight:400 900;font-style:italic}
@font-face{font-family:'AntonVN';src:url('assets/fonts/Anton-Regular.ttf');font-weight:400;font-style:normal}
"""

BASE_CSS = """__TEXT_EXTRA__
#root{position:absolute;inset:0;overflow:hidden;font-family:'BVP',sans-serif;-webkit-font-smoothing:antialiased}
.h{opacity:0;visibility:hidden}
.ab{position:absolute;left:0;width:1080px;text-align:center}
.l1{display:block;font-weight:800;font-size:58px;line-height:1.3;color:#0A1A3A;text-transform:uppercase;letter-spacing:.01em;filter:__SH_L1__}
.key{display:inline-block;font-weight:900;font-style:italic;font-size:110px;line-height:1.32;padding:6px 34px 0;text-transform:uppercase;letter-spacing:-.015em;
  background:__KEY_GRAD__;-webkit-background-clip:text;background-clip:text;color:transparent;
  filter:__SH_KEY__}
.dark .l1{color:#fff;filter:drop-shadow(0 3px 16px rgba(0,0,0,.75))}
.dark .key{background:linear-gradient(180deg,#BFE0FF 0%,#6AAEFF 50%,#2F7BFF 100%);-webkit-background-clip:text;background-clip:text;filter:drop-shadow(0 6px 22px rgba(0,0,0,.65))}
.glass{position:absolute;background:rgba(12,16,26,.80);-webkit-backdrop-filter:blur(22px);backdrop-filter:blur(22px);border:1.5px solid rgba(255,255,255,.16);border-radius:40px;color:#fff;box-shadow:0 30px 80px rgba(0,0,0,.35)}
.pill{display:inline-flex;align-items:center;gap:18px;background:rgba(12,16,26,.82);-webkit-backdrop-filter:blur(22px);backdrop-filter:blur(22px);border:1.5px solid rgba(255,255,255,.16);border-radius:999px;color:#fff;padding:20px 44px;font-weight:800;font-size:50px;line-height:1.25;box-shadow:0 20px 60px rgba(0,0,0,.3)}
.pill.navy{background:#0A1A3A;border-color:rgba(255,255,255,.0)}
.lab{font-weight:600;font-size:30px;line-height:1.3;letter-spacing:.12em;text-transform:uppercase;color:rgba(255,255,255,.66)}
.num{font-family:'AntonVN';font-weight:400;font-variant-numeric:tabular-nums;line-height:1.05;color:#fff}
.blue{color:#4F97FF}
.serif{font-family:'PFD';font-style:italic;font-weight:600}
.col{display:flex;flex-direction:column;align-items:center;gap:20px}
.row{display:flex;align-items:center;justify-content:center;gap:20px}
.ib{display:inline-block}
"""

TEXT_PRESETS = {
    # navy shadow (sharp 3px + soft 26px) and a deeper blue key: strongest on white/grey walls
    "deep": dict(sh_l1="drop-shadow(0 2px 2px rgba(5,15,40,.35)) drop-shadow(0 6px 20px rgba(5,15,40,.35))",
                 sh_key="drop-shadow(0 3px 0 rgba(5,20,70,.55)) drop-shadow(0 10px 26px rgba(5,20,70,.45))",
                 grad="linear-gradient(180deg,#2F7BFF 0%,#1450E0 55%,#0A36A8 100%)", extra=""),
    # same navy shadow, original brighter blue
    "shadow": dict(sh_l1="drop-shadow(0 2px 2px rgba(5,15,40,.35)) drop-shadow(0 6px 20px rgba(5,15,40,.35))",
                   sh_key="drop-shadow(0 3px 0 rgba(5,20,70,.55)) drop-shadow(0 10px 26px rgba(5,20,70,.45))",
                   grad="linear-gradient(180deg,#4F97FF 0%,#1A5CF2 55%,#0B3FC4 100%)", extra=""),
    # white type in difference blend: black on white walls, white on dark, inverted colour on colour
    "difference": dict(sh_l1="drop-shadow(0 0 0 rgba(0,0,0,0))", sh_key="drop-shadow(0 0 0 rgba(0,0,0,0))", grad="none",
        extra=""".kt{mix-blend-mode:difference}
.kt .l1,.kt .key,.kt .serif,.kt .num{color:#fff!important;background:none!important;-webkit-text-fill-color:#fff;filter:none!important}
.kt svg path,.kt svg circle{stroke:#fff;fill-opacity:1}
.kt svg circle{fill:#fff}
"""),
}

def helpers(start):
    return f"""
const S={start};
const tl=gsap.timeline({{paused:true}});
const $=(s)=>document.querySelector(s);
const L=(t)=>Math.max(0,+(t-S).toFixed(3));
// soft blur pop (hook/title only)
const POP=(s,t,o={{}})=>tl.fromTo(s,{{autoAlpha:0,y:o.y??30,scale:o.s??0.9}},{{autoAlpha:1,y:0,scale:1,duration:o.d??0.4,ease:o.e??'back.out(1.7)'}},L(t));
// slide in from an offset, no blur
const IN=(s,t,o={{}})=>tl.fromTo(s,{{autoAlpha:0,x:o.x??0,y:o.y??0,scale:o.s??1,rotation:o.r??0}},{{autoAlpha:1,x:0,y:0,scale:1,rotation:0,duration:o.d??0.5,ease:o.e??'power4.out'}},L(t));
// slide out toward an offset
const OUT=(s,t,o={{}})=>tl.fromTo(s,{{autoAlpha:1,x:0,y:0}},{{autoAlpha:0,x:o.x??0,y:o.y??-60,duration:o.d??0.32,ease:'power3.in',immediateRender:false}},L(t));
// left-to-right wipe reveal
const WIPE=(s,t,d)=>{{tl.fromTo(s,{{autoAlpha:1,clipPath:'inset(0% 100% 0% 0%)'}},{{clipPath:'inset(0% 0% 0% 0%)',duration:d??0.45,ease:'power3.inOut'}},L(t));tl.set(s,{{clipPath:'none'}},L(t)+(d??0.45));}};
// rise out of its own baseline
const RISE=(s,t,d)=>{{tl.fromTo(s,{{autoAlpha:1,y:50,clipPath:'inset(0% 0% 100% 0%)'}},{{y:0,clipPath:'inset(0% 0% 0% 0%)',duration:d??0.5,ease:'power3.out'}},L(t));tl.set(s,{{clipPath:'none'}},L(t)+(d??0.5));}};
// rubber-stamp landing
const STAMP=(s,t,r)=>tl.fromTo(s,{{autoAlpha:0,scale:2.2,rotation:(r??-4)-10}},{{autoAlpha:1,scale:1,rotation:r??0,duration:0.32,ease:'back.out(1.3)'}},L(t));
// letters drop one by one
const DROP=(s,t,st)=>tl.fromTo(s,{{autoAlpha:0,y:-140}},{{autoAlpha:1,y:0,duration:0.45,ease:'bounce.out',stagger:st??0.08}},L(t));
// grow horizontally from centre
const GROW=(s,t,d)=>tl.fromTo(s,{{autoAlpha:1,scaleX:0}},{{scaleX:1,duration:d??0.45,ease:'expo.out'}},L(t));
const COUNT=(sel,to,t,d)=>{{const el=$(sel);const o={{v:0}};tl.fromTo(o,{{v:0}},{{v:to,duration:d,ease:'power3.out',onUpdate:()=>{{el.textContent=Math.round(o.v)}}}},L(t));}};
const DRAW=(sel,t,d)=>{{const p=$(sel);const Ln=Math.ceil(p.getTotalLength())+2;p.style.strokeDasharray=Ln;tl.fromTo(p,{{strokeDashoffset:Ln}},{{strokeDashoffset:0,duration:d??0.5,ease:'power2.inOut'}},L(t));}};
"""

def chev(cls, left=False, color="#1A5CF2"):
    d = "M30 8 L10 30 L30 52" if left else "M10 8 L30 30 L10 52"
    return (f'<svg class="{cls}" width="54" height="80" viewBox="0 0 40 60">'
            f'<path d="{d}" stroke="{color}" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')

CHECK_SVG = ('<svg width="64" height="64" viewBox="0 0 64 64"><circle cx="32" cy="32" r="29" fill="#1A5CF2"/>'
             '<path id="{id}" d="M18 33 L28 43 L46 23" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
PERSON = ('<svg id="{id}" class="h" width="70" height="80" viewBox="0 0 70 80"><circle cx="35" cy="20" r="16" fill="#6AAEFF"/>'
          '<path d="M6 78 C6 54 18 42 35 42 C52 42 64 54 64 78 Z" fill="#6AAEFF"/></svg>')

def letters(word, cls, style=""):
    return "".join(f'<span class="{cls} ib h" style="{style}">{c}</span>' if c != " " else '<span class="ib" style="width:.3em"></span>' for c in word)

scenes = []

# ---------------------------------------------------------------- 1 HOOK  0 – 4.70
scenes.append(("hook", 0.0, 4.70, f"""
<div id="h-a" class="ab kt" style="top:330px">
  <span class="l1">Xe</span>
  <div class="row" style="gap:6px">{chev('h-a-l')}<span id="h-a-k" class="key" style="font-size:150px">nhỏ hơn</span>{chev('h-a-r', True)}</div>
</div>
<div id="h-b" class="ab kt" style="top:330px">
  <span id="h-b-l1" class="l1 h">Mà ngồi</span>
  <div id="h-b-row" class="row h" style="gap:6px">{chev('h-b-l', True)}<span id="h-b-k" class="key" style="font-size:136px">rộng hơn</span>{chev('h-b-r')}</div>
</div>
<div id="h-c" class="ab kt" style="top:330px">
  <span id="h-c-l1" class="l1 h">Cắt giảm</span>
  <div style="position:relative;display:inline-block"><span id="h-c-k" class="key h" style="font-size:140px;background:linear-gradient(180deg,#7C8AA5,#3E4A63);-webkit-background-clip:text;background-clip:text">option</span>
  <div id="h-c-x" class="h" style="position:absolute;left:30px;right:30px;top:52%;height:14px;border-radius:7px;background:#FF3B4E;transform-origin:left center"></div></div>
</div>
<div id="h-d" class="ab kt" style="top:330px">
  <span id="h-d-l1" class="l1 h">Nhưng lại</span>
  <div class="row" style="gap:0"><span id="h-d-k" class="key h" style="font-size:100px">tăng giá trị</span>
  <svg id="h-d-up" class="h" width="78" height="110" viewBox="0 0 60 84"><path d="M30 80 L30 10 M8 32 L30 8 L52 32" stroke="#1A5CF2" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
</div>
""", """
tl.fromTo('#h-a-k',{scale:1.15},{scale:1,duration:0.55,ease:'power3.out'},0);
tl.fromTo('.h-a-l',{x:-60},{x:0,duration:0.5,ease:'power3.out'},0);
tl.fromTo('.h-a-r',{x:60},{x:0,duration:0.5,ease:'power3.out'},0);
OUT('#h-a',0.92,{y:-40});
POP('#h-b-l1',1.05,{y:20});
tl.fromTo('#h-b-row',{autoAlpha:0},{autoAlpha:1,duration:0.15},L(1.42));
tl.fromTo('#h-b-k',{scaleX:0.6},{scaleX:1,duration:0.5,ease:'back.out(2)'},L(1.42));
tl.fromTo('.h-b-l',{x:60},{x:-12,duration:0.5,ease:'power3.out'},L(1.42));
tl.fromTo('.h-b-r',{x:-60},{x:12,duration:0.5,ease:'power3.out'},L(1.42));
OUT('#h-b',2.02,{y:-40});
POP('#h-c-l1',2.15,{y:20});
WIPE('#h-c-k',2.66,0.35);
tl.fromTo('#h-c-x',{autoAlpha:1,scaleX:0},{scaleX:1,duration:0.25,ease:'power3.out'},L(2.95));
OUT('#h-c',3.08,{y:-40});
POP('#h-d-l1',3.16,{y:20});
IN('#h-d-k',3.70,{y:70,s:0.8,e:'back.out(2.2)'});
IN('#h-d-up',3.80,{y:80,e:'back.out(2)'});
OUT('#h-d',4.40,{y:-50});
"""))

# ---------------------------------------------------------------- 2 TITLE 4.70 – 9.88
scenes.append(("title", 4.70, 5.18, """
<div id="t-a" class="ab kt" style="top:330px">
  <span id="t-a-l1" class="l1 h">Nghe rất</span>
  <span id="t-a-k" class="key h" style="font-size:160px">vô lý?</span>
</div>
<div id="t-b" class="ab kt" style="top:300px">
  <span id="t-b-vin" class="l1 h" style="text-transform:none;font-size:64px;letter-spacing:.02em">Thương hiệu</span>
  <span id="t-b-vf" class="key h" style="font-size:250px;line-height:1.1;background:linear-gradient(105deg,#1A5CF2 0%,#1A5CF2 38%,#EAF3FF 48%,#FFFFFF 50%,#EAF3FF 52%,#1A5CF2 62%,#0B3FC4 100%);background-size:300% 100%;background-position:100% 0;-webkit-background-clip:text;background-clip:text">MẪU</span>
  <span id="t-b-an" class="serif h" style="display:block;margin-top:-26px;font-size:112px;color:#0A1A3A;filter:__SH_L1__">All New</span>
</div>
""", """
POP('#t-a-l1',4.75,{y:20});
POP('#t-a-k',5.20,{s:0.6,e:'back.out(2.5)'});
[5.62,5.68,5.74,5.80,5.86,5.92].forEach((t,i)=>tl.fromTo('#t-a-k',{x:i%2?14:-14},{x:i%2?-14:14,duration:0.06,ease:'none',immediateRender:false},L(t)));
tl.fromTo('#t-a-k',{x:-14},{x:0,duration:0.08,immediateRender:false},L(5.98));
OUT('#t-a',6.95,{y:-60});
RISE('#t-b-vin',7.60,0.4);
tl.fromTo('#t-b-vf',{autoAlpha:0,scale:1.6,filter:'blur(18px) __SH_KEY__'},{autoAlpha:1,scale:1,filter:'blur(0px) __SH_KEY__',duration:0.32,ease:'power4.out'},L(8.13));
tl.fromTo('#t-b-vf',{backgroundPosition:'100% 0'},{backgroundPosition:'0% 0',duration:0.7,ease:'power2.inOut',immediateRender:false},L(8.40));
WIPE('#t-b-an',8.57,0.4);
OUT('#t-b',9.62,{y:-80});
"""))

# ---------------------------------------------------------------- 3 SPECS 9.88 – 16.56
def gauge(gid, numid, labid, label):
    return f"""
<div id="{gid}" class="glass h" style="position:relative;width:420px;height:310px;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;padding-top:26px">
  <svg width="300" height="160" viewBox="0 0 300 160" style="position:absolute;top:30px;left:60px">
    <path d="M24 150 A126 126 0 0 1 276 150" stroke="rgba(255,255,255,.14)" stroke-width="16" fill="none" stroke-linecap="round"/>
    <path id="{gid}-arc" d="M24 150 A126 126 0 0 1 276 150" stroke="#3D8BFF" stroke-width="16" fill="none" stroke-linecap="round"/>
  </svg>
  <span id="{numid}" class="num" style="font-size:132px;margin-top:58px">0</span>
  <span id="{labid}" class="lab h" style="margin-top:2px">{label}</span>
</div>"""

scenes.append(("specs", 9.88, 6.68, f"""
<div id="sp-chips" class="ab col" style="top:860px;gap:16px">
  <div id="sp-c1" class="pill h"><span class="blue">1</span> PHIÊN BẢN</div>
  <div id="sp-c2" class="pill h"><span class="blue">1</span> MOTOR</div>
  <div id="sp-c3" class="pill h">DẪN ĐỘNG <span class="blue">CẦU TRƯỚC</span></div>
</div>
<div class="ab row" style="top:930px;gap:28px">
  {gauge('sp-g1','sp-n1','sp-l1','Mã lực')}
  {gauge('sp-g2','sp-n2','sp-l2','Nm · Mô-men xoắn')}
</div>
""", """
IN('#sp-c1',9.90,{x:-700});
IN('#sp-c2',10.46,{x:700});
IN('#sp-c3',11.64,{x:-700});
OUT('#sp-c1',12.30,{x:800,y:0}); OUT('#sp-c2',12.34,{x:-800,y:0}); OUT('#sp-c3',12.38,{x:800,y:0});
IN('#sp-g1',12.62,{y:420,e:'back.out(1.2)',d:0.55});
COUNT('#sp-n1',228,12.65,1.2); DRAW('#sp-g1-arc',12.65,1.2);
RISE('#sp-l1',13.47,0.35);
IN('#sp-g2',14.08,{y:420,e:'back.out(1.2)',d:0.55});
COUNT('#sp-n2',330,14.10,1.2); DRAW('#sp-g2-arc',14.10,1.2);
RISE('#sp-l2',15.11,0.35);
OUT('#sp-g1',16.20,{y:420}); OUT('#sp-g2',16.24,{y:420});
"""))

# ---------------------------------------------------------------- 4 WEIGHT 16.56 – 21.32
scenes.append(("weight", 16.56, 4.76, """
<div id="w-card" class="glass h" style="left:90px;top:290px;width:900px;height:290px;padding:30px 44px">
  <div class="lab">So với MẪU bản cũ</div>
  <div style="display:flex;align-items:center;margin-top:30px"><span style="width:190px;font-weight:800;font-size:38px;color:rgba(255,255,255,.7)">Bản cũ</span>
    <div id="w-b1" style="height:44px;width:600px;border-radius:22px;background:linear-gradient(90deg,#5B6478,#8A93A8);transform-origin:left center"></div></div>
  <div style="display:flex;align-items:center;margin-top:26px"><span style="width:190px;font-weight:800;font-size:38px">All New</span>
    <div id="w-b2" style="height:44px;width:600px;border-radius:22px;background:linear-gradient(90deg,#1A5CF2,#6AAEFF);transform-origin:left center"></div></div>
</div>
<div id="w-badge" class="h" style="position:absolute;left:540px;top:520px;background:#1A5CF2;border-radius:30px;padding:8px 34px 14px;box-shadow:0 20px 50px rgba(10,40,140,.45)">
  <span class="num" style="font-size:112px">−500 KG</span>
</div>
""", """
IN('#w-card',16.60,{y:-420,d:0.6,e:'power4.out'});
tl.fromTo('#w-b1',{scaleX:0},{scaleX:1,duration:0.6,ease:'power3.out'},L(16.95));
tl.fromTo('#w-b2',{scaleX:0},{scaleX:1,duration:0.6,ease:'power3.out'},L(17.10));
tl.fromTo('#w-b2',{scaleX:1},{scaleX:0.74,duration:0.7,ease:'power3.inOut',immediateRender:false},L(18.84));
STAMP('#w-badge',19.84,-4);
OUT('#w-card',21.00,{x:-1100,y:0,d:0.38}); OUT('#w-badge',21.00,{x:700,y:0,d:0.38});
"""))

# ---------------------------------------------------------------- 5 RANGE 21.32 – 27.92
BOLT = '<svg width="44" height="54" viewBox="0 0 44 54"><path d="M26 2 L4 32 H20 L16 52 L40 20 H24 Z" fill="#4F97FF"/></svg>'
THERMO = ('<svg width="40" height="56" viewBox="0 0 40 56"><rect x="13" y="3" width="14" height="34" rx="7" fill="none" stroke="#4F97FF" stroke-width="5"/>'
          '<circle cx="20" cy="43" r="10" fill="#4F97FF"/><rect x="17" y="18" width="6" height="22" fill="#4F97FF"/></svg>')
scenes.append(("range", 21.32, 6.60, f"""
<div id="r-a" class="ab kt" style="top:320px">
  <div class="row"><div id="r-c1" class="pill navy h">{BOLT}HỆ THỐNG ĐIỆN</div></div>
  <div class="row" style="margin-top:18px"><div id="r-c2" class="pill navy h">{THERMO}QUẢN LÝ NHIỆT</div></div>
  <span id="r-sub" class="l1 h" style="margin-top:14px;font-size:50px">Công nghệ <span style="color:#1A5CF2">mới</span></span>
</div>
<div id="r-b" class="ab kt" style="top:290px">
  <span id="r-b-l1" class="l1 h" style="font-size:50px">Lên đến hơn</span>
  <div id="r-b-row" class="row h" style="gap:18px;margin-top:-6px">
    <span id="r-n" class="num" style="font-size:230px;color:#0A1A3A;filter:__SH_L1__">0</span>
    <div style="display:flex;flex-direction:column;align-items:flex-start;gap:10px">
      <span class="num" style="font-size:110px;color:#1A5CF2;filter:__SH_L1__">KM</span>
      <svg width="130" height="62" viewBox="0 0 130 62"><rect x="3" y="3" width="112" height="56" rx="12" fill="rgba(255,255,255,.7)" stroke="#0A1A3A" stroke-width="6"/>
        <rect x="118" y="20" width="9" height="22" rx="3" fill="#0A1A3A"/>
        <rect id="r-bat" x="12" y="12" width="94" height="38" rx="6" fill="#1A5CF2" style="transform-origin:12px 31px"/></svg>
      <span id="r-sub2" class="l1 h" style="font-size:36px;line-height:1.2;text-align:left">/ 1 lần sạc</span>
    </div>
  </div>
</div>
""", """
IN('#r-c1',21.38,{x:-800});
IN('#r-c2',21.88,{x:800});
RISE('#r-sub',22.48);
OUT('#r-c1',24.40,{x:-900,y:0}); OUT('#r-c2',24.40,{x:900,y:0}); OUT('#r-sub',24.40,{y:-60});
RISE('#r-b-l1',24.73,0.4);
IN('#r-b-row',25.11,{y:120,s:0.7,e:'back.out(1.6)'});
COUNT('#r-n',500,25.15,1.2);
tl.fromTo('#r-bat',{scaleX:0},{scaleX:1,duration:1.2,ease:'power3.out'},L(25.15));
IN('#r-sub2',26.27,{x:200});
OUT('#r-b',27.58,{y:-120});
"""))

# ---------------------------------------------------------------- 6 SUSPENSION 27.92 – 33.80
scenes.append(("susp", 27.92, 6.38, """
<div id="su-h" class="ab row h" style="top:330px"><div class="pill" style="font-size:40px;padding:14px 36px;letter-spacing:.06em">HỆ THỐNG TREO</div></div>
<div id="su-a" class="glass h" style="left:90px;top:450px;width:600px;padding:28px 42px">
  <div id="su-a-l" class="lab h">Phía trước</div><div class="serif" style="font-size:88px;line-height:1.2">MacPherson</div>
</div>
<div id="su-b" class="glass h" style="left:390px;top:680px;width:600px;padding:28px 42px;text-align:right">
  <div id="su-b-l" class="lab h">Phía sau</div><div class="serif" style="font-size:88px;line-height:1.2">Đa điểm</div>
</div>
<div id="su-f" class="glass h" style="left:90px;top:420px;width:900px;padding:30px 40px 40px;text-align:center">
  <div class="lab">Phuộc thích ứng</div>
  <div class="num" style="font-size:240px;line-height:1.08;height:259px">""" + letters("FSD", "su-fl", "background:linear-gradient(180deg,#BFE0FF,#3D8BFF);-webkit-background-clip:text;background-clip:text;color:transparent;padding:0 6px") + """</div>
  <div id="su-f-sub" class="serif h" style="font-size:52px;line-height:1.25"><span class="blue">F</span>requency <span class="blue">S</span>elective <span class="blue">D</span>amping</div>
</div>
""", """
IN('#su-h',28.00,{y:-200,e:'back.out(1.6)'});
IN('#su-a',28.29,{x:-800,d:0.55});
RISE('#su-a-l',29.03,0.35);
IN('#su-b',30.16,{x:800,d:0.55});
RISE('#su-b-l',30.58,0.35);
OUT('#su-h',31.55,{y:-200}); OUT('#su-a',31.55,{x:-900,y:0}); OUT('#su-b',31.55,{x:900,y:0});
GROW('#su-f',31.92,0.5);
DROP('.su-fl',32.66,0.09);
WIPE('#su-f-sub',33.00,0.5);
OUT('#su-f',33.95,{y:-300,d:0.3});
"""))

# ---------------------------------------------------------------- 7 ROAD 33.80 – 39.25 (low on screen)
scenes.append(("road", 33.80, 6.00, """
<div id="ro-card" class="glass h" style="left:90px;top:1150px;width:900px;padding:26px 44px 30px">
  <div style="display:flex;align-items:center;justify-content:space-between;height:104px">
    <div style="width:440px"><div id="ro-l1" class="lab h">Đường bằng phẳng</div>
      <svg width="440" height="60" viewBox="0 0 440 60"><path id="ro-flat" d="M6 30 L434 30" stroke="#fff" stroke-width="10" fill="none" stroke-linecap="round" style="stroke-dasharray:1000;stroke-dashoffset:1000"/></svg></div>
    <span id="ro-r1" class="h" style="display:inline-block;font-weight:900;font-style:italic;font-size:62px;padding-right:6px">CỨNG CÁP</span>
  </div>
  <div style="height:2px;background:rgba(255,255,255,.12);margin:14px 0 16px"></div>
  <div id="ro-row2" style="display:flex;align-items:center;justify-content:space-between;height:104px">
    <div style="width:440px"><div id="ro-l2" class="lab h">Đường gồ ghề</div>
      <svg width="440" height="72" viewBox="0 6 440 88">
        <path id="ro-bump" d="M6 50 L40 50 L58 14 L76 86 L94 22 L112 78 L130 50 L170 50 L188 18 L206 82 L224 28 L242 72 L260 50 L300 50 L318 16 L336 84 L354 26 L372 74 L390 50 L434 50" stroke="rgba(255,255,255,.5)" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:2000;stroke-dashoffset:2000"/>
        <path id="ro-soft" class="h" d="M6 50 C60 50 70 36 100 36 C130 36 140 64 170 64 C200 64 210 36 240 36 C270 36 280 64 310 64 C340 64 360 50 434 50" stroke="#4F97FF" stroke-width="10" fill="none" stroke-linecap="round"/>
      </svg></div>
    <span id="ro-r2" class="h blue" style="display:inline-block;font-weight:900;font-style:italic;font-size:62px;padding-right:6px">MỀM MẠI</span>
  </div>
</div>
""", """
IN('#ro-card',33.84,{y:500,d:0.55});
WIPE('#ro-r1',34.05,0.4);
RISE('#ro-l1',35.20,0.35); DRAW('#ro-flat',35.20,0.6);
DRAW('#ro-bump',36.95,0.5);
WIPE('#ro-r2',36.95,0.4);
tl.fromTo('#ro-bump',{autoAlpha:1},{autoAlpha:0,duration:0.5,ease:'power2.inOut',immediateRender:false},L(37.50));
tl.fromTo('#ro-soft',{autoAlpha:0},{autoAlpha:1,duration:0.5,ease:'power2.inOut'},L(37.50));
RISE('#ro-l2',38.28,0.35);
OUT('#ro-card',39.45,{y:500,d:0.3});
"""))

# ---------------------------------------------------------------- 8 VALUE 39.25 – 48.00
ITEMS = [("v-i1", "Ghế thiết kế hiện đại", 42.19), ("v-i2", "Siêu êm ái", 43.75), ("v-i3", "Khoang lái gọn gàng", 45.01), ("v-i4", "Ngập tràn công nghệ", 46.59)]
rows = "".join(f'<div id="{i}" class="h" style="display:flex;align-items:center;gap:26px;height:96px">'
               + CHECK_SVG.replace("{id}", i + "-ck") + f'<span style="font-weight:800;font-size:50px">{t}</span></div>' for i, t, _ in ITEMS)
item_js = "\n".join(f"IN('#{i}',{t},{{x:-260,d:0.45}}); DRAW('#{i}-ck',{t+0.12:.2f},0.3);" for i, _, t in ITEMS)
scenes.append(("value", 39.25, 8.75, f"""
<div id="v-q" class="ab kt dark" style="top:330px">
  <span id="v-q-l1" class="l1 h">Tại sao</span>
  <span id="v-q-k" class="key h" style="font-size:116px">giá trị hơn?</span>
</div>
<div id="v-card" class="glass h" style="left:90px;top:560px;width:900px;padding:36px 50px 30px">
  <div class="lab" style="margin-bottom:10px">Vì chúng ta có</div>
  {rows}
</div>
""", f"""
RISE('#v-q-l1',39.25,0.4);
WIPE('#v-q-k',40.28,0.45);
OUT('#v-q',41.95,{{y:-140,d:0.3}});
IN('#v-card',41.01,{{x:1000,d:0.6}});
{item_js}
OUT('#v-card',47.70,{{x:1100,y:0,d:0.35}});
"""))

# ---------------------------------------------------------------- 9 REAR 48.00 – 56.08
SEAT = ('<svg width="66" height="66" viewBox="0 0 66 66"><path d="M14 58 H52" stroke="#4F97FF" stroke-width="6" stroke-linecap="round"/>'
        '<path d="M18 48 H46" stroke="#fff" stroke-width="8" stroke-linecap="round"/>'
        '<path id="re-back" d="M18 48 L10 12" stroke="#fff" stroke-width="8" stroke-linecap="round"/></svg>')
people = "".join(PERSON.replace("{id}", f"re-p{i}") for i in (1, 2, 3))
scenes.append(("rear", 48.00, 8.08, f"""
<div id="re-h" class="ab row h" style="top:320px"><div class="pill" style="font-size:40px;padding:14px 36px;letter-spacing:.06em">HÀNG GHẾ SAU</div></div>
<div class="ab col" style="top:440px;gap:18px">
  <div id="re-1" class="pill h">{SEAT}Độ ngả <span class="blue">cực tốt</span></div>
  <div id="re-2" class="pill h" style="font-size:44px">Mặt ghế dài<span id="re-2b" class="h" style="display:inline-block;padding-left:12px"> · <span class="blue">đỡ hết phần đùi</span></span></div>
  <div id="re-3" class="pill h">Sàn <span class="blue">phẳng</span></div>
</div>
<div id="re-4" class="ab h" style="top:340px">
  <div class="glass" style="position:relative;display:inline-flex;flex-direction:column;align-items:center;padding:26px 56px 30px">
    <div class="row" style="gap:16px">{people}</div>
    <div style="font-weight:800;font-size:52px;margin-top:10px">Ngồi <span class="blue">3 người</span> vẫn thoải mái</div>
  </div>
</div>
""", """
IN('#re-h',48.06,{y:-200,e:'back.out(1.6)'});
IN('#re-1',48.91,{x:-800});
tl.fromTo('#re-back',{rotation:0,transformOrigin:'18px 48px'},{rotation:-22,duration:0.8,ease:'power2.inOut'},L(49.10));
IN('#re-2',50.25,{x:800});
WIPE('#re-2b',50.95,0.45);
IN('#re-3',52.23,{x:-800});
OUT('#re-h',52.85,{y:-200}); OUT('#re-1',52.88,{x:-900,y:0}); OUT('#re-2',52.91,{x:900,y:0}); OUT('#re-3',52.94,{x:-900,y:0});
IN('#re-4',53.07,{y:300,s:0.85,e:'back.out(1.4)',d:0.55});
[53.26,53.45,53.60].forEach((t,i)=>tl.fromTo('#re-p'+(i+1),{autoAlpha:0,y:-120},{autoAlpha:1,y:0,duration:0.45,ease:'bounce.out'},L(t)));
OUT('#re-4',55.75,{y:300});
"""))

# ---------------------------------------------------------------- 10 BRAND 56.08 – 64.00
scenes.append(("brand", 56.08, 7.92, """
<div id="b-a" class="ab kt" style="top:290px">
  <div class="row"><div id="b-one" class="h" style="width:150px;height:150px;border-radius:75px;background:linear-gradient(180deg,#4F97FF,#1A5CF2);display:flex;align-items:center;justify-content:center;box-shadow:0 16px 40px rgba(26,92,242,.45)"><span class="num" style="font-size:92px">+1</span></div></div>
  <span id="b-a-l" class="l1 h" style="margin-top:14px">Điểm cộng cho</span>
  <span id="b-a-k" class="key h" style="font-size:132px;text-transform:none">Thương hiệu</span>
</div>
<div id="b-b" class="ab kt" style="top:330px">
  <span id="b-b-1" class="l1 h">Vì sự</span>
  <span id="b-b-k" class="key h" style="font-size:116px">lắng nghe</span>
  <span id="b-b-2" class="l1 h">người tiêu dùng</span>
</div>
<div id="b-c" class="ab kt" style="top:320px">
  <span id="b-c-k1" class="key h" style="font-size:108px">thực dụng hơn</span>
  <span id="b-c-l" class="l1 h">&amp; phù hợp thị trường</span>
  <div style="height:170px">""" + letters("VIỆT NAM", "b-c-ch key", "font-size:128px;padding:6px 2px 0") + """</div>
</div>
""", """
tl.fromTo('#b-one',{autoAlpha:0,scale:0.2,rotation:-180},{autoAlpha:1,scale:1,rotation:0,duration:0.6,ease:'back.out(2)'},L(57.08));
RISE('#b-a-l',57.34,0.4);
WIPE('#b-a-k',58.44,0.4);
OUT('#b-a',58.92,{x:-1000,y:0,d:0.3});
IN('#b-b-1',59.00,{x:600});
IN('#b-b-k',59.18,{s:1.8,e:'expo.out',d:0.45});
RISE('#b-b-2',59.46,0.4);
OUT('#b-b',61.22,{y:-200});
WIPE('#b-c-k1',61.50,0.45);
RISE('#b-c-l',62.28,0.4);
DROP('.b-c-ch',63.36,0.05);
OUT('#b-c',63.82,{y:-160,d:0.25});
"""))

# ---------------------------------------------------------------- 11 CTA 64.00 – end
PIN = ('<svg width="96" height="124" viewBox="0 0 96 124"><path d="M48 4 C24 4 6 22 6 46 C6 76 48 120 48 120 C48 120 90 76 90 46 C90 22 72 4 48 4 Z" fill="#1A5CF2"/>'
       '<circle cx="48" cy="46" r="16" fill="#fff"/></svg>')
PHONE = ('<svg width="62" height="62" viewBox="0 0 24 24"><path fill="#4F97FF" d="M6.6 10.8c1.4 2.8 3.8 5.1 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.6 21 3 13.4 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2z"/></svg>')
scenes.append(("cta", 64.00, DUR - 64.00, f"""
<div id="c-a" class="ab kt" style="top:330px">
  <span id="c-a-l1" class="l1 h">Để</span>
  <div class="row" style="gap:6px"><span id="c-a-k" class="key h" style="font-size:128px">kiểm chứng</span>
  <svg id="c-ckc" class="h" width="100" height="100" viewBox="0 0 64 64"><circle cx="32" cy="32" r="29" fill="#1A5CF2"/><path id="c-ck" d="M18 33 L28 43 L46 23" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
</div>
<div id="c-pin" class="ab h" style="top:470px">{PIN}</div>
<div id="c-card" class="glass h" style="left:90px;top:560px;width:900px;padding:80px 40px 44px;text-align:center">
  <div id="c-name" class="h" style="font-weight:900;font-size:54px;line-height:1.25">Thương hiệu <span class="blue">Chi nhánh</span></div>
  <div id="c-addr" class="h" style="font-weight:600;font-size:38px;line-height:1.35;color:rgba(255,255,255,.8);margin-top:10px">Địa chỉ của bạn</div>
  <div id="c-tel" class="row h" style="margin-top:22px;gap:18px">{PHONE}<span class="num" style="font-size:96px;letter-spacing:.02em">0909 000 000</span></div>
  <div class="row" style="margin-top:26px"><div id="c-btn" class="h" style="background:linear-gradient(180deg,#4F97FF,#1A5CF2);border-radius:999px;padding:22px 70px;font-weight:900;font-size:50px;letter-spacing:.04em;box-shadow:0 18px 50px rgba(26,92,242,.5)">LÁI THỬ NGAY</div></div>
</div>
""", """
RISE('#c-a-l1',64.06,0.3);
WIPE('#c-a-k',64.12,0.4);
STAMP('#c-ckc',64.42,0);
DRAW('#c-ck',64.50,0.3);
OUT('#c-a',66.40,{x:-1000,y:0,d:0.35});
IN('#c-card',67.20,{y:700,d:0.6});
tl.fromTo('#c-pin',{autoAlpha:0,y:-300},{autoAlpha:1,y:0,duration:0.55,ease:'bounce.out'},L(67.43));
RISE('#c-name',67.60,0.45);
RISE('#c-addr',68.20,0.4);
IN('#c-tel',68.60,{x:-500});
STAMP('#c-btn',69.41,0);
tl.fromTo('#c-btn',{scale:1},{scale:1.06,duration:0.45,ease:'sine.inOut',yoyo:true,repeat:5,immediateRender:false},L(69.90));
"""))

# ---------------------------------------------------------------- CAMERA punch-ins (root timeline)
# (time, scale, reset_time) — reset lands on the next cut (cuts shifted −0.04 by the media trim)
PUNCH = [(8.13, 1.07, 9.84), (12.65, 1.06, 16.52), (19.84, 1.07, 21.28), (25.15, 1.06, 27.88),
         (32.66, 1.07, 34.96), (40.28, 1.06, 42.12), (57.08, 1.06, 61.50), (63.36, 1.06, 64.68)]
punch_js = "\n".join(
    f"      tl.fromTo('#cam',{{scale:1}},{{scale:{s},duration:0.35,ease:'power3.out',immediateRender:false}},{t});\n"
    + (f"      tl.fromTo('#cam',{{scale:{s}}},{{scale:1,duration:0.45,ease:'power2.inOut',immediateRender:false}},{r});"
       if r == 61.50 else
       f"      tl.set('#cam',{{scale:1}},{r});")
    for t, s, r in PUNCH)

# ---------------------------------------------------------------- SFX
PEAK = {"pop": .12, "pop-high": .10, "pop-low": .133, "whoosh": .162, "whoosh-low": .198, "click-soft": .073,
        "key-press": .076, "ping": .324, "impact-bass-1": .073, "sparkle": .027}
LEN = {"pop": .72, "pop-high": .61, "pop-low": .80, "whoosh": .575, "whoosh-low": .70, "click-soft": .366,
       "key-press": .40, "ping": 1.32, "impact-bass-1": 2.12, "sparkle": 1.80}
VOL = {"pop": .55, "pop-high": .5, "pop-low": .55, "whoosh": .35, "whoosh-low": .35, "click-soft": .9,
       "key-press": 1.0, "ping": .45, "impact-bass-1": .28, "sparkle": .2}
CUES = [
    (0.00, "whoosh"), (1.42, "whoosh-low"), (2.15, "pop-high"), (2.66, "whoosh"), (2.95, "click-soft"), (3.70, "sparkle"),
    (5.20, "pop"),
    (8.13, "impact-bass-1", 0.5), (8.40, "sparkle", 0.3), (8.57, "whoosh-low", 0.45),
    (9.90, "whoosh"), (10.46, "whoosh-low"), (11.64, "whoosh"),
    (12.62, "pop-low"), (13.87, "ping"), (14.08, "pop-high"), (15.30, "click-soft"),
    (16.60, "whoosh-low"), (18.84, "click-soft"), (19.84, "impact-bass-1", 0.22),
    (21.38, "whoosh"), (21.88, "whoosh-low"), (25.11, "pop"), (26.35, "ping"),
    (28.00, "pop-high"), (28.29, "whoosh"), (30.16, "whoosh-low"), (31.92, "whoosh"),
    (32.70, "key-press"), (32.79, "key-press"), (32.88, "key-press"),
    (33.84, "whoosh-low"), (35.20, "click-soft"), (36.95, "pop-low"), (38.28, "click-soft"),
    (39.25, "pop"), (40.28, "whoosh"), (41.01, "whoosh-low"),
    (42.19, "click-soft"), (43.75, "key-press"), (45.01, "click-soft"), (46.59, "key-press"),
    (48.06, "pop-high"), (48.91, "whoosh"), (50.25, "whoosh-low"), (52.23, "whoosh"),
    (53.07, "pop-low"), (53.30, "key-press"), (53.49, "key-press"), (53.64, "key-press"),
    (57.08, "sparkle"), (58.44, "whoosh"), (59.18, "pop"), (61.50, "whoosh-low"), (63.36, "pop-high"),
    (64.12, "whoosh"), (64.42, "click-soft"), (67.20, "whoosh-low"), (67.43, "pop-low"), (68.60, "pop-high"), (69.41, "click-soft"),
]

# ---------------------------------------------------------------- MAP (hybrid real-estate videos)
# When the project has map.json, run `node <skill>/map/mapscene.mjs <project>` first: it writes the map
# segments and map_layer.json (root markup, root tweens, SFX cues), spliced in below. No map.json → no-op.
MAP = {"html": "", "js": "", "cues": []}
if os.path.exists(os.path.join(PROJ, "map_layer.json")):
    MAP = json.load(open(os.path.join(PROJ, "map_layer.json")))
    CUES = CUES + [tuple(c) for c in MAP["cues"]]

def sfx_tags():
    items = []
    for c in CUES:
        t, name = c[0], c[1]
        vol = c[2] if len(c) > 2 else VOL[name]
        start = max(0.0, round(t + 0.04 - PEAK[name], 3))
        items.append((start, start + LEN[name], name, vol, None))
    # riser cresting on the MẪU slam: last 2.1 s of the 10.03 s file
    items.append((6.17, 8.17, "riser", 0.3, 0.5))
    items.sort()
    lanes, out = [], []
    for n, (start, end, name, vol, mstart) in enumerate(items):
        lane = next((i for i, e in enumerate(lanes) if e <= start), None)
        if lane is None:
            lanes.append(end); lane = len(lanes) - 1
        else:
            lanes[lane] = end
        ms = f' data-media-start="{mstart}"' if mstart is not None else ''
        out.append(f'      <audio id="sfx-{n+1:02d}" class="clip" src="assets/sfx/{name}.mp3" data-start="{start}"{ms} '
                   f'data-duration="{round(end-start,3)}" data-track-index="{3+lane}" data-volume="{vol}"></audio>')
    return "\n".join(out), len(lanes)

# ---------------------------------------------------------------- WRITE
os.makedirs(os.path.join(PROJ, "compositions"), exist_ok=True)
# ---------------------------------------------------------------- AUTO TONE (pasted into the build before WRITE)
# For each kinetic-text wrapper (class "kt"), measure the footage behind its band at the moment it
# appears: bright background -> dark navy shadow (preset), dark background -> white shadow ("tone-dark").
import re as _re, subprocess as _sp
AUTO_TONE = True
TONE_THRESHOLD = 0.42      # mean luma (0-1) of the band below which the background counts as dark
TONE_CSS = """
.tone-dark .l1,.tone-dark .serif,.tone-dark .num{color:#0A1A3A;filter:drop-shadow(0 0 2px rgba(255,255,255,.95)) drop-shadow(0 2px 16px rgba(255,255,255,.85))!important}
.tone-dark .key{filter:drop-shadow(0 0 3px rgba(255,255,255,.95)) drop-shadow(0 4px 22px rgba(255,255,255,.75))!important}
"""
def band_luma(t, top, h=340):
    out = _sp.run(["ffmpeg", "-v", "info", "-hide_banner", "-ss", f"{max(0, t):.2f}", "-i", os.path.join(PROJ, VIDEO), "-frames:v", "1",
                   "-vf", f"crop=880:{h}:100:{max(0, top)},signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"],
                  capture_output=True, text=True).stderr
    m = _re.findall(r"YAVG=([\d.]+)", out)
    return (float(m[-1]) - 16) / 219 if m else 1.0
TONES = {}
def apply_tone(html, js):
    if not AUTO_TONE: return html
    def fix(m):
        wid, top = m.group(1), int(m.group(3))
        times = [float(x) for x in _re.findall(rf"'#{wid}(?:-[\w-]+)?'\s*,\s*(?:\{{[^}}]*\}}\s*,\s*\{{[^}}]*\}}\s*,\s*L\()?([\d.]+)", js)]
        times += [float(x) for x in _re.findall(rf"'#{wid}(?:-[\w-]+)?'[^;]*?L\(([\d.]+)\)", js)]
        if not times: return m.group(0)
        t0 = min(times)
        y = (band_luma(t0 + 0.25, top) + band_luma(t0 + 0.6, top)) / 2
        tone = "tone-dark" if y < TONE_THRESHOLD else "tone-light"
        TONES[wid] = (round(t0, 2), round(y, 2), tone)
        return f'<div id="{wid}" class="ab kt {tone}"{m.group(2)} style="top:{top}px'
    return _re.sub(r'<div id="([\w-]+)" class="ab kt(?: dark)?"(\s*)style="top:(\d+)px', fix, html)
scenes = [(sid, st, du, apply_tone(h, j), j) for sid, st, du, h, j in scenes]
BASE_CSS += TONE_CSS

for sid, start, dur, html, js in scenes:
    doc = f"""<template>
  <style>{FONTS}{BASE_CSS}</style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
{html}
  </div>
  <script>
  (function(){{
{helpers(start)}
{js}
    window.__timelines["{sid}"] = tl;
  }})();
  </script>
</template>
"""
    P = TEXT_PRESETS[TEXT_STYLE]
    doc = (doc.replace("__SH_L1__", P["sh_l1"]).replace("__SH_KEY__", P["sh_key"])
              .replace("__KEY_GRAD__", P["grad"]).replace("__TEXT_EXTRA__", P["extra"]))
    open(os.path.join(PROJ, "compositions", f"{sid}.html"), "w").write(doc)

hosts = "\n".join(
    f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{start}" '
    f'data-duration="{round(dur, 3)}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920"></div>'
    for sid, start, dur, *_ in scenes)
sfx, nl = sfx_tags()

index = f"""<!doctype html>
<html lang="vi">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #000; }}
      #root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
      #cam {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 0; transform-origin: 50% 45%; }}
      #footage {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
      <div id="cam">
        <video id="footage" class="clip" src="{VIDEO}" data-start="0" data-media-start="{MEDIA_START}" data-duration="{DUR}" data-track-index="0" muted playsinline></video>
      </div>
      <audio id="voice" class="clip" src="assets/audio/voice.wav" data-start="0" data-media-start="{MEDIA_START}" data-duration="{DUR}" data-track-index="2" data-volume="1"></audio>
{MAP["html"]}
      <audio id="bgm" class="clip" src="assets/bgm/bed.wav" data-start="0" data-duration="{DUR}" data-track-index="{3+nl}" data-volume="0.13"></audio>
{hosts}
{sfx}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
{punch_js}
{MAP["js"]}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open(os.path.join(PROJ, "index.html"), "w").write(index)
print("tones:", TONES)
print("scenes:", len(scenes), "sfx:", len(CUES) + 1, "sfx lanes:", nl)
