"""film.py: every frame of the picture. python film.py stills 0.5,1.2,... | render a b out.mp4   (frames, 30 fps)"""
import sys,json,os
from look import *; from fin import *; from cap import *; from tl import *; from broll import op
N=F(END); FACE=json.load(open('work/faces.json')); R='work/r'
_p={}
def plate(n): 
    if n not in _p: _p.clear(); _p[n]=Plate(n)                       # one open 4K plate at a time
    return _p[n]
def track(n,side,i):
    k=(n,side)
    if k not in _tr:
        q=np.array(FACE[n][side],float); g=np.arange(0,520); o=[]
        for c in (1,2): y=np.interp(g,q[:,0],q[:,c]); w=np.hanning(33); w/=w.sum(); o.append(np.convolve(np.pad(y,16,'edge'),w,'valid'))
        _tr[k]=np.array(o)
    return _tr[k][:,int(cl(i,0,519))]
_tr={}
def tgt(n,p,i):
    if isinstance(p,tuple): return np.array(p,float)
    if p=='M': return (track(n,'L',i)+track(n,'R',i))/2
    return track(n,p,i)
# camera keys per plate: (reel t, target, scale, screen x, screen y, move seconds)
CAM=dict(
 Z=[(0,'R',1.36,560,760,0),(.02,'R',1.52,560,770,1.2)],
 A=[(1.30,(1080,1920),.86,540,960,0),(1.325,(1080,1920),.50,540,960,.17)],
 B=[(3.9,'R',1.28,560,740,0),(4.02,'R',1.42,560,740,1.2),(5.38,(1020,900),.60,540,560,.24),(6.66,'M',1.02,540,760,.22)],
 C=[(7.5,'R',1.10,560,760,0),(7.6,'R',1.22,560,760,1.0),(8.60,(1330,2130),4.2,540,900,.42)],
 D=[(13.4,'L',1.05,520,760,0),(13.5,'L',1.10,520,760,1.0),(14.55,'L',1.34,520,770,.18),(15.48,'M',.74,540,880,.24),(17.22,'L',1.22,520,760,.22),(18.52,'L',1.52,530,780,.16),(19.60,'R',1.38,550,760,.24)],
 E=[(20.27,'R',1.12,560,760,0),(20.3,'R',1.20,560,760,1.3),(21.92,'R',1.46,560,770,.18)],
 F=[(22.86,'R',1.22,560,760,0),(22.9,'R',1.18,560,760,.6),(23.56,'R',1.50,560,770,.18),(24.0,'M',.60,540,700,1.5)],
 G=[(25.92,'R',.92,560,800,0),(26.0,'R',1.0,560,800,.8),(26.86,'R',1.10,560,900,.22),(27.86,'R',1.24,560,780,.24),(28.86,'R',1.42,560,780,.22),(29.72,'R',1.56,560,790,1.3)],
 H=[(31.22,'R',1.50,560,780,0),(31.35,'R',1.32,560,780,.16),(32.58,'R',1.16,560,780,.16),(33.34,'R',1.42,560,780,.16),(34.04,'R',1.0,560,800,.18),(35.0,(1080,1920),.505,540,969.6,.34),(35.4,(1080,1920),.53,540,1017.6,.9)],
 I=[(45.6,(1080,1920),.6,540,960,0),(45.76,'R',1.00,800,740,.36),(46.4,'R',1.09,800,740,2.0),(48.40,'R',1.22,805,760,.16),(49.0,'R',1.0,800,760,.8)],
 J=[(53.8,'L',.76,520,720,0),(53.85,'L',.84,520,720,1.0),(54.86,'L',1.12,520,730,.18),(55.92,'M',.5,540,700,.26)],
 K=[(58.62,'L',.92,500,720,0),(58.7,'L',1.0,500,720,.8),(59.72,(1080,1920),.5,540,960,.3),(60.7,(900,1800),.60,540,900,.5),(61.5,(1080,1920),.5,540,960,.35),(63.50,'L',.98,520,760,.24),(64.55,'L',1.10,520,760,.2),(65.62,'R',.96,560,740,.2),(66.55,'R',1.12,560,740,.2),(67.36,'M',.74,540,760,.24),(68.96,'R',1.05,560,740,.2)])
