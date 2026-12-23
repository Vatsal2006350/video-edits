"""pops.py: 2.5D sprites for real product photos and real cut-outs from the store: size/rotation/flip with true motion blur, focus blur, occlusion by people."""
import cv2,numpy as np
from fx import *
_S={}
class Spr:
    def __init__(s,p):
        a=p if isinstance(p,np.ndarray) else cv2.imread(p,-1); a=a.astype(np.float32); a[...,:3]*=a[...,3:]/255; s.m=[a]
        while max(s.m[-1].shape[:2])>90: s.m.append(cv2.resize(s.m[-1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
        s.h,s.w=a.shape[:2]; s.L=max(s.h,s.w)
def spr(n):
    if n not in _S: _S[n]=Spr(n if '/' in n else f'cut/shoe/{n}.png')
    return _S[n]
def _one(buf,x0,y0,S,cx,cy,size,r,sx,sy):
    z=size/S.L; k=0
    while k<len(S.m)-1 and z*(2**(k+1))<=1.02: k+=1
    im=S.m[k]; h,w=im.shape[:2]; q=z*S.w/w; c,s_=np.cos(r),np.sin(r); A=np.float32([[q*sx*c,-q*sy*s_,0],[q*sx*s_,q*sy*c,0]]); A[:,2]=[cx-x0-(A[0,0]*w/2+A[0,1]*h/2),cy-y0-(A[1,0]*w/2+A[1,1]*h/2)]
    return cv2.warpAffine(im,A,(buf.shape[1],buf.shape[0]),flags=cv2.INTER_LINEAR if z*(2**k)<=1.02 else cv2.INTER_CUBIC)
def draw(f,n,fn,t,occ=None,shade=(1,1,1),blur=0.,al=1.,shut=.5,maxn=24,fps=30.,step=4.5):
    """fn(t) -> cx,cy,size,rot(rad, clockwise),sx,sy. f: float BGR frame (edited in place and returned)."""
    S=spr(n) if isinstance(n,str) else n; A_=fn(t-shut/2/fps); B_=fn(t+shut/2/fps); d=max(abs(A_[0]-B_[0]),abs(A_[1]-B_[1]),abs(A_[2]-B_[2])*.6,abs(A_[3]-B_[3])*A_[2]*.4); N=int(np.clip(np.ceil(d/step),1,maxn)); P=[fn(t+(k/(N-1)-.5)*shut/fps) for k in range(N)] if N>1 else [fn(t)]
    x0=max(0,int(min(p[0]-p[2]*.75 for p in P))-4); x1=min(W,int(max(p[0]+p[2]*.75 for p in P))+4); y0=max(0,int(min(p[1]-p[2]*.75 for p in P))-4); y1=min(H,int(max(p[1]+p[2]*.75 for p in P))+4)
    if x1-x0<3 or y1-y0<3 or P[0][2]<2: return f
    buf=np.zeros((y1-y0,x1-x0,4),np.float32)
    for p in P: buf+=_one(buf,x0,y0,S,*p)
    buf=np.clip(buf/N,0,255); 
    if blur>.6: buf=cv2.GaussianBlur(buf,(0,0),blur)
    a=buf[...,3:]/255*al; a_=a if occ is None else a*(1-occ[y0:y1,x0:x1,None]); c=np.clip(buf[...,:3],0,255)*np.array(shade[::-1],np.float32)*(al if occ is None else al*(1-occ[y0:y1,x0:x1,None])); s=np.s_[y0:y1,x0:x1]; f[s]=f[s]*(1-a_)+c; return f
def shadow(f,cx,cy,w,h,al,soft=.35,occ=None):
    """contact shadow on a real surface (only where a product stands on a floor or table)"""
    x0,x1,y0,y1=int(max(0,cx-w)),int(min(W,cx+w)),int(max(0,cy-h*1.6)),int(min(H,cy+h*1.6))
    if x1<=x0 or y1<=y0 or al<=0: return f
    Y,X=np.mgrid[y0:y1,x0:x1].astype(np.float32); d=np.sqrt(((X-cx)/(w/2))**2+((Y-cy)/(h/2))**2); a=(1-ss(d,1-soft*1.6,1+soft*1.6))*al
    if occ is not None: a=a*(1-occ[y0:y1,x0:x1])
    f[y0:y1,x0:x1]*=(1-a[...,None]); return f
def spin(u):
    """one turn step: 0..1 -> x scale of a card flipping past edge-on, fast in the middle"""
    return abs(np.cos(np.pi*u))
