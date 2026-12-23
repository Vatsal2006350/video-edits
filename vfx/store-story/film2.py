"""film2.py: v2 of the film. New scenes + the v1 scenes on their new clock (tl2.py). film2.py stills out.jpg <sec|fN> .. | render a b out.mp4"""
import sys,json,os
import film as V
from film import *
from tl2 import *; from pops import *; from pops import _S
R='work/r'
SKYC={}
def sky(d,i,strn=0.):
    im=cv2.imread(f'{R}/{d}/{i:04d}.png',1).astype(np.float32); s=cv2.GaussianBlur(cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC),(0,0),3)
    if strn>0:
        if 'st' not in SKYC: r=np.random.default_rng(5); z=np.zeros((H,W),np.float32); n=420; xs=r.integers(4,W-4,n); ys=(r.random(n)**1.3*1150).astype(int)+4; z[ys,xs]=r.uniform(.25,1.,n)**2; SKYC['st']=(cv2.GaussianBlur(z,(0,0),.8)*4.2+cv2.GaussianBlur(z,(0,0),2.4)*5.)
        s=s+(SKYC['st']*strn*190)[...,None]*np.array([1.,.96,.90],np.float32)
    n=np.random.default_rng(i).normal(0,.7,(H,W,1)).astype(np.float32); return s+n                                   # dither: no banding in the gradient
def city(d,i): im=cv2.imread(f'{R}/{d}/{i:04d}.png',-1); return im.astype(np.float32)
def sky3(d,i):
    """the new skies are rendered at full size with their own stars: only a dither on top"""
    im=cv2.imread(f'{R}/{d}/{i:04d}.png',1).astype(np.float32); im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC) if im.shape[0]!=H else im
    return im+np.random.default_rng(i).normal(0,.55,(H,W,1)).astype(np.float32)
CC=json.load(open('bl/count_city3.json')); CE=json.load(open('bl/count_city3_end.json'))
import ppl3
from hairfix import hairfix
from cars import cars
def stand(f,kind,j):
    """the two real people, from the 4K footage, on the sand in front of everything"""
    p,a=ppl3.people(kind,j); return f*(1-a)+ppl3.light(p,a,kind,j)
def yroll(f,a,b,u,size,cx,cy,al=1.,occ=None):
    """a year that rolls like an odometer from a to b, digit by digit"""
    fnt=font(DIN,size); w=max(fnt.getlength(c) for c in '0123456789'); x=cx-w*1.5
    for k in range(4):
        da,db=int(str(a)[k]),int(str(b)[k])
        if da==db: f=puthero(f,str(da),size,x+k*w,cy,1.,al,occ=occ); continue
        n=(db-da)%10+(10 if k==3 else 0); q=eio(cl(u*1.15-.05*(3-k)),2.4)*n; d0=int(np.floor(q)); r=q-d0
        for j,yy_ in ((0,-r),(1,1-r)):
            aa=1-abs(yy_)**1.5
            if aa>.02: f=puthero(f,str((da+d0+j)%10),size,x+k*w,cy+yy_*size*.80,1.,al*aa,occ=occ)
    return f
Y0_=404
def s_open2(j,t):
    if 62<=j<94:                                                      # his own voice: "1990". nothing behind him yet but sand and one tower
        u=(j-62)/32.; z=1.05+.06*u; bgc=over_sky('city3_cu','sky3_cu',0,1.); bgc=cv2.GaussianBlur(warp(bgc,sim(z,540,1000,540,1000)),(0,0),3.2); p=plate('O'); i=int(cl(np.floor((t-P2['O3']['s']+9.06-8.9)*30+.5),0,p.len-1)); s=1.50+.10*ss(u); q=track('O','R',i); M=sim(s,q[0],q[1],600,880); M[0,2]=np.clip(M[0,2],W-s*SW,0); b,k,m=p.layers(i,M); a=ss(cv2.GaussianBlur(m,(0,0),1.),.25,.90); k=skin(k)*np.array([.90,1.,1.07],np.float32); g_=k.mean(2); w_=((1-ss(g_,34,84))*ss(np.arange(H,dtype=np.float32),1010,1060)[:,None]*.9)[...,None]; k=k*(1-w_)+g_[...,None]*np.array([1.06,1.,.98],np.float32)*w_; x0=(M[0,0]*1130+M[0,2]); a=a*ss(xx,x0-30,x0+30)
        rim=cl(a-cv2.warpAffine(cv2.GaussianBlur(a,(0,0),12),np.float32([[1,0,19],[0,1,9]]),(W,H)))*ss(a,.3,.98)*ss(k.mean(2),34,120); k=255-(255-k)*(1-rim[...,None]*.14*np.array([.55,.78,1.],np.float32)); f=bgc
        x=pop(t,2.10,.16); f=puthero(f,'1990',486,540,526,.82+.18*x,cl((t-2.08)/.06),occ=a); f=f*(1-a[...,None])+k*a[...,None]
        y=pop(t,2.40,.14); f=puthero(f,'FIRST JOB',202,540,1300,.85+.15*y,cl((t-2.38)/.06),color=WHT,glow=.35)
        e=cl((j-62)/5.); f=zoomblur(f,(560,860),.20*(1-e)**2,24) if e<1 else f; return f
    f=sky3('sky3_open',j); c=city('city3',j); c=ppl3.mend(c,'openA' if j<62 else 'openC',j) if 20<=j<118 else c; a=c[...,3:]/255
    if t>=4.86: n=max(1,CC[min(len(CC)-1,j)]); hit=np.exp(-max(0,t-5.92)*8) if t>=5.92 else 0; f=puthero(f,str(n),430,540,447,1+.09*hit,cl((t-4.86)/.12))         # the count stands behind the skyline
    f=stand(cars(f*(1-a)+c[...,:3]*a,j),'openA' if j<62 else 'openC',j)
    if 3.78<=t<4.80: u=cl((t-3.82)/.44); al=cl((t-3.78)/.07)*(1-ss(t,4.68,4.80)); f=yroll(f,1990,2009,u,330,540,Y0_,al)
    if 4.18<=t<4.80: x=pop(t,4.18,.14); f=puthero(f,'NEXT CHAIN',150,540,Y0_+196,.85+.15*x,cl((t-4.18)/.06)*(1-ss(t,4.68,4.80)),color=WHT,glow=.5)
    if t>=5.94: x=pop(t,5.96,.14); f=puthero(f,'STORES',150,540,674,.85+.15*x,cl((t-5.94)/.07),color=WHT,glow=.6)
    f=bloom(f,190 if t<4.5 else 170,.22+.14*ss(t,4.4,5.4)); return f
