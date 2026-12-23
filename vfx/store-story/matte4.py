"""matte4.py plate [a b [tag]] : hair-level cut-outs (ViTMatte on the BG exposure, trimap from the _m3 silhouette), motion-stabilised over 3 frames, and a KEY
exposure whose edge pixels carry only the person's own colour (no lit wall). Lens you can see the wall through -> mostly transparent.
-> clean/<n>_m4.mp4 (gray) and clean/<n>_key4.mp4 (both 2160x3840). With a b [tag]: writes clean/t_<tag>_m4/_key4 for that range only."""
import cv2,numpy as np,torch,json,subprocess,sys,os,time
from collections import deque
from transformers import VitMatteForImageMatting
from pymatting import estimate_foreground_ml
FC=json.load(open('work/faces.json')); SW,SH=2160,3840; DEV='mps'; HALF=os.environ.get('HALF','1')=='1'
torch.mps.set_per_process_memory_fraction(.42)                          # on a 24 GB Mac this job once grew to 14
net=VitMatteForImageMatting.from_pretrained('hustvl/vitmatte-small-composition-1k').eval().to(DEV)
def track(n,s,N):
    q=np.array(FC[n][s],float); g=np.arange(N); o=[]
    for c in (1,2): y=np.interp(g,q[:,0],q[:,c]); w=np.hanning(33); w/=w.sum(); o.append(np.convolve(np.pad(y,16,'edge'),w,'valid'))
    return o[0],o[1],float(np.median(q[:,3]))
el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); ss=lambda x,a,b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); G=lambda x,s: cv2.GaussianBlur(x,(0,0),s)
_SZ={}
def vit(im,T,part='u'):
    h,w=T.shape; H_,W_=(h+31)//32*32,(w+31)//32*32; o=_SZ.get(part,(0,0)); H_,W_=max(H_,o[0]),max(W_,o[1]); _SZ[part]=(H_,W_)                     # one padded size per part: every new size costs GPU memory for good
    im=cv2.copyMakeBorder(im,0,H_-h,0,W_-w,cv2.BORDER_REPLICATE); T2=cv2.copyMakeBorder(T,0,H_-h,0,W_-w,cv2.BORDER_REPLICATE)
    x=torch.from_numpy(im[...,::-1].copy()).permute(2,0,1).float()/127.5-1; t=torch.from_numpy(T2).float()[None]/255
    with torch.no_grad(): a=net(pixel_values=torch.cat([x,t],0)[None].to(DEV)).alphas[0,0].float().cpu().numpy()[:h,:w]
    del x,t; torch.mps.empty_cache(); a[T==255]=1; a[T==0]=0; return np.clip(a,0,1)
def trimap(m,X,Y,fw,x0,y0):
    """unknown band around the old silhouette: narrow on the jacket, wider round the hair, widest on the jeans (floor and denim look alike)"""
    k=fw/110.; di=cv2.distanceTransform((m>215).astype(np.uint8),cv2.DIST_L2,5); do=cv2.distanceTransform((m<40).astype(np.uint8),cv2.DIST_L2,5); h,w=m.shape; yy=np.arange(h)[:,None]+y0; xx=np.arange(w)[None]+x0
    top=ss(yy,Y-.1*fw,Y-.5*fw); low=ss(yy,Y+3.6*fw,Y+4.6*fw); ri=(15+5*(1-top)*ss(yy,Y+1.4*fw,Y+1.9*fw)+14*low)*k; ro=(20+10*top+16*low)*k; T=np.full(m.shape,128,np.uint8); T[di>ri*np.ones_like(di)]=255; T[do>ro*np.ones_like(do)]=0; return T
def person_alpha(f,m,X,Y,fw):
    """close crop of head + torso at full size, legs at a lower size; returns (alpha, weight, box)"""
    x0,x1=int(max(0,X-5.0*fw)),int(min(SW,X+5.0*fw)); ya,yb,yc=int(max(0,Y-2.2*fw)),int(min(SH,Y+6.6*fw)),int(min(SH,Y+17*fw)); H_=yc-ya; W_=x1-x0; A=np.zeros((H_,W_),np.float32)
    def part(y0,y1,sc):
        c=f[y0:y1,x0:x1]; t=trimap(m[y0:y1,x0:x1],X,Y,fw,x0,y0)
        if sc<1: s=(max(32,int(c.shape[1]*sc)),max(32,int(c.shape[0]*sc))); c=cv2.resize(c,s,interpolation=cv2.INTER_AREA); t2=cv2.resize(t,s,interpolation=cv2.INTER_NEAREST)
        else: t2=t
        if not (t2==128).any(): return (t==255).astype(np.float32)
        a=vit(c,t2,'l' if y0>ya else 'u')
        if sc<1: a=cv2.resize(a,(x1-x0,y1-y0),interpolation=cv2.INTER_CUBIC).clip(0,1); a[t==255]=1; a[t==0]=0
        return a
    ar=(yb-ya)*W_; up=part(ya,yb,min(1.,(1.65e6/ar)**.5)); A[:yb-ya]=up
    if yc>yb+40:
        o=int(.9*fw); lo=part(yb-o,yc,min(.62,(.7e6/((yc-yb+o)*W_))**.5)); r=ss(np.arange(o),0,o-1)[:,None].astype(np.float32); A[yb-ya-o:yb-ya]=up[-o:]*(1-r)+lo[:o]*r; A[yb-ya:]=lo[o:]
    wx=np.minimum(1 if x0==0 else np.clip(np.arange(W_)/(.5*fw),0,1),1 if x1==SW else np.clip((W_-1-np.arange(W_))/(.5*fw),0,1)); w=np.repeat((wx*np.ones(W_)+1e-3)[None],H_,0).astype(np.float32); return A,w,(x0,ya,x1,yc)
