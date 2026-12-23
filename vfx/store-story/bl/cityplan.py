"""cityplan.py: the street plan behind the shops: blocks, buildings, landmarks, lamps -> bl/tex/plan.json, ground_col.jpg, ground_glow.jpg (x -480..480, y 10..1290, .25 m per pixel)"""
import numpy as np,cv2,json,os
T=os.path.dirname(os.path.abspath(__file__))+'/tex/'; r=np.random.default_rng(21); X0,X1,Y0,Y1,S=-480,480,10,1290,4
bend=lambda x,y: (x+15*np.sin(y/210.)+7*np.sin(y/83.+x/300.)-15*np.sin(30/210.),y+12*np.sin(x/120.))
AX=[-440,-360,-285,-215,-150,-82,0,82,150,215,285,360,440]; AY=[52,112,176,246,322,404,492,586,686,792,904,1022,1146,1276]
LM=dict(khalifa=(27,1124,95),arab=(-104,800,60),em1=(-226,954,45),em2=(-166,1016,45),frame=(96,300,62),twist=(205,708,38),index=(120,930,48))          # landmarks: x,y,radius kept free
col=np.zeros(((Y1-Y0)*S,(X1-X0)*S,3),np.float32); H_,W_=col.shape[:2]; glow=np.zeros((H_//2,W_//2,3),np.float32); px=lambda x,y: ((np.asarray(x)-X0)*S,(Y1-np.asarray(y))*S)
n=lambda s_,seed: cv2.resize(np.random.default_rng(seed).random((H_//s_+2,W_//s_+2)).astype(np.float32),(W_,H_),interpolation=cv2.INTER_CUBIC)
g=n(40,1)*.5+n(12,2)*.3+n(4,3)*.2; col[:]=np.array([.150,.215,.270],np.float32)*(.55+.9*g[...,None]); gr=(n(90,4)>.60).astype(np.float32); gr=cv2.GaussianBlur(gr,(0,0),6)[...,None]; col=col*(1-gr*.8)+np.array([.030,.085,.048],np.float32)*(.6+.8*g[...,None])*gr*.8
def road(P,w,lanes):
    P=np.array([bend(*p) for p in P]); q=np.round(np.c_[px(P[:,0],P[:,1])]*8).astype(np.int32) if False else np.round(np.stack(px(P[:,0],P[:,1]),1)*8).astype(np.int32)
    cv2.polylines(col,[q],False,(.20,.24,.26),int((w+5)*S),cv2.LINE_AA,3); cv2.polylines(col,[q],False,(.052,.048,.045),int(w*S),cv2.LINE_AA,3)
    if lanes: 
        for k in range(1,lanes):
            off=(k/lanes-.5)*w; d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; Q=P+np.c_[-d[:,1],d[:,0]]*off; qq=np.round(np.stack(px(Q[:,0],Q[:,1]),1)*8).astype(np.int32); [cv2.line(col,tuple(int(v) for v in qq[i]),tuple(int(v) for v in qq[i+1]),(.34,.36,.36),1,cv2.LINE_AA,3) for i in range(0,len(qq)-1,2)]
lamps=[]
def lampline(P,off,step,col_):
    P=np.array([bend(*p) for p in P]); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for l in np.arange(step*.5,L[-1],step):
        c=np.array([np.interp(l,L,P[:,0]),np.interp(l,L,P[:,1])]); t=np.array([np.interp(l,L,d[:,0]),np.interp(l,L,d[:,1])])
        for sd in ((-1,1) if off>0 else (1,)): q=c+np.array([-t[1],t[0]])*off*sd; lamps.append([round(float(q[0]),1),round(float(q[1]),1),col_])
for y in AY: P=[(x,y) for x in range(X0-20,X1+21,10)]; road(P,11,2); lampline(P,7.5,38,0)
for x in AX: P=[(x,y) for y in range(Y0-20,Y1+21,10)]; road(P,34 if x==0 else 15,8 if x==0 else 4); lampline(P,19 if x==0 else 9.5,30 if x==0 else 40,1 if x==0 else 0)
BL=[]
for i in range(len(AX)-1):
    for j in range(len(AY)-1):
        a,b,c,d=AX[i]+(21 if AX[i]==0 else 11.5),AX[i+1]-(21 if AX[i+1]==0 else 11.5),AY[j]+9.5,AY[j+1]-9.5; nx=1 if b-a<34 else int(r.integers(1,3)); ny=int(r.integers(1,3))+(1 if d-c>75 else 0)
        for u in range(nx):
            for v in range(ny):
                x0,x1=a+(b-a)*u/nx+2.5,a+(b-a)*(u+1)/nx-2.5; y0,y1=c+(d-c)*v/ny+2.5,c+(d-c)*(v+1)/ny-2.5; w=(x1-x0)*r.uniform(.66,.96); h=(y1-y0)*r.uniform(.66,.96); cx,cy=(x0+x1)/2,(y0+y1)/2; X,Y=bend(cx,cy); dist=np.hypot(X,Y+118)
                if any(np.hypot(X-p[0],Y-p[1])<p[2] for p in LM.values()) or r.random()<.10: continue
                az=np.degrees(np.arctan2(X,Y+118)); mid=np.exp(-((az-1.)/11.)**2); lim=(17 if Y<130 else 26 if Y<215 else 48 if Y<330 else 86 if Y<480 else 190)
                hh=r.uniform(9,24) if r.random()<(.72 if Y<480 else .34) else r.uniform(30,95)
                if Y>480 and r.random()<.40: hh=r.uniform(110,215)*(.72+.45*mid)
                hh=float(min(hh,lim)); wmax=34 if hh>80 else 60; dx=(bend(cx+1,cy)[1]-Y); BL.append([round(float(q),2) for q in (X,Y,min(w,wmax),min(h,wmax),hh,np.arctan2(dx,1.))]); q=cv2.boxPoints(((float((X-X0)*S),float((Y1-Y)*S)),(float(min(w,wmax)+4)*S,float(min(h,wmax)+4)*S),-float(np.degrees(np.arctan2(dx,1.))))); cv2.fillPoly(col,[np.round(q).astype(np.int32)],(.17,.20,.22),cv2.LINE_AA)
for x,y,c in lamps:
    if X0<x<X1 and Y0<y<Y1:
        a,b=(x-X0)*S/2,(Y1-y)*S/2; R=38 if c else 28; i0,i1,j0,j1=int(max(0,b-R)),int(min(H_//2,b+R)),int(max(0,a-R)),int(min(W_//2,a+R)); yy,xx=np.mgrid[i0:i1,j0:j1]; k=np.exp(-(((yy-b)**2+(xx-a)**2)/(R*.36)**2))[...,None]; glow[i0:i1,j0:j1]+=k*np.array([.34,.66,1.] if c else [.18,.50,.98],np.float32)
alb=cv2.resize(col,(W_//2,H_//2),interpolation=cv2.INTER_AREA); gl=glow*(.12+2.2*alb); cv2.imwrite(T+'ground_col.jpg',(np.clip(col,0,1)**(1/2.2)*255).astype(np.uint8),[1,92]); cv2.imwrite(T+'ground_glow.jpg',(np.clip(gl,0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
bl=[[round(float(v),1) for v in bend(0,y)] for y in range(20,1300,10)]; json.dump(dict(b=BL,lamps=lamps,lm=LM,axis=bl),open(T+'plan.json','w')); print('buildings',len(BL),'tall',sum(b[4]>100 for b in BL),'lamps',len(lamps),col.shape)
v=np.hstack([cv2.resize(np.clip(col,0,1)**(1/2.2),(720,960)),cv2.resize(np.clip(gl,0,1)**(1/2.2),(720,960))]); cv2.imwrite('work/plan.jpg',(v*255).astype(np.uint8))
