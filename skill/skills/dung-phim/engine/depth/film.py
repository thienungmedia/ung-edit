"""depth film: builds an EDITABLE HyperFrames project where every word, card, photo and effect is its own root
clip (its own block in timeline), in real depth layers around a cut-out of the presenter.

Times given to the block functions are FILM seconds; inside a block's JS, time is LOCAL (0 = block start), so a block
keeps working when the user drags it. Exits are placed from the block's current length, so trimming works too.
Blocks are drawn around a canonical head: x=540, y=960 = top of the hair. follow=True moves them to the real head."""
import html as _h, json, os, re, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(HERE)
Z = {"video": 1, "fx": 2, "photo": 3, "text": 4, "text3d": 5, "matte": 6, "ui": 7, "photo-front": 8, "fx-front": 9, "text-front": 10}
DEPTH = {"video": 0, "matte": 0, "fx": -160, "photo": -120, "text": -320, "text3d": 120, "ui": 160, "photo-front": 200, "fx-front": 140, "text-front": 180}
PEAK = {"whoosh": .162, "whoosh-low": .198, "pop": .12, "pop-high": .10, "pop-low": .133, "click-soft": .073, "key-press": .076, "ping": .324, "impact-bass-1": .073, "sparkle": .027}
LEN = {"whoosh": .575, "whoosh-low": .70, "pop": .72, "pop-high": .61, "pop-low": .80, "click-soft": .366, "key-press": .40, "ping": 1.32, "impact-bass-1": 2.12, "sparkle": 1.80}
VOL = {"whoosh": .3, "whoosh-low": .32, "pop": .45, "pop-high": .4, "pop-low": .45, "click-soft": .7, "key-press": .55, "ping": .4, "impact-bass-1": .45, "sparkle": .2}

CSS = """
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-SemiBold.ttf');font-weight:600}
@font-face{font-family:'BVP';src:url('assets/fonts/BeVietnamPro-ExtraBold.ttf');font-weight:800}
@font-face{font-family:'PFD';src:url('assets/fonts/PlayfairDisplay-Italic.ttf');font-weight:400 900;font-style:italic}
@font-face{font-family:'AntonVN';src:url('assets/fonts/Anton-Regular.ttf');font-weight:400}
#root{position:absolute;inset:0;font-family:'BVP',sans-serif;-webkit-font-smoothing:antialiased}
#root *{box-sizing:border-box}
.ab{position:absolute;left:0;width:1080px;text-align:center}
.h{opacity:0}
.sm{display:block;font-weight:600;letter-spacing:-.035em;line-height:1.3;white-space:nowrap}
.key{display:inline-block;font-family:'PFD';font-style:italic;font-weight:600;letter-spacing:-.03em;line-height:1.36;padding:0 .14em;white-space:nowrap;
  -webkit-background-clip:text;background-clip:text;color:transparent}
.light .sm{color:#0A1A3A;filter:drop-shadow(0 0 14px rgba(255,255,255,.55))}
.light .key{background-image:linear-gradient(168deg,#06205F 6%,#1450E0 44%,#3D8BFF 76%,#0A36A8 100%);filter:drop-shadow(0 3px 1px rgba(5,20,70,.28)) drop-shadow(0 16px 30px rgba(5,20,70,.24))}
.darkbg .sm{color:#fff;filter:drop-shadow(0 3px 14px rgba(0,0,0,.55))}
.darkbg .key{background-image:linear-gradient(168deg,#E3F2FF 5%,#8CC4FF 45%,#3D8BFF 95%);filter:drop-shadow(0 8px 26px rgba(0,0,0,.5))}
.glassd{background:rgba(12,16,26,.84);border:1.5px solid rgba(255,255,255,.16);color:#fff;box-shadow:0 30px 70px rgba(0,0,0,.32)}
.glassl{background:rgba(250,252,255,.94);border:1.5px solid #fff;color:#0A1A3A;box-shadow:0 26px 60px rgba(6,20,60,.26)}
"""

