import subprocess,numpy as np,json,sys
S=json.load(open(sys.argv[1]))['segs']
def rd(f): return np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-v','error','-i',f,'-ac','1','-ar','8000','-f','f32le','-'],capture_output=True).stdout,np.float32)
A={'h':rd('work/mL.wav'),'S':rd('work/mR.wav')}
def lv(x):
    n=len(x)//160; return 20*np.log10(np.sqrt((x[:n*160].reshape(n,160)**2).mean(1))+1e-6)
V={k:lv(v) for k,v in A.items()}   # 20 ms frames
def sp(w,t):  # is `w` himself speaking at t (own mic loud and louder than the other)
    i=int(t*50); o='S' if w=='h' else 'h'; return V[w][i]>-29 and V[w][i]>V[o][i]+3
def run(w,t,d):   # follow the speech from t in direction d until 120 ms silence
    q=t;last=t
    while abs(q-last)<.12 and abs(q-t)<1.5:
        q+=.02*d
        if sp(w,q): last=q
    return last
for k,s in enumerate(S):
    a,b,w=s['i'],s['i']+s['d'],s['who']; n=S[k+1] if k+1<len(S) else None; p=S[k-1] if k else None
    msg=[]
    if (sp(w,b-.02) or sp(w,b-.04)) and (sp(w,b+.02) or sp(w,b+.04)):
        same=n and n['who']==w and abs(n['i']-b)<.13
        if not same: msg.append(f"END CLIPPED speech runs to {run(w,b,1):.2f}")
    if (sp(w,a+.02) or sp(w,a+.04)) and (sp(w,a-.02) or sp(w,a-.04)):
        same=p and p['who']==w and abs(p['i']+p['d']-a)<.13
        if not same: msg.append(f"START CLIPPED speech from {run(w,a,-1):.2f}")
    f=[i for i in range(int(a*50),int(b*50)) if V[w][i]>-30 or V['S' if w=='h' else 'h'][i]>-27]
    own=[i for i in range(int(a*50),int(b*50)) if sp(w,i/50)]
    if own:
        if own[0]/50-a>.35: msg.append(f"late start {own[0]/50:.2f}")
        if b-own[-1]/50>.4: msg.append(f"tail silence from {own[-1]/50:.2f}")
        g=[(x/50,y/50) for x,y in zip(own,own[1:]) if y-x>22]
        if g: msg.append("gaps "+" ".join(f"{x:.2f}-{y:.2f}" for x,y in g))
    print(f"{s['id']:5}{w} film {18.48+(s['t']-13.12)/1.05 if s['t']>13 else s['t']/1.05:6.1f} master {a:.2f}-{b:.2f}",'|',' ; '.join(msg))
for a,b in((280.6,282.6),(459.9,461.4),(701,701)):
    print(a,' '.join(f"{t/100:.2f}:{V['h'][t//2]:.0f}/{V['S'][t//2]:.0f}" for t in range(int(a*100),int(b*100),4)))