def over_sky(d,sd,i,x): s=cv2.imread(f'{R}/{sd}/{i:04d}.png',1).astype(np.float32); s=cv2.resize(s,(W,H),interpolation=cv2.INTER_CUBIC); c=city(d,i); a=c[...,3:]/255; return s*(1-a)+c[...,:3]*a
# ---- a plain talking shot with my own camera keys (new plates Q, W)
def shot(n,i,tg,sc,sx,sy,amt=1.,dim=.86):
    p=plate(n); i=int(cl(i,0,p.len-1)); q=np.array(tgt(n,tg,i),float); s=max(sc,.5); M=sim(s,q[0],q[1],sx,sy); M[0,2]=np.clip(M[0,2],W-s*SW,0); M[1,2]=np.clip(M[1,2],H-s*SH,0); b,k,m=p.layers(i,M.astype(np.float64)); f,a=relight(b,k,m,amt,dim); return sharp(f,s),a,M
def src(k,t): p=P2[k]; return p['a']+(t-p['s'])                                                       # clip second that is heard at film second t
def keys(K,x):
    """[(x, v...)...] smooth keyframes; a key with a trailing 'c' tag cuts"""
    if x<=K[0][0]: return np.array(K[0][1:],float)
    for a,b in zip(K,K[1:]):
        if x<b[0]: k=ss((x-a[0])/(b[0]-a[0])); return np.array(a[1:],float)*(1-k)+np.array(b[1:],float)*k
    return np.array(K[-1][1:],float)
# ---- S2c: four beats, four real shoes, real studio photos on colour
BEAT=28.916/2; REAL=[('navyslip','brand_a',(228,92,70),(255,168,138)),('blackwhite','brand_b',(246,184,0),(255,226,96)),('coral','brand_c',(0,92,106),(38,168,172)),('pinkrun','yourbrand',(70,44,168),(150,118,250))]
BR_={'brand_a':'navyslip orangekid tanslip darksand'.split(),'brand_b':'navyheel mauve orangecroc roseheel copper blackwhite'.split(),'brand_c':'coral tanmule'.split(),'yourbrand':'blackmule brownslide greenwedge whitepump bluerun pinkrun'.split()}
_L={}
def logo(n,w,tint=None):
    k=(n,w,tint)
    if k not in _L:
        a=cv2.imread(f'raw/v2/logos/{n}.png',-1).astype(np.float32); ys,xs=np.where(a[...,3]>10); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]; a[...,:3]*=a[...,3:]/255; h=int(round(w*a.shape[0]/a.shape[1])); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA if w<a.shape[1] else cv2.INTER_CUBIC).clip(0,255)
        if tint is not None and n in('brand_a','brand_a2'): c_=a[...,:3]/np.maximum(a[...,3:],1)*255; a[...,3]*=np.clip((c_.max(2)-c_.min(2))/110,0,1)
        if tint is not None: a[...,:3]=a[...,3:]*np.array(tint[::-1],np.float32)/255
        _L[k]=a
    return _L[k]
def paste(f,im,cx,cy,al=1.):
    h,w=im.shape[:2]; x0=int(round(cx-w/2)); y0=int(round(cy-h/2)); X0,Y0,X1,Y1=max(0,x0),max(0,y0),min(W,x0+w),min(H,y0+h)
    if X1<=X0 or Y1<=Y0: return f
    q=im[Y0-y0:Y1-y0,X0-x0:X1-x0]*al; r=f[Y0:Y1,X0:X1]; f[Y0:Y1,X0:X1]=r*(1-q[...,3:]/255)+q[...,:3]; return f
_BG={}
def sweep(b,c0,c1,brand,j):
    """a colour studio: wall, floor, soft light, and the brand's own logo running past in rows"""
    if b not in _BG:
        c0,c1=np.array(c0[::-1],np.float32),np.array(c1[::-1],np.float32); d=np.exp(-(((xx-540)/760)**2+((yy-1010)/820)**2)); wall=c0*(1-d[...,None]*.80)+c1*d[...,None]*.80; fl=ss(yy,1230,1330)[...,None]; flo=c0*.80+c1*.30*np.exp(-(((xx-540)/620)**2+((yy-1420)/260)**2))[...,None]; _BG[b]=(wall*(1-fl)+flo*fl).clip(0,255)
    f=_BG[b].copy(); lw=dict(brand_b=210).get(brand,560); im=logo(brand,lw,(255,255,255)); h=im.shape[0]; st=lw+130; rw=h+92
    for r in range(-1,int(H/rw)+2):
        y=r*rw+40; d=1 if r%2 else -1; x0=(d*(j*13.+b*170)+r*190)%st
        for k in range(-1,int(W/st)+2): f=paste(f,im,x0+k*st-st/2,y,.17)
    return f
