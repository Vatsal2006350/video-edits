"""terrain.py: the desert, baked once to height grids (run with: uv run --with numpy,scipy,opencv). x right, y away from camera, metres, store front at y=0.
hero dunes = hand-drawn S-curve crests with real slopes (windward ~11 deg, slip face 32 deg), smaller dunes on top, flat pan round the store,
and a 6.5 mm patch round their feet with the photographed ripples (Ground097/098) as real relief. -> bl/tex/terr_{near,mid,far}.npz"""
import numpy as np,cv2,sys,os
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=HERE+'/bl/tex/'; X=HERE+'/bl/ext/'
_p=np.random.default_rng(11); PERM=np.concatenate([(q:=_p.permutation(256)),q]); GR=np.stack([np.cos(a:=np.arange(256)/256*2*np.pi*7.31),np.sin(a)],1)
def perlin(x,y):
    xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); xf=x-xi; yf=y-yi; xi&=255; yi&=255; u=xf**3*(xf*(xf*6-15)+10); v=yf**3*(yf*(yf*6-15)+10)
    def g(ix,iy,dx,dy): h=PERM[PERM[ix&255]+(iy&255)]; return GR[h,0]*dx+GR[h,1]*dy
    a=g(xi,yi,xf,yf); b=g(xi+1,yi,xf-1,yf); c=g(xi,yi+1,xf,yf-1); d=g(xi+1,yi+1,xf-1,yf-1); return ((a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v)*1.45
def fbm(x,y,s,o=4,k=.5,off=0.): 
    r=np.zeros_like(x); a=1.; n=0.
    for i in range(o): r+=a*perlin(x/s+off+17.3*i,y/s+off*1.7+9.1*i); n+=a; a*=k; s/=2.03
    return r/n
ss=lambda x,a,b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def spline(P,n=900):
    P=np.array(P,float); P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); t=np.linspace(0,len(P)-3-1e-9,n); i=t.astype(int); f=(t-i)[:,None]; a,b,c,d=P[i],P[i+1],P[i+2],P[i+3]; return .5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f**2+(-a+3*b-3*c+d)*f**3)
