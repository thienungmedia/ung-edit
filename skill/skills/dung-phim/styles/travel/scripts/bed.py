import subprocess,sys
# bed.py <track_long.wav> <track_LUFS> <out.wav>
TR,LU,OUT=sys.argv[1],float(sys.argv[2]),sys.argv[3]
HE,INTRO,OS,DUR=55.52,6.32,188.16,193.16
JL=-12.6; DUCK=0.17; JG=0.8; OG=0.6
nt=10**((-14-LU)/20); nj=10**((-14-JL)/20)
B=DUR-(HE+INTRO); o=OS-(HE+INTRO)
fc=(f"[0:a]atrim=0:{HE},asetpts=PTS-STARTPTS,volume={nt*DUCK:.4f},afade=t=out:st={HE-0.4}:d=0.4[h];"
    f"[1:a]atrim=0.7:{0.7+INTRO},asetpts=PTS-STARTPTS,volume={nj*JG:.4f},afade=t=in:d=0.05,afade=t=out:st={INTRO-0.6}:d=0.6[j];"
    f"[0:a]atrim=0:{B},asetpts=PTS-STARTPTS,volume=volume='{nt:.4f}*({DUCK}+({OG}-{DUCK})*min(1,max(0,(t-{o})/0.5)))':eval=frame,afade=t=in:d=0.3,afade=t=out:st={B-1.5}:d=1.5[b];"
    f"[h][j][b]concat=n=3:v=0:a=1[o]")
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',TR,'-i','j.wav','-filter_complex',fc,'-map','[o]','-ar','48000','-ac','2',OUT],check=True)
print(OUT, subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',OUT],capture_output=True,text=True).stdout.strip())