def s_real(j,t):
    b=min(3,int(j/BEAT+1e-6)); x=(j-b*BEAT)/BEAT; n,brand,c0,c1=REAL[b]; f=sweep(b,c0,c1,brand,j); rg=np.random.default_rng(40+b)
    # the rest of that brand's range blows out from behind the hero
    fr=[q for q in BR_[brand] if q!=n]; Q=11
    for q in range(Q):
        a0=2*np.pi*(q+rg.uniform(-.25,.25))/Q; ph=rg.uniform(.85,1.15); w0=rg.uniform(-2.6,2.6); nm=fr[q%len(fr)]; k=1 if nm=='bluerun' else 1+q%3; sz=rg.uniform(230,330)
        def fn(tm,a0=a0,ph=ph,w0=w0,sz=sz): y=max(0,(tm*30-j+ (j-b*BEAT))/BEAT); e=1-np.exp(-y*3.3); r=(110+900*e*ph)*(1+.18*y); return 540+np.cos(a0)*r*.80,985+np.sin(a0)*r*1.02,sz*(.25+.95*e),w0*(y*.9+.2),1.,1.
        f=draw(f,f'{nm}_{k}',fn,j/30.,blur=0 if q%3 else 3.2)
    # the hero: real angle 1, 2, 3 on the turntable
    turn=lambda y: float(eio(cl((y-.27)/.22),2.4)+eio(cl((y-.60)/.22),2.4)); u=turn(x); a=int(np.floor(u+.5)); S=spr(f'{n}_{a+1}'); base=1372.; big=905 if b!=2 else 800
    def fn(tm):
        y=(tm*30-b*BEAT)/BEAT; u_=turn(y); xs=np.cos(np.pi*(u_-a)); xs=xs if abs(u_-a)<=.5 else 0.; ins=np.exp(-max(0,y)/.055); z=big*(1+1.7*ins)*(1+.10*y); z=z*np.exp(3.6*ein(cl((y-.66)/.36),2.2)) if b==3 else z; sq=1-.10*np.exp(-max(0,y-.12)/.06)*np.cos((y-.12)*42) if y>.12 else 1.; hh=S.h/S.L*z*sq
        cy=base-hh/2-260*ins; cy=lerp2(cy,960,ein(cl((y-.66)/.34),2.)) if b==3 else cy; return 540+(1-xs)*0,cy,z,-.20*ins*(1 if b%2 else -1)+(.5*ein(cl((y-.66)/.34),2.) if b==3 else 0),max(.02,xs),sq
    cx,cy,z,r,xs,sq=fn(j/30.); 
    if b!=3 or x<.70: f=shadow(f,540,base-6,z*S.w/S.L*.86*max(.12,xs),64,.46*(1-np.exp(-max(0,x)/.05)),.5)
    f=draw(f,f'{n}_{a+1}',fn,j/30.,blur=0,maxn=15); L=logo(brand,dict(brand_b=300).get(brand,690)); y0=300+L.shape[0]/2; zz=1+.35*np.exp(-max(0,x)/.06); LL=L if zz<1.01 else cv2.resize(L,None,fx=zz,fy=zz,interpolation=cv2.INTER_LINEAR); 
    if not(b==3 and x>.80): f=paste(f,LL,540,y0,1.)
    e=cl(x*BEAT/3.); f=f+(255-f)*(.55*(1-e)**2) if x*BEAT<3 and b>0 else f; return f
