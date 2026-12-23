"""Cut-outs -> bl/tex/prod: colour-bled RGBA texture + inflated height field per product; the lead's live card for the tornado; glass shards."""
import cv2,numpy as np,json,sys; sys.path.insert(0,'.'); from look import *
SRC=dict(redslide='cut/hv/3510_03_1',silver='cut/hv/3510_05_1',strass='cut/hv/3510_13_1',beige='cut/hv/3511_03_1',pebble='cut/hv/3512_01_2',buckle='cut/hv/3512_04_2',wine='cut/hv/3512_06_1',tan='cut/hv/3516_01_2',mary='cut/hv/3516_19_1',bag='cut/hv/3525_01_3',wineflat='cut/hv/3531_01_1',goldring='cut/hv/3531_03_1',clog='cut/hv/3549_01_2',camel='cut/hv/3551_03_1',stone='cut/hv/3551_04_2',navypair='cut/hv/3555_10_1',pair='cut/hv/3510_01_1',cross='cut/i_7362_a_1')
idx=dict(good=[k for k in SRC],size={},spin=['redslide','goldring','clog','silver','mary','cross'])
for n,p in SRC.items():
    a=cv2.imread(p+'.png',-1).astype(np.float32); al=a[...,3]/255; c=a[...,:3]/np.maximum(al,.02)[...,None]; c=np.clip(c,0,255)
    if n=='mary': al[int(al.shape[0]*.955):]=0                      # its own reflection on the shelf
    nn,l,st,_=cv2.connectedComponentsWithStats((al>.4).astype(np.uint8)); big=1+np.argmax(st[1:,4]); al=al*(cv2.dilate((l==big).astype(np.uint8),np.ones((5,5)))>0)
    ys,xs=np.where(al>.3); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; pd=int(.03*max(y1-y0,x1-x0)); al=cv2.copyMakeBorder(al[y0:y1,x0:x1],pd,pd,pd,pd,0); c=cv2.copyMakeBorder(c[y0:y1,x0:x1],pd,pd,pd,pd,0)
    k=min(1.,1100/max(al.shape)) if n!='cross' else min(1.,2000/max(al.shape)); up=max(1.,700/max(al.shape)); k*=up
    al=cv2.resize(al,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC); c=cv2.resize(c,(al.shape[1],al.shape[0]),interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC); al=ss(np.clip(al,0,1),.35,.8)
    core=(cv2.erode((al>.9).astype(np.uint8),np.ones((3,3)),iterations=2)).astype(np.float32); s=core[...,None]*c; w=core.copy(); o=c*core[...,None]; done=core>0          # bleed clean colour outwards
    for r in (3,7,15,31,63): b=cv2.blur(s,(r,r)); bw=cv2.blur(w,(r,r)); m=(~done)&(bw>1e-3); o[m]=(b/np.maximum(bw,1e-4)[...,None])[m]; done|=m
    if n!='cross': bl=cv2.GaussianBlur(o,(0,0),1.6); o=o+(o-bl)*.7; g=o.mean(2,keepdims=True); o=(g+(o-g)*1.15)*1.08
    cv2.imwrite(f'bl/tex/prod/{n}.png',np.dstack([np.clip(o,0,255),al*255]).astype(np.uint8))
    R=84; sc=R/max(al.shape); ga=cv2.resize(al,(max(8,round(al.shape[1]*sc)),max(8,round(al.shape[0]*sc))),interpolation=cv2.INTER_AREA); m=(ga>.12).astype(np.uint8); d=cv2.distanceTransform(cv2.copyMakeBorder(m,1,1,1,1,0),cv2.DIST_L2,5)[1:-1,1:-1]; dm=min(d.max(),R*.17); t=np.clip(d/dm,0,1); h=np.sqrt(np.maximum(0,1-(1-t)**2))*dm/R*.85; h=cv2.GaussianBlur(h.astype(np.float32),(0,0),1.3)*(m>0); lum=cv2.GaussianBlur(cv2.resize(o.mean(2),(ga.shape[1],ga.shape[0]),interpolation=cv2.INTER_AREA),(0,0),1.); h=h+(m>0)*np.clip((lum-cv2.GaussianBlur(lum,(0,0),6))/255,-.3,.3)*.05*t
    np.savez(f'bl/tex/prod/{n}.npz',h=h.astype(np.float32),a=cv2.dilate(m,np.ones((3,3)))>0); idx['size'][n]=2.5 if al.shape[0]>al.shape[1]*1.2 else 2.35