def cam(n,t,i):
    K=CAM[n]; q=np.array([*tgt(n,K[0][1],i),*K[0][2:5]],float); v=0.
    for k in K[1:]:
        if t<k[0]: break
        x=(t-k[0])/max(k[5],1e-3); e=(eout(x,4) if k[5]<.45 else ss(x)) ; T_=np.array([*tgt(n,k[1],i),*k[2:5]],float); ls=np.log(q[2])*(1-e)+np.log(T_[2])*e
        if k[5]<.45 and x<1.6: v=max(v,abs(np.log(T_[2]/q[2]))*4*max(0,1-x)**3*.55)
        q=q*(1-e)+T_*e; q[2]=np.exp(ls)
    s=q[2]*(1+.004*np.sin(t*1.7)); s=max(s,.5); M=sim(s,q[0],q[1],q[3]+2.2*np.sin(t*1.3),q[4]+2.*np.sin(t*1.9+1)); M[0,2]=np.clip(M[0,2],W-s*SW,0); M[1,2]=np.clip(M[1,2],H-s*SH,0); return M.astype(np.float64),v,s
def sharp(f,s): 
    if s<.85: return f
    b=cv2.GaussianBlur(f,(0,0),1.1*s); return f+(f-b)*min(.55,.42*s)
# ---------- light in the store, for the "don't take the risk" stretch. lamps in 4K plate coordinates of E-H
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def band(M,x0,x1,y0,y1,soft=70):
    s=M[0,0]; X0,X1=(M[0,0]*x0+M[0,2],M[0,0]*x1+M[0,2]); Y0,Y1=(M[1,1]*y0+M[1,2],M[1,1]*y1+M[1,2]); k=soft*s; g=lambda v,a,b: cl((v-a)/k+.5)*cl((b-v)/k+.5); return g(xx,X0,X1)*g(yy,Y0,Y1)
COLS=dict(b1=(-1200,352),b2=(352,900),b3=(900,1420),b4=(1420,1800),b5=(1800,3300))
OFF=dict(b1=23.90,b5=24.22,b2=24.54,b4=24.86,b3=25.18,floor=25.18,led=25.50,sign=25.82)
ON=dict(b3=31.35,b2=32.59,b4=32.59,b1=34.06,b5=34.06,led=34.06,floor=35.01,sign=35.01)
def flick(x): return 0. if x<0 else 1.+.25*np.exp(-x*11)                             # one clean hit with a short overshoot. (v1 dropped back to dark for one frame, which looked like a fault next to his outline)
def lamp(k,t):
    if t<OFF[k]: return 1.
    x=t-OFF[k]
    if t<ON[k]: return (.25 if x<.04 else .8 if x<.08 else max(.035,.3*np.exp(-(x-.08)*16)))
    return max(.035,flick(t-ON[k]))
def lightmap(M,t):
    X=(np.arange(W,dtype=np.float32)-M[0,2])/M[0,0]; Y=(np.arange(H,dtype=np.float32)-M[1,2])/M[1,1]; L=np.zeros(W,np.float32); tot=np.zeros(W,np.float32)
    for k,(x0,x1) in COLS.items(): w=1/(1+np.exp(-(X-x0)/85.))*1/(1+np.exp((X-x1)/85.)); L+=w*lamp(k,t); tot+=w
    L=L/np.maximum(tot,1e-3); led=np.exp(-((Y-940)/330.)**2)[:,None]; o=L[None]*(1-led)+led*np.minimum(1.3,.35*L[None]+.65*lamp('led',t)); sg=1/(1+np.exp((Y-640)/26.))[:,None]; return (o*(1-sg)+sg*lamp('sign',t)).astype(np.float32)[...,None]
