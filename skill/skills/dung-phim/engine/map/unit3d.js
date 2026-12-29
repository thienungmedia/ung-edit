/* One apartment pulled out of the tower. Called by building3d.js. Unit axes: u along the long facade, v from the corridor (0) to the facade (d).
 B.cut = {t, floor, close?}; B.plan = {units:[{x,y,w,d,out,color,rooms:[{type,r:[u,v,w,d]}],windows?,doors?}], image?}
 B.units = [{unit:i, t, end, sign:["CĂN 2 PN","68 m²"], scale, view:{t,end,length,spread,color}}] */
window.UNIT3D=(T,B,X)=>{ // X: {scene, ang, x0,y0,w,d, z(cut height), foot, mats, cl, io, map}
 const {ang,x0,y0,z,cl,io}=X,OPEN=new Set(["khach","bep","sanh"]),FL={khach:"#e4d9c8",bep:"#dcd8d0",ngu:"#c79a68",wc:"#b9c6cf",logia:"#8d9a94",sanh:"#e4dccf",kho:"#cfcac0"};
 const std=(c,o={})=>new T.MeshStandardMaterial({color:c,roughness:.8,...o}),M={wall:std("#f6f3ec"),edge:std("#d9d4c8"),wood:std("#8a5c36"),white:std("#fbfaf6"),sheet:std("#8fb2cf"),sofa:std("#6f7f92"),rug:std("#b9d3de"),dark:std("#3a3d44"),green:std("#4f9a4c"),glass:std("#9fd3ee",{transparent:true,opacity:.45}),stone:std("#e8e6e1")};
 const w2=(x,y)=>[Math.cos(ang)*x-Math.sin(ang)*y,Math.sin(ang)*x+Math.cos(ang)*y];
 // walls of a set of rooms: shared edges once, open between living spaces, doors cut automatically
 const wallsOf=(U)=>{const R=U.rooms,out=[],eps=.06,sides=[];
  R.forEach((a,i)=>{const [u,v,w,d]=a.r;[["h",v,u,u+w],["h",v+d,u,u+w],["v",u,v,v+d],["v",u+w,v,v+d]].forEach(s=>sides.push({o:s[0],c:s[1],a:s[2],b:s[3],i}));});
  const lines={};sides.forEach(s=>{const k=Object.keys(lines).find(k=>k[0]===s.o&&Math.abs(+k.slice(1)-s.c)<eps)||(s.o+s.c);(lines[k]=lines[k]||[]).push(s);});
  const doors=(U.doors||[]).slice();const done=new Set();let best={};
  for(const k in lines){const L=lines[k];for(let p=0;p<L.length;p++)for(let q=p+1;q<L.length;q++){const a=L[p],b=L[q];if(a.i===b.i)continue;const lo=Math.max(a.a,b.a),hi=Math.min(a.b,b.b);if(hi-lo<.7)continue;const A=R[a.i],C=R[b.i];
    if(OPEN.has(A.type)&&OPEN.has(C.type)){doors.push([k[0],a.c,lo+.02,hi-.02]);continue;}
    const priv=OPEN.has(A.type)?b.i:OPEN.has(C.type)?a.i:(A.type==="wc"?a.i:C.type==="wc"?b.i:C.type==="logia"?b.i:a.i),sc=(OPEN.has(A.type)||OPEN.has(C.type)?100:0)+hi-lo;if(!best[priv]||best[priv].sc<sc)best[priv]={sc,o:k[0],c:a.c,lo,hi,lg:R[priv].type==="logia"};}}
  if(!U.doors)Object.values(best).forEach(b=>{const m=(b.lo+b.hi)/2,h=Math.min((b.hi-b.lo)*.8,b.lg?2.2:.9)/2;doors.push([b.o,b.c,m-h,m+h]);});
  const en=R.find(r=>(r.type==="bep"||r.type==="sanh"||r.type==="khach")&&r.r[1]<eps);if(en&&!U.doors){const m=en.r[0]+en.r[2]/2;doors.push(["h",0,m-.5,m+.5]);}
  for(const k in lines){const L=lines[k],c=L[0].c,pts=[...new Set(L.flatMap(s=>[s.a,s.b]).concat(doors.filter(d=>d[0]===k[0]&&Math.abs(d[1]-c)<eps).flatMap(d=>[d[2],d[3]])))].sort((a,b)=>a-b);
   for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1],m=(a+b)/2;if(b-a<.02||!L.some(s=>s.a<=m&&s.b>=m)||doors.some(d=>d[0]===k[0]&&Math.abs(d[1]-c)<eps&&d[2]<=m&&d[3]>=m))continue;out.push([k[0],c,a,b]);}}
  return out;};
 // coloured floor plan at the cut
 const P=B.plan||{units:[]},px=22,cv=document.createElement("canvas");cv.width=Math.round(X.w*px);cv.height=Math.round(X.d*px);const g=cv.getContext("2d");
 const paint=(img)=>{g.fillStyle="#f7f6f2";g.fillRect(0,0,cv.width,cv.height);if(img){g.drawImage(img,0,0,cv.width,cv.height);return;}
  P.units.forEach(U=>{const at=(u,v)=>[(U.x+u)*px,cv.height-(U.out>0?U.y+v:U.y+U.d-v)*px];g.fillStyle=U.color||"#cfe3a4";g.globalAlpha=.85;let a=at(0,0),b=at(U.w,U.d);g.fillRect(Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));g.globalAlpha=1;
   U.rooms.forEach(r=>{if(r.type==="wc"||r.type==="logia"){a=at(r.r[0],r.r[1]);b=at(r.r[0]+r.r[2],r.r[1]+r.r[3]);g.fillStyle="rgba(255,255,255,.55)";g.fillRect(Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));}});
   g.strokeStyle="#1b2130";g.lineWidth=px*.2;wallsOf(U).forEach(([o,c,s,e])=>{const p=o==="h"?at(s,c):at(c,s),q=o==="h"?at(e,c):at(c,e);g.beginPath();g.moveTo(...p);g.lineTo(...q);g.stroke();});});};
 paint();const tx=new T.CanvasTexture(cv);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=16;if(P.image){const im=new Image();im.onload=()=>{paint(im);tx.needsUpdate=true;};im.src=P.image;}
 const sg=new T.ShapeGeometry(new T.Shape(X.foot.map(p=>new T.Vector2(...p)))),pp=sg.attributes.position,uv=[];for(let i=0;i<pp.count;i++){const a=pp.getX(i),b=pp.getY(i),lx=Math.cos(ang)*a+Math.sin(ang)*b,ly=-Math.sin(ang)*a+Math.cos(ang)*b;uv.push((lx-x0)/X.w,(ly-y0)/X.d);}sg.setAttribute("uv",new T.Float32BufferAttribute(uv,2));
 const plan=new T.Mesh(sg,new T.MeshBasicMaterial({map:tx,transparent:true,side:T.DoubleSide,toneMapped:false,color:"#cfcfcf"}));plan.position.z=z+.2;plan.visible=false;X.scene.add(plan);
 // ghost of the floors that were lifted away
 const gp=[],n=X.foot.length;for(let h=z+X.fh;h<=X.top+.01;h+=X.fh)X.foot.forEach((p,i)=>{const q=X.foot[(i+1)%n];gp.push(p[0],p[1],h,q[0],q[1],h);});X.foot.forEach(p=>gp.push(p[0],p[1],z,p[0],p[1],X.top));const gg=new T.BufferGeometry();gg.setAttribute("position",new T.Float32BufferAttribute(gp,3));const ghost=new T.LineSegments(gg,new T.LineBasicMaterial({color:"#cfe6ff",transparent:true,opacity:0,depthWrite:false}));X.scene.add(ghost);
 const items=(B.units||[]).map(K=>{const U=P.units[K.unit],G=new T.Group(),H=2.7,box=(u,v,h,a,b,c,m,geo)=>{const e=new T.Mesh(geo||new T.BoxGeometry(a,b,c),m);e.position.set(u-U.w/2,(U.out>0?v-U.d/2:U.d/2-v),h+c/2);G.add(e);return e;};
  box(U.w/2,U.d/2,-.3,U.w+.3,U.d+.3,.3,M.edge);
  U.rooms.forEach(r=>{const [u,v,w,d]=r.r,cu=u+w/2,cv2=v+d/2;box(cu,cv2,0,w,d,.05,std(r.color||FL[r.type]||"#ddd"));
   if(r.type==="ngu"){const bw=Math.min(1.7,w*.6),bl=Math.min(2.1,d*.6),bu=u+w*.5,bv=v+d*.5;box(bu,bv,.05,bw+.12,bl+.1,.28,M.wood);box(bu,bv,.33,bw,bl,.22,M.white);box(bu,bv+bl*.14,.42,bw+.04,bl*.66,.16,M.sheet);for(const s of [-1,1]){box(bu+s*bw*.24,bv-bl*.4,.55,bw*.36,.34,.13,M.white);box(bu+s*(bw/2+.3),bv-bl*.42,.05,.4,.4,.42,M.wood);}if(d>3)box(cu,v+.36,.05,w*.62,.55,1.9,M.stone);}
   if(r.type==="khach"){const sw=Math.min(2.2,w*.7);box(cu,cv2,.05,Math.min(2.6,w*.8),Math.min(2.1,d*.7),.04,M.rug);const L=u+.55;box(L,cv2,.05,.85,Math.min(2.2,d*.7),.4,M.sofa);box(L-.32,cv2,.45,.22,Math.min(2.2,d*.7),.42,M.sofa);box(cu+.05,cv2,.05,.6,1,.36,M.wood);box(u+w-.3,cv2,.05,.4,Math.min(1.8,d*.6),.45,M.wood);box(u+w-.2,cv2,.6,.07,1.3,.75,M.dark);}
   if(r.type==="bep"){box(u+.38,cv2,.05,.6,d*.8,.86,M.stone);box(u+.38,cv2+d*.18,.9,.5,.6,.04,M.dark);box(u+.38,v+d*.16,.05,.65,.7,1.8,M.edge);if(w>2.4){box(u+w*.68,cv2,.7,.85,1.4,.06,M.wood);box(u+w*.68,cv2,.05,.3,.6,.65,M.wood);for(const a of [-1,1])for(const b of [-1,1])box(u+w*.68+a*.62,cv2+b*.36,.05,.4,.42,.45,M.sofa);}}
   if(r.type==="wc"){box(u+w*.25,v+d*.3,.05,.4,.62,.42,M.white);box(u+w*.72,v+d*.25,.05,.7,.48,.8,M.stone);box(u+w*.5,v+d*.8,.05,w*.75,d*.28,.06,M.white);box(u+w*.5,v+d*.64,.05,w*.7,.05,1.9,M.glass);}
   if(r.type==="logia"){for(let i=0;i<Math.max(1,Math.floor(w/1.6));i++){const a=u+.5+i*1.5;box(a,cv2,.05,.34,.34,.34,M.wood);box(a,cv2,.36,.7,.7,.7,M.green,new T.IcosahedronGeometry(.38,1));}}});
  wallsOf(U).forEach(([o,c,a,b])=>{const ext=o==="h"?(c<.05||c>U.d-.05):(c<.05||c>U.w-.05),face=o==="h"&&c>U.d-.05,lg=face&&U.rooms.some(r=>r.type==="logia"&&r.r[0]<=a+.05&&r.r[0]+r.r[2]>=b-.05),h=lg?1.05:face?.9:K.wall_height||1.5,t=ext?.2:.11;
   if(o==="h")box((a+b)/2,c,.05,b-a+t,t,h,lg?M.glass:M.wall);else box(c,(a+b)/2,.05,t,b-a+t,h,M.wall);if(face&&!lg)box((a+b)/2,c,.95,(b-a)*.8,.06,1.1,M.glass);});
  G.rotation.z=ang;G.visible=false;X.scene.add(G);
  let sign=null;if(K.sign){const c=document.createElement("canvas");c.width=1024;c.height=420;const q=c.getContext("2d"),r=q.createLinearGradient(0,0,1024,420);r.addColorStop(0,"#0B2E7E");r.addColorStop(1,"#1A5CF2");q.fillStyle="#fff";q.beginPath();q.roundRect(0,0,1024,420,46);q.fill();q.fillStyle=r;q.beginPath();q.roundRect(12,12,1000,396,38);q.fill();q.textAlign="center";q.textBaseline="middle";q.fillStyle="#cfe2ff";q.font="700 104px BVP3,sans-serif";q.fillText(K.sign[0],512,122,920);q.fillStyle="#fff";q.font="800 168px BVP3,sans-serif";q.fillText(K.sign[1]||"",512,280,940);
   const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=16;const pg=new T.PlaneGeometry(1,.41);pg.translate(0,.205,0);sign=new T.Mesh(pg,new T.MeshBasicMaterial({map:t,transparent:true,toneMapped:false,side:T.DoubleSide}));sign.rotation.order="ZYX";X.scene.add(sign);sign.visible=false;}
  const c0=[x0+U.x+U.w/2,y0+U.y+U.d/2],nrm=[0,U.out];let cone=null;
  if(K.view){const V=K.view,len=V.length||380,sp=(V.spread||62)*Math.PI/180,seg=40,P2=[0,0,z],Uv=[.5,0],I=[],face=[x0+U.x+U.w/2,U.out>0?y0+U.y+U.d:y0+U.y],o=w2(...face);P2[0]=o[0];P2[1]=o[1];const base=ang+(U.out>0?Math.PI/2:-Math.PI/2);for(let i=0;i<=seg;i++){const a=base-sp/2+sp*i/seg;P2.push(o[0]+Math.cos(a)*len,o[1]+Math.sin(a)*len,1);Uv.push(i/seg,1);if(i<seg)I.push(0,i+1,i+2);}
   // subdivide radially so the fade is smooth
   const g2=new T.BufferGeometry(),A=[],D=[],J=[],R=24;for(let r=0;r<=R;r++)for(let i=0;i<=seg;i++){const a=base-sp/2+sp*i/seg,k=r/R;A.push(o[0]+Math.cos(a)*len*k,o[1]+Math.sin(a)*len*k,1.2+(z-1.2)*Math.pow(1-k,3));D.push(i/seg,k);if(r<R&&i<seg){const v=r*(seg+1)+i;J.push(v,v+1,v+seg+1,v+1,v+seg+2,v+seg+1);}}g2.setAttribute("position",new T.Float32BufferAttribute(A,3));g2.setAttribute("uv",new T.Float32BufferAttribute(D,2));g2.setIndex(J);
   cone=new T.Mesh(g2,new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,uniforms:{c:{value:new T.Color(V.color||U.color||"#7fd8ff")},p:{value:0},a:{value:0},t:{value:0}},vertexShader:"varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",fragmentShader:"varying vec2 u;uniform vec3 c;uniform float p,a,t;void main(){float e=smoothstep(0.,.1,u.x)*smoothstep(1.,.9,u.x),f=pow(1.-u.y,.75),w=step(u.y,p),r=.86+.14*sin(u.y*34.-t*5.);gl_FragColor=vec4(c*(.62*e*f*w*a*r+.5*a*w*smoothstep(.05,0.,p-u.y)*step(p,.995)),1.);}"}));cone.visible=false;cone.renderOrder=9;X.scene.add(cone);}
  return {K,U,G,sign,cone,c0,nrm};});
 return t=>{const c=B.cut,on=t>=c.t&&!(c.close&&t>c.close+.9),k=io((t-c.t)/1)*(c.close?1-io((t-c.close)/.9):1);plan.visible=on&&k>.8;plan.material.opacity=cl((k-.8)/.18);ghost.material.opacity=.13*k;ghost.visible=k>.01;
  items.forEach(({K,U,G,sign,cone,c0,nrm})=>{const end=K.end??1e9,s=1-Math.pow(1-cl((t-K.t)/.9),3),b=1-io((t-end)/.6),m=s*b;G.visible=m>.002;const sc=1+((K.scale||1.3)-1)*m,off=(U.d*.5+U.d*sc*.5+(K.gap??3))*m,p=w2(c0[0]+nrm[0]*off,c0[1]+nrm[1]*off);G.position.set(p[0],p[1],z+.35+(K.lift??0)*m);G.scale.setScalar(sc);
   if(sign){const q=cl((t-K.t-.75)/.45),e=(1-Math.pow(1-q,3)*(1-q*1.2))*b;sign.visible=q>0&&b>.05;const be=X.map.getBearing()*Math.PI/180,rad=(Math.min(U.w,U.d)*.5+1.2)*sc,wd=Math.max(U.w,U.d)*sc*1.02;sign.position.set(p[0]+Math.sin(be)*rad,p[1]+Math.cos(be)*rad,z+1.9*sc);sign.rotation.set(Math.PI/2,0,-be);sign.scale.set(wd,wd*Math.max(.02,e),1);}
   if(cone){const V=K.view,u=cone.material.uniforms;cone.visible=t>V.t&&t<V.end;u.p.value=io((t-V.t)/1.1);u.a.value=cl((V.end-t)/.5);u.t.value=t;}});
  return {cutH:k>=.999?-1:k>0?X.top+16+(z-(X.top+16))*k:null};};
};
