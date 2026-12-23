"""matte2.py A B ..: close 4K crops of each head+torso from the BG exposure (white beard reads there), blended into the full-body matte -> clean/<n>_m2.mp4 (gray 2160x3840)"""
import cv2,numpy as np,torch,json,subprocess,sys
dev='mps'; net=torch.hub.load('PeterL1n/RobustVideoMatting','resnet50',trust_repo=True).eval().to(dev); FC=json.load(open('work/faces.json')); SW,SH,Q=2160,3840,832
def track(n,s,N):
    q=np.array(FC[n][s],float); g=np.arange(N); o=[]
    for c in (1,2): y=np.interp(g,q[:,0],q[:,c]); w=np.hanning(33); w/=w.sum(); o.append(np.convolve(np.pad(y,16,'edge'),w,'valid'))
    return o,float(np.median(q[:,3]))
u=np.linspace(0,1,Q,dtype=np.float32); e=np.clip(np.minimum(u,1-u)/.09,0,1); e=e*e*(3-2*e)
for n in sys.argv[1:]:
    b=cv2.VideoCapture(f'clean/{n}_bg.mp4'); m=cv2.VideoCapture(f'clean/{n}_m.mp4'); N=int(m.get(7)); wr=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{SW}x{SH}','-r','30','-i','-','-c:v','libx264','-preset','ultrafast','-crf','8','-pix_fmt','yuv420p',f'clean/{n}_m2.tmp.mp4'],stdin=subprocess.PIPE)
    T={s:track(n,s,N) for s in 'LR'}; rec={s:[None]*4 for s in 'LR'}
    with torch.no_grad():
        for i in range(N):
            f=b.read()[1]; o=cv2.resize(m.read()[1][...,0],(SW,SH),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
            for s in 'LR':
                (X,Y),fw=T[s]; S=int(min(1500,fw*9)); x0=int(np.clip(X[i]-S/2,0,SW-S)); y0=int(np.clip(Y[i]-S*.32,0,SH-S)); c=cv2.resize(f[y0:y0+S,x0:x0+S],(Q,Q),interpolation=cv2.INTER_AREA); t=torch.from_numpy(c[...,::-1].copy()).to(dev).permute(2,0,1)[None].float()/255
                for _ in range(6 if i==0 else 1): _,p,*r=net(t,*rec[s],downsample_ratio=.6); rec[s]=r
                a=cv2.resize(p[0,0].clamp(0,1).cpu().numpy(),(S,S),interpolation=cv2.INTER_LINEAR)
                ex=np.where((x0==0)&(u<.5),1,e) if x0==0 else (np.where(u>.5,1,e) if x0==SW-S else e); w=cv2.resize((e[:,None]*ex[None]).astype(np.float32),(S,S)); g=o[y0:y0+S,x0:x0+S]; o[y0:y0+S,x0:x0+S]=g*(1-w)+a*w
            wr.stdin.write((o*255).round().astype(np.uint8).tobytes())
    wr.stdin.close(); wr.wait(); subprocess.run(['mv',f'clean/{n}_m2.tmp.mp4',f'clean/{n}_m2.mp4']); print(n,N,flush=True)