_r=np.random.default_rng(8); DUST=[(_r.uniform(-420,420),_r.random(),_r.uniform(-30,46),_r.uniform(.4,1.)) for _ in range(90)]
def darkstage(b,k,m,M,t,dark):
    """bg follows the lamps; the pool of light keeps the lead."""
    a=edge(m)[...,None]; L=lightmap(M,t); base=grade_bg(b,.88)
    spot=np.exp(-(((xx-(M[0,0]*1600+M[0,2]))/(M[0,0]*330))**2+((yy-(M[1,1]*2960+M[1,2]))/(M[1,1]*150))**2))[...,None]*(1-L.min())*dark
    bg=base*L*np.where(L<.5,np.array([1.15,1.,.82],np.float32),1.)+base*spot*.75
    q=cl(1-L.mean()*1.6)*dark
    if q>.02:                                                        # one lamp left: a cone of light with dust in it
        s_=M[0,0]; cx=s_*1600+M[0,2]; y0=s_*150+M[1,2]; h=(yy-y0)/s_; hw=26+h*.112; cone=1/(1+np.exp((np.abs(xx-cx)/s_-hw)/(10+h*.018)))*cl(h/200)*np.exp(-h/2600.); cone=cone*(.86+.14*np.sin(t*9)*np.sin(t*5.3)); D_=np.zeros((H,W),np.float32)
        for px,py,sp,rad in DUST:
            X_=cx+(px+30*np.sin(t*.7+py*9))*s_; Y_=y0+((py*3000+sp*t)%3000)*s_
            if 4<X_<W-4 and 4<Y_<H-4: D_[int(Y_),int(X_)]+=rad*(.6+.4*np.sin(t*2+px))
        D_=cv2.GaussianBlur(D_,(0,0),1.5)*13+cv2.GaussianBlur(D_,(0,0),4.)*40; bg=bg+((cone*40+cone*D_*70+5)*q)[...,None]*np.array([.80,.95,1.05],np.float32)
    X=(xx-M[0,2])/M[0,0]; lead=ss(X,1180,1320)[...,None]; pk=skin(k); lv=np.clip(L,.0,1.); vat=.16+.84*lv; dl=1.0; p=pk*(lead*dl+(1-lead)*vat); cone=1.
    return bg*(1-a)+p*a,a[...,0]
# ---------- cracks (same shards the 3D glass uses)
SHD=json.load(open('bl/tex/shards.json')); IP=(.54,.40)
def _ln(ln):
    n=noise(W,H,((40,1.),(130,1.)),9); a=ln.astype(np.float32)/255*np.clip((n-.30)*2.2,.10,1.); rg=np.random.default_rng(12); r_=np.zeros((H,W),np.uint8); c=np.array([IP[0]*W,IP[1]*H])
    for k in range(17):                                              # long jagged runs from the hit
        th=2*np.pi*(k+rg.uniform(-.35,.35))/17; p=c.copy(); P_=[p.copy()]; L_=rg.uniform(260,1250); g=0
        while g<L_: st=rg.uniform(30,95); th+=rg.normal(0,.13); p=p+st*np.array([np.cos(th),np.sin(th)]); P_.append(p.copy()); g+=st
        cv2.polylines(r_,[np.round(np.array(P_)*16).astype(np.int32)],False,int(rg.uniform(120,255)),1 if k%3 else 2,cv2.LINE_AA,4)
    return np.maximum(a,r_.astype(np.float32)/255)
def _cr():
    lab=np.zeros((H,W),np.int32); ln=np.zeros((H,W),np.uint8); rg=np.random.default_rng(3); off=np.zeros((len(SHD)+1,3),np.float32)
    for i,s in enumerate(SHD):
        p=(np.array(s['p'])*[W,H]); cv2.fillPoly(lab,[np.round(p).astype(np.int32)],i+1); cv2.polylines(ln,[np.round(p*16).astype(np.int32)],True,255,1,cv2.LINE_AA,4); off[i+1]=[*(rg.normal(0,1,2)*7),rg.normal(0,1)*.06]
    d=np.hypot((xx/W-IP[0]),(yy/H-IP[1])*1.35); return lab,_ln(ln),off,d
