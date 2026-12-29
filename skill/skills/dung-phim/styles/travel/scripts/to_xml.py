"""Rough cut -> FCP7 XML for Premiere (original media, 100% speed). usage: to_xml.py NAME OUTDIR TITLE"""
import json,os,sys,subprocess,glob,urllib.parse
from xml.sax.saxutils import escape
N,O,TITLE=sys.argv[1:4]; D="/Volumes/FILM DATA/F09 - TOUR CHECK TÂY NINH"
P=json.load(open(N+'_pic.json'))['pic']; S=json.load(open(N+'_segs.json'))['segs']; BR=json.load(open('broll.json'))
IN={l.split()[0]:float(l.split()[1]) for l in open('work/bjobs')}; HE=13.12; FPS=25
g=lambda p: glob.glob(p)[0]
SONY=g(D+'/1-*/C7374.MP4'); DJI=g(D+'/1-*/DJI_*_0044_D.MP4'); I=lambda n: g(D+f'/0 INTRO/*_{n}_D.MP4')
# intro: file, start s, frames
INTRO=[(I('0026'),2.6,23),(I('0028'),5.45,36),(I('0024'),10.1,23),(I('0024'),12.55,23),(I('0023'),12.75,24),(I('0024'),16.5,82)]
NI=sum(x[2] for x in INTRO); HF=round(HE*FPS); fr=lambda t:(lambda n:n if n<HF else n+NI)(round(t*FPS))
end=lambda t:(lambda n:n if n<=HF else n+NI)(round(t*FPS))
info={}
def probe(f):
    if f in info: return info[f]
    j=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-of','json',f],capture_output=True,text=True).stdout)['streams']
    v=next((s for s in j if s['codec_type']=='video'),None); a=next((s for s in j if s['codec_type']=='audio'),None)
    if v:
        n,d=map(int,v['r_frame_rate'].split('/')); w,h=v['width'],v['height']
        if any(abs(int(x.get('rotation',0)))==90 for x in v.get('side_data_list',[])): w,h=h,w
        r=n/d; tb=round(r); nt=d==1001; dur=float(v['duration'])
    else: r=FPS;tb=FPS;nt=False;w=h=0;dur=float(a['duration'])
    info[f]=dict(r=r,tb=tb,nt=nt,w=w,h=h,n=int(dur*r),a=int(a['channels']) if a else 0,id=f"file-{len(info)+1}",seen=False); return info[f]
rate=lambda tb,nt:f"<rate><timebase>{tb}</timebase><ntsc>{'TRUE' if nt else 'FALSE'}</ntsc></rate>"
def filexml(f):
    i=info[f]
    if i['seen']: return f'<file id="{i["id"]}"/>'
    i['seen']=True; u='file://localhost'+urllib.parse.quote(f)
    m=(f'<video><samplecharacteristics>{rate(i["tb"],i["nt"])}<width>{i["w"]}</width><height>{i["h"]}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video>' if i['w'] else '')
    if i['a']: m+=f'<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>{i["a"]}</channelcount></audio>'
    return f'<file id="{i["id"]}"><name>{escape(os.path.basename(f))}</name><pathurl>{escape(u)}</pathurl>{rate(i["tb"],i["nt"])}<duration>{i["n"]}</duration><media>{m}</media></file>'
k=0
def clip(f,a,b,src,z=1.0,audio=False,label=None):
    global k; k+=1; i=probe(f); s=round(src*i['r']); e=s+round((b-a)/FPS*i['r']); assert 0<=s<e<=i['n'],(f,src,i['n'])
    x=f'<clipitem id="clip-{k}"><name>{escape(label or os.path.basename(f))}</name><enabled>TRUE</enabled><duration>{i["n"]}</duration>{rate(i["tb"],i["nt"])}<start>{a}</start><end>{b}</end><in>{s}</in><out>{e}</out>{filexml(f)}'
    if audio: x+='<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>'
    else:
        sc=max(1080/i['w'],1920/i['h'])*100*z
        x+=f'<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype><parameter authoringApp="PremierePro"><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>{sc:.3f}</value></parameter></effect></filter>'
    return x+'</clipitem>'
# picture: split at the hook end, join pieces that simply continue
Q=[]
for p in P:
    p=dict(p)
    if p['t0']<HE-.001<p['t1']-.002: Q.append({**p,'t1':HE}); p={**p,'v':p['v']+HE-p['t0'],'t0':HE}
    if Q and abs(p['t0']-HE)>.001 and Q[-1]['src']==p['src'] and Q[-1]['z']==p['z'] and abs(Q[-1]['v']+Q[-1]['t1']-Q[-1]['t0']-p['v'])<.03: Q[-1]['t1']=p['t1']
    else: Q.append(p)
V1=[clip(SONY if p['src']=='sony' else DJI,fr(p['t0']),end(p['t1']),p['v']+(1.237 if p['src']=='sony' else 0),p['z']) for p in Q if p['t1']<=HE+.001]
a=HF
for f,s,n in INTRO: V1.append(clip(f,a,a+n,s)); a+=n
V1+=[clip(SONY if p['src']=='sony' else DJI,fr(p['t0']),end(p['t1']),p['v']+(1.237 if p['src']=='sony' else 0),p['z']) for p in Q if p['t0']>=HE-.001]
V2=[]
for b in BR:
    n=os.path.basename(b['file'])[:-4]; V2.append(clip(f'{O}/BROLL/{n}.mp4',fr(b['t0']),end(b['t1']),IN[n]))
A={'h':[],'S':[]}; W={'h':f'{O}/TIENG/MIC KHACH HOI.wav','S':f'{O}/TIENG/MIC TU VAN.wav'}
for s in S: A[s['who']].append(clip(W[s['who']],fr(s['t']),end(s['t']+s['d']),s['i'],audio=True))
TOT=end(S[-1]['t']+S[-1]['d'])
tr=lambda c,x='':('<track PannerCurrentValue="0.5" PannerIsInverted="true" PannerName="Balance" currentExplodedTrackIndex="0" totalExplodedTrackCount="1" premiereTrackType="Mono">' if x else '<track>')+''.join(c)+x+'<enabled>TRUE</enabled><locked>FALSE</locked></track>'
xml=f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="4"><sequence id="sequence-1"><name>{escape(TITLE)}</name><duration>{TOT}</duration>{rate(25,False)}<timecode>{rate(25,False)}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode><media><video><format><samplecharacteristics>{rate(25,False)}<width>1080</width><height>1920</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></format>{tr(V1)}{tr(V2)}</video><audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format>{tr(A['h'],'<outputchannelindex>1</outputchannelindex>')}{tr(A['S'],'<outputchannelindex>2</outputchannelindex>')}</audio></media></sequence></xmeml>'''
open(f'{O}/{TITLE}.xml','w').write(xml); print('V1',len(V1),'V2',len(V2),'A',len(A['h']),len(A['S']),'frames',TOT,TOT/25)