def lerp2(a,b,k): return a*(1-k)+b*k
# ---- after the glass: two of his own zoom-outs welded into one move. the sandal pulls back to the wall while shoes fly past the lens onto the shelves, dive into the red bag, out of a red bag to the whole shop, then the table empties into the lens
ZC2=[(7362,1.72,3.1,292,360),(7363,1.25,3.72,600,1010)]
ALLSH=[q for b in BR_ for q in BR_[b]]
SHELF=[(135,775,120),(405,800,96),(517,800,92),(705,828,66),(180,1180,112),(272,1180,108),(392,1166,100),(520,1156,88),(700,1130,62),(300,1352,112),(404,1386,96),(524,1350,86),(640,1322,70),(560,1555,84)]
def s_zoom2(j,t):
    c=min(1,j//29); k=j-29*c; u=k/29.; n,ta,tb,fx_,fy_=ZC2[c]; q=eio(cl(u/.72),2.2) if c else eout(cl(u/.72),2.0); f=V.zc(n,ta+(tb-ta)*q+.45*u*29/30.); p=ein(cl((u-.70)/.30),2.6); z=1+p*5.
    g=f.mean(2,keepdims=True); f=g+(f-g)*1.10; f=curve(f,[(0,0),(.12,.10),(.5,.54),(.85,.91),(1,1)])
    if p>0: M=sim(z,fx_,fy_,540*p+fx_*(1-p),960*p+fy_*(1-p)); M[0,2]=np.clip(M[0,2],W-z*W,0); M[1,2]=np.clip(M[1,2],H-z*H,0); f=warp(f,M,q=cv2.INTER_CUBIC); f=zoomblur(f,(540,960),.34*p)
    e=1-cl(u/.16) if c else 0.
    if e>0: f=zoomblur(f,(540,960),.24*e*e)
    f=np.asarray(f,np.float32).copy(); rg=np.random.default_rng(91+c)
    if c==0:
        for q_,(tx,ty,ts) in enumerate(SHELF):
            a=np.arctan2(ty-960,tx-540)+rg.uniform(-.5,.5); T0=2.+rg.uniform(0,8.5); D=rg.uniform(10,12.5); w0=rg.uniform(-3.4,3.4); nm=ALLSH[(q_*5+3)%len(ALLSH)]; ang=1 if nm=='bluerun' else 1+q_%3; big=rg.uniform(620,980)
            y=(k-T0)/D
            if not 0<=y<1.12: continue
            def fn(tm,a=a,T0=T0,D=D,w0=w0,tx=tx,ty=ty,ts=ts,big=big): y=cl((tm*30-T0)/D); e=(1-y)**2.1; r=1500*e; return tx+np.cos(a)*r*.75,ty+np.sin(a)*r-120*np.sin(np.pi*y)*(1-y),ts+big*e,w0*e,1.,1.
            f=draw(f,f'{nm}_{ang}',fn,k/30.,al=1-cl((y-.92)/.20))
    elif k>=13:
        for q_ in range(13):
            x0=rg.uniform(280,820); y0=rg.uniform(1000,1140); a=rg.uniform(0,2*np.pi) if q_>2 else (-2.5,-.6,1.4)[q_]; T0=13.+rg.uniform(0,6.5); D=rg.uniform(11,14); w0=rg.uniform(-3.,3.); sz=rg.uniform(700,1250); nm=ALLSH[(q_*7+1)%len(ALLSH)]; ang=1 if nm=='bluerun' else 1+q_%3
            if k<T0: continue
            def fn(tm,x0=x0,y0=y0,a=a,T0=T0,D=D,w0=w0,sz=sz): y=max(0.,(tm*30-T0)/D); e=y**2.3; return lerp2(x0,540,min(1,y))+np.cos(a)*(70*y+820*e),lerp2(y0,960,min(1,y))+np.sin(a)*(70*y+980*e)-230*np.sin(np.pi*min(1,y))*(1-.5*min(1,y)),66+sz*e,w0*y,1.,1.
            f=draw(f,f'{nm}_{ang}',fn,k/30.,al=cl((k-T0+1)/2.))
    return f
def s_found(j,t):
    f=cv2.imread(f'{R}/founders/{j:04d}.png',1).astype(np.float32); g=.30+.55*np.exp(-abs(j-184)/3.); f=bloom(f,172,g); f=f*vig(.14); return f
STJ=json.load(open('bl/steps_t.json')) if os.path.exists('bl/steps_t.json') else dict(g0=110,n=178,go=118,out=165,hit=[16,35,76])
def s_adv(j,t):
    if t<P2['A2']['s']-.045:                                            # me asking
        i=(src('A1',t)-PL2['Q'][1])*30+.5; x=t-T0('adv'); c,sx,sy,mix=keys([(0,.98,496,820,.46),(1.05,1.06,500,820,.40),(1.32,1.52,520,800,0.),(3.1,1.62,520,800,0.),(3.32,1.02,540,800,.5),(4.2,1.05,540,800,.5)],x); q=track('Q','L',i)*(1-mix)+track('Q','R',i)*mix; f,a,M=shot('Q',i,tuple(q),c,sx,sy,.46,1.0); v=.30*(1-cl(x/.16))**2 if x<.16 else 0; f=zoomblur(f,(540,800),v,14) if v>.004 else f; return f
    k='A2' if t<P2['A3']['s']-.03 else 'A3' if t<P2['A4']['s']-.02 else 'A4'; i=(src(k,t)-PL2['W'][1])*30+.5; g=j-STJ['g0']; c={'A2':1.36,'A3':1.46,'A4':1.40}[k]; x=(t-P2[k]['s']); c*=1+.018*x; imp=sum(np.exp(-(g-h)/2.4) for h in STJ['hit'] if g>=h); q=track('W','R',i); dy=9*imp*np.cos(g*2.2); f,a,M=shot('W',i,tuple(q),c,560,610+dy,.52,1.0)
    v=.26*(1-cl((t-P2['A2']['s']+.045)/.16))**2 if t<P2['A2']['s']+.12 else 0; f=zoomblur(f,(560,620),v,14) if v>.004 else f
    if 0<=g<STJ['n']:
        s_=bk('steps',min(g,140),1).copy(); lift=g>STJ['go']+2
        if lift: s_[:1031]=0
        if g>=139: s_[:]=0                                              # from here the boxes come from the render, the sneaker flies on its own path
        al=s_[...,3]/255
        if g<STJ['go']+6:                                               # contact shadow on him where the boxes stand
            sh=cv2.GaussianBlur(al,(0,0),16)*.26*(1-al); f=f*(1-sh[...,None])
        f=rgba(f,s_)
        if lift: f=orbit(f,g,a)
    return f
# the sneaker circles him once: in front of his chest, round his shoulder, hidden behind his head (the photo changes there), out on the left, past the lens. it never crosses his face
ORB=np.array([[118.3,423,944,318,0],[119.3,427,939,318,-.05],[120.3,440,927,319,-.13],[123,507,896,326,-.24],[127,676,872,334,-.32],[131,842,822,322,-.38],[134.8,920,706,300,-.40],[138.6,910,600,284,-.33],[143,778,562,250,-.20],[147.5,600,566,204,0],[152,428,562,240,.16],[156.5,292,536,282,.22],[161,218,534,322,.12],[165.5,182,586,392,-.04],[169.5,130,690,530,-.24],[173,0,850,800,-.46],[176,-250,1050,1180,-.66],[179,-640,1300,1600,-.86]])
def spline(P):
    """natural cubic through timed keys"""
    x=P[:,0]; Y=P[:,1:]; n=len(x); h=np.diff(x); A=np.eye(n); R_=np.zeros_like(Y)
    for i in range(1,n-1): A[i,i-1:i+2]=h[i-1],2*(h[i-1]+h[i]),h[i]; R_[i]=6*((Y[i+1]-Y[i])/h[i]-(Y[i]-Y[i-1])/h[i-1])
    K=np.linalg.solve(A,R_)
    def at(t):
        t=float(np.clip(t,x[0],x[-1])); i=int(np.clip(np.searchsorted(x,t)-1,0,n-2)); d=h[i]; u=t-x[i]; v=x[i+1]-t; return K[i]*v**3/(6*d)+K[i+1]*u**3/(6*d)+(Y[i]/d-K[i]*d/6)*v+(Y[i+1]/d-K[i+1]*d/6)*u
    return at
orb=spline(ORB); ORB_IN,ORB_MID,ORB_OUT=139,147.5,159                    # goes behind him, changes photo, comes back in front: all three while nothing of it touches his outline
def orbspr():
    """the inner side of the shoe is all white: light it from the shop's ceiling (tops stay bright, sides and sole fall off) so it does not melt into the white shelves"""
    if 'orb2' in _S: return
    q=cv2.imread('cut/shoe/redwhite_2.png',-1).astype(np.float32); h,w=q.shape[:2]; y=np.linspace(0,1,h)[:,None,None]; c=q[...,:3]/255; l=c.mean(2,keepdims=True); c=l+(c-l)*1.35; c=np.clip(c,0,1)**1.30*np.array([.955,.975,1.]); c*=1-.15*ss(y,.42,1.); edge=cv2.GaussianBlur(q[...,3]/255,(0,0),11); c*=(1-.20*(1-ss(edge,.45,1.)))[...,None]; q[...,:3]=c.clip(0,1)*255; _S['orb2']=Spr(q)
def orbit(f,g,a,only=False):
    orbspr()
    def fn(tm): x,y,z,r=orb(tm*30.); return x,y,z,r,1.,1.
    q=orb(g); hid=ORB_IN<=g<ORB_OUT; nm='redwhite_1' if g<ORB_MID else 'orb2'
    if not hid and g<ORB_IN and not only:                               # it throws a soft shadow on his jacket while it passes in front
        m=np.zeros((H,W,3),np.float32); m=draw(m+0.,nm,lambda tm:(q[0]+14,q[1]+46,q[2]*1.02,q[3],1.,1.),g/30.,shade=(1,1,1),maxn=1); sh=cv2.GaussianBlur((m.max(2)>20)*1.,(0,0),22)*.24*cl((g-STJ['go']-2)/5.)*a; f=f*(1-sh[...,None])
    return draw(f,nm,fn,g/30.,occ=a if hid else None,blur=max(0.,(q[2]-520)/170.),maxn=40,step=2.4)
# ---- S6: his store comes alive. shoes leave the LED screen, the real red mule on the table hops and jumps into the lens, the shelves shake on +10%, the posted comment fires shoes, they circle me
KT={k:{int(a):np.array(b) for a,b in json.load(open(f'work/ktrack_{k}.json')).items()} for k in ('screen','mule','wall') if os.path.exists(f'work/ktrack_{k}.json')}
beat=lambda n: 39.10+n*BEAT/30.                                                                         # n beats after the drop, film seconds
def tagspr():
    if 'tag30' in _S: return
    for v in ('30%','50%'):
        w,h=300,430; q=2; im=Image.new('RGBA',(w*q,h*q),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((20*q,90*q,(w-20)*q,(h-16)*q),34*q,fill=(255,222,33,255)); d.polygon([(20*q,130*q),(95*q,40*q),((w-95)*q,40*q),((w-20)*q,130*q)],fill=(255,222,33,255)); d.ellipse(((w/2-20)*q,62*q,(w/2+20)*q,102*q),fill=(0,0,0,0)); d.text((w/2*q,232*q),v,font=font(DIN,150*q),fill=(20,18,16,255),anchor='mm'); d.text((w/2*q,338*q),'OFF',font=font(DIN,92*q),fill=(20,18,16,255),anchor='mm')
        a=np.asarray(im.resize((w,h),Image.LANCZOS))[...,[2,1,0,3]].copy(); _S['tag'+v[:2]]=Spr(a)
def pt(M,T,p): q=(np.vstack([M,[0,0,1]]) if M.shape[0]==2 else M)@T@np.array([p[0],p[1],1.]); return q[:2]/q[2]
_mu={}
def mule_layers():
    if not _mu:
        J=json.load(open('cut/mule.json')); a=cv2.imread('cut/mule.png',-1).astype(np.float32); a[...,:3]=grade_bg(a[...,:3],1.02).clip(0,255); _mu.update(J=J,S=Spr(a),P=cv2.imread('cut/table_patch.png',-1).astype(np.float32))
    return _mu
def flood(kind):
    """a stream of births: list of (birth time, seed)"""
    rg=np.random.default_rng(dict(screen=7,box=9)[kind]); o=[]
    if kind=='screen':
        for n,c in ((76,9),(77,8),(78,8)):
            for q in range(c): o.append((beat(n)-.02+.030*q+rg.uniform(0,.02),rg.integers(1<<30)))
    else:
        for q in range(16): o.append((82.56+.058*q,rg.integers(1<<30)))                       # the moment the word is complete and posted
    return o
BIG=[n for n in 'navyslip orangekid tanslip navyheel mauve orangecroc roseheel copper blackwhite coral tanmule redwhite skygum whitegum navygum navywedge olive redslide pinkkid pinksand burgslide blackmule brownslide greenwedge whitepump pinkrun'.split()]
TAGS=[('tag30',75.72,(620,1780),(1270,790),480,.05,-.9),('tag50',76.10,(620,2240),(1352,1322),550,-.04,.8)]        # sprite, second it leaves the screen, spot on his LED wall, spot on the real wall (4K px of the tracked frame), size, rest angle, side it swings from
def s_off(j,t,old):
    """his discount, three calm things and nothing over a face: two price tags leave his real LED screen and stay on the wall, +10% stands behind him, the comment is typed"""
    ot=old/30.; b,k,m,M,v,s,ix=V.talk('K',ot); ix=int(np.floor((ot+V.SRC('K',ot)-V.PL['K'][1])*30+.501))
    f,a=relight(b,k,m,.5,1.02); f=sharp(f,s)
    if 63.20<ot<65.75: x=pop(ot,63.55,.14); f=puthero(f,'+10%',424,540,440,1.6-.6*x,cl((ot-63.52)/.06),occ=a)
    f=V.fly(f,v)
    if TAGS[0][1]-.05<t<79.03 and ix in KT['wall']:
        # they are born on the screen and hang on the wall: the wall stays in view, the screen does not
        tagspr(); TS=KT['screen'].get(ix,KT['wall'][ix]); T=KT['wall'][ix]; MT=(np.vstack([M,[0,0,1]]) if M.shape[0]==2 else M)@T; z=np.sqrt(abs(np.linalg.det(MT[:2,:2])))
        for nm,t0,p0,p1,sz,r0,sd in TAGS:
            if t<t0: continue
            e=(t-t0)/.30
            if e<1:                                                    # the screen ripples and glows where the tag comes through
                o=pt(M,TS,p0); R=300*z; x0,x1,y0,y1=int(max(0,o[0]-R*1.3)),int(min(W,o[0]+R*1.3)),int(max(0,o[1]-R*1.3)),int(min(H,o[1]+R*1.3))
                if x1-x0>8 and y1-y0>8: rd=np.sqrt((xx[y0:y1,x0:x1]-o[0])**2+((yy[y0:y1,x0:x1]-o[1])*.9)**2); g_=np.exp(-((rd-R*(.15+.8*e))/(R*(.07+.05*e)))**2)*(1-e)**1.2*.55+np.exp(-(rd/(R*.45))**2)*(1-e)**2*.45; f[y0:y1,x0:x1]+=(255-f[y0:y1,x0:x1])*g_[...,None]
            def fn(tm,t0=t0,p0=p0,p1=p1,sz=sz,r0=r0,sd=sd):
                x=max(0.,tm-t0); u=cl(x/.46); q=1-(1-u)**3; y=max(0.,x-.34); sw=.30*sd*np.exp(-y/.42)*np.cos(y*7.4)*ss(x,.10,.34)+.022*np.sin(tm*1.9+p1[0]); cxy=pt(M,TS,p0)*(1-q)+pt(M,T,(p1[0],p1[1]+7*np.sin(tm*1.7+p1[1])))*q-np.array([0,260*z*np.sin(np.pi*q)*(1-q)]); return cxy[0],cxy[1],sz*z*(.34+.66*q+.24*np.sin(np.pi*q)),r0+sw,1.,1.
            c_=fn(t); sh=cl((t-t0-.22)/.3)
            if sh>0: f=shadow(f,c_[0]+c_[2]*.10,c_[1]+c_[2]*.14,c_[2]*.74,c_[2]*1.02,.13*sh,.42,a)                                      # the light of the room falls on the wall behind it
            f=draw(f,_S[nm],fn,t,occ=a,al=cl((t-t0)/.05+.25),maxn=26)
    if ot>65.6: f=V.comment(f,ot)
    return f
def s_end2(j,t):
    f=sky3('sky3_end',j); c=city('city3_end',j); a=c[...,3:]/255; n=CE[min(len(CE)-1,j)]
    if j<30: x=pop(t,T0('end')+.10,.16); al=cl((t-T0('end')-.06)/.08)*(1-ss(j,27,30)); f=puthero(f,'125 STORES',186,540,392,.8+.2*x,al)
    f=stand(cars(f*(1-a)+c[...,:3]*a,j,'end',20+j/30.,1-.5*ss(j/30.,.35,1.15)),'end',j)
    if j<30: f=puthero(f,'YOUR LINE ONE',92,540,532,1.,al*cl((t-T0('end')-.34)/.08),color=WHT)                        # in front of the tower, or it cuts a letter
    f=bloom(f,170,.36)
    if j>=35: x=pop(t,DROPB,.16); f=puthero(f,'YOUR LINE TWO',145,540,400,.85+.15*x,cl((t-DROPB+.01)/.05)*(1-ss(t,DROPB+1.13,DROPB+1.27)))     # gone before his sign arrives: the sign is the last word
    x=cl(j/7.); return zoomblur(f,(540,900),.22*(1-x)**2,16) if x<1 else f
# ---- refinements over v1 -------------------------------------------------------------------------------------------
def zoomblur(f,c,amt,n=12):
    """radial blur without ghost steps: 4 passes of 3 samples = 81 effective samples"""
    if amt<.003: return f
    f=np.asarray(f,np.float32)
    for k in range(4):
        st=amt/3**k/1.5; o=f.copy()
        for d in (-1,1): z=1+d*st/2; M=np.float32([[z,0,c[0]*(1-z)],[0,z,c[1]*(1-z)]]); o+=cv2.warpAffine(f,M,(f.shape[1],f.shape[0]),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        f=o/3
    return f
V.zoomblur=zoomblur
_rl=V.relight
_G=dict(s=1.); _ly=V.Plate.layers
def layers(self,i,M): _G.update(s=float(M[0,0]),n=self.n,i=i,clean=self.clean,M=M); return _ly(self,i,M)
V.Plate.layers=layers
def tight(k,m):
    """light stays inside the outline. where the edge of the person is dark (black jacket, dark hair) the light mask pulls in by ~2 source pixels, so no lit wall is left as a bright line; beard, skin and shirt keep the full mask"""
    if G4['clean']: return m
    m=cl((m-.20)/.78).astype(np.float32); s=max(.7,_G['s']); q=2                                                              # masks at half size: same look, a quarter of the work
    ms=cv2.resize(m,(W//q,H//q),interpolation=cv2.INTER_AREA); l=cv2.resize(np.asarray(k,np.float32).mean(2),(W//q,H//q),interpolation=cv2.INTER_AREA); c=(ms>.6).astype(np.float32); w=int(11*s/q)*2+1
    L=cv2.boxFilter(l*c,-1,(w,w))/np.maximum(cv2.boxFilter(c,-1,(w,w)),1e-3); dk=1-ss(L,42,92); r=max(1,int(round(1.9*s/q))); e=cv2.erode(ms,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))); e=cv2.GaussianBlur(e,(0,0),max(.6,.55*s/q))
    up=lambda x: cv2.resize(x.astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR); d=up(dk); return m*(1-d)+np.minimum(m,up(e))*d
def trim(b,k,m):
    """lit scenes: the same hair zone, mask only. The guessed colour makes a pale dome over his hair when the dark poster is behind him; the real frame underneath already has the real hair edge"""
    if not _G.get('clean') or _G.get('n') not in 'CEFGH' or os.environ.get('NOLIT'): return m
    return hairfix(_G['n'],_G['i'],_G['M'],b,k,m,1.)[1]
def relight(b,k,m,amt=1.,dim=.86): return _rl(b,k,tight(k,trim(b,k,m)),amt,dim)
_ds=V.darkstage
def darkstage(b,k,m,M,t,dark):
    if _G.get('clean') and _G.get('n') in 'FGH' and not os.environ.get('NOHAIR'):                                                                  # no pale rim over his hair, only while the room round his head is dark
        h_=np.argwhere(m[::8,::8]>.5); y_=int(h_[:,0].min()*8) if len(h_) else 0; c_=h_[h_[:,0]*8<y_+90][:,1]*8 if len(h_) else np.array([540]); L_=V.lightmap(M,t)[max(0,y_-60):y_+90,max(0,int(c_.min())-60):int(c_.max())+60]; a_=float(dark)*(1-ss(float(L_.mean()),.05,.22))
        if os.environ.get('NOLIT'): k,m=hairfix(_G['n'],_G['i'],M,b,k,m,a_)
        else: k2,m=hairfix(_G['n'],_G['i'],M,b,k,m,1.); k=k+(k2-k)*a_                                                                            # the outline is the same in dark and light, only the colour of its rim follows the lamps
    return _ds(b,k,tight(k,m) if not os.environ.get('OLDM') else m,M,t,dark)
V.darkstage=darkstage
V.relight=relight
V.CAM['C']=[(7.5,(1130,2000),.92,540,900,0),(7.55,(1130,1995),.98,540,900,1.2),(8.24,(1300,1990),2.9,540,800,.36),(8.60,(1300,1988),3.2,540,800,.8)]   # both of them under the sign, then a push that stops on his face and holds
# ---- v1 scenes keep their code but read the new renders (real shoe photos, real logos, relit the lead)
NEWR=dict(phone='phone2',h_roof='h_roof2',h_counter='h_counter2',crowd='crowd2',shatter='shatter2'); _bk1=V.bk
def bk_new(d,i,a=False):
    n=NEWR.get(d)
    if n and os.path.exists(f'{R}/{n}/{int(i):04d}.png'):
        x=_bk1(n,i,a)
        return x if d!='crowd' or i<344 else portrait(x,ss(i,344,366))
    if n and os.environ.get('TB') and os.path.exists(f'{R}/{TB[d]}/{int(i):04d}.png'): return cv2.resize(_bk1(TB[d],i,a),(1080,1920),interpolation=cv2.INTER_CUBIC)      # half-size test frames
    if n and os.environ.get('STRICT'): raise FileNotFoundError(f'{n}/{i}')
    return _bk1(d,i,a)
TB=dict(phone='t_phone',h_roof='t_hroof',h_counter='t_hcounter',crowd='t_crowd',shatter='t_shatter')
def portrait(x,k): y=255*(1-(1-np.clip(x/255.,0,1))**2.25); l=y.mean(2,keepdims=True); y=l+(y-l)*.90; return x*(1-k)+y*k                      # his portrait as bright as a lit photo, highlights never clip
V.bk=bk_new
_rgba=V.rgba
V.rgba=lambda f,im,occ=None: _rgba(f,im[:,:f.shape[1]] if im.shape[1]!=f.shape[1] else im,occ)          # the phone layer is 1480 px wide
# ---- 'something of my own': the wall behind him loses gravity, shoes lift off the shelves and hang in the air. on 'not being encouraged' gravity comes back, they fall, and the lamps go out
DREAM=[(95,640,150),(255,395,196),(415,545,120),(70,905,176),(285,745,142),(190,1075,128),(395,250,112),(545,415,150),(775,300,190),(950,480,152),(1015,735,186),(985,985,134),(660,235,106),(345,930,112),(1005,255,120),(130,300,104)]
UP,DOWN=21.56,23.94
def dream(f,a,n,ix,M,t):
    if not UP-.05<t<DOWN+1.15: return f
    s_=float(M[0,0]); hd=track(n,'R',ix); c0=np.array([560.,760.]); z0=.82; L_=[]                                    # places are kept relative to his head, so the punch-ins carry them along
    for q,(x,y,sz) in enumerate(DREAM):
        rg=np.random.default_rng(500+q); t0=UP+.055*((q*7)%len(DREAM)); t1=DOWN+rg.uniform(0,.24); w0=rg.uniform(-.55,.55); ph=rg.uniform(0,6.28); r0=rg.uniform(-.45,.45); dr=rg.uniform(-14,14); rise=rg.uniform(110,210)
        def fn(tm,x=x,y=y,sz=sz,t0=t0,t1=t1,w0=w0,ph=ph,r0=r0,dr=dr,rise=rise):
            e=eout(cl((tm-t0)/.95),2.6); h=tm-t0; fall=max(0.,tm-t1); X=x+dr*h+7*np.sin(1.7*h+ph); Y=y+rise*(1-e)-11*np.sin(2.1*h+ph)*e-10*h+.5*5200*fall**2; Z=sz*(.40+.60*e)
            k=s_/z0; u=M@np.array([hd[0],hd[1],1.]); return u[0]+(X-c0[0])*k,u[1]+(Y-c0[1])*k,Z*k,r0*e+w0*h+w0*9*fall**1.4,1.,1.
        if t<t0: continue
        L_.append((sz,q,fn,cl((t-t0)/.10)))
    for sz,q,fn,al in sorted(L_):
        nm=ALLSH[(q*7+2)%len(ALLSH)]; g=draw(f,f'{nm}_{1 if nm=="bluerun" else 1+q%3}',fn,t,occ=a,al=al,maxn=24); f=g
    return f
def _own(i,t): f,a,M,v,s,ix=V.lit('E',t); return V.fly(dream(f,a,'E',ix,M,t),v),a
_dk=V.s_dark
def _dark(i,t):
    if t>=DOWN+1.15: return _dk(i,t)
    b,k,m,M,v,s,ix=V.talk('F',t); f,a=V.darkstage(b,k,m,M,t,ss(t,23.8,25.9)); f=sharp(f,s); return V.fly(dream(f,a,'F',ix,M,t),v),a
V.s_own=_own; V.s_dark=_dark
# ---- captions on the new clock: v1 lines keep their words, new scenes get their own
NEWCAP=[(.03,1.02,"This is a *caption*",1400),(1.04,1.90,"on the *new clock*",1400)]                                             # your own lines: (in, out, text, y)
def segend(t): return min((g[0]+g[1])/30. for g in ST.values() if (g[0]+g[1])/30.>t+1e-3)                      # a line never hangs over into the next scene
CAP2=list(NEWCAP)
for a_,b_,s_,y_ in V.CAPS:
    n0=nt(a_+1e-3); 
    if n0 is None or (a_<4.0): continue
    n1=nt(b_-1e-3); y_=962 if '13 brands' in s_ else y_; CAP2.append((n0-1e-3,(n1 if n1 is not None else min(n0+b_-a_,segend(n0)-.004))+1e-3,s_,y_))    # the shoes pop up where v1 had this line
def caps2(f,t):
    for a,b,s,y in CAP2:
        if a<=t<b: B,A,E=caption(s,stk=8 if s=='and now the company has' else 3); f=put(f,B,A,E,540,y,.90+.10*eout((t-a)/.12) if t<a+.12 else 1.,cl((t-a)/.05+.35))
    return f
def frame2(n,final=True):
    g,j,old=seg(n); t=n/30.
    if g=='open': f=s_open2(j,t)
    elif g=='zoom': f=s_zoom2(j,t)
    elif g=='real': f=s_real(j,t)
    elif g=='found': f=s_found(j,t)
    elif g=='adv': f=s_adv(j,t)
    elif g=='s6': f=s_off(j,t,old)
    elif g=='end': f=s_end2(j,t)
    else: f=V.pic(old)
    if 862<=n<890: f=np.asarray(f,np.float32)*(1-(1-ss(xx,60,330))*.95*(1-cl((n-884)/6.)))[...,None]                     # the host's shoe was cut by the left edge while the room is dark
    f=caps2(np.asarray(f,np.float32).copy(),t); return np.clip(grain(f,n,1.6) if final else f,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='stills':
        o=[]
        for x in sys.argv[3:]: i=int(x[1:]) if x[0]=='f' else int(round(float(x)*30)); g=frame2(i).copy(); cv2.putText(g,f'{i/30:.2f} f{i}',(20,60),0,1.5,(0,0,255),4); o.append(g)
        sheet(sys.argv[2],o,cols=int(os.environ.get('COLS','8')),h=int(os.environ.get('SH','640')))
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; w=Writer(out,crf=10)
        for i in range(a,b): w.add(frame2(i))
        print(out,w.close())