_C=None
def crack(f,rad,amt=1.):
    global _C
    if rad<=0: return f
    if _C is None: _C=_cr()
    lab,ln,off,d=_C; m=ss(rad-d+.05*np.sin(lab*1.7),0,.05); o=off[lab]; mx=(xx+o[...,0]*m*amt).astype(np.float32); my=(yy+o[...,1]*m*amt).astype(np.float32); g=cv2.remap(f.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); g=g*(1+o[...,2:3]*m[...,None]*amt)
    e=(ln*m); w=cv2.GaussianBlur(e,(0,0),1.6); sh=np.roll(e,(2,2),(0,1)); g=g*(1-.55*sh[...,None]); return g+(255-g)*np.clip(e*.85+w*.5,0,1)[...,None]
# ---------- baked 3D
def bk(d,i,a=False):
    im=cv2.imread(f'{R}/{d}/{int(i):04d}.png',-1 if a else 1)
    if im is None: raise FileNotFoundError(f'{d}/{i}')
    return im.astype(np.float32)
def rgba(f,im,occ=None): a=im[...,3:]/255; a=a if occ is None else a*(1-occ[...,None]); return f*(1-a)+im[...,:3]*a
def pop(t,t0,d=.16): x=(t-t0)/d; return 0. if x<0 else 1+.0*x if x>=1 else eout(x,3)*(1+.10*np.sin(np.pi*x))
# ---------- captions: (in, out, text, y)
CY=1262
CAPS=[(.05,1.34,"This is a *caption*",CY),(1.40,3.0,"two lines,|one *yellow word*",CY)]                                  # your own lines: (in, out, text, y)
def caps(f,t):
    for a,b,s,y in CAPS:
        if a<=t<b: B,A,E=caption(s); f=put(f,B,A,E,540,y,.90+.10*eout((t-a)/.12) if t<a+.12 else 1.,cl((t-a)/.05+.35))
    return f
CNT=json.load(open('bl/count_open.json')); CT0=(next(k for k,v in enumerate(CNT) if v>=1)+BAKE)/30.; CT1=(next(k for k,v in enumerate(CNT) if v>=125)+BAKE)/30.; CNE=json.load(open('bl/count_end.json'))
def talk(n,t):
    """relit plate through the moving camera. returns frame, person alpha, 3x3, blur"""
    p=plate(n); i=int(np.floor((t+SRC(n,t)-PL[n][1])*30+.501)); i=int(cl(i,0,p.len-1)); M,v,s=cam(n,t,i); b,k,m=p.layers(i,M); return b,k,m,M,v,s,i
def SRC(n,t):
    """clip second = reel second + SRC"""
    best=None
    for k,p in P.items():
        if PMAP[k]==n and t>=p['s']-.16: best=p['a']-p['s']
    if best is None: k=[k for k in P if PMAP[k]==n][0]; best=P[k]['a']-P[k]['s']
    return best
PMAP=dict(P1a='Z',P1b='A',P2='B',P3='C',P4='D',P5='E',P6='F',P7a='G',P7b='G',P8a='H',P8c='H',P8d='H',P8e='H',P8f='H',P9a='I',P9b='I',P10a='I',P10b='I',P11='J',P13='K',P14='K')
# ================================================================= sections. each returns the picture before captions/grain
def lit(n,t,amt=1.,dim=.86):
    b,k,m,M,v,s,i=talk(n,t); f,a=relight(b,k,m,amt,dim); f=sharp(f,s); return f,a,M,v,s,i
def fly(f,v,c=(540,800)): return zoomblur(f,c,min(v,.28),12) if v>.004 else f
def count(v): return f'{int(v):,}'
def whip(f,x,d=1):
    """directional smear, x 0..1 strength"""
    k=int(x*260)|1
    return f if k<5 else cv2.blur(f,(1,k)) if d==0 else cv2.blur(f,(k,1))
