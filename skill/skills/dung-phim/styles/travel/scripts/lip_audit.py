"""Lips vs voice. usage: lip_audit.py NAME  (reads NAME_pic.json NAME_segs.json broll.json)
Flags film ranges where the consultant is on screen and (A) his own mic shows him talking at the PICTURE's
master time but that speech is not what we hear, or (B) we hear him but the picture is from another moment."""
import subprocess,numpy as np,json,sys,os
N=sys.argv[1]; P=json.load(open(N+'_pic.json'))['pic']; D=json.load(open(N+'_segs.json')); S=D['segs']
B=[(b['t0'],b['t1']) for b in json.load(open('broll.json'))]
def lv(f):
    x=np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-v','error','-i',f,'-ac','1','-ar','8000','-f','f32le','-'],capture_output=True).stdout,np.float32)
    n=len(x)//160; return 20*np.log10(np.sqrt((x[:n*160].reshape(n,160)**2).mean(1))+1e-6)
H,V=lv('work/mL.wav'),lv('work/mR.wav')
def talk(t,g=3):
    i=int(t*50); return 0<=i<min(len(V),len(H)) and V[i]>-29 and V[i]>H[i]+g
F=lambda r: r/1.05 if r<13.12 else 20.92+(r-13.12)/1.05
if __name__=='__main__':
    bad=[]
    for k in range(int(D['dur']*25)):
        t=k/25+.02
        if any(a<=t<b for a,b in B): continue
        p=next((p for p in P if p['t0']<=t<p['t1']),None); s=next((s for s in S if s['t']<=t<s['t']+s['d']),None)
        if not p or not s: continue
        v=p['v']+t-p['t0']; a=s['i']+t-s['t']
        if abs(v-a)<.1: continue
        e='A' if talk(v) else ('B' if s['who']=='S' and talk(a) else None)
        if e: bad.append((t,e,v,s['id']))
    G=[]
    for x in bad:
        if G and x[0]-G[-1][-1][0]<.3 and G[-1][-1][3]==x[3]: G[-1].append(x)
        else: G.append([x])
    for g in G:
        n=len(g)*.04
        if n>=.12: print(f"film {F(g[0][0]):7.2f}-{F(g[-1][0]):7.2f} rough {g[0][0]:.2f}-{g[-1][0]:.2f} {g[0][3]:5} {''.join(sorted({x[1] for x in g}))} {n:.2f}s  pic master {g[0][2]:.2f}-{g[-1][2]:.2f}")
    print('ranges',len(G))
