/* lockup: 3-beat title animation (small line -> key word -> support line). LOCKUP(tl, rootEl, at, out)
   DOM comes from lockup.py: .lk > .ln[data-m][data-t] > .in > .ch*. Everything is seek-safe; vertical gradients live on each letter. */
const LOCKUP=(tl,root,at,out)=>{
  const mix=(a,b,u)=>a+(b-a)*u,uid=root.id||'lk';let n=0;
  const PLAY=(a,b,t,d,e,fn)=>{const o={_v:a};Object.defineProperty(o,'v',{get(){return o._v},set(v){o._v=v;fn(v)}});fn(a);tl.fromTo(o,{v:a},{v:b,duration:d,ease:e||'none',immediateRender:false},t);};
  // one directional blur filter per line, used for entry and exit
  const blurOf=(el)=>{const id=uid+'-f'+(n++);root.insertAdjacentHTML('beforeend',`<svg width="0" height="0" style="position:absolute"><filter id="${id}" x="-40%" y="-40%" width="180%" height="180%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="0 0"/></filter></svg>`);
    const g=root.querySelector('#'+id+' feGaussianBlur');
    return (ax,t,d,a,b,e)=>{tl.set(el,{filter:`url(#${id})`},t);PLAY(a,b,t,d,e,v=>g.setAttribute('stdDeviation',ax==='x'?Math.max(0,v).toFixed(2)+' 0':'0 '+Math.max(0,v).toFixed(2)));if(b===0)tl.set(el,{filter:'none'},t+d);};};
  const show=(el,t,d=.12)=>tl.fromTo(el,{opacity:0},{opacity:1,duration:d,ease:'none',immediateRender:false},t);
  const clip=(ln,t,d)=>{tl.set(ln,{clipPath:'inset(-0.06em -0.3em -0.04em -0.3em)'},t);tl.set(ln,{clipPath:'none'},t+d);};
  const rail=(p,k)=>{const r=document.createElement('i');r.className='rail';r.innerHTML=`<i class="hd ${k}"></i>`;p.appendChild(r);return r;};
  const wipe=(el,t,d,head)=>{ // soft-edged reveal, left to right, with a light at the writing point
    const h=rail(el.parentNode,head);
    PLAY(-14,101,t,d,'sine.inOut',v=>{const m=v>=100?'none':`linear-gradient(98deg,#000 ${v}%,transparent ${v+13}%)`;el.style.webkitMaskImage=m;el.style.maskImage=m;h.style.transform=`translateX(${Math.min(100,Math.max(0,v+6)).toFixed(2)}%)`;});
    tl.fromTo(h,{opacity:0},{opacity:1,duration:.06,ease:'none',immediateRender:false},t+.02);tl.to(h,{opacity:0,duration:.2,ease:'none'},t+d-.06);tl.set(el,{opacity:1},t);};
  root.querySelectorAll('.ln').forEach((ln)=>{
    const el=ln.querySelector('.in'),ch=[...ln.querySelectorAll('.ch')],m=ln.dataset.m,t=at+parseFloat(ln.dataset.t),bl=blurOf(el),N=ch.length,c=(N-1)/2;
    tl.set(ln,{visibility:'visible'},t);
    if(m==='rise'||m==='drop'){clip(ln,t,.5);show(el,t,.06);tl.fromTo(el,{yPercent:m==='rise'?115:-115},{yPercent:0,duration:.5,ease:'expo.out',immediateRender:false},t);bl('y',t,.3,16,0,'power2.out');}
    else if(m==='left'||m==='right'){clip(ln,t,.55);show(el,t,.05);tl.fromTo(el,{xPercent:m==='left'?-104:104},{xPercent:0,duration:.55,ease:'expo.out',immediateRender:false},t);bl('x',t,.34,38,0,'power2.out');}
    else if(m==='write')wipe(el,t,.42,'star');
    else if(m==='sweep')wipe(el,t,.46,'orb');
    else if(m==='bloom'){tl.fromTo(el,{opacity:0,filter:'brightness(.35) blur(7px)',scale:1.05},{opacity:1,filter:'brightness(1.35) blur(0px)',scale:1,duration:.38,ease:'power2.out',immediateRender:false},t);tl.to(el,{filter:'brightness(1) blur(0px)',duration:.3,ease:'sine.out'},t+.38);}
    else if(m==='flare'){show(el,t,.05);tl.fromTo(el,{scaleX:1.3},{scaleX:1,duration:.4,ease:'expo.out',immediateRender:false},t);bl('x',t,.36,70,0,'power3.out');
      for(const s of[-1,1]){const f=rail(ln,'orb');tl.fromTo(f,{xPercent:50,opacity:1},{xPercent:s<0?-6:106,duration:.36,ease:'power2.out',immediateRender:false},t);tl.to(f,{opacity:0,duration:.16,ease:'none'},t+.24);}}
    else if(m==='track'){show(el,t,.3);ch.forEach((x,i)=>tl.fromTo(x,{x:(i-c)*26},{x:0,duration:.6,ease:'expo.out',immediateRender:false},t));bl('x',t,.3,10,0,'power2.out');}
    else if(m==='pop'){tl.set(ch,{opacity:0},t);tl.set(el,{opacity:1},t);ch.forEach((x,i)=>tl.fromTo(x,{scale:.15,opacity:0,yPercent:30},{scale:1,opacity:1,yPercent:0,duration:.34,ease:'back.out(1.7)',immediateRender:false},t+i*Math.min(.035,.34/N)));}
    else if(m==='chars'){clip(ln,t,.75);tl.set(ch,{yPercent:115},t);tl.set(el,{opacity:1},t);ch.forEach((x,i)=>tl.fromTo(x,{yPercent:115},{yPercent:0,duration:.42,ease:'expo.out',immediateRender:false},t+i*Math.min(.018,.3/N)));}
    else if(m==='slam'){show(el,t,.05);tl.fromTo(el,{scale:1.9},{scale:1,duration:.32,ease:'expo.out',immediateRender:false},t);bl('y',t,.2,18,0,'power2.out');}
    else if(m==='split'){ // the word arrives as two halves that lock together on a line of light
      const a=el.cloneNode(true),b=el.cloneNode(true);[a,b].forEach((k,i)=>{k.classList.add('half');k.setAttribute('aria-hidden','true');k.style.clipPath=i?'inset(52% -1em -1em -1em)':'inset(-1em -1em 48% -1em)';ln.appendChild(k);tl.fromTo(k,{opacity:0,x:i?34:-34,yPercent:i?46:-46},{opacity:1,x:0,yPercent:0,duration:.44,ease:'expo.inOut',immediateRender:false},t);tl.set(k,{opacity:0},t+.44);});
      tl.set(el,{opacity:1},t+.44);const f=document.createElement('i');f.className='hd slit';ln.appendChild(f);tl.fromTo(f,{opacity:0,scaleX:.1},{opacity:1,scaleX:1,duration:.24,ease:'power2.out',immediateRender:false},t+.08);tl.to(f,{opacity:0,scaleX:1.25,duration:.26,ease:'power2.in'},t+.44);}
    else if(m==='bar'){const b=ln.querySelector('.bg'),s=ln.querySelector('.sh');tl.fromTo(b,{scaleX:0},{scaleX:1,duration:.42,ease:'expo.out',immediateRender:false},t);tl.set(ch,{yPercent:130,opacity:0},t);tl.set(el,{opacity:1},t);
      ch.forEach((x,i)=>tl.fromTo(x,{yPercent:130,opacity:0},{yPercent:0,opacity:1,duration:.34,ease:'expo.out',immediateRender:false},t+.12+i*Math.min(.018,.28/N)));tl.fromTo(s,{xPercent:0},{xPercent:720,duration:.7,ease:'sine.inOut',immediateRender:false},t+.5);}
    else if(m==='line'){tl.set(el,{opacity:1},t);tl.fromTo(el,{scaleX:0},{scaleX:1,duration:.45,ease:'expo.out',immediateRender:false},t);}
    else if(m==='draw'){tl.set(el,{opacity:1},t);el.querySelectorAll('path,circle,rect,line,polyline').forEach((p,i)=>{const L=Math.ceil(p.getTotalLength())+2;p.style.strokeDasharray=L;tl.fromTo(p,{strokeDashoffset:L},{strokeDashoffset:0,duration:.45,ease:'power2.inOut',immediateRender:false},t+i*.06);});}
    // exit: short, last line first, sliding away with blur
    if(out!=null){const k=[...ln.parentNode.querySelectorAll('.ln')].indexOf(ln),d=.3,o=out-d-.04*k,s=k%2?-1:1;tl.to(ln,{x:s*90,duration:d,ease:'power3.in'},o);tl.to(ln,{opacity:0,duration:d*.7,ease:'none'},o+d*.3);bl('x',o,d,0,30,'power2.in');tl.set(ln,{visibility:'hidden'},out);}
  });
};