def s_hook(i,t):
    if t<1.36: f,a,M,v,s,_=lit('Z',t); f=fly(f,v); return f,a
    if i<53: f,a,M,v,s,_=lit('A',t); f=fly(f,v)
    if i<45: return f,a
    g=bk('open',i-BAKE); g=bloom(g,175,.35)
    if i<53: x=ss((i-45)/8); return f*(1-x)+g*x,None
    return g,None
def s_atrium_type(f,i,t):
    if i>=45:
        n=max(1,CNT[min(len(CNT)-1,i-BAKE)]); x=pop(t,CT0); hit=np.exp(-max(0,t-CT1)*9) if t>=CT1 else 0; 
        if t>=CT0: f=puthero(f,count(min(125,n)),430,540,440,(.7+.3*x)*(1+.12*hit),cl((t-CT0)/.1)); f=puthero(f,'STORES',150,540,655,1.,cl((t-CT0-.06)/.1),color=WHT)
    return f
def s_name(i,t):
    f,a,M,v,s,_=lit('B',t)
    if 4.05<t<5.45:                                                  # FIRST / LAST name drawn on the store behind them, tracked to the wall
        x=pop(t,4.05,.18); y=pop(t,4.45,.18); f=puthero(f,'FIRST',240,540,366-60*(1-x),.8+.2*x,cl((t-4.05)/.08),occ=a); f=puthero(f,'LAST',240,540,541,.8+.2*y,cl((t-4.45)/.08),occ=a)
    if t>6.70: x=pop(t,6.72,.18); f=puthero(f,'FOUNDER',300,540,480,.8+.2*x,cl((t-6.70)/.07),occ=a)
    return fly(f,v),a
def s_join(i,t):
    if i<270: f,a,M,v,s,_=lit('C',t); f=fly(f,v,(560,780)); return f,a
    g=bk('crowd',min(398,i-BAKE)); g=bloom(g,190,.25); x=cl((i-270)/7.); g=zoomblur(g,(540,900),.18*(1-x)**2,10) if x<1 else g; return g,None
def s_join_type(f,i,t):
    if t>=11.70: n=50000*eio(cl((t-11.70)/.75),2.4); f=puthero(f,count(max(30,n)),300,540,1170,1+.08*np.exp(-max(0,t-12.45)*10)*(t>12.45),cl((t-11.70)/.1)); f=puthero(f,'EMPLOYEES',130,540,1350,1.,cl((t-11.85)/.1),color=WHT)
    return f
def s_quit(i,t):
    f,a,M,v,s,_=lit('D',t)
    if 15.48<t<17.24:
        n=int(1+27*eout(cl((t-15.55)/.95),1.6)); x=pop(t,15.5,.18); f=puthero(f,str(n),640,540,520,(.8+.2*x)*(1+.03*(t-15.5)),cl((t-15.48)/.08),occ=a); f=puthero(f,'YEARS',170,540,820,1,cl((t-15.7)/.1),occ=a,color=WHT) if 0 else f
    if t>18.5 and t<19.6: x=pop(t,18.62,.12); f=puthero(f,'QUIT?',360,540,440,1.5-.5*x,cl((t-18.60)/.06),occ=a)
    return fly(f,v),a
