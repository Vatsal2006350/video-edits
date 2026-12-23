"""look.py: the two-exposure relight. People come from the opened KEY exposure through a soft person matte, everything else
(store, sign, floor) stays on the BG exposure, so the YourBrand logo is never touched. All at source 4K, sampled through one warp."""
import cv2,os,numpy as np
from fx import *
SW,SH=2160,3840
G4=dict(clean=False)                                                  # set by the plate that was read last: its cut-out is hair-level (matte4), so nothing needs to be tightened or hardened
_K5=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
def decon(k,m):
    """edge pixels take their colour from the solid person just inside them: no sign, lamp or shelf colour is left in hair, beard or jacket"""
    ys,xs=np.where(m[::4,::4]>.004)
    if not len(ys): return k
    y0,y1,x0,x1=max(0,ys.min()*4-40),min(H,ys.max()*4+44),max(0,xs.min()*4-40),min(W,xs.max()*4+44); q=k[y0:y1,x0:x1]; c=cv2.erode((m[y0:y1,x0:x1]>.965).astype(np.float32),_K5); s=q*c[...,None]; o=q.copy(); done=c>0
    for r in (7,13,25,45):
        bw=cv2.blur(c,(r,r)); f=(~done)&(bw>2e-3)
        if f.any(): bs=cv2.blur(s,(r,r)); o[f]=bs[f]/bw[f][:,None]; done|=f
    o=cv2.GaussianBlur(o,(0,0),.8)*(1-c[...,None])+q*c[...,None]; e=cv2.GaussianBlur(c,(0,0),1.1)[...,None]; k=k.copy(); k[y0:y1,x0:x1]=q*e+o*(1-e); return k
class Fill:
    """a clip with single frames replaced by pictures (clean/x4, made by fill_m4.py)"""
    def __init__(s,base,n,k): s.b=base; s.n=base.n; s.k=k; s.p={int(f[len(n)+1:-6]):'clean/x4/'+f for f in (os.listdir('clean/x4') if os.path.isdir('clean/x4') else []) if f.startswith(n+'_') and f.endswith(f'_{k}.png')}; s.c={}
    def __getitem__(s,i):
        j=int(np.floor(cl(i,0,s.n-1)+1e-3))
        if j not in s.p: return s.b[i]
        if j not in s.c: s.c={} if len(s.c)>2 else s.c; s.c[j]=cv2.imread(s.p[j],cv2.IMREAD_GRAYSCALE if s.k=='m' else cv2.IMREAD_COLOR)
        return s.c[j]
class Plate:
    def __init__(s,n):
        s.n=n; s.bg=Clip(f"clean/{n}_bg.mp4",keep=3); s.key=Clip(f"clean/{n}_key.mp4",keep=3); q=[(f"clean/{n}_m3.mp4",1.),(f"clean/{n}_m2.mp4",1.),(f"clean/{n}_m.mp4",2.)]; p2,s.mk=[x for x in q if os.path.exists(x[0])][0]; s.m=Matte(p2,keep=3); s.len=min(s.m.n,s.bg.n); s.clean=False
        if os.path.exists(f'clean/{n}_m4.mp4') and os.path.exists(f'clean/{n}_key4.mp4') and not os.environ.get('OLDM'): s.m=Matte(f'clean/{n}_m4.mp4',keep=3); s.mk=1.; s.key=Clip(f'clean/{n}_key4.mp4',keep=3); s.clean=True; s.m=s.m if os.environ.get('NOFILL') else Fill(s.m,n,'m'); s.key=s.key if os.environ.get('NOFILL') else Fill(s.key,n,'k'); s.len=min(s.m.n,s.bg.n)   # m3 = Vision on close crops (solid beards), m2 = refined, m = raw
    def layers(s,i,M,q=cv2.INTER_AREA):
        """M: 2x3 or 3x3 from 4K source px to output px. Returns bg, key, alpha in output space (float32)."""
        M=np.vstack([M,[0,0,1]]) if M.shape[0]==2 else M; z=np.sqrt(abs(np.linalg.det(M[:2,:2]))); q=cv2.INTER_AREA if z<.8 else cv2.INTER_CUBIC
        def w(im,A,k): 
            if z<.62:                                                  # prefilter: halve first so warps do not alias
                im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); A=A@np.diag([2.,2.,1.])
            return cv2.warpPerspective(im,A,(W,H),flags=cv2.INTER_LINEAR if k else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        b=w(s.bg[i],M,0).astype(np.float32); k=w(s.key[i],M,0).astype(np.float32); A_=M@np.diag([s.mk,s.mk,1.]); im_=s.m[i]; G4['clean']=s.clean
        if s.clean and z<.62: im_=cv2.resize(im_,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); A_=A_@np.diag([2.,2.,1.])
        m=cv2.warpPerspective(im_,A_,(W,H),flags=cv2.INTER_LINEAR).astype(np.float32)/255
        if s.clean and not os.environ.get('NODECON'): k=decon(k,m)
        return b,k,m
def skin(k):
    """Gentle beauty light: open the mids, keep highlights, neutral-warm."""
    k=curve(k,[(0,0),(.12,.12),(.35,.40),(.6,.68),(.85,.89),(1,.985)]); g=k.mean(2,keepdims=True); k=g+(k-g)*1.06
    return k*np.array([.965,1.,1.02],np.float32)
def grade_bg(b,dim=.86):
    g=b.mean(2,keepdims=True); b=g+(b-g)*1.12; b=curve(b*dim,[(0,0),(.1,.07),(.5,.5),(1,1)]); return b
def edge(m):
    """the alpha that goes into the picture"""
    return np.clip(cv2.GaussianBlur(m,(0,0),.55),0,1) if G4['clean'] else ss(cv2.GaussianBlur(m,(0,0),1.1),.08,.92)
def relight(b,k,m,amt=1.,dim=.86):
    """amt 0 = as shot, 1 = fully lit."""
    a=edge(m); p=skin(k); base=grade_bg(b,dim); wr=.09 if G4['clean'] else .16
    person=curve(b,[(0,0),(1,1)])*(1-amt)+p*amt
    # light wrap: a little of the store's glow on the edge so they sit in the room
    ed=cl(cv2.GaussianBlur(1-a,(0,0),9)-.25)*a; glow=cv2.GaussianBlur(base,(0,0),22)
    person=person*(1-wr*ed[...,None])+glow*wr*ed[...,None]
    return base*(1-a[...,None])+person*a[...,None],a
