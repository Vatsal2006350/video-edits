"""founders_tex.py: the lead from plate X (co-founder line) as a live RGBA card, one per frame of the founders scene (207). Size and place are locked to his head and shoes, so the phone moving closer does not show. Joins between voice cuts are optical-flow morphs."""
import sys,json,cv2,os; sys.path.insert(0,'.'); from look import *; from tl2 import P2,T0,ST
W_,H_,BODY,FOOT=1200,1640,1430,1600                                   # card px, his height in it, y of his shoes
key=Clip('clean/X_key.mp4',keep=4); M=Matte('clean/X_m3.mp4',keep=4); fc=np.array(json.load(open('work/faces.json'))['X']['R'],float); g=np.arange(0,300); fx_=np.interp(g,fc[:,0],fc[:,1]); fy_=np.interp(g,fc[:,0],fc[:,2]); fw_=np.interp(g,fc[:,0],fc[:,3])
def box_(i):
    a=M[i]; x0=int(fx_[i]-620); x1=int(min(2160,fx_[i]+620)); s=a[:,max(0,x0):x1]>140; n,l,st,_=cv2.connectedComponentsWithStats(s.astype(np.uint8)); k=1+np.argmax(st[1:,4]); L=(l==k); ys=np.where(L.any(1))[0]; cy=int(fy_[i]); hx=np.where(L[max(0,cy-int(1.1*fw_[i])):cy].any(1))[0]; top=max(0,cy-int(1.1*fw_[i]))+(hx.min() if len(hx) else 0); return top,ys.max(),max(0,x0)
pf='work/x_box.json'
if not os.path.exists(pf): json.dump([[int(v) for v in box_(i)] for i in range(0,300,2)],open(pf,'w'))
B=np.array(json.load(open(pf)),float); q=np.arange(0,300,2); sm=lambda v: (lambda y,w: np.convolve(np.pad(y,12,'edge'),w,'valid'))(np.interp(g,q,cv2.medianBlur(v.astype(np.float32)[None],5)[0]),np.hanning(27)[1:-1]/np.hanning(27).sum()); top,bot=sm(B[:,0]),sm(B[:,1]); fxs=(lambda y,w: np.convolve(np.pad(y,12,'edge'),w,'valid'))(fx_,np.hanning(27)[1:-1]/np.hanning(27).sum())
def card(i):
    i=int(cl(i,0,299)); s=BODY/(bot[i]-top[i]); A=np.float32([[s,0,W_*.55-s*fxs[i]],[0,s,FOOT-s*bot[i]]]); k=cv2.warpAffine(skin(key[i].astype(np.float32)).clip(0,255),A,(W_,H_),flags=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); a=cv2.warpAffine(M[i].astype(np.float32)/255,A,(W_,H_),flags=cv2.INTER_LINEAR); a=ss(cv2.GaussianBlur(a,(0,0),.9),.30,.90)
    n,l,st,ce=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8)); k_=1+np.argmax(st[1:,4]); a=a*cv2.dilate((l==k_).astype(np.uint8),np.ones((5,5)))
    core=cv2.erode((a>.97).astype(np.uint8),np.ones((5,5))).astype(np.float32); S=k*core[...,None]; o=k*core[...,None]; d=core>0
    for r in (5,9,17,33): bs=cv2.blur(S,(r,r)); bw=cv2.blur(core,(r,r)); m=(~d)&(bw>1e-3); o[m]=(bs/np.maximum(bw,1e-4)[...,None])[m]; d|=m
    e=cv2.GaussianBlur(core,(0,0),1.2)[...,None]; return np.dstack([o*(1-e)+k*e,a*255]).astype(np.float32)
KS=['F1','F2','F3','F4','F5']; S0=T0('found')
def src(k,t): return int((P2[k]['a']+(t-P2[k]['s'])-40.8)*30+.5)
def pm(x): x=x.copy(); x[...,:3]*=x[...,3:]/255; return x
def morph(A,B_,u):
    A,B_=pm(A),pm(B_); ga=cv2.resize(cv2.cvtColor((A[...,:3]+90*(1-A[...,3:]/255)).clip(0,255).astype(np.uint8),6),None,fx=.5,fy=.5); gb=cv2.resize(cv2.cvtColor((B_[...,:3]+90*(1-B_[...,3:]/255)).clip(0,255).astype(np.uint8),6),None,fx=.5,fy=.5); D=cv2.DISOpticalFlow_create(2); up=lambda f: cv2.resize(cv2.GaussianBlur(f,(0,0),3),(W_,H_))*2; f1=up(D.calc(ga,gb,None)); f2=up(D.calc(gb,ga,None)); X,Y=np.meshgrid(np.arange(W_,dtype=np.float32),np.arange(H_,dtype=np.float32))
    a=cv2.remap(A,X-f1[...,0]*u,Y-f1[...,1]*u,1); b=cv2.remap(B_,X-f2[...,0]*(1-u),Y-f2[...,1]*(1-u),1); o=a*(1-u)+b*u; al=o[...,3:]/255; o[...,:3]=np.where(al>.01,o[...,:3]/np.maximum(al,.01),0); return o
if __name__=='__main__':
    a,b=int(sys.argv[1]),int(sys.argv[2]); os.makedirs('bl/tex/leadX',exist_ok=True)
    J=[(P2[KS[n]]['e']+P2[KS[n+1]]['s'])/2 for n in range(4)]
    for f in range(a,b):
        t=S0+f/30.; n=sum(t>=j for j in J); d=[(j,m) for m,j in enumerate(J) if abs(t-j)<.10]
        if d: j,m=d[0]; o=morph(card(src(KS[m],t)),card(src(KS[m+1],t)),float(ss((t-j+.10)/.20)))
        else: o=card(src(KS[n],t))
        cv2.imwrite(f'bl/tex/leadX/{f+1:04d}.png',o.clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1])
    print('cards',a,b)