def s_own(i,t): f,a,M,v,s,_=lit('E',t); return fly(f,v),a
def s_dark(i,t):
    n='F' if t<25.92 else 'G' if t<31.22 else 'H'; b,k,m,M,v,s,_=talk(n,t); dk=ss(t,23.8,25.9)*(1-ss(t,34.9,35.2)); f,a=darkstage(b,k,m,M,t,dk); f=sharp(f,s); fl=1.
    if 27.0<t<27.92: x=pop(t,27.18,.16); f=puthero(f,'50',676,540,524,.8+.2*x,cl((t-27.14)/.08)*.96,occ=a)
    if 29.20<t<30.9: x=pop(t,29.32,.12); fk=1. if t>29.62 else (1. if int(t*30)%3 else .45); f=puthero(f,'RISK',430,540,437,1.25-.25*x,cl((t-29.28)/.06)*fk*(1-ss(t,30.6,30.9)),occ=a)
    f=bloom(f,185,.30) if t>31 else f
    if t>34.9:
        r=.02 if t<35.05 else 0; r=ss(t,35.10,35.14)*.34+ss(t,35.52,35.56)*.38+ss(t,35.94,36.0)*.95; sh=np.exp(-max(0,min(abs(t-x) for x in (35.12,35.54,35.97)))*22); f=warp(f,sim(1+.012*sh,540,960,540+7*sh*np.sin(i*2.1),960+7*sh*np.cos(i*2.7))); f=crack(f,r)
    return fly(f,v),a
