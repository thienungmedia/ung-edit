/* map3d live layer. Draws outlines, routes, pins on the baked flight, exactly on the ground, from window.MAPTRACK.
   LIVE(tl, el, D, kind, cfg): el = the block's host div (its data-start gives film time, so dragging the block keeps it glued to the map). */
const LIVE=(tl,root,hostId,D,kind,cfg)=>{
  const host=document.getElementById(hostId),T0=host?parseFloat(host.getAttribute('data-start'))||0:0,K=window.MAPTRACK,c=root.querySelector('canvas'),g=c.getContext('2d'),W=c.width,H=c.height;
  const cl=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),out3=u=>1-Math.pow(1-cl(u),3),io=u=>{u=cl(u);return u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;};
  const mc=([x,y])=>[((x+180)/360-K.origin[0])*K.K,(.5-Math.log(Math.tan(Math.PI/4+y*Math.PI/360))/(2*Math.PI)-K.origin[1])*K.K];
  let M=null;const seek=(t)=>{const f=cl((T0+t)*K.fps,0,K.m.length-1),i=Math.floor(f),j=Math.min(K.m.length-1,i+1),u=f-i;M=K.m[i].map((v,k)=>v+(K.m[j][k]-v)*u);};
  const P=([x,y])=>{const w=M[6]*x+M[7]*y+1;return [(M[0]*x+M[1]*y+M[2])/w,(M[3]*x+M[4]*y+M[5])/w];};
  const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)).join(','),col=rgb(cfg.color||'#2BE4DC');
  const trace=(pts,close)=>{g.beginPath();pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));if(close)g.closePath();};
  const len=(p)=>{let s=0;const a=[0];for(let i=1;i<p.length;i++){s+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);a.push(s);}return a;};
  const cut=(p,u)=>{const a=len(p),L=a[a.length-1]*cl(u);const r=[p[0]];for(let i=1;i<p.length;i++){if(a[i]<=L)r.push(p[i]);else{const k=(L-a[i-1])/((a[i]-a[i-1])||1);r.push([p[i-1][0]+(p[i][0]-p[i-1][0])*k,p[i-1][1]+(p[i][1]-p[i-1][1])*k]);break;}}return r;};
  const line=(pts,w,a,close,glow)=>{trace(pts,close);g.lineJoin=g.lineCap='round';if(glow){g.shadowColor=`rgba(${col},.9)`;g.shadowBlur=glow;}g.strokeStyle=`rgba(${col},${a})`;g.lineWidth=w;g.stroke();g.shadowBlur=0;};
  const ring=cfg.ring?cfg.ring.map(mc):null,path=cfg.path?cfg.path.map(mc):null,pt=cfg.at?mc(cfg.at):null,end=(t)=>1-io((t-(D-.45))/.45);
  const place=(p,a)=>root.querySelectorAll('[data-pin]').forEach(e=>{e.style.transform=`translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`;const k=e.querySelector('[data-card]');if(k){const w=(k.firstElementChild.offsetWidth||0)/2,x=cl(p[0]+(+k.dataset.dx||0),w+48,W-48-w)-p[0];k.style.left=x.toFixed(1)+'px';}});
  const draw=(t)=>{seek(t);g.clearRect(0,0,W,H);const o=end(t);
    if(kind==='zone'){const p=ring.map(P),q=[...p,p[0]];
      if(cfg.style==='net-dut'){ // a spark runs round the lot and leaves dashes, then the ground lights up
        const u=io(t/1.1),k=cut(q,u),f=out3((t-1)/.5)*o;trace(p,true);g.fillStyle=`rgba(${col},${.30*f})`;g.fill();
        g.setLineDash([26,16]);line(k,7,o,false,18);g.setLineDash([]);g.globalAlpha=.35*o;line(k,20,.35,false,0);g.globalAlpha=1;
        if(u<1&&t>0){const e=k[k.length-1],r=g.createRadialGradient(e[0],e[1],0,e[0],e[1],46);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.25,`rgba(${col},.9)`);r.addColorStop(1,`rgba(${col},0)`);g.fillStyle=r;g.fillRect(e[0]-46,e[1]-46,92,92);}
      }else{ // stacked outlines rise out of the ground
        const f=out3(t/.35)*(t<.22?(.55+.45*Math.sin(t*70)):1)*o,n=cfg.layers||5,gap=cfg.gap||11;trace(p,true);g.fillStyle=`rgba(${col},${.36*f})`;g.fill();
        for(let k=n;k>=1;k--){const r=out3((t-.35-k*.07)/.45)*o;if(r<=0)continue;const s=p.map(([x,y])=>[x,y-k*gap*r]);line(s,5.5-k*.6,(.92-k*.15)*r,true,k===1?10:0);}
        line(cut(q,io((t+.1)/.5)),8,o,false,20);}
      const l=root.querySelector('[data-pin]');if(l&&cfg.label_at)place(P(mc(cfg.label_at)));else if(l)place([p.reduce((s,v)=>s+v[0],0)/p.length,p.reduce((s,v)=>s+v[1],0)/p.length]);}
    if(kind==='route'){const p=path.map(P),u=io(t/(cfg.draw||1.2)),k=cut(p,u);line(k,16,.28*o,false,22);line(k,8,o,false,8);g.setLineDash([16,20]);g.lineDashOffset=-t*60;trace(k);g.strokeStyle=`rgba(255,255,255,${.95*o})`;g.lineWidth=3.5;g.stroke();g.setLineDash([]);}
    if(kind==='pin'){const p=P(pt),sq=Math.max(.35,Math.cos(M[8]*Math.PI/180));
      for(let k=0;k<2;k++){const u=((t*.7+k*.5)%1),a=(1-u)*o*out3(t/.3);g.beginPath();g.ellipse(p[0],p[1],14+u*62,(14+u*62)*sq,0,0,7);g.strokeStyle=`rgba(${col},${a})`;g.lineWidth=5;g.stroke();}
      g.beginPath();g.ellipse(p[0],p[1],15,15*sq,0,0,7);g.fillStyle=`rgba(255,255,255,${o*out3(t/.2)})`;g.fill();place(p);}
  };
  const s={_v:0};Object.defineProperty(s,'v',{get(){return s._v},set(v){s._v=v;draw(v);}});draw(0);tl.fromTo(s,{v:0},{v:D,duration:D,ease:'none',immediateRender:false},0);
};
