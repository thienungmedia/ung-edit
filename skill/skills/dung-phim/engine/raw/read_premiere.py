"""Read a Premiere project: per sequence, exact cuts, shot lengths, speeds, transitions, text. usage: pr.py file.prproj [--full]"""
import sys,gzip,os,statistics as S,collections
import xml.etree.ElementTree as ET
T=254016000000
def load(p):
    r=ET.fromstring(gzip.open(p).read()); O={}
    for e in r:
        k=e.get('ObjectID') or e.get('ObjectUID')
        if k: O[k]=e
    return O
def ref(O,e):
    if e is None: return None
    return O.get(e.get('ObjectRef') or e.get('ObjectURef') or '')
def seqs(p):
    O=load(p)
    for o in list(O.values()):
        if o.tag!='Sequence': continue
        name=o.findtext('Name'); tracks=[]
        for tg in o.iter('Second'):
            g=ref(O,tg)
            if g is None or g.tag not in('VideoTrackGroup','AudioTrackGroup'): continue
            for i,t in enumerate(g.iter('Track')):
                tr=ref(O,t)
                if tr is None: continue
                items=[]
                for kind,path in(('clip','ClipItems'),('trans','TransitionItems')):
                    for box in tr.iter(path):
                        for ti in box.iter('TrackItem'):
                            it=ref(O,ti)
                            if it is None: continue
                            x=it.find('.//TrackItem') 
                            s=it.findtext('.//Start'); e=it.findtext('.//End'); s=int(s or 0)/T; e=int(e or 0)/T
                            d=dict(kind=kind,s=s,e=e)
                            if kind=='clip':
                                sc=ref(O,it.find('.//SubClip')); 
                                if sc is not None:
                                    d['name']=sc.findtext('Name'); c=ref(O,sc.find('Clip'))
                                    if c is not None:
                                        d['in']=int(c.findtext('.//InPoint') or 0)/T; d['out']=int(c.findtext('.//OutPoint') or 0)/T
                                        d['speed']=float(c.findtext('.//PlaybackSpeed') or 1)
                                        d['back']=c.findtext('.//PlayBackwards')
                                ch=ref(O,it.find('.//Components'))
                                fx=[]
                                if ch is not None:
                                    for cr in ch.iter('Component'):
                                        co=ref(O,cr)
                                        if co is not None:
                                            n=co.findtext('.//DisplayName') or co.findtext('MatchName')
                                            if n: fx.append(n)
                                d['fx']=fx
                            else:
                                d['name']=it.findtext('.//DisplayName') or it.findtext('.//MatchName') or it.findtext('.//VideoFilterMatchName')
                            items.append(d)
                if items: tracks.append((g.tag[:5],i,sorted(items,key=lambda d:d['s'])))
        if tracks: yield name,tracks
if __name__=='__main__':
    full='--full' in sys.argv
    for p in [a for a in sys.argv[1:] if a[0]!='-']:
        print('#####',os.path.basename(p))
        for name,tr in seqs(p):
            dur=max(i['e'] for t in tr for i in t[2]); v=[i for t in tr if t[0]=='Video' for i in t[2] if i['kind']=='clip']
            if len(v)<8: continue
            L=[i['e']-i['s'] for t in tr if t[0]=='Video' and t[1]==0 for i in t[2] if i['kind']=='clip']
            q=S.quantiles(L,n=4) if len(L)>3 else L
            sp=collections.Counter(round(i.get('speed',1),2) for i in v); trn=[i for t in tr if t[0]=='Video' for i in t[2] if i['kind']=='trans']
            print(f'== {name} | {dur:.0f}s | {len(v)} video clips | V1 shot q1/med/q3 '+'/'.join('%.2f'%a for a in q),'| speeds',sp.most_common(5),'| trans',len(trn),collections.Counter(i['name'] for i in trn).most_common(3),'len %.2f'%(S.median(i['e']-i['s'] for i in trn) if trn else 0))
            print('   fx',collections.Counter(f for i in v for f in i['fx']).most_common(12))
            print('   audio',[(t[1],len(t[2]),sorted({i.get('name') or '' for i in t[2]})[:4]) for t in tr if t[0]=='Audio'][:8])
