"""matte3.py plate ..: Apple's subject model on close crops of each person (bg exposure, where the white beard has contrast) laid over the RVM body matte.
-> clean/<n>_m3.mp4 (gray 2160x3840). C has a third window: the lead standing at the back of the shop."""
import cv2,numpy as np,json,subprocess,sys,os
FC=json.load(open('work/faces.json')); SW,SH,Q=2160,3840,960
def track(n,s,N):
    q=np.array(FC[n][s],float); g=np.arange(N); o=[]
    for c in (1,2): y=np.interp(g,q[:,0],q[:,c]); w=np.hanning(33); w/=w.sum(); o.append(np.convolve(np.pad(y,16,'edge'),w,'valid'))
    return o[0],o[1],float(np.median(q[:,3]))
class Seg:
    def __init__(s,w,h): s.p=subprocess.Popen(['tools/segpipe',str(w),str(h)],stdin=subprocess.PIPE,stdout=subprocess.PIPE); s.w,s.h=w,h
    def __call__(s,f):
        s.p.stdin.write(cv2.cvtColor(f,cv2.COLOR_BGR2BGRA).tobytes()); s.p.stdin.flush(); return np.frombuffer(s.p.stdout.read(s.w*s.h),np.uint8).reshape(s.h,s.w)
u=np.linspace(0,1,Q,dtype=np.float32); r1=lambda x: (lambda e: e*e*(3-2*e))(np.clip(x/.07,0,1))
def keep(a,o):
    """only blobs that are mostly person in the body matte"""
    n,l,st,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8)); ok=np.zeros(n,bool)
    for i in range(1,n): m=l==i; ok[i]=st[i,4]>400 and (o[m]>.4).mean()>.45
    k=cv2.dilate(ok[l].astype(np.uint8),np.ones((9,9))) if ok.any() else np.zeros(a.shape,np.uint8); return a*k,ok.any()
if __name__=='__main__':
    seg=Seg(Q,Q)
    for n in sys.argv[1:]:
        b=cv2.VideoCapture(f'clean/{n}_bg.mp4'); m=cv2.VideoCapture(f'clean/{n}_m2.mp4' if os.path.exists(f'clean/{n}_m2.mp4') else f'clean/{n}_m.mp4'); N=int(m.get(7)); wr=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{SW}x{SH}','-r','30','-i','-','-c:v','libx264','-preset','ultrafast','-crf','8','-pix_fmt','yuv420p',f'clean/{n}_m3.tmp.mp4'],stdin=subprocess.PIPE)
        T=[(*track(n,s,N),s) for s in FC[n]]; miss=0; d=0.
        for i in range(N):
            f=b.read()[1]; o=m.read()[1][...,0]; o=(o if o.shape[0]==SH else cv2.resize(o,(SW,SH),interpolation=cv2.INTER_LINEAR)).astype(np.float32)/255
            W=[(int(min(1500,fw*8)),X[i],Y[i],.34,Y[i]+1.25*fw) for X,Y,fw,s in T]
            if n=='C': W.append((1150,1420,2330,.5,9e9))
            for S,x,y,k,ch in W:
                x0=int(np.clip(x-S/2,0,SW-S)); y0=int(np.clip(y-S*k,0,SH-S)); c=cv2.resize(f[y0:y0+S,x0:x0+S],(Q,Q),interpolation=cv2.INTER_AREA if S>Q else cv2.INTER_CUBIC); a=seg(c).astype(np.float32)/255; g=o[y0:y0+S,x0:x0+S]; go=cv2.resize(g,(Q,Q),interpolation=cv2.INTER_AREA); a,ok=keep(a,go)
                if not ok or (a>.5).sum()<.7*(go>.5).sum(): miss+=1; continue
                ex=np.minimum(1 if x0==0 else r1(u),1 if x0==SW-S else r1(1-u)); ey=np.minimum(r1(u),1 if y0==SH-S else r1(1-u)); w=cv2.resize((ey[:,None]*ex[None]).astype(np.float32) if np.ndim(ex) else np.repeat(ey[:,None],Q,1).astype(np.float32),(S,S)); a=cv2.resize(a,(S,S),interpolation=cv2.INTER_LINEAR); t=np.clip((np.arange(S)+y0-ch)/60.,0,1)[:,None].astype(np.float32); a=np.maximum(a,g*t); r=g*(1-w)+a*w; d+=np.abs(r-g).sum(); o[y0:y0+S,x0:x0+S]=r
            wr.stdin.write((o*255).round().astype(np.uint8).tobytes())
        wr.stdin.close(); wr.wait(); subprocess.run(['mv',f'clean/{n}_m3.tmp.mp4',f'clean/{n}_m3.mp4']); print(n,N,'kept old matte in',miss,'windows, px changed per frame',int(d/N),flush=True)
