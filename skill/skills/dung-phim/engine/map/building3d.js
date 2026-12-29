/* Tower on the real lot, inside the MapLibre scene (three.js custom layer, metres, z up). window.BUILDING3D(THREE,map,B) -> layer
 B: {lot:[[lng,lat]], footprint:[[lng,lat]], podium:[[lng,lat]]?, floors, floor_height, podium_floors, podium_height,
     colors:{wall,accent,frame,glass,podium,slab}, bay (m), balcony (m), crown:true, pool:true, facade:{front:dataURL, side:dataURL}?,
     cue:{line,grid,rise,done,out?,gone?}, glow:["#ffffff","#8b5cff"], outline:"#FFD83A"} */
window.BUILDING3D=async(T,map,B)=>{
 const C={wall:"#e9e4da",accent:"#d98a45",frame:"#3b3f4a",glass:"#5f86a8",podium:"#6b4634",slab:"#f3efe6",...(B.colors||{})},cue=B.cue;
 const o=B.footprint.reduce((a,p)=>[a[0]+p[0]/B.footprint.length,a[1]+p[1]/B.footprint.length],[0,0]),mk=maplibregl.MercatorCoordinate.fromLngLat(o,0),S=mk.meterInMercatorCoordinateUnits();
 const loc=r=>{let p=r.map(q=>{const m=maplibregl.MercatorCoordinate.fromLngLat(q,0);return [(m.x-mk.x)/S,-(m.y-mk.y)/S];});const n=p.length;if(Math.hypot(p[0][0]-p[n-1][0],p[0][1]-p[n-1][1])<.05)p.pop();
  const a=p.reduce((s,q,i)=>{const k=p[(i+1)%p.length];return s+q[0]*k[1]-k[0]*q[1];},0);return a<0?p.reverse():p;};
 const foot=loc(B.footprint),pod=B.podium?loc(B.podium):null,lot=B.lot?loc(B.lot):null;
 let best=0,ang=0;foot.forEach((p,i)=>{const q=foot[(i+1)%foot.length],l=Math.hypot(q[0]-p[0],q[1]-p[1]);if(l>best+.02){best=l;ang=Math.atan2(q[1]-p[1],q[0]-p[0]);}});
 const fh=B.floor_height||3.3,pf=B.podium_floors??0,ph=pf*(B.podium_height||4.5),nf=B.floors-pf,top=ph+nf*fh,bay=B.bay||3.6;
 const U={H:{value:-1},band:{value:Math.min(16,top*.2)},g0:{value:new T.Color((B.glow||[])[0]||"#ffffff")},g1:{value:new T.Color((B.glow||[])[1]||"#8b5cff")},T:{value:0},ang:{value:ang},K:{value:1e6}};
 const HASH="float h3(vec3 p){p=fract(p*.3183099+vec3(.71,.113,.419));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}";
 // every material is eaten by the same glowing cells: solid below the front, scattered lit cells inside the band, nothing above
 const cells=(m,lit)=>{m.onBeforeCompile=s=>{Object.assign(s.uniforms,{uH:U.H,uB:U.band,uG0:U.g0,uG1:U.g1,uT:U.T,uA:U.ang,uK:U.K});
   s.vertexShader=s.vertexShader.replace("#include <common>","#include <common>\nvarying vec3 vP;varying vec2 vM;").replace("#include <begin_vertex>","#include <begin_vertex>\nvP=(modelMatrix*vec4(position,1.)).xyz;vM=uv;");
   s.fragmentShader=s.fragmentShader.replace("#include <common>",`#include <common>\nvarying vec3 vP;varying vec2 vM;uniform float uH,uB,uT,uA,uK;uniform vec3 uG0,uG1;${HASH}`)
    .replace("#include <map_fragment>",`#include <map_fragment>\n vec3 q=vec3(cos(uA)*vP.x+sin(uA)*vP.y,-sin(uA)*vP.x+cos(uA)*vP.y,vP.z);vec3 ce=floor(q/vec3(1.9,1.9,1.55)+.01);float r=h3(ce);float d=uH-ce.z*1.55-r*uB;if(d<0.)discard;if(uK<9e5&&vP.z>${B.cut?((B.podium_floors??0)*(B.podium_height||4.5)+(B.cut.floor-(B.podium_floors??0))*(B.floor_height||3.3)+.15).toFixed(2):"1e6"}&&(uK<0.||uK-ce.z*1.55-r*6.<0.))discard;`)
    .replace("#include <emissivemap_fragment>",`#include <emissivemap_fragment>\n float gl=(1.-smoothstep(0.,uB*.42,d));float tw=.75+.25*sin(uT*9.+r*40.);totalEmissiveRadiance+=mix(uG1,uG0,smoothstep(.35,1.,gl*(.55+r*.6)))*gl*1.5*tw;${lit?"if(diffuseColor.b>diffuseColor.r*1.12){float w=h3(vec3(floor(vM.x/"+bay.toFixed(2)+"*2.),floor(vM.y),3.));totalEmissiveRadiance+=vec3(1.,.72,.38)*step("+(1-(B.lit??.22)).toFixed(2)+",w)*.55;}":""}`);};return m;};
 const tex=(draw,w,h)=>{const c=document.createElement("canvas");c.width=w;c.height=h;draw(c.getContext("2d"),w,h);const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=T.SRGBColorSpace;t.anisotropy=16;t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;return t;};
 const bayTex=side=>tex((g,w,h)=>{g.fillStyle=side?C.accent:C.wall;g.fillRect(0,0,w,h);const pane=(x,y,a,b)=>{g.fillStyle=C.frame;g.fillRect(x-5,y-5,a+10,b+10);const q=g.createLinearGradient(x,y,x+a,y+b);q.addColorStop(0,"#9cc3e0");q.addColorStop(.45,C.glass);q.addColorStop(1,"#27405a");g.fillStyle=q;g.fillRect(x,y,a,b);g.fillStyle=C.frame;g.fillRect(x+a/2-2,y,4,b);};
   if(side){pane(w*.36,h*.24,w*.28,h*.46);}else{pane(w*.09,h*.16,w*.44,h*.74);pane(w*.66,h*.26,w*.25,h*.42);g.fillStyle="rgba(20,28,44,.35)";g.fillRect(0,0,w,h*.07);}},256,256);
 const podTex=tex((g,w,h)=>{g.fillStyle=C.podium;g.fillRect(0,0,w,h);const q=g.createLinearGradient(0,0,0,h);q.addColorStop(0,"#ffe2a8");q.addColorStop(1,"#a7783f");g.fillStyle=q;g.fillRect(w*.1,h*.2,w*.8,h*.72);g.fillStyle=C.frame;g.fillRect(w*.48,h*.2,w*.04,h*.72);},256,256);
 const img=u=>new Promise((ok,no)=>new T.TextureLoader().load(u,t=>{t.colorSpace=T.SRGBColorSpace;t.anisotropy=16;ok(t);},0,no));
 const FI=B.facade||{},fr=FI.front?await img(FI.front):null,si=FI.side?await img(FI.side):null;
 const mat=(p,l)=>cells(new T.MeshStandardMaterial({roughness:.92,metalness:0,side:T.DoubleSide,...p}),l);
 const G=new T.Group(),scene=new T.Scene(),mF=mat({map:bayTex(false)},true),mS=mat({map:bayTex(true)},true),mP=mat({map:podTex}),mSl=mat({color:C.slab}),mFr=mat({color:C.frame}),mAc=mat({color:C.accent});
 const walls=(ring,z0,z1,fhh,pick)=>ring.forEach((p,i)=>{const q=ring[(i+1)%ring.length],L=Math.hypot(q[0]-p[0],q[1]-p[1]);if(L<.05)return;const a=Math.atan2(q[1]-p[1],q[0]-p[0]),long=Math.abs(Math.cos(a-ang))>.7,k=pick(long,L);
   const n=k.photo?1:Math.max(1,Math.round(L/bay)),v=k.photo?1:Math.round((z1-z0)/fhh),g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute([p[0],p[1],z0,q[0],q[1],z0,q[0],q[1],z1,p[0],p[1],z1],3));g.setAttribute("uv",new T.Float32BufferAttribute([0,0,n,0,n,v,0,v],2));g.setIndex([0,1,2,0,2,3]);g.computeVertexNormals();G.add(new T.Mesh(g,k.m));});
 const shape=(r)=>new T.Shape(r.map(p=>new T.Vector2(p[0],p[1])));
 const grow=(r,d)=>{const n=r.length;return r.map((p,i)=>{const a=r[(i+n-1)%n],b=r[(i+1)%n],u=[p[0]-a[0],p[1]-a[1]],w=[b[0]-p[0],b[1]-p[1]],lu=Math.hypot(...u)||1,lw=Math.hypot(...w)||1,n1=[u[1]/lu,-u[0]/lu],n2=[w[1]/lw,-w[0]/lw],k=d/Math.max(.35,1+n1[0]*n2[0]+n1[1]*n2[1]);return [p[0]+(n1[0]+n2[0])*k,p[1]+(n1[1]+n2[1])*k];});};
 const slab=(r,z,h,m)=>{const g=new T.ExtrudeGeometry(shape(r),{depth:h,bevelEnabled:false}),e=new T.Mesh(g,m);e.position.z=z;G.add(e);return e;};
 const box=(x,y,z,a,b,c,m)=>{const e=new T.Mesh(new T.BoxGeometry(a,b,c),m),k=Math.cos(ang),s=Math.sin(ang);e.position.set(k*x-s*y,s*x+k*y,z+c/2);e.rotation.z=ang;G.add(e);return e;};
 if(ph)walls(pod||grow(foot,2.2),0,ph,ph/pf,()=>({m:mP})),slab(pod||grow(foot,2.6),ph-.3,.6,mSl);
 const pm=t=>({m:mat({map:t}),photo:true});const PF=fr&&pm(fr),PS=si&&pm(si);
 walls(foot,ph,top,fh,(l)=>l?(PF||{m:mF}):(PS||{m:mS}));
 if(!fr)for(let i=1;i<=nf;i++)slab(grow(foot,B.balcony??.55),ph+i*fh-.14,.28,mSl);else slab(grow(foot,.3),top-.2,.4,mSl);
 // piers make the long facade read as a real building instead of a grid
 const L=foot.map(p=>[Math.cos(ang)*p[0]+Math.sin(ang)*p[1],-Math.sin(ang)*p[0]+Math.cos(ang)*p[1]]),x0=Math.min(...L.map(p=>p[0])),x1=Math.max(...L.map(p=>p[0])),y0=Math.min(...L.map(p=>p[1])),y1=Math.max(...L.map(p=>p[1])),cx=(x0+x1)/2,cy=(y0+y1)/2,w=x1-x0,d=y1-y0;
 if(!fr&&foot.length<=6){const n=Math.max(2,Math.round(w/(bay*3)));for(let i=0;i<=n;i++)for(const y of [y0,y1])box(x0+w*i/n,y,ph,.9,1.5,top-ph+1.2,i%2?mSl:mAc);}
 if(B.crown!==false){const r=foot;walls(r,top,top+1.3,1.3,()=>({m:mSl}));box(cx+w*.12,cy,top,w*.2,d*.5,4.2,mFr);box(cx+w*.12,cy,top+4.2,w*.22,d*.56,.4,mSl);
  if(B.pool!==false){const wm=mat({color:"#35c9e8",roughness:.15,emissive:"#0a6d88",emissiveIntensity:.5});box(cx-w*.24,cy,top+.35,w*.28,d*.36,.3,wm);}
  if(foot.length<=6)for(let i=0;i<=8;i++)box(cx-w*.42+w*.84*i/8,y0+.6,top,.35,.35,3.4,mAc),i<8&&box(cx-w*.42+w*.84*(i+.5)/8,y0+.6,top+3.2,w*.84/8,.5,.3,mAc);}
 scene.add(G);scene.add(new T.HemisphereLight("#dfe9ff","#4a4038",1.15));const sun=new T.DirectionalLight("#fff0d8",2.6);const sd=new T.Vector3(...(B.sun||[-.55,-.75,.8])).normalize();sun.position.copy(sd.clone().multiplyScalar(100));scene.add(sun);
 // ground: lot line, tile grid, one flat shadow
 const flat=(geo,m,z)=>{const e=new T.Mesh(geo,m);e.position.z=z;scene.add(e);return e;};
 const base=pod||foot,GM=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{p:{value:0},a:{value:0},ang:{value:ang},mn:{value:new T.Vector2(x0,y0)},sz:{value:new T.Vector2(w,d)},n:{value:new T.Vector2(Math.max(3,Math.round(w/6)),Math.max(2,Math.round(d/6)))},c:{value:new T.Color(B.grid||"#2fc4e6")}},
  vertexShader:"varying vec2 v;uniform float ang;void main(){v=vec2(cos(ang)*position.x+sin(ang)*position.y,-sin(ang)*position.x+cos(ang)*position.y);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader:"varying vec2 v;uniform vec2 mn,sz,n;uniform float p,a;uniform vec3 c;void main(){vec2 u=(v-mn)/sz*n,f=fract(u),i=floor(u);float o=clamp(p*(n.x+n.y+3.)-(i.x+i.y),0.,1.),e=min(min(f.x,1.-f.x)*sz.x/n.x,min(f.y,1.-f.y)*sz.y/n.y),l=1.-smoothstep(.22,.42,e);gl_FragColor=vec4(mix(c,vec3(1.),l),a*max(l*step(.02,o),o*.72));}"});
 flat(new T.ShapeGeometry(shape(base)),GM,.5);
 let line=null;if(lot){const w2=B.line_width||1.1,a=grow(lot,w2/2),b=grow(lot,-w2/2),n=lot.length,cum=[0];lot.forEach((p,i)=>{const q=lot[(i+1)%n];cum.push(cum[i]+Math.hypot(q[0]-p[0],q[1]-p[1]));});const P=[],U2=[],I=[];for(let i=0;i<=n;i++){const k=i%n;P.push(...a[k],0,...b[k],0);U2.push(cum[i]/cum[n],0,cum[i]/cum[n],1);if(i<n){const v=i*2;I.push(v,v+1,v+2,v+1,v+3,v+2);}}
  const g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute(P,3));g.setAttribute("uv",new T.Float32BufferAttribute(U2,2));g.setIndex(I);line=new T.ShaderMaterial({transparent:true,side:T.DoubleSide,uniforms:{p:{value:0},c:{value:new T.Color(B.outline||"#FFD83A")}},vertexShader:"varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",fragmentShader:"varying vec2 u;uniform float p;uniform vec3 c;void main(){if(u.x>p)discard;gl_FragColor=vec4(mix(c,vec3(1.),smoothstep(.06,0.,p-u.x)*step(p,.999)),1.);}"});flat(g,line,.7);}
 const SM=new T.MeshBasicMaterial({color:"#000",transparent:true,opacity:.5,side:T.DoubleSide,depthFunc:T.LessDepth}),SG=new T.BufferGeometry(),SF=T.ShapeUtils.triangulateShape(foot.map(p=>new T.Vector2(...p)),[]);const shadow=flat(SG,SM,.25);shadow.frustumCulled=false;
 const shade=h=>{const sx=-sd.x/sd.z*h,sy=-sd.y/sd.z*h,P=[];foot.forEach((p,i)=>{const q=foot[(i+1)%foot.length];P.push(p[0],p[1],0,q[0],q[1],0,q[0]+sx,q[1]+sy,0,p[0],p[1],0,q[0]+sx,q[1]+sy,0,p[0]+sx,p[1]+sy,0);});SF.forEach(f=>f.forEach(i=>P.push(foot[i][0]+sx,foot[i][1]+sy,0)));SG.setAttribute("position",new T.Float32BufferAttribute(P,3));};
 const cl=v=>Math.max(0,Math.min(1,v)),io=u=>(u=cl(u),u<.5?2*u*u:1-Math.pow(-2*u+2,2)/2),cam=new T.Camera();let R;
 const cz=B.cut?ph+(B.cut.floor-pf)*fh:0,unit=B.cut?UNIT3D(T,B,{scene,ang,x0,y0,w,d,z:cz,foot,fh,top,cl,io,map}):null;
 return {id:"tower",type:"custom",renderingMode:"3d",onAdd(m,gl){R=new T.WebGLRenderer({canvas:m.getCanvas(),context:gl,antialias:true});R.autoClear=false;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=B.exposure||.82;},
  render(gl,args){const t=window.__bt||0,b1=cue.out??1e9,b2=cue.gone??b1+2.5,k=t<b1?io((t-cue.rise)/(cue.done-cue.rise)):1-io((t-b1)/(b2-b1)),full=top+8+U.band.value;U.H.value=k<=0?-1:k*full*1.42;U.T.value=t;G.visible=k>0;
   if(unit){const h=unit(t).cutH;U.K.value=h===null?1e6:h;}GM.uniforms.p.value=t<b1?cl((t-cue.grid)/Math.max(.4,cue.rise-cue.grid-.2)):1-cl((t-b2)/.8);GM.uniforms.a.value=t<cue.grid?0:t<b1?1-cl((k-.12)/.2):1-cl((k-.05)/.15);if(line)line.uniforms.p.value=cl((t-cue.line)/.7);
   shadow.visible=k>.02;if(k>.02)shade(Math.min(top,k*top));
   const M=args.defaultProjectionData?args.defaultProjectionData.mainMatrix:args;cam.projectionMatrix=new T.Matrix4().fromArray(M).multiply(new T.Matrix4().makeTranslation(mk.x,mk.y,0).scale(new T.Vector3(S,-S,S)));cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
   R.resetState();R.render(scene,cam);R.resetState();}};
};
