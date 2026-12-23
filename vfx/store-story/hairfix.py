"""hairfix.py: dark scenes only. Round the top of the head the cut-out had to guess the colour of the hair edge, and on black that guess glowed (pale rim, a pink blob for ten frames, a sliver of the red poster).
In that thin zone, found by comparing the guessed colours with the real opened footage, the person fades out and the real frame behind shows through, so the hair ends where the real hair ends. Returns colour and mask."""
import cv2,numpy as np
from look import *
_rk={}
def raw(n):
    if n not in _rk: _rk.clear(); _rk[n]=Clip(f'clean/{n}_key.mp4',keep=3)
    return _rk[n]
def hairfix(n,i,M,b,k,m,amt=1.):
    if amt<=.01: return k,m
    A=np.vstack([M,[0,0,1]]) if M.shape[0]==2 else M; s=float(A[0,0]); ys,xs=np.where(m[::4,::4]>.5); me=np.abs(xs*4-(s*(1283 if n=='C' else 1600)+A[0,2]))<(120 if n=='C' else 210)*s; ys,xs=ys[me],xs[me]; c_=n=='C'; s=s*.74 if c_ else s                    # where the lead stands in the 4K frame (1283 in the wide shot C, 1600 in the others); nobody else is touched
    if len(ys)<40: return k,m                                                          # he is smaller in the wide shot C: every distance below shrinks with him, and only pixels right next to dark hair are touched (his forehead keeps its edge)
    top=ys.min()*4; y0,y1=max(0,int(top-34*s)),min(H,int(top+72*s)); row=xs[ys*4<top+72*s]*4; x0,x1=max(0,int(row.min()-34*s)),min(W,int(row.max()+38*s))            # from above the head to half way down the forehead
    if y1-y0<20 or x1-x0<20: return k,m
    T=np.array([[1,0,-x0],[0,1,-y0],[0,0,1.]]); r=cv2.warpPerspective(raw(n)[i],T@A,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    q=k[y0:y1,x0:x1]; mm=m[y0:y1,x0:x1]; g=lambda z,w: cv2.GaussianBlur(z.astype(np.float32),(0,0),w*s); box=lambda z,w: cv2.boxFilter(z,-1,(int(w*s)*2+1,)*2)
    lr=r.mean(2); hair=((lr<78)&(mm>.5)).astype(np.float32); near=ss(box(hair,16),.05,.22) if c_ else ss(box(hair,40),.006,.045); fall=(1-ss(np.arange(y0,y1,dtype=np.float32),top+38*s,top+68*s))[:,None]
    ex=ss(g(np.abs(q-r).mean(2),1.1),4,13)*(1-ss(g(((lr<70)&(q.mean(2)<92)).astype(np.float32),1.3),.45,.85))          # guessed colour, and not a pixel that is dark hair in both
    # red over green: his skin measures 1.79 at most in these shots, the red poster 1.98 and up
    rt=lambda c: ss(g(c[...,2],.8)/(g(c[...,1],.8)+8.),1.81,1.96)*ss(g(c[...,2],.8),80,110); red=np.maximum(rt(r),rt(q)); z=np.clip(g(np.maximum(ex*near,cv2.dilate(red.astype(np.float32),np.ones((3,3),np.uint8)))*fall,1.5)*1.12,0,1)*amt; kr=int(24*s); core=cv2.erode((mm>.9).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*kr+1,)*2),borderType=cv2.BORDER_CONSTANT,borderValue=1); z=z*(1-g(core,3.))     # only a thin band along the outline, never the inside of the head
    
    u=mm*(1-.96*z); n_,lab,st,_=cv2.connectedComponentsWithStats((u>.10).astype(np.uint8),connectivity=8)
    if n_>2: u=u*(1-amt*cv2.dilate(np.isin(lab,1+np.where(st[1:,4]<260*s*s)[0]).astype(np.float32),np.ones((5,5),np.uint8)))      # loose specks that no longer touch the head go
    m=m.copy(); m[y0:y1,x0:x1]=u; h3=box(hair,38); hc=box(r*hair[...,None],38)/np.maximum(h3,4e-3)[...,None]; y_=hc.mean(2,keepdims=True); hc=(y_+(hc-y_)*.35)*.7; k=k.copy(); k[y0:y1,x0:x1]=q*(1-z[...,None])+np.minimum(q,hc)*z[...,None]; return k,m