def lens(f,Xi,Yi,fw,lo):
    """the glass in front of his eye when he turns sideways shows the bright wall. a brightness key inside a soft window that travels with his head: no yes/no decision, so it can not flicker"""
    x0,x1,y0,y1=int(Xi-.95*fw),int(Xi+.06*fw),int(Yi-.42*fw),int(Yi+.12*fw); c=f[y0:y1,x0:x1].astype(np.float32); l=G(c.max(2)*.5+c.mean(2)*.5,1.1); u=(np.arange(x0,x1)-Xi)/fw; v=(np.arange(y0,y1)-Yi)/fw; wx=ss(u,-.92,-.80)*(1-ss(u,-.10,.02)); wv=ss(v,-.33,-.25)*(1-ss(v,-.03,.07)); return (ss(l,lo,lo+30)*wx[None]*wv[:,None]).astype(np.float32),(x0,y0,x1,y1)
def skinlevel(n,T,N):
    """how bright his skin and moustache get on the BG exposure: the glass key starts above that"""
    c=cv2.VideoCapture(f'clean/{n}_bg.mp4'); r={}
    for s,(X,Y,fw) in T.items():
        q=[]
        for i in range(0,N,max(1,N//8)): c.set(1,i); f=c.read()[1]; z=f[int(Y[i]-.05*fw):int(Y[i]+.12*fw),int(X[i]-.12*fw):int(X[i]+.18*fw)].astype(np.float32); q.append(np.percentile(z.max(2)*.5+z.mean(2)*.5,85))
        r[s]=float(max(84,np.median(q)*1.30))
    return r
def clean_key(K,a,k):
    """edge pixels keep only the person's own colour: ML foreground, never brighter than the solid person just inside the edge"""
    F=estimate_foreground_ml(K[...,::-1].astype(np.float64)/255,a.astype(np.float64))[...,::-1].astype(np.float32)*255; hf=lambda x: cv2.resize(x,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    core=cv2.erode((a>.985).astype(np.uint8),el(max(2,int(round(5*k))))).astype(np.float32); c2=hf(core); K2=hf(K.astype(np.float32)); num=np.zeros_like(K2); den=np.zeros_like(c2); 
    for s,w in ((3.*k,1.),(9.*k,.02),(30.*k,.0004)): num+=w*G(K2*c2[...,None],s); den+=w*G(c2,s)
    E=cv2.resize(num/np.maximum(den,1e-7)[...,None],(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR); D=cv2.distanceTransform((a>.5).astype(np.uint8),cv2.DIST_L2,5); w=(1-ss(D,4*k,11*k))[...,None].astype(np.float32); lim=np.minimum(F,E*1.10+5); F=F*(1-w)+lim*w; e=ss(a,.25,.02)[...,None]; return F*(1-e)+np.minimum(E,F)*e
fl=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
def warpto(a1,g0,g1):
    """alpha of a neighbour frame moved onto this one; weight falls where the pictures disagree"""
    F=fl.calc(g0,g1,None); h,w=g0.shape; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); gw=cv2.remap(g1,xx+F[...,0],yy+F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); W_=np.exp(-(G(np.abs(gw.astype(np.float32)-g0),1.5)/9.)**2); H1,W1=a1.shape; F2=cv2.resize(F,(W1,H1),interpolation=cv2.INTER_LINEAR)*(W1/w); Y1,X1=np.mgrid[0:H1,0:W1].astype(np.float32); return cv2.remap(a1,X1+F2[...,0],Y1+F2[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),cv2.resize(W_,(W1,H1),interpolation=cv2.INTER_LINEAR)
def writer2(out):
    """one encoder process for both files (the compute guard allows two on this Mac): the frame carries the KEY picture on top and the mask below"""
    return subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{SW}x{SH*2}','-r','30','-i','-','-filter_complex',f'[0]split[a][b];[a]crop={SW}:{SH}:0:0[k];[b]crop={SW}:{SH}:0:{SH},format=gray[m]','-map','[m]','-c:v','libx264','-preset','ultrafast','-crf','8','-pix_fmt','yuv420p',out+'_m4.tmp.mp4','-map','[k]','-c:v','h264_videotoolbox','-b:v','95M','-maxrate','120M','-bufsize','120M','-pix_fmt','yuv420p',out+'_key4.tmp.mp4'],stdin=subprocess.PIPE)
USED=dict(A=(5,237),D=(12,210),E=(15,85),B=(9,111),C=(12,50),Q=(23,125),W=(30,214),I=(27,182))              # plate frames the film shows, with a margin; outside them the old mask and key are copied
def run(n,a0=None,a1=None,tag=None):
    lo_,hi_=USED.get(n,(0,10**6)) if tag is None else (0,10**6)
    cb,ck,cm=[cv2.VideoCapture(f'clean/{n}_{x}.mp4') for x in ('bg','key','m3')]; N=int(cm.get(7)); T={s:track(n,s,N) for s in FC[n]}; a0=a0 or 0; a1=min(N,(a1 or N)); 
    for c in (cb,ck,cm): c.set(1,a0) if a0 else None
    out=f'clean/{"t_"+tag if tag else n}'; wr=writer2(out); P=[t for t in T.values()]; LO=list(skinlevel(n,T,N).values()); R=None; buf=deque(); t0=time.time(); lensn=0
    x0=int(max(0,min(t[0].min()-5*t[2] for t in P))); x1=int(min(SW,max(t[0].max()+5*t[2] for t in P))); y0=int(max(0,min(t[1].min()-2.2*t[2] for t in P))); y1=int(min(SH,max(t[1].max()+17*t[2] for t in P))); hs=lambda f: cv2.resize(cv2.cvtColor(f[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    def emit(p,c,q):
        i,f,K,m,a,g=c; nu=a*2; de=np.full(a.shape,2.,np.float32)
        for o in (p,q):
            if o is not None: w_,ww=warpto(o[4],g,o[5]); nu+=w_*ww; de+=ww
        A=nu/de; full=np.zeros((SH,SW),np.float32); full[y0:y1,x0:x1]=A
        A=full[y0:y1,x0:x1]; Kc=K[y0:y1,x0:x1]; F=clean_key(Kc,A,P[0][2]/110.); near=cv2.dilate((A>.004).astype(np.uint8),el(9))[...,None].astype(bool); Ko=K.copy(); Ko[y0:y1,x0:x1]=np.where(near,np.clip(F,0,255),Kc).round().astype(np.uint8)
        wr.stdin.write(Ko.tobytes()); wr.stdin.write(cv2.merge([(full*255).round().astype(np.uint8)]*3).tobytes())
    prev=cur=None
    for i in range(a0,a1):
        f=cb.read()[1]; K=ck.read()[1]; m=cm.read()[1]
        if f is None or K is None or m is None: break
        if not lo_<=i<=hi_:
            if cur is not None: emit(prev,cur,None)
            prev=cur=None; wr.stdin.write(K.tobytes()); wr.stdin.write(m.tobytes()); continue
        m=m[...,0]; nu=np.zeros((SH,SW),np.float32); de=np.full((SH,SW),1e-6,np.float32)
        for X,Y,fw in P: A,w,(u0,v0,u1,v1)=person_alpha(f,m,X[i],Y[i],fw); nu[v0:v1,u0:u1]+=A*w; de[v0:v1,u0:u1]+=w
        al_=nu/de
        for (X,Y,fw),lo in zip(P,LO):
            L,(u0,v0,u1,v1)=lens(f,X[i],Y[i],fw,lo); lensn+=int(L.max()>.3); al_[v0:v1,u0:u1]*=1-.80*L
        a=al_[y0:y1,x0:x1]; rest=de[y0:y1,x0:x1]<1e-4; a[rest]=(m[y0:y1,x0:x1].astype(np.float32)/255)[rest]; nxt=(i,f,K,m,a,hs(f))
        if cur is not None: emit(prev,cur,nxt)
        prev,cur=cur,nxt
        if (i-a0)%30==29: print(n,i,round((time.time()-t0)/(i-max(a0,lo_)+1),2),'s/frame, gpu GB',round(torch.mps.driver_allocated_memory()/1e9,1),flush=True)
    if cur is not None: emit(prev,cur,None)
    wr.stdin.close(); assert wr.wait()==0
    for x in ('m4','key4'): os.replace(f'{out}_{x}.tmp.mp4',f'{out}_{x}.mp4')
    print(n,a0,a1,'done, lens frames',lensn,'glass key from',[round(x) for x in LO],round(time.time()-t0),'s',flush=True)
if __name__=='__main__':
    if os.path.exists('work/m4_next.txt'):                               # plates that jump the queue
        nx=open('work/m4_next.txt').read().split(); os.remove('work/m4_next.txt'); [run(n) for n in nx]
    if len(sys.argv)>=4 and sys.argv[2].isdigit(): run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else 'x')
    else:
        for n in sys.argv[1:]: run(n)