# hero: the footage frame itself (7362 at 1.72 s), full-res cut-out registered in that frame, flat-lit
f=cv2.imread('cut/src/7362_a.png'); L=cv2.imread('cut/i_7362_a_1.png',-1); r=cv2.matchTemplate(cv2.resize(f,None,fx=.25,fy=.25),cv2.resize(L[...,:3],None,fx=.25,fy=.25),cv2.TM_CCORR_NORMED,mask=((cv2.resize(L[...,3],None,fx=.25,fy=.25)>200)*255).astype(np.uint8)); _,v,_,(x,y)=cv2.minMaxLoc(r); print('hero at',x*4,y*4,L.shape,round(v,4))
al=L[...,3]/255.; pd=int(.03*max(L.shape[:2])); ys,xs=np.where(al>.3); idx['heroframe']=dict(x=(x*4+xs.min()-pd)/2,y=(y*4+ys.min()-pd)/2,w=(xs.max()+1-xs.min()+2*pd)/2,h=(ys.max()+1-ys.min()+2*pd)/2); idx['hero']='cross'
# the lead facing camera, frames H 62-141, live
p=Plate('H'); m=p.m[100]; n,l,st,ct=cv2.connectedComponentsWithStats((m>128).astype(np.uint8)); big=[i for i in np.argsort(-st[:,4]) if i][:2]; q=max(big,key=lambda i: ct[i][0]); x,y,W0,H0_=st[q][:4]; print('lead',x,y,W0,H0_); bh=H0_; x-=40; y-=30; W0+=80; H0_+=55
for j in range(82):
    i=62+j; a=cv2.GaussianBlur(p.m[i][y:y+H0_,x:x+W0],(0,0),.7).astype(np.float32)/255; a=ss(a,.3,.92); k=skin(cv2.resize(p.key[i][y*2:(y+H0_)*2,x*2:(x+W0)*2],(W0,H0_),interpolation=cv2.INTER_AREA).astype(np.float32)); n,l,st,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8)); b=1+np.argmax(st[1:,4]); a=a*(cv2.dilate((l==b).astype(np.uint8),np.ones((9,9)))>0); cv2.imwrite(f'bl/tex/leadH/{j+1:04d}.png',np.dstack([np.clip(k,0,255)*(a[...,None]>.02),a*255]).astype(np.uint8))
idx['leadH']=[int(W0),int(H0_)]; idx['leadHt']=1.80*H0_/bh; idx['leadOff']=25/H0_*idx['leadHt']; json.dump(idx,open('bl/tex/prod/index.json','w')); print(idx)
# shards: Voronoi around the impact, clipped to the frame
from scipy.spatial import Voronoi
from shapely.geometry import Polygon,box as bx
rg=np.random.default_rng(8); ip=np.array([.54,.40]); th=rg.random(170)*2*np.pi; rr=.95*rg.random(170)**1.9; pt=np.c_[ip[0]+rr*np.cos(th),ip[1]+rr*np.sin(th)*.62]; pt=np.r_[pt,rg.random((70,2))*[1.1,1.1]-.05]; far=np.array([[-9,-9],[9,-9],[-9,9],[9,9],[0,-9],[0,9],[-9,0],[9,0]]); V=Voronoi(np.r_[pt*[1,16/9],far]); out=[]
for i in range(len(pt)):
    rgn=V.regions[V.point_region[i]]
    if -1 in rgn or not rgn: continue
    g=Polygon(V.vertices[rgn]/[1,16/9]).intersection(bx(0,0,1,1))
    if g.is_empty or g.geom_type!='Polygon' or g.area<2e-5: continue
    c=list(g.exterior.coords)[:-1]; c=c if g.exterior.is_ccw else c[::-1]; out.append(dict(p=[list(map(float,q)) for q in c],c=[g.centroid.x,g.centroid.y],a=g.area))
json.dump(out,open('bl/tex/shards.json','w')); print('shards',len(out),'cover',round(sum(o['a'] for o in out),4))
