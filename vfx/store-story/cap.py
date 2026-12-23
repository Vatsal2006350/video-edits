"""cap.py: the type system. phrase captions (Montserrat bold, one yellow word) + hero words (DIN Condensed, yellow, soft glow)."""
import cv2,numpy as np
from functools import lru_cache
from fx import *
YEL=(33,222,255); WHT=(255,255,255); CAPF='Montserrat-Bold.ttf'; DIN='/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf'
def _run(txts,cols,f,sw):
    x=0; parts=[]
    for t,c in zip(txts,cols): parts.append((x,t,c)); x+=f.getlength(t)
    a,d=f.getmetrics(); w,h=int(x)+2*sw+8,a+d+2*sw+8; rgb=np.zeros((h,w,3),np.float32); A=np.zeros((h,w),np.float32); E=np.zeros((h,w),np.float32)
    for x0,t,c in parts:
        im=Image.new('L',(w,h)); ImageDraw.Draw(im).text((x0+sw+4,sw+4),t,font=f,fill=255); m=np.asarray(im,np.float32)/255; rgb=rgb*(1-m[...,None])+np.array(c,np.float32)*m[...,None]; A=np.maximum(A,m)
        im=Image.new('L',(w,h)); ImageDraw.Draw(im).text((x0+sw+4,sw+4),t,font=f,fill=255,stroke_width=sw,stroke_fill=255); E=np.maximum(E,np.asarray(im,np.float32)/255)
    return rgb,A,E
@lru_cache(None)
def caption(line,size=62,maxw=700,stk=3):
    """'*word*' is yellow. Returns BGR,alpha,edge for one centred block (1-2 lines)."""
    f=font(CAPF,size); rows=line.split('|'); R=[]
    for r in rows:
        seg=r.split('*'); t=[]; c=[]
        for i,s in enumerate(seg):
            if s: t.append(s); c.append(YEL if i%2 else WHT)
        R.append((t,c))
    wd=max(sum(f.getlength(x) for x in t) for t,_ in R)
    if wd>maxw: return caption(line,int(size*maxw/wd),maxw,stk)
    P=[_run(t,c,f,stk) for t,c in R]; w=max(p[0].shape[1] for p in P); lh=int(size*1.12); h=lh*(len(P)-1)+P[0][0].shape[0]; B=np.zeros((h,w,3),np.float32); A=np.zeros((h,w),np.float32); E=np.zeros((h,w),np.float32)
    for i,(b,a,e) in enumerate(P):
        x=(w-b.shape[1])//2; y=i*lh; s=np.s_[y:y+b.shape[0],x:x+b.shape[1]]; B[s]=np.where(a[...,None]>0,b,B[s]); A[s]=np.maximum(A[s],a); E[s]=np.maximum(E[s],e)
    return B,A,E
def put(f,B,A,E,cx,cy,s=1.,al=1.):
    h,w=A.shape; M=np.float32([[s,0,cx-s*w/2],[0,s,cy-s*h/2]]); k=lambda x: cv2.warpAffine(x,M,(W,H),flags=cv2.INTER_LINEAR if s<=1 else cv2.INTER_CUBIC)
    y0,y1=int(max(0,cy-s*h/2-4)),int(min(H,cy+s*h/2+4)); b=k(B)[y0:y1]; a=(cl(k(A))[y0:y1]*al)[...,None]; e=(cl(k(E))[y0:y1]*al)[...,None]; g=f[y0:y1]; g=g*(1-e*.62); g=g*(1-a)+b*a; f[y0:y1]=g; return f
@lru_cache(None)
def hero(t,size,color=YEL,fn=DIN):
    f=font(fn,size); b=f.getbbox(t); p=int(size*.42); im=Image.new('L',(b[2]-b[0]+2*p,b[3]-b[1]+2*p)); ImageDraw.Draw(im).text((p-b[0],p-b[1]),t,font=f,fill=255); m=np.asarray(im,np.float32)/255
    g=cv2.GaussianBlur(m,(0,0),size*.035)*.55+cv2.GaussianBlur(m,(0,0),size*.12)*.42; return m,g,np.array(color,np.float32),p
def puthero(f,t,size,cx,cy,s=1.,al=1.,glow=1.,color=YEL,occ=None,r=0.,xs=1.):
    """occ: alpha of what stands in front (people), so the word sits behind them."""
    m,g,c,p=hero(t,size,color); h,w=m.shape; M=sim(s,w/2,h/2,cx,cy,r); 
    if xs!=1: M=M@np.float32([[xs,0,w/2*(1-xs)],[0,1,0],[0,0,1]])
    k=lambda x: cv2.warpAffine(x,M,(W,H),flags=cv2.INTER_LINEAR); a=k(m)*al; q=k(g)*al*glow
    if occ is not None: a=a*(1-occ); q=q*(1-occ*.8)
    q=q[...,None]; a=a[...,None]; f=255-(255-np.clip(f,0,255))*(1-q*c/255*.85); return f*(1-a)+c*a