Z3=[(7362,1.72,None),(7361,None,None),(7363,None,None)]
_z={}
def zc(n,t): c=_z.setdefault(n,Clip(f'clean/z_{n}.mp4',keep=4)); return cv2.resize(c[t*60+.001],(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)
ZT=dict(); 
def s_drop(i,t):
    j=i-1089
    if j<58: g=bk('shatter',j+1); g=bloom(g,190,.28); return (ca(g,5*np.exp(-j/6.)) if j<20 else g),None
    if j<145: return zoomchain(j-58),None
    if j<188: g=bk('spin',j-145+1); x=(j-145)%7.2; return bloom(g,205,.15),None
    g=bk('tornado',min(78,j-188+1)); return bloom(g,150,.42),None
def zoomchain(k):
    c=min(2,k//29); u=(k-29*c)/29.; n,ta,tb,fx_,fy_=ZC[c]; q=eio(cl(u/.72),2.2) if c else eout(cl(u/.72),2.0); f=zc(n,ta+(tb-ta)*q+.45*u*29/30.); p=ein(cl((u-.70)/.30),2.6); z=1+p*5.; 
    if p>0: M=sim(z,fx_,fy_,540*p+fx_*(1-p),960*p+fy_*(1-p)); M[0,2]=np.clip(M[0,2],W-z*W,0); M[1,2]=np.clip(M[1,2],H-z*H,0); f=warp(f,M,q=cv2.INTER_CUBIC); f=zoomblur(f,(540,960),.30*p,14)
    e=1-cl(u/.16) if c else 0.
    if e>0: f=zoomblur(f,(540,960),.22*e*e,12)
    g=f.mean(2,keepdims=True); f=g+(f-g)*1.10; return curve(f,[(0,0),(.12,.10),(.5,.54),(.85,.91),(1,1)])
def phone_occ(a,q,dx):
    """shoes that leave the phone go behind his head and in front of his jacket; the phone itself always stays in front"""
    if a is None or not 24<=q<=136: return None
    m=cv2.imread(f'work/r/phone_m/{q:04d}.png',-1)
    if m is None: return None
    k=1920/m.shape[0]; pm=warp(m[...,3].astype(np.float32)/255,np.float32([[k,0,dx],[0,k,0]]),border=cv2.BORDER_CONSTANT); pm=cl(cv2.GaussianBlur(cv2.dilate(pm,np.ones((9,9),np.uint8)),(0,0),2.5)); return a*(1-ss(yy,900,985))*(1-pm)
RING=(560,560)
def s_online(i,t):
    if i<=1506:
        if i<1373:                                                    # the 3D ring lands on the real one, then the whole shopfront pulls out
            c=_z.setdefault('sign',Clip('clean/sign.mp4',keep=3)); u=(i-1355)/18.; q=eio(cl(u*1.05),2.3); si=20+(i-1355)*.7; rx,ry=760-14*(si-20),416-9.6*(si-20); z=np.exp(np.log(2.5)*(1-q)+np.log(.52)*q); M=sim(z,rx*(1-q)+1080*q,ry*(1-q)+1500*q,540,960*(1-q)+900*q); M[0,2]=np.clip(M[0,2],W-z*SW,0); M[1,2]=np.clip(M[1,2],H-z*SH,0); f=c[si]; f=warp(f,M,q=cv2.INTER_LINEAR) if z>.8 else warp(cv2.resize(f,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),(M@np.diag([2.,2.,1.])).astype(np.float32)); f=grade_bg(f.astype(np.float32),1.); f=zoomblur(f,(540,900),.20*np.sin(np.pi*cl(u))+.0,10); a=None
        else: f,a,M,v,s,_=lit('I',t); f=fly(f,v)
        if i>=1365: q=min(142,i-1364); im=bk('phone',q,True); dx=-395*(1-eio(cl((q-98)/22.),2.6)); L=warp(im,sim(1,0,0,dx,0),border=cv2.BORDER_CONSTANT) if dx<-.5 else im[:,:W]; f=rgba(f,L,phone_occ(a,q,dx))
        return f,a
    return s_open(i,t),None
def s_open(i,t):
    if t<52.10: g=op(3564,t-43.5); z=1.0+.55*eio(cl((t-50.25)/1.0),2.2)+.05*(t-50.2); M=sim(z,470,1340,lerp_(470,540,z),lerp_(1340,1010,z)); M[0,2]=np.clip(M[0,2],W-z*W,0); M[1,2]=np.clip(M[1,2],H-z*H,0); return warp(g,M,q=cv2.INTER_CUBIC)
    if t<52.90: u=t-52.10; g=op(3569,OPA+u); z=1.02+.05*u; return whip(warp(g,sim(z,540,800,540,800)),max(0,1-u/.13)*.8,1)
    u=t-52.90; g=op(3570,OPB+u); z=1.02+.05*u; return whip(warp(g,sim(z,540,800,540,800)),max(0,1-u/.13)*.8,1)
def lerp_(a,b,z): x=cl((z-1)/.55); return a+(b-a)*x
OPA,OPB=3.38,3.05
def s_house(i,t):
    b,k,m,M,v,s,_=talk('J',t); f,a=relight(b,k,m,.5,.96); f=sharp(f,s); f=fly(f,v)
    if i>=1678:
        q_=min(84,i-1678+1); f=rgba(f,bk('h_roof',q_,True),a); front=bk('h_counter',q_,True)
        n=sum(1 for x in HT if x<=i-1677); x=pop(t,55.96); 
        if n and t<58.62: f=puthero(f,str(n),330,520,690,1+.10*np.exp(-max(0,(i-1677)-max([h for h in HT if h<=i-1677]))/2.),cl((t-55.96)/.1),occ=a)
        f=rgba(f,front)
    return f,a
HT=json.load(open('bl/house_t.json')) if os.path.exists('bl/house_t.json') else []
def s_offer(i,t):
    b,k,m,M,v,s,_=talk('K',t); f,a=relight(b,k,m,.5,1.02); f=sharp(f,s)
    if 63.20<t<65.6: x=pop(t,63.55,.14); f=puthero(f,'+10%',424,540,440,1.6-.6*x,cl((t-63.52)/.06),occ=a)
    f=fly(f,v)
    if t>65.6: f=comment(f,t)
    return f,a
def rr(w,h,r,ss_=2): im=Image.new('L',(w*ss_,h*ss_)); ImageDraw.Draw(im).rounded_rectangle((0,0,w*ss_-1,h*ss_-1),r*ss_,fill=255); return np.asarray(im.resize((w,h),Image.LANCZOS),np.float32)/255
_cm={}
def comment(f,t):
    """a comment field that types the word itself, then the word leaves the box"""
    if not 66.0<t<68.92: return f
    n=int(cl((t-66.42)/.075,0,8)); key=(n,int(t*3)%2 if n<8 else 0)
    if key not in _cm:
        im=Image.new('RGB',(724,118),(255,255,255)); d=ImageDraw.Draw(im); d.ellipse((20,20,98,98),fill=(33,120,150)); d.text((59,60),'you',font=font(CAPF,26),fill=(255,255,255),anchor='mm'); s_='DISCOUNT'[:n]; ft=font(CAPF,46)
        if s_: d.text((122,58),s_,font=ft,fill=(18,18,20),anchor='lm')
        else: d.text((122,58),'Add a comment',font=font('Montserrat-Bold.ttf',38),fill=(160,160,165),anchor='lm')
        x=126+(ft.getlength(s_) if s_ else 0)
        if key[1]: d.rectangle((x,34,x+4,84),fill=(18,18,20))
        d.text((640,58),'Post',font=font(CAPF,36),fill=(0,120,250) if n==8 else (170,200,250),anchor='mm'); _cm[key]=(np.asarray(im)[...,::-1].astype(np.float32),rr(724,118,59))
    im,al=_cm[key]; x=eout((t-66.0)/.28,3); o=ein((t-68.72)/.18,2); y=int(1440+260*(1-x)+300*o)-59; x0=(W-724)//2; y1=min(H,y+118); h=y1-y
    if h>0: s=np.s_[y:y1,x0:x0+724]; f=f.copy(); f[s]=f[s]*(1-al[:h,:,None])+im[:h]*al[:h,:,None]
    return f
def s_end(i,t):
    g=bk('end',min(90,i-2118+1)); g=bloom(g,175,.35); x=cl((i-2118)/8.); return (zoomblur(g,(540,900),.22*(1-x)**2,10) if x<1 else g),None
def s_end_type(f,i,t):
    if t<71.98: x=pop(t,70.80,.16); al=cl((t-70.78)/.08)*(1-ss(t,71.84,71.98)); f=puthero(f,'125 STORES',196,540,392,.8+.2*x,al); f=puthero(f,'YOUR LINE ONE',117,540,540,1.,al*cl((t-71.0)/.08),color=WHT)
    elif t<73.0: x=pop(t,72.04,.16); f=puthero(f,'YOUR LINE TWO',145,540,400,.85+.15*x,cl((t-72.02)/.08)*(1-ss(t,72.86,72.98)))
    return f
def putc(f,s,y,al): 
    if al<=0: return f
    B,A,E=caption(s,66); return put(f,B,A,E,540,y,1.,al)
def pic(i):
    t=i/30.
    if i<120: f,a=s_hook(i,t); f=s_atrium_type(f,i,t)
    elif i<225: f,a=s_name(i,t)
    elif i<408: f,a=s_join(i,t); f=s_join_type(f,i,t)
    elif i<609: f,a=s_quit(i,t)
    elif i<686: f,a=s_own(i,t)
    elif i<1089: f,a=s_dark(i,t)
    elif i<1355: f,a=s_drop(i,t)
    elif i<1614: f,a=s_online(i,t)
    elif i<1757: f,a=s_house(i,t)
    elif i<2118: f,a=s_offer(i,t)
    else: f,a=s_end(i,t); f=s_end_type(f,i,t)
    return f
def frame(i,final=True):
    f=caps(pic(i).astype(np.float32),i/30.)
    return np.clip(grain(f,i,1.6) if final else f,0,255).astype(np.uint8)
ZC=[(7362,1.72,3.1,190,1470),(7361,1.0,3.0,330,1080),(7363,1.25,3.72,600,1010)]
if os.path.exists('zc.json'): ZC=[tuple(x) for x in json.load(open('zc.json'))]
if __name__=='__main__':
    if sys.argv[1]=='stills':
        o=[]
        for x in sys.argv[3:]:
            i=int(x[1:]) if x[0]=='f' else F(float(x)); g=frame(i).copy(); cv2.putText(g,f'{i/30:.2f} f{i}',(20,60),0,1.5,(0,0,255),4); o.append(g)
        sheet(sys.argv[2],o,cols=8,h=640)
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; w=Writer(out,crf=10)
        for i in range(a,b): w.add(frame(i))
        print(out,w.close())