LIB = """
const host=document.getElementById("__ID__"),AUTH=__D__,D=host?(parseFloat(host.getAttribute("data-duration"))||AUTH):AUTH;
const tl=gsap.timeline({paused:true}),$=(s)=>document.querySelector(s);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),mix=(a,b,u)=>a+(b-a)*u;
// value that runs on the timeline: PLAY(from,to,t,d,ease,fn) calls fn(v) on every seek, forward or backward
const PLAY=(a,b,t,d,e,fn)=>{const o={_v:a};Object.defineProperty(o,'v',{get(){return o._v},set(v){o._v=v;fn(v)}});fn(a);tl.fromTo(o,{v:a},{v:b,duration:d,ease:e||'none',immediateRender:false},t);};
// smear: directional motion blur that peaks at the fastest frame of the move
let fN=0;const smear=(s,ax,t,d,from,to,ease)=>{const id="__ID__-mb"+(fN++);const el=$(s);$("#root").insertAdjacentHTML('beforeend',`<svg width="0" height="0" style="position:absolute"><filter id="${id}" x="-60%" y="-60%" width="220%" height="220%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="0 0"/></filter></svg>`);
  const g=document.querySelector('#'+id+' feGaussianBlur');
  tl.set(el,{filter:`url(#${id})`},t);PLAY(from,to,t,d,ease,(v)=>g.setAttribute('stdDeviation',ax==='x'?`${Math.max(0,v).toFixed(2)} 0`:`0 ${Math.max(0,v).toFixed(2)}`));
  if(to===0)tl.set(el,{filter:'none'},t+d);};
const IN=(s,t,o={})=>{const x=o.x||0,y=o.y||0,d=o.d||.5;tl.fromTo(s,{x,y,scale:o.s??1,rotation:o.r||0,opacity:0},{x:0,y:0,scale:1,rotation:0,duration:d,ease:o.e||'expo.out'},t);tl.to(s,{opacity:1,duration:Math.min(.16,d*.4),ease:'none'},t);
  if(x||y)smear(s,Math.abs(x)>Math.abs(y)?'x':'y',t,d*.62,o.b??34,0,'power2.out');};
const OUT=(s,o={})=>{const d=o.d||.26,t=Math.max(0,D-(o.lead||0)-d);const x=o.x||0,y=o.y||0;tl.to(s,{x,y,scale:o.s??1,duration:d,ease:'power3.in'},t);tl.to(s,{opacity:0,duration:d*.6,ease:'none'},t+d*.4);
  if(x||y)smear(s,Math.abs(x)>Math.abs(y)?'x':'y',t,d,0,o.b??40,'power2.in');};
const DRAW=(s,t,d,e)=>{const p=$(s),n=Math.ceil(p.getTotalLength())+2;p.style.strokeDasharray=n;tl.fromTo(p,{strokeDashoffset:n},{strokeDashoffset:0,duration:d||.6,ease:e||'power2.inOut'},t);};
"""


