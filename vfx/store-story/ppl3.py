"""ppl3.py: puts the two speakers into the 3D desert in 2D, at full plate quality: exact camera of the render (bl/campath3_*.json), motion blur from sub-frames, shoes laid on the sand.
people(kind,f) -> premultiplied BGR(float) , alpha   kind: openA / openC / end"""
import json,cv2,numpy as np,os
W,H=1080,1920; J=json.load(open('bl/cam_A.json')); R0=np.array(J['R']); toB=lambda v: np.array([v[0],-v[2],v[1]],float); C=toB(J['C']); RT,DN,FW=toB(R0.T@[1,0,0]),toB(R0.T@[0,1,0]),toB(R0.T@[0,0,1]); cf=J['f']; PD=3.72; ZG=.040; BX=json.load(open('bl/tex/ppl2.json')); _L={}; _P={}
def path(kind):
    if kind not in _L: _L[kind]={int(q[0]):(np.array(q[1]),np.array(q[2]),q[3]) for q in json.load(open(f'bl/campath3_{kind}.json'))}
    return _L[kind]
def cam(kind,t):
    L=path(kind); a=int(np.floor(t)); a=min(max(a,min(L)),max(L)-1); k=t-a; A,B=L[a],L[a+1]; R=A[1]*(1-k)+B[1]*k; u,_,v=np.linalg.svd(R); return A[0]*(1-k)+B[0]*k,u@v,A[2]*(1-k)+B[2]*k
def homs(e,R,lens,W_=W,H_=H):
    """plate pixel (4K) -> output pixel, for the standing card and for the part that lies on the sand"""
    f=lens/36*W_; K=np.array([[f,0,W_/2],[0,f,H_/2],[0,0,1.]]); T=np.stack([R[:,0],-R[:,1],-R[:,2]]); D=np.stack([RT/cf,DN/cf,FW-RT*1080/cf-DN*1920/cf],1)                    # direction as a linear map of (px,py,1)
    A=D*PD; A=A.copy(); A[:,2]+=C-e; G=np.outer(C-e,D[2])+(ZG-C[2])*D; G=G*np.sign(-1.); return K@T@A,K@T@(-G),D
def card(path_):
    if path_ not in _P:
        im=cv2.imread(path_,-1).astype(np.float32); z=(BX['y1']-BX['y0'])/im.shape[0]; im[...,:3]*=im[...,3:]/255; pyr=[(im,z)]
        while pyr[-1][0].shape[0]>60: q=pyr[-1][0]; pyr.append((cv2.resize(q,(q.shape[1]//2,q.shape[0]//2),interpolation=cv2.INTER_AREA),pyr[-1][1]*2))
        _P.clear(); _P[path_]=pyr
    return _P[path_]
def people(kind,f,img=None,W_=W,H_=H,shutter=.42,n=9):
    pyr=card(img or f'bl/tex/ppl4/{(f+1 if kind!="end" else 203):04d}.png'); out=np.zeros((H_,W_,4),np.float32); ts=[f] if n==1 else f+np.linspace(-shutter/2,shutter/2,n)
    e,R,l=cam(kind,f); A,_,D=homs(e,R,l,W_,H_); p=lambda x,y: (lambda q: q[:2]/q[2])(A@np.array([x,y,1.])); sc=np.linalg.norm(p(1200,1700)-p(1200,2700))/1000. ; lv=min(len(pyr)-1,max(0,int(np.floor(np.log2(max(1.,1/(sc*pyr[0][1]))))))); im,z=pyr[lv]; S=np.array([[z,0,BX['x0']+(z-1)/2],[0,z,BX['y0']+(z-1)/2],[0,0,1.]])
    h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); zc=C[2]+PD*(D[2,0]*(xx*z+BX['x0'])+D[2,1]*(yy*z+BX['y0'])+D[2,2]); lie=np.clip((ZG-zc)/(PD*abs(D[2,1])*z)+.5,0,1)[...,None]; up=im*(1-lie); lo=im*lie; b0=int(np.argmax((lie[...,0]>0).any(1))) if (lie>0).any() else h
    for t in ts:
        e,R,l=cam(kind,t); A,G,_=homs(e,R,l,W_,H_); out+=cv2.warpPerspective(up,A@S,(W_,H_),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        if b0<h: out+=cv2.warpPerspective(lo,G@S,(W_,H_),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    out/=len(ts); return out[...,:3],np.clip(out[...,3:]/255,0,1)
def light(p,a,kind,f):
    """sun from the back left: warmer and brighter on their left, a touch darker on the right; at night the neutral light of the shops"""
    t=f/30. if kind!='end' else 20.; n=np.clip((t-4.2)/1.2,0,1); n=n*n*(3-2*n); return p*(np.array([.955,1.0,1.035],np.float32)*(1-n)+np.array([.99,.95,.93],np.float32)*n)
def ground(kind,f):
    """sand plane (world x,y at height ZG) -> output pixel, for the camera of frame f"""
    e,R,l=cam(kind,f); k=l/36*W; K=np.array([[k,0,W/2],[0,k,H/2],[0,0,1.]]); T=np.stack([R[:,0],-R[:,1],-R[:,2]]); return K@T@np.array([[1,0,-e[0]],[0,1,-e[1]],[0,0,ZG-e[2]]])
def mend(c,kind,f,box=(.335,.49,-6.200,-6.035),sh=(-.43,-.015)):
    """the shadow of his front leg starts with a square corner between his shoes: lit sand from just beside it is laid over that hand-sized spot, fixed to the ground"""
    G=ground(kind,f); q=[G@np.array([x,y,1.]) for x in box[:2] for y in box[2:]]
    if min(v[2] for v in q)*max(v[2] for v in q)<=0: return c
    q=np.array([v[:2]/v[2] for v in q]); x0,y0=np.floor(q.min(0)-14).astype(int); x1,y1=np.ceil(q.max(0)+14).astype(int); x0,y0,x1,y1=max(0,x0),max(0,y0),min(W,x1),min(H,y1)
    if x1-x0<8 or y1-y0<6: return c
    S=np.array([[1,0,sh[0]],[0,1,sh[1]],[0,0,1.]]); O=np.array([[1,0,x0],[0,1,y0],[0,0,1.]]); src=cv2.warpPerspective(c,G@S@np.linalg.inv(G)@O,(x1-x0,y1-y0),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float64); w=np.linalg.inv(G)@np.stack([xx.ravel(),yy.ravel(),np.ones(xx.size)]); X=(w[0]/w[2]).reshape(xx.shape); Y=(w[1]/w[2]).reshape(xx.shape); s=lambda v,a,b: (lambda t: t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1)); m=(s(X,box[0]-.012,box[0]+.008)*(1-s(X,box[1]-.04,box[1]))*s(Y,box[2]-.012,box[2]+.012)*(1-s(Y,box[3]-.012,box[3]+.006)))[...,None].astype(np.float32)
    c=c.copy(); c[y0:y1,x0:x1,:3]=c[y0:y1,x0:x1,:3]*(1-m)+src[...,:3]*m; return c
