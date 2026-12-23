"""join2.py : one film from the rendered chunks. EDL below: (first film frame, file); a later line wins, so a small patch file can replace a few frames.
 ./py.sh join2.py list                         which frames come from where, and what is missing
 ./py.sh join2.py master out.mp4               full film + work/mix2.wav, delivery master (crf 15 slow)
 ./py.sh join2.py draft out.mp4                small fast copy with sound (540 px) for checking
 ./py.sh join2.py cmp a.mp4 [b.mp4]            exports against the chunks, every 5th frame"""
import sys,os,glob,re,subprocess,cv2,numpy as np
from tl2 import N2
C='work/c2/'; NAMES=dict(open=0,s1a=204,s1b=354,s1c=491,s1d=850,shat=1173,zoomreal=1231,found=1347,s4=1554,house=1803,adv=1935,s6=2223,end=2584)
EDL=[(b,f'{C}{n}.mp4') for n,b in NAMES.items()]+sorted((int(re.findall(r'p(\d+)\w*\.mp4',p)[0]),p) for p in glob.glob(C+'p[0-9]*.mp4'))   # patches: p<first frame><letter>.mp4, later letters win
def plan():
    own=[None]*N2
    for a,p in EDL:
        if not os.path.exists(p) or os.path.getsize(p)<2000: continue
        if re.search(r'/p\d+\w*\.mp4$',p):                                  # a patch only counts while it is newer than the chunk it patches
            base=f"{C}{max((b,n) for n,b in NAMES.items() if b<=a)[1]}.mp4"
            if os.path.exists(base) and os.path.getmtime(base)>os.path.getmtime(p): continue
        v=cv2.VideoCapture(p); n=int(v.get(cv2.CAP_PROP_FRAME_COUNT)); v.release()
        for i in range(a,min(N2,a+n)): own[i]=(p,i-a)
    return own
def runs(own):
    r=[]
    for i,o in enumerate(own):
        k=o[0] if o else 'MISSING'
        if r and r[-1][0]==k: r[-1][2]=i
        else: r.append([k,i,i])
    return r
class Rd:
    """sequential reader over the plan"""
    def __init__(s,own): s.own=own; s.v={}; s.at={}
    def __call__(s,i,need=True):
        p,k=s.own[i]
        if p not in s.v: s.v[p]=cv2.VideoCapture(p); s.at[p]=0
        while s.at[p]<k: s.v[p].grab(); s.at[p]+=1
        s.at[p]+=1
        if not need: s.v[p].grab(); return None
        ok,f=s.v[p].read(); assert ok,(p,k); return f
if __name__=='__main__':
    own=plan(); m=sys.argv[1]
    if m=='list': [print(f'{a:5d}-{b:5d}  {a/30:6.2f}-{(b+1)/30:6.2f}  {k}') for k,a,b in runs(own)]; sys.exit()
    assert m=='cmp' or m=='draft' or all(own),'frames missing: '+str([r for r in runs(own) if r[0]=='MISSING'])
    if m=='cmp':
        V=[cv2.VideoCapture(p) for p in sys.argv[2:]]; rd=Rd(own); D=[]
        for i in range(N2):
            z=i%5==0; g=[x.grab() for x in V]; assert all(g),('short',i,g); f=rd(i,z)
            if z: s=lambda q: cv2.resize(q,(270,480),interpolation=cv2.INTER_AREA).astype(np.float32); f=s(f); D.append([np.abs(s(x.retrieve()[1])-f).mean() for x in V]+[i])
        D=np.array(D); print('frames',N2,'left over',[x.grab() for x in V],' mean/max diff per file:',[(round(D[:,k].mean(),2),round(D[:,k].max(),2),f'f{int(D[D[:,k].argmax(),-1])}') for k in range(len(V))]); sys.exit()
    out=sys.argv[2]; assert not os.path.exists(out) or 'work/' in out,'refusing to overwrite '+out; dr=m=='draft'; R=runs(own); I=[]; F=[]                       # joined as YUV with trim + concat: no colour conversion on the way
    for q,(p,a,b) in enumerate(R):
        if p=='MISSING': I+=['-f','lavfi','-i',f'color=black:s=1080x1920:r=30:d={(b-a+1)/30+.5:.3f},format=yuv420p']; k=0
        else: I+=['-i',p]; k=own[a][1]
        F.append(f'[{q}:v]trim=start_frame={k}:end_frame={k+b-a+1},setpts=PTS-STARTPTS,setsar=1[v{q}]')
    F.append(''.join(f'[v{q}]' for q in range(len(R)))+f'concat=n={len(R)}:v=1:a=0'+(',scale=540:960' if dr else '')+'[o]')
    enc=['-preset','veryfast','-crf','20'] if dr else ['-preset','slow','-crf','15','-profile:v','high']
    r=subprocess.run(['ffmpeg','-nostdin','-v','error','-y',*I,'-i','work/mix2.wav','-filter_complex',';'.join(F),'-map','[o]','-map',f'{len(R)}:a','-c:v','libx264',*enc,'-pix_fmt','yuv420p','-r','30','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart',out]); print(out,len(R),'pieces rc',r.returncode)