class Film:
    def __init__(self, proj, dur, video="assets/video/main.mp4", tone="light", voice="assets/audio/voice.wav", bgm=None, bgm_vol=.13):
        self.p, self.dur, self.video, self.tone, self.voice, self.bgm, self.bgm_vol = proj, dur, video, tone, voice, bgm, bgm_vol
        self.blocks, self.cam, self.cues, self.n = [], [], [], {}
        os.makedirs(f"{proj}/compositions", exist_ok=True)
        for d in ("fonts", "sfx"):
            shutil.copytree(f"{SKILL}/assets/{d}", f"{proj}/assets/{d}", dirs_exist_ok=True)
        js = os.path.join(proj, "assets/matte.json")
        self.mattes = json.load(open(js)) if os.path.exists(js) else []
        hj = os.path.join(proj, "assets/head.json")
        self.head = json.load(open(hj)) if os.path.exists(hj) else []

    # ---- core
    def block(self, layer, label, start, end, body, js, depth=None, follow=True, group=None, cls=None, kind=None):
        base = (kind or layer).replace("-", "")
        self.n[base] = self.n.get(base, 0) + 1
        bid = f"{base}{self.n[base]}"; d = round(end - start, 3)
        doc = (f'<template>\n  <style>{CSS}</style>\n  <div id="root" data-composition-id="{bid}" data-width="1080" data-height="1920">'
               f'<div class="{cls or ("light" if self.tone == "light" else "darkbg")}">\n{body}\n  </div></div>\n  <script>\n  (function(){{\n{LIB}\n{js}\n'
               f'    window.__timelines=window.__timelines||{{}};window.__timelines["{bid}"]=tl;\n  }})();\n  </script>\n</template>\n')
        doc = doc.replace("__ID__", bid).replace("__D__", str(d))
        open(f"{self.p}/compositions/{bid}.html", "w").write(doc)
        self.blocks.append(dict(id=bid, layer=layer, label=label, s=round(start, 3), d=d, z=DEPTH[layer] if depth is None else depth,
                                follow=("540,960," + ("0.4,1" if layer == "text" else "0.5,0.6" if layer == "ui" else "1,1") if follow is True else follow), group=group))
        return bid

    def camera(self, t, z=0, x=0, y=0, e="io"):
        """z: push in (+), px. x,y: aim point relative to the frame centre. e: ease INTO this key (io/out/in/sine/lin)."""
        self.cam.append(dict(t=round(t, 3), z=z, x=x, y=y, e=e))

    def sfx(self, t, name, vol=None): self.cues.append((t, name, vol))

    # ---- text
    def title(self, start, end, small, key, key_t=None, size=300, small_size=66, top=None, layer="text", frm="x", label=None, depth=None, follow=True, tone=None, sfx="whoosh"):
        """Small line + one huge serif word behind the head. key_t = film time the key word is SPOKEN."""
        k = max(0, (key_t if key_t is not None else start) - start)
        top = 960 - int(size * .80) - (small_size if small else 0) if top is None else top
        x, y = {"x": (260, 0), "-x": (-260, 0), "y": (0, 170), "-y": (0, -170)}[frm]
        sm = f'<span id="a" class="sm h" style="font-size:{small_size}px;margin-bottom:{-int(size*.27)}px">{small}</span>' if small else ""
        body = f'  <div class="ab" style="top:{top}px">{sm}<div id="b" class="h"><span class="key" style="font-size:{size}px">{key}</span></div></div>'
        js = (f"IN('#a',0,{{x:{-x or 0},y:{-y//3 if y else 0},d:.42,b:22}});OUT('#a',{{x:{x//2},y:{y//2},lead:.03}});" if small else "")
        js += f"IN('#b',{k:.3f},{{x:{x},y:{y},s:.94,d:.55,b:46}});OUT('#b',{{x:{-x//2},y:{-y//2},b:50}});"
        if sfx: self.sfx(start + k, sfx)
        return self.block(layer, label or re.sub("<.*?>", "", key), start, end, body, js, depth=depth, follow=follow, cls=tone)

    def lockup(self, start, end, preset, small="", key="", sub="", key_t=None, left=80, top=260, size=150, colors="xanh", sfx="whoosh", layer="text", **k):
        """2-3 line title from engine/text (12 presets, see references/titles.md). key_t = film time the key word is SPOKEN."""
        import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "text")); import lockup as LK
        size = LK.fit(key, size, 1040 - left, k.get("font", "heavy"), k.get("num", ""))
        u = f"lk{sum(self.n.values())}"; kt = None if key_t is None else max(0, key_t - start)
        body = f'<style>{LK.css(colors)}</style><div style="position:absolute;left:{left}px;top:{top}px">{LK.html(u, preset, small, key, sub, size=size, **({} if kt is None else dict(key_at=kt)), **k)}</div>'
        if sfx: self.sfx(start + (.24 if kt is None else kt), sfx)
        return self.block(layer, re.sub("<.*?>", "", key), start, end, body, f'{LK.JS}\nLOCKUP(tl,document.getElementById("{u}"),0,D);', kind="lockup")

    def ring_word(self, start, end, word, angle, radius=325, size=80, cy=1020, dim_at=None, label=None, depth=None):
        """A word riding the ring around the head. angle: degrees clockwise from the top. dim_at: film time it steps back."""
        body = ('  <div id="r" class="h" style="position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:540px %dpx">'
                '<svg width="1080" height="1920" style="overflow:visible"><path id="__ID__-p" fill="none" d="M%d %d A%d %d 0 1 1 %d %d A%d %d 0 1 1 %d %d"/>'
                '<text font-family="BVP" font-weight="800" font-size="%d" letter-spacing="-2" fill="%s" text-anchor="middle"><textPath href="#__ID__-p" startOffset="50%%">%s</textPath></text></svg></div>'
                % (cy, 540, cy + radius, radius, radius, 540, cy - radius, radius, radius, 540, cy + radius, size, "#0A1A3A" if self.tone == "light" else "#fff", _h.escape(word)))
        a0 = angle + 38
        js = f"tl.fromTo('#r',{{rotation:{a0},scale:1.22,filter:'blur(16px)'}},{{rotation:{angle},scale:1,filter:'blur(0px)',duration:.55,ease:'expo.out'}},0);tl.to('#r',{{opacity:1,duration:.12,ease:'none'}},0);"
        js += f"tl.to('#r',{{rotation:{angle-9},duration:Math.max(.1,D-.55),ease:'none'}},.55);"
        if dim_at is not None:
            js += f"tl.to('#r',{{opacity:.2,filter:'blur(4px)',duration:.3,ease:'power2.inOut'}},{dim_at-start:.3f});"
        js += "tl.to('#r',{opacity:0,duration:.16,ease:'none'},Math.max(0,D-.16));"
        self.sfx(start, "whoosh", .2)
        return self.block("text3d", label or word, start, end, body, js, depth=depth, kind="ring")

    # ---- UI
    def search(self, start, end, text, typed_by, top=1270, button="Tìm"):
        body = (f'  <div id="u" class="h glassl" style="position:absolute;left:110px;top:{top}px;width:860px;height:124px;border-radius:62px;display:flex;align-items:center;padding:0 14px 0 40px;gap:22px">'
                '<svg width="44" height="44" viewBox="0 0 44 44"><circle cx="18" cy="18" r="13" fill="none" stroke="#5A6785" stroke-width="5"/><path d="M28 28 L40 40" stroke="#5A6785" stroke-width="5" stroke-linecap="round"/></svg>'
                '<span style="flex:1;font-weight:600;font-size:42px;white-space:nowrap;overflow:hidden;line-height:1.5"><span id="tx"></span><i id="cr" style="display:inline-block;width:4px;height:48px;background:#1A5CF2;vertical-align:-9px;margin-left:4px"></i></span>'
                f'<span id="bt" style="height:96px;padding:0 42px;border-radius:48px;background:linear-gradient(100deg,#8CC4FF,#1A5CF2 70%);color:#fff;font-weight:800;font-size:38px;display:flex;align-items:center">{button}</span></div>')
        d = max(.3, typed_by - start - .16)
        js = (f"const T=Array.from({json.dumps(text, ensure_ascii=False)});IN('#u',0,{{y:150,d:.5}});"
              f"PLAY(0,T.length,.16,{d:.3f},'none',(v)=>{{$('#tx').textContent=T.slice(0,Math.round(v)).join('');}});"
              f"PLAY(0,{end-start:.3f},0,{end-start:.3f},'none',(v)=>{{$('#cr').style.opacity=(v*2%1)<.55?1:0;}});"
              f"tl.to('#bt',{{scale:.92,duration:.08,yoyo:true,repeat:1,ease:'power2.inOut'}},{d+.2:.3f});OUT('#u',{{y:120}});")
        n = max(3, int(d / .13))
        for i in range(n): self.sfx(start + .16 + d * i / n, "key-press", .22)
        self.sfx(start + d + .2, "click-soft")
        return self.block("ui", "Ô tìm kiếm", start, end, body, js, kind="search")

    def toggle(self, start, end, left, right, flip_t, top=1270):
        w = 330
        body = (f'  <div id="u" class="h glassd" style="position:absolute;left:{540-w-10}px;top:{top}px;width:{2*w+20}px;height:128px;border-radius:64px">'
                f'<div id="th" style="position:absolute;left:10px;top:9px;width:{w}px;height:107px;border-radius:54px;background:linear-gradient(100deg,#8CC4FF,#1A5CF2 70%)"></div>'
                f'<span style="position:absolute;left:10px;width:{w}px;top:0;line-height:124px;text-align:center;font-weight:800;font-size:44px">{left}</span>'
                f'<span style="position:absolute;right:10px;width:{w}px;top:0;line-height:124px;text-align:center;font-weight:800;font-size:44px">{right}</span></div>')
        f = flip_t - start
        js = (f"IN('#u',0,{{y:150,d:.5}});tl.to('#th',{{x:{w-3},duration:.42,ease:'expo.inOut'}},{max(0, f-.16):.3f});"
              f"tl.to('#th',{{scaleX:1.12,duration:.16,yoyo:true,repeat:1,ease:'sine.inOut'}},{max(0, f-.12):.3f});OUT('#u',{{y:120}});")
        self.sfx(start, "pop-low", .3); self.sfx(flip_t, "click-soft")
        return self.block("ui", f"Nút gạt {left} → {right}", start, end, body, js, kind="toggle")

    def html(self, layer, label, start, end, body, js, **k):
        """Anything custom (gauges, cards, checklists...). Local time; use IN / OUT / DRAW / PLAY."""
        return self.block(layer, label, start, end, body, js, **k)

    # ---- effects around the body (two halves: behind and in front of the presenter; one group = moves together)
    def arc(self, start, end, radius=350, cy=1330, draw=.7):
        body = (f'  <svg width="1080" height="1920" style="overflow:visible"><defs><linearGradient id="__ID__-g" x1="0" x2="1"><stop offset="0" stop-color="#DDF0FF"/><stop offset=".5" stop-color="#6AAEFF"/><stop offset="1" stop-color="#1450E0"/></linearGradient></defs>'
                f'<g id="g" style="filter:drop-shadow(0 0 16px rgba(61,139,255,.55))"><path id="p" d="M{540-radius} {cy} A{radius} {radius} 0 0 1 {540+radius} {cy}" fill="none" stroke="url(#__ID__-g)" stroke-width="26" stroke-linecap="round"/>'
                f'<circle id="c" r="23" fill="#fff" cx="{540-radius}" cy="{cy}"/></g></svg>')
        js = (f"DRAW('#p',0,{draw},'power3.inOut');PLAY(0,1,0,{draw},'power3.inOut',(v)=>{{const a=Math.PI*(1-v);$('#c').setAttribute('cx',540+{radius}*Math.cos(a));$('#c').setAttribute('cy',{cy}-{radius}*Math.sin(a));}});"
              "tl.to('#g',{opacity:0,duration:.24,ease:'power2.in'},Math.max(0,D-.24));")
        return self.block("fx", "Vòng cung sáng", start, end, body, js, kind="arc")

    def ribbon(self, start, end, cy=1300, radius=520, height=760, turns=1.7, width=118, label="Dải kính"):
        g = f"ribbon{self.n.get('ribbonb', 0)}"
        for side, layer in (("b", "fx"), ("f", "fx-front")):
            body = '  <canvas id="cv" width="1080" height="1920" style="position:absolute;inset:0;width:1080px;height:1920px;filter:drop-shadow(0 18px 26px rgba(6,40,120,.22));opacity:.9"></canvas>'
            js = f"""
const g=$('#cv').getContext('2d'),N=520,FRONT={'true' if side == 'f' else 'false'};let a0=0,a1=0,spin=0;
const pt=(u)=>{{const a=u*Math.PI*2*{turns}+spin-.9,r={radius}*(.72+.38*(1-u));const w={width}*Math.pow(Math.sin(Math.PI*clamp((u-a0)/Math.max(.001,a1-a0),0,1)),.35)*(1-.45*u);return {{x:540+r*Math.cos(a),y:{cy}+{height}*(.42-u)+r*.24*Math.sin(a),f:Math.sin(a),a,w}};}};
const paint=()=>{{g.clearRect(0,0,1080,1920);if(a1<=a0)return;const top=[],bot=[];
 for(let i=0;i<N;i++){{const u=mix(a0,a1,i/N),v=mix(a0,a1,(i+1)/N),p=pt(u),q=pt(v+(a1-a0)/N*.5);if((p.f>=0&&p.y>1235)!==FRONT)continue; // never in front of the face: above the chest it always runs behind
  const l=.5+.5*Math.sin(p.a*2.1+1.1),R=mix(28,205,l*l),G=mix(104,234,l),B=255;const gr=g.createLinearGradient(0,p.y-p.w/2,0,p.y+p.w/2);const c=(k,al)=>`rgba(${{Math.round(mix(R,255,k))}},${{Math.round(mix(G,255,k))}},${{B}},${{al}})`;
  gr.addColorStop(0,c(.85,1));gr.addColorStop(.1,c(.12,1));gr.addColorStop(.55,c(.3,1));gr.addColorStop(.9,c(0,1));gr.addColorStop(1,c(.75,1));
  g.fillStyle=gr;g.beginPath();g.moveTo(p.x,p.y-p.w/2);g.lineTo(q.x,q.y-q.w/2);g.lineTo(q.x,q.y+q.w/2);g.lineTo(p.x,p.y+p.w/2);g.closePath();g.fill();}}}};
PLAY(0,1,0,.95,'power2.out',(v)=>{{a1=v;paint();}});PLAY(0,1,Math.max(.95,D-.42),.42,'power2.in',(v)=>{{a0=v;paint();}});PLAY(0,-.9,0,D,'none',(v)=>{{spin=v;paint();}});
"""
            self.block(layer, label + (" (trước)" if side == "f" else " (sau)"), start, end, body, js, group=g, depth=0, kind="ribbon" + side)
        self.sfx(start, "whoosh-low"); self.sfx(start + .5, "sparkle", .14)

    def orbit(self, start, end, images, cy=1290, rx=390, ry=70, card=(230, 290), turns=.55, label="Ảnh bay quanh"):
        """images: project-relative paths of the user's own pictures/frames."""
        g = f"orbit{self.n.get('orbitb', 0)}"; n = len(images); w, h = card
        for side, layer in (("b", "photo"), ("f", "photo-front")):
            body = "\n".join(f'  <div class="c" style="position:absolute;left:{540-w//2}px;top:{cy-h//2}px;width:{w}px;height:{h}px;border-radius:26px;overflow:hidden;border:4px solid rgba(255,255,255,.92);box-shadow:0 22px 46px rgba(5,15,40,.35);opacity:0">'
                             f'<img src="{im}" alt="" style="width:100%;height:100%;object-fit:cover;display:block"></div>' for im in images)
            js = f"""
const C=[...document.querySelectorAll('.c')],FRONT={'true' if side == 'f' else 'false'};let e=0,x=0;
const put=()=>C.forEach((el,i)=>{{const k=clamp(e*1.5-i*.12,0,1),kk=1-Math.pow(1-k,3),a=(i/{n}+x)*Math.PI*2+.9+(1-kk)*-1.3,f=Math.cos(a),s=mix(.52,1,(f+1)/2)*mix(.4,1,kk)*(1-.25*q);
  el.style.transform=`translate(${{(Math.sin(a)*{rx}*mix(.3,1,kk)).toFixed(1)}}px,${{(f*{ry}+(1-kk)*120).toFixed(1)}}px) rotateY(${{(-Math.sin(a)*24).toFixed(1)}}deg) scale(${{s.toFixed(3)}})`;
  el.style.zIndex=Math.round(f*100)+100;el.style.opacity=((f>=0)===FRONT)?(kk*(1-q)*mix(.8,1,(f+1)/2)).toFixed(3):0;}});let q=0;
PLAY(0,1,0,.7,'none',(v)=>{{e=v;put();}});PLAY(0,{turns},0,D,'sine.out',(v)=>{{x=v;put();}});PLAY(0,1,Math.max(0,D-.24),.24,'power2.in',(v)=>{{q=v;put();}});
"""
            self.block(layer, label + (" (trước)" if side == "f" else " (sau)"), start, end, body, js, group=g, depth=60 if side == "f" else -60, kind="orbit" + side)
        self.sfx(start, "whoosh-low", .26)

    def rise(self, start, end, top=1180, label="Đường đi lên"):
        """A rising glowing line behind the presenter. Decorative: no numbers, no axis."""
        pts = [(-20, 420), (110, 372), (220, 392), (350, 280), (470, 306), (610, 190), (740, 214), (880, 86), (1100, 10)]
        line = "M" + " L".join(f"{x} {y}" for x, y in pts)
        body = (f'  <svg id="s" width="1080" height="560" viewBox="0 0 1080 560" style="position:absolute;left:0;top:{top}px;overflow:visible"><defs><linearGradient id="__ID__-a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1F6BFF" stop-opacity=".62"/><stop offset="1" stop-color="#1F6BFF" stop-opacity="0"/></linearGradient></defs>'
                f'<path id="f" d="{line} L1100 560 L-20 560 Z" fill="url(#__ID__-a)"/><path id="l" d="{line}" fill="none" stroke="#1450E0" stroke-width="12" stroke-linejoin="round" stroke-linecap="round" style="filter:drop-shadow(0 0 14px rgba(31,107,255,.8))"/></svg>')
        js = "DRAW('#l',0,.75,'power3.inOut');PLAY(100,0,0,.75,'power3.inOut',(v)=>{$('#f').style.clipPath=`inset(0 ${v}% 0 0)`;});tl.to('#s',{opacity:0,duration:.24,ease:'power2.in'},Math.max(0,D-.24));"
        return self.block("fx", label, start, end, body, js, follow="540,960,0,1", kind="rise")

    # ---- write index.html
    def write(self):
        esc = lambda s: _h.escape(str(s), quote=True)
        J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
        # the take is split where a cut-out starts or ends; each piece = picture + cut-out + voice in one group,
        # so the user can cut, move or grade it in the timeline and the three stay together
        ms = sorted((m["start"], min(m["end"], self.dur), m["src"]) for m in self.mattes if m["start"] < self.dur)
        parts, t = [], 0.0
        for a, b, src in ms:
            if a > t + .02: parts.append((t, a, None))
            parts.append((a, b, src)); t = b
        if t < self.dur - .02: parts.append((t, self.dur, None))
        if not ms: parts = [(0.0, self.dur, None)]
        parts[-1] = (parts[-1][0], self.dur, parts[-1][2])
        v, voices = [], []
        for i, (a, b, src) in enumerate(parts):
            n = i + 1; g = f' data-tn-group="take{n}"'; tm = f'data-start="{round(a,3)}" data-duration="{round(b-a,3)}"'
            v.append(f'      <video id="footage{n}" data-label="{esc(os.path.basename(self.video))}" data-tn-layer="video"{g} data-depth="0" class="clip" src="{self.video}" {tm} data-media-start="{round(a,3)}" data-track-index="0" style="z-index:10" muted playsinline></video>')
            if src: v.append(f'      <video id="matte{n}" data-label="Người (tách nền)" data-tn-layer="matte"{g} data-depth="0" class="clip" src="{src}" {tm} data-media-start="0" data-track-index="{Z["matte"]*10}" style="z-index:{Z["matte"]*10}" muted playsinline></video>')
            voices.append(f'      <audio id="voice{n}" data-label="Giọng nói" data-tn-layer="voice"{g} class="clip" src="{self.voice}" {tm} data-media-start="{round(a,3)}" data-track-index="201" data-volume="1"></audio>')
        busy = {}   # blocks of one layer that overlap in time get their own track (higher = drawn on top), like a real edit
        for b in sorted(self.blocks, key=lambda b: b["s"]):
            L = busy.setdefault(b["layer"], [])
            k = next((i for i, e in enumerate(L) if e <= b["s"] + 1e-6), len(L))
            if k == len(L): L.append(0)
            L[k] = b["s"] + b["d"]; b["track"] = Z[b["layer"]] * 10 + k
        for b in self.blocks:
            grp = f' data-tn-group="{b["group"]}"' if b["group"] else ""
            fol = f' data-follow="{b["follow"]}"' if b["follow"] else ""
            v.append(f'      <div id="{b["id"]}" data-label="{esc(b["label"])}" data-tn-layer="{b["layer"]}" data-depth="{b["z"]}"{fol}{grp} data-composition-id="{b["id"]}" data-composition-src="compositions/{b["id"]}.html" '
                     f'data-start="{b["s"]}" data-duration="{b["d"]}" data-track-index="{b["track"]}" data-track-kind="graphics" data-width="1080" data-height="1920" data-layout-allow-overflow data-layout-allow-overlap style="z-index:{b["track"]}"></div>')
        v += voices
        if self.bgm: v.append(f'      <audio id="bgm" data-label="Nhạc nền" data-tn-layer="music" class="clip" src="{self.bgm}" data-start="0" data-duration="{self.dur}" data-track-index="202" data-volume="{self.bgm_vol}"></audio>')
        lib = os.path.join(self.p, "assets/sfx/sfx.json")   # extra sounds
        for n, (pk, ln) in (json.load(open(lib)) if os.path.exists(lib) else {}).items(): PEAK.setdefault(n, pk); LEN.setdefault(n, ln); VOL.setdefault(n, .3)
        lanes, items = [], []
        for t, n, vol in self.cues:
            if n == "riser": items.append((max(0, t - 2), n, vol or .26, 2.0, .5))   # t = the slam it builds to
            else: items.append((max(0, round(t + .04 - PEAK[n], 3)), n, vol or VOL[n], LEN[n], 0))
        for i, (s, n, vol, L, ms) in enumerate(sorted(items)):
            L = min(L, self.dur - s)
            if L <= .05: continue
            k = next((k for k, e in enumerate(lanes) if e <= s), None)
            if k is None: lanes.append(0); k = len(lanes) - 1
            lanes[k] = s + L
            m = f' data-media-start="{ms}"' if ms else ""
            v.append(f'      <audio id="sfx{i+1:02d}" data-label="{n}" data-tn-layer="sfx" class="clip" src="assets/sfx/{n}.mp3" data-start="{round(s,3)}"{m} data-duration="{round(L,3)}" data-track-index="{203+k}" data-volume="{vol}"></audio>')
        nl = "\n"
        doc = f"""<!doctype html>
<html lang="vi">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #000; }}
      #root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; }}
      #root > video, #root > div {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }}
      #root > video {{ object-fit: cover; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{self.dur}" data-width="1080" data-height="1920">
{nl.join(v)}
    </div>
    <script id="tn-cam" type="application/json">{J(sorted(self.cam, key=lambda k: k["t"]))}</script>
    <script id="tn-head" type="application/json">{J(self.head)}</script>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
    <script id="tn-cam-runtime">
{open(os.path.join(HERE, "cam.js")).read()}
    </script>
  </body>
</html>
"""
        open(f"{self.p}/index.html", "w").write(doc)
        print(f"blocks {len(self.blocks)}, camera keys {len(self.cam)}, sfx {len(self.cues)} on {len(lanes)} lanes")