# crest lines: (x,y,height). lee (steep, in shadow) is to the right of the drawing direction
BIG=dict(ww=22.,p=2.1,k=1.9); LOW=dict(ww=11.5,p=1.55,k=1.5)
RID=[ # the hero: starts low on the right, winds up behind the store and climbs to the big peak on the left
 ([(19,-34,.05),(23,-15,1.2),(28,8,4.),(18,34,9.),(9,58,16.),(20,84,25.),(26,108,34.),(5,136,45.),(-34,156,53.),(-80,170,50.),(-130,176,38.),(-180,192,22.),(-230,230,8.),(-262,262,1.)],BIG),
 # left: its steep shadow side faces the camera
 ([(-19,-8,.05),(-28,12,2.8),(-29,38,8.),(-46,64,13.5),(-43,92,19.),(-60,122,26.),(-92,142,31.)],BIG),
 # right, for the wide shots
 ([(58,-8,.1),(74,22,6.),(66,58,14.),(88,96,25.),(124,142,35.),(176,190,31.),(236,236,13.),(290,276,1.)],BIG),
 ([(-78,40,.1),(-92,66,6.),(-84,98,13.),(-104,128,22.),(-126,160,30.)],BIG),
 ([(-120,-70,.1),(-104,-40,4.),(-112,-6,9.),(-134,30,13.),(-150,70,16.)],LOW),
 ([(66,-90,.1),(84,-62,3.5),(112,-30,8.),(118,10,11.)],LOW),
]
WIND,LEE=np.tan(np.radians(11.5)),np.tan(np.radians(32.))
fW=lambda t,p=1.55: np.clip(1-t,0,1)**p
fL=lambda t: np.where(t<.78,1-t*1.08,.1576*np.clip((1.22-t)/.44,0,1)**2)
def env(x,y,q,f,slope,k):
    """upper envelope of every crest point's own cone: no seams where two parts of a crest are equally far. coarse grid, then smooth upsampling"""
    ax,ay=x[0],y[:,0]; n=min(len(ax),340); m=min(len(ay),360); cx=np.interp(np.linspace(0,len(ax)-1,n),np.arange(len(ax)),ax); cy=np.interp(np.linspace(0,len(ay)-1,m),np.arange(len(ay)),ay); gx,gy=np.meshgrid(cx,cy); o=np.zeros(gx.shape)
    for a,b,h in q[::5]: h=max(h,.02); o=np.maximum(o,h*f(np.hypot(gx-a,gy-b)/(h/slope*k)))
    o=cv2.GaussianBlur(o.astype(np.float32),(0,0),1.); ix=np.interp(ax,cx,np.arange(n)); iy=np.interp(ay,cy,np.arange(m)); mx,my=np.meshgrid(ix.astype(np.float32),iy.astype(np.float32)); return cv2.remap(o,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def ridge(x,y,P,O=LOW):
    ws,kp,kw=np.tan(np.radians(O['ww'])),O['p'],O['k']; f_=lambda t: fW(t,kp); q=spline(P); tan=np.gradient(q[:,:2],axis=0); tr=cKDTree(q[:,:2]); d,i=tr.query(np.c_[x.ravel(),y.ravel()],workers=4); dx=x.ravel()-q[i,0]; dy=y.ravel()-q[i,1]; side=(tan[i,0]*dy-tan[i,1]*dx).reshape(x.shape); H=np.maximum(q[i,2],.02).reshape(x.shape); d=d.reshape(x.shape)                     # side<0: right of the crest = lee
    w=ss(d,2.5,12.); hw=H*f_(d/(H/ws*kw))*(1-w)+env(x,y,q,f_,ws,kw)*w; hl=H*fL(d/(H/LEE*1.10)); w=ss(d,2.,7.); hl=hl*(1-w)+np.maximum(env(x,y,q,fL,LEE,1.10),0)*w; tn=np.hypot(tan[i,0],tan[i,1]).reshape(x.shape); sn=np.clip(side/np.maximum(tn*d,1e-6),-1,1); wt=ss(.5+.5*sn,0,1); wt=np.where(d<.02,.5,wt); return np.maximum(hw*wt+hl*(1-wt),0),np.where((side<=0)&(d<H/LEE*1.1),1.,0.)
def small_dunes(x,y,lam,th,amp,off,sharp=.72):
    w=fbm(x,y,lam*2.6,2,off=off)*lam*.95+fbm(x,y,lam*.8,2,off=off+5)*lam*.16; ph=(x*np.cos(th)+y*np.sin(th)+w)/lam; p=ph-np.floor(ph); pr=np.where(p<sharp,(p/sharp)**1.55*(1.55-.55*(p/sharp)),np.clip(1-(p-sharp)/(1-sharp),0,1)**1.15); m=np.clip(.55+1.15*fbm(x,y,lam*3.1,2,off=off+3),0,1.4); return amp*pr*m
def height(x,y,fine=False):
    r=np.hypot(x*.92,y+2.); hs=np.zeros_like(x); slip=np.zeros_like(x); k=.35
    acc=np.ones_like(x)
    for P,O in RID: h,s=ridge(x,y,P,O); slip=np.where(h>hs,s,slip); hs=np.where(np.abs(h-hs)<1.2,.5*(h+hs)+np.sqrt((h-hs)**2+.02)*.5,np.maximum(h,hs))
    pan=ss(np.hypot((x-1.)/1.0,(y+9.)*.62),13.,46.); hs=hs*pan; far=ss(np.hypot(x,y-60),230,620); hs=hs*(1-far*.0)+far*(small_dunes(x,y,215,.35,27,40.,.74)+small_dunes(x,y,88,.10,8.,60.,.72))
    away=ss(r,15,46); ws=1-.85*slip
    h=hs+away*ws*(small_dunes(x,y,27,.42,1.25,7.)+.45*small_dunes(x,y,10.5,.20,.62,21.))+ss(r,7,18)*.10*fbm(x,y,5.2,3,off=2.)+.035*fbm(x,y,1.7,2,off=8.)*ss(r,3.,9.)
    drift=.62*np.exp(-((np.abs(x)-6.4)/1.25)**2)*np.exp(-((y-.2)/2.6)**2)*(1+.25*fbm(x,y,1.6,2,off=4.))+.16*np.exp(-((np.abs(x)-3.7)/1.2)**2)*np.exp(-((y+.05)/.55)**2)                                        # sand blown up against the building
    bank=(.33+.05*fbm(x,y,1.3,2,off=14.))*np.exp(-(np.minimum(y+.12,0)/1.05)**2)*ss(5.9-np.abs(x),0,.7)*np.where(y>0,np.exp(-(y/.5)**2),1.)                                 # covers the mall floor in the photo
    return h+np.maximum(drift,bank)+.035
_t={}
def tex(n,res): 
    if n not in _t: i=cv2.imread(f'{X}{n}/{n}_{res}-JPG_Displacement.jpg',0).astype(np.float32)/255; l=np.tile(cv2.resize(i,(128,128),interpolation=cv2.INTER_AREA),(3,3)); l=cv2.resize(cv2.GaussianBlur(l,(0,0),18.)[127:257,127:257],None,fx=i.shape[1]/128.,fy=i.shape[0]/128.,interpolation=cv2.INTER_CUBIC); o=(l.shape[0]-i.shape[0])//2; _t[n]=i-l[o:o+i.shape[0],o:o+i.shape[1]]
    return _t[n]
def samp(im,u,v): h,w=im.shape; return cv2.remap(im,((u%1.)*w).astype(np.float32),((v%1.)*h).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
RIP=dict(th=np.radians(-28.),s1=1.45,s2=1.85)                          # ripple direction (crests run across this) and tile size in metres: ~12 cm between crests
def ripuv(x,y,s,off=0.):
    """world metres -> texture tile, bent by slow noise so no tile repeats in a straight line. the shader uses the same rotation and the same warp field (baked)"""
    c,s_=np.cos(RIP['th']),np.sin(RIP['th']); wx=.30*perlin(x/3.7+3.1,y/3.7+1.2)+.9*perlin(x/17+8.,y/17+2.); wy=.30*perlin(x/3.3+7.7,y/3.3+4.4)+.9*perlin(x/15+1.,y/15+6.); a=x+wx; b=y+wy; return (a*c+b*s_)/s+off,(-a*s_+b*c)/s+off*.37
if __name__=='__main__':
    q=float(sys.argv[1]) if len(sys.argv)>1 else 1.                     # 1 = full, .5 = half resolution for tests
    A2=sys.argv[2] if len(sys.argv)>2 else ''; feet=np.array([[float(v) for v in p.split(',')] for p in A2.split(';')]) if ',' in A2 else np.zeros((0,3))
    n=int(1700*q); xm=np.linspace(-135,150,n); ym=np.linspace(-62,238,int(n*1.05)); gx,gy=np.meshgrid(xm,ym); z=height(gx,gy); np.savez(T+'terr_mid.npz',x=xm.astype(np.float32),y=ym.astype(np.float32),z=z.astype(np.float32)); print('mid',z.shape,z.min().round(2),z.max().round(2))
    n=int(900*q); u=np.linspace(-1,1,n); u=np.sign(u)*np.abs(u)**2.2; xf=u*3600; yf=u*3600+90; gx,gy=np.meshgrid(xf,yf); z=height(gx,gy); ins=(1-ss(np.maximum(np.maximum(-135-gx,gx-150),np.maximum(-62-gy,gy-238)),-14,-3)); z=z-ins*1.6*ss(np.hypot(gx,gy),20,60)-ins*.6; edge=ss(np.hypot(gx,gy),2300,3500); z=z*(1-edge)-edge*20; np.savez(T+'terr_far.npz',x=xf.astype(np.float32),y=yf.astype(np.float32),z=z.astype(np.float32)); print('far',z.shape,z.max().round(1))
    d=.0066/q; x0,x1,y0,y1=-5.4,5.0,-13.4,-3.0; xn=np.arange(x0,x1,d); yn=np.arange(y0,y1,d); gx,gy=np.meshgrid(xn,yn); base=height(gx,gy)
    u1,v1=ripuv(gx,gy,RIP['s1']); u2,v2=ripuv(gx,gy,RIP['s2'],.31); a=samp(tex('Ground097','4K'),u1,v1); b=samp(tex('Ground098','4K'),u2,v2); mk=ss(fbm(gx,gy,2.6,2,off=12.),-.12,.16); rp=(a*(1-mk)+b*mk)*.020*(.72+.45*fbm(gx,gy,1.9,2,off=30.))
    tr=samp(tex('Ground080','2K'),gx/2.6,gy/2.6)*.034; tm=np.zeros_like(gx); up=np.zeros_like(gx); wob=1+.35*fbm(gx,gy,.09,2,off=3.)
    for fx,fy,fr in feet: r=np.hypot((gx-fx),(gy-fy)*.8); tm=np.maximum(tm,np.exp(-(r/.42)**2)); up+=.019*np.exp(-((r-fr*1.06)/.045)**2)*wob-.012*np.exp(-(r/(fr*.8))**4)
    st=np.zeros_like(gx); sm=np.zeros_like(gx)                           # two lines of footprints: they walked here
    for P in ([(-5.7,-8.3),(-4.2,-7.9),(-2.6,-7.1),(-1.35,-6.72),(-.80,-6.55)],[(5.4,-7.0),(4.0,-7.15),(2.4,-7.05),(1.15,-6.85),(.50,-6.72)]):
        P=np.array(P); tt=np.linspace(0,len(P)-1,400); c=np.c_[np.interp(tt,np.arange(len(P)),P[:,0]),np.interp(tt,np.arange(len(P)),P[:,1])]; c=np.c_[np.convolve(np.pad(c[:,0],30,'edge'),np.ones(61)/61,'valid'),np.convolve(np.pad(c[:,1],30,'edge'),np.ones(61)/61,'valid')]; L=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
        for k,l in enumerate(np.arange(.1,L[-1],.63)):
            x_,y_=np.interp(l,L,c[:,0]),np.interp(l,L,c[:,1]); x2,y2=np.interp(l+.1,L,c[:,0]),np.interp(l+.1,L,c[:,1]); dd=np.array([x2-x_,y2-y_]); dd=dd/max(1e-6,np.hypot(*dd)); sd=.085*(1 if k%2 else -1); cx,cy=x_-dd[1]*sd,y_+dd[0]*sd; m=(np.abs(gx-cx)<.32)&(np.abs(gy-cy)<.32); u=(gx[m]-cx)*dd[0]+(gy[m]-cy)*dd[1]; v=-(gx[m]-cx)*dd[1]+(gy[m]-cy)*dd[0]; v=v*(1.12-.9*np.clip(u,-.1,.1)); r=np.hypot(np.maximum(np.abs(u)-.10,0),v); r=r+.012*perlin(gx[m]*23,gy[m]*23); st[m]+=-.030*(1-ss(r,.026,.060))*(1-.35*np.exp(-(u/.03)**2))+.011*np.exp(-((r-.078)/.020)**2); sm[m]=np.maximum(sm[m],1-ss(r,.05,.14))
    rp=rp*(1-tm)*(1-.85*sm)+tr*np.maximum(tm,.25*sm)+up+st; e=ss(np.minimum(np.minimum(gx-x0,x1-gx),np.minimum(gy-y0,y1-gy)),0,.9); z=base+rp*e+.004*e-.05*(1-ss(np.minimum(np.minimum(gx-x0,x1-gx),np.minimum(gy-y0,y1-gy)),0,.05)); np.savez(T+'terr_near.npz',x=xn.astype(np.float32),y=yn.astype(np.float32),z=z.astype(np.float32)); print('near',z.shape,(rp.max()-rp.min()).round(4))
    # warp field for the shader (same bend everywhere): 16-bit, 0.5 = 0, covers 120 m, repeats never inside the view that matters
    N=2048; g=np.linspace(-60,60,N,endpoint=False); gx,gy=np.meshgrid(g,g); wx=.30*perlin(gx/3.7+3.1,gy/3.7+1.2)+.9*perlin(gx/17+8.,gy/17+2.); wy=.30*perlin(gx/3.3+7.7,gy/3.3+4.4)+.9*perlin(gx/15+1.,gy/15+6.); m1=ss(fbm(gx,gy,2.6,2,off=12.),-.12,.16); im=np.dstack([m1,wy/3+.5,wx/3+.5]); cv2.imwrite(T+'warp.png',(np.flipud(im).clip(0,1)*65535).astype(np.uint16)); print('warp',wx.min().round(2),wx.max().round(2))
    if len(sys.argv)>3:
        Z=np.load(T+'terr_mid.npz'); z=Z['z']; dx=Z['x'][1]-Z['x'][0]; gy_,gx_=np.gradient(z,dx); az,el=np.radians(-98),np.radians(22); L=np.array([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)]); sh=np.clip((-gx_*L[0]-gy_*L[1]+L[2])/np.sqrt(gx_**2+gy_**2+1),0,1); cv2.imwrite(sys.argv[3],cv2.resize(np.flipud((sh**.6*255).astype(np.uint8)),(900,945)))
