import xml.etree.ElementTree as T,sys,subprocess,urllib.parse,os,numpy as np
from concurrent.futures import ThreadPoolExecutor
X,REF=sys.argv[1:3]; r=T.parse(X).getroot(); F={}
for f in r.iter('file'):
    if f.find('pathurl') is not None: F[f.get('id')]=urllib.parse.unquote(f.find('pathurl').text).replace('file://localhost','')
print('missing',[p for p in F.values() if not os.path.exists(p)])
i=lambda e,t:int(e.find(t).text)
def rt(c): b=int(c.find('rate/timebase').text); return b/1.001 if c.find('rate/ntsc').text=='TRUE' else b
vt=[t.findall('clipitem') for t in r.findall('.//video/track')]
for n,t in enumerate(vt+[t.findall('clipitem') for t in r.findall('.//audio/track')]):
    g=[(i(a,'end'),i(b,'start')) for a,b in zip(t,t[1:]) if i(a,'end')!=i(b,'start')]; o=[x for x in g if x[0]>x[1]]
    print('track',n,'clips',len(t),'from',i(t[0],'start'),'to',i(t[-1],'end'),'gaps',len(g) ,'overlaps',o)
def frame(f,t,crop=1.0):
    y=subprocess.run(['ffmpeg','-nostdin','-v','error','-hwaccel','auto','-ss',f'{t:.3f}','-i',f,'-map','0:v:0','-frames:v','1','-vf',f"scale='if(gt(a,9/16),-2,180)':'if(gt(a,9/16),320,-2)',crop=180:320,crop=iw/{crop}:ih/{crop},scale=90:160,format=gray",'-f','rawvideo','-'],capture_output=True).stdout
    return np.frombuffer(y,np.uint8).astype(float)
def one(a):
    n,c=a; s,e=i(c,'start'),i(c,'end'); m=(s+e)//2; f=F[c.find('file').get('id')]
    if n==0 and any(i(b,'start')<=m<i(b,'end') for b in vt[1]): 
        for m in list(range(s+3,e-3)):
            if not any(i(b,'start')-2<=m<i(b,'end')+2 for b in vt[1]): break
        else: return (n,s,None,f)
    t=(i(c,'in'))/rt(c)+(m-s)/25; sc=float(c.find('.//parameter/value').text)
    w=int(c.find('.//file/media/video/samplecharacteristics/width').text) if c.find('.//file/media') is not None else None
    A,B=frame(f,t),frame(REF,m/25+.01)
    g=lambda v:(lambda q:np.hypot(*np.gradient(q)))(v.reshape(160,90)).ravel()
    return (n,s,np.corrcoef(A,B)[0,1],np.corrcoef(g(A),g(B))[0,1],os.path.basename(f))
with ThreadPoolExecutor(5) as ex: R=list(ex.map(one,[(n,c) for n,t in enumerate(vt) for c in t]))
R.sort(key=lambda x:(x[2] is None,x[2] or 0)); print('lowest',*R[:10],sep='\n'); print('hidden',sum(x[2] is None for x in R),'checked',len(R))
# sound
def wav(f): return np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-v','error','-i',f,'-vn','-ac','1','-ar','8000','-f','f32le','-'],capture_output=True).stdout,np.float32)
ref=wav(REF); W={k:wav(p) for k,p in F.items() if p.endswith('.wav')}; bad=[];off=[]
for t in r.findall('.//audio/track'):
    for c in t.findall('clipitem'):
        s,e=i(c,'start')*320,i(c,'end')*320; a=W[c.find('file').get('id')][i(c,'in')*320:][:e-s]; best=(0,0)
        for l in range(-480,481,8):
            b=ref[max(0,s+l):][:len(a)]; n=min(len(a),len(b)); q=np.corrcoef(a[400:n-400],b[400:n-400])[0,1]
            if q>best[0]: best=(q,l/8)
        off.append(best[1]); 
        if best[0]<.9: bad.append((i(c,'start')/25,best))
print('sound offsets ms',min(off),max(off),'weak',bad)
