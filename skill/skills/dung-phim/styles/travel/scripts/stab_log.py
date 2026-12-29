"""10-bit log proxy of a Pocket clip, stabilised (translation+roll, smoothed path). stab.py IN start dur OUT"""
import cv2,numpy as np,subprocess,sys
f,st,du,out=sys.argv[1:5]; W,H=1144,2034; cv2.setNumThreads(2)
src=['ffmpeg','-nostdin','-v','error','-ss',st,'-t',du,'-i',f,'-map','0:v:0','-an']
g=subprocess.Popen(src+['-vf','fps=25,scale=572:1017,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
prev=None;D=[]
while True:
    b=g.stdout.read(572*1017)
    if len(b)<572*1017: break
    im=cv2.createCLAHE(3).apply(np.frombuffer(b,np.uint8).reshape(1017,572))
    if prev is not None:
        p=cv2.goodFeaturesToTrack(prev,500,.005,9); q,s,_=cv2.calcOpticalFlowPyrLK(prev,im,p,None,winSize=(21,21)); s=s[:,0]==1
        M,_=cv2.estimateAffinePartial2D(p[s],q[s],method=cv2.RANSAC,ransacReprojThreshold=1.0)
        if M is None: D.append((0,0,0))
        else:
            a=np.arctan2(M[1,0],M[0,0]); c=np.array([286,508.5]); d=M[:,:2]@c+M[:,2]-c; D.append((d[0]*2,d[1]*2,a))
    prev=im
T=np.vstack([[0,0,0],np.cumsum(D,0)]); n=len(T); sg=20
k=np.exp(-.5*(np.arange(-60,61)/sg)**2); k/=k.sum(); S=np.stack([np.convolve(np.pad(T[:,i],60,mode='reflect'),k,'valid') for i in range(3)],1)
C=S-T; C[:,2]=np.clip(C[:,2],-.006,.006); C[:,:2]=np.clip(C[:,:2],[-26,-44],[26,44])
r=subprocess.Popen(src+['-vf',f'fps=25,scale={W}:{H}:flags=lanczos:in_color_matrix=bt709,format=rgb48le','-f','rawvideo','-'],stdout=subprocess.PIPE)
w=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb48le','-s','1080x1920','-r','25','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-profile:v','high10','-crf','10','-preset','veryfast','-threads','4','-g','25',out],stdin=subprocess.PIPE)
for i in range(n):
    b=r.stdout.read(W*H*6)
    if len(b)<W*H*6: break
    im=np.frombuffer(b,np.uint16).reshape(H,W,3); a=C[i,2]; c,s=np.cos(a),np.sin(a)
    M=np.array([[c,-s,0],[s,c,0]]); ce=np.array([W/2,H/2]); M[:,2]=np.array([540,960])-M[:,:2]@ce+C[i,:2]
    w.stdin.write(cv2.warpAffine(im,M,(1080,1920),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).tobytes())
w.stdin.close();w.wait();print(out,n,'max shift',np.abs(C[:,:2]).max(0).round(1),'jitter in',np.abs(np.diff(T,2,axis=0))[:,:2].mean(0).round(2),'left',np.abs(np.diff(T+C,2,axis=0))[:,:2].mean(0).round(2))
