"""shops.py: four lit shoe-shop interiors painted from his real product photos -> bl/tex/shop{0..3}.png (then agxinv -> _inv.exr)
atlas 3240x1750 at 200 px/m: back wall [0:870,0:1840], left wall [0:870,1840:3240], right wall [880:1750,0:1400], floor 100 px/m [880:1580,1400:2320], ceiling [880:1580,2320:3240], table front [1590:1740,1400:2000], table shoes (alpha) in shopt.png"""
import cv2,numpy as np,os,sys
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rng=np.random.default_rng(8); PX=200
side=['blackmule_2','blackwhite_1','blackwhite_3','bluerun_1','brownslide_2','burgslide_1','burgslide_2','copper_1','copper_2','coral_1','coral_2','darksand_1','goldheel_1','goldheel_2','greenwedge_1','mauve_1','mauve_2','navygum_1','navyheel_2','navyslip_1','navyslip_2','navywedge_1','navywedge_2','olive_1','olive_2','orangecroc_1','orangecroc_2','orangekid_1','pinkkid_1','pinkkid_2','pinkrun_1','pinkrun_2','pinksand_1','pinksand_3','redslide_1','redslide_2','redwhite_1','redwhite_3','rosegold_2','roseheel_1','roseheel_2','skygum_1','skygum_3','tanmule_1','tanslip_1','whitegum_1','whitegum_3','whitepump_1','whitepump_2']
SH={n:cv2.imread(f'{H}/cut/shoe/{n}.png',-1).astype(np.float32)/255 for n in side}; SH={n:np.dstack([a[...,2::-1]**2.2*a[...,3:],a[...,3]]) for n,a in SH.items()}
def put(im,n,cx,base,w,flip=False,gain=1.):
    a=SH[n]; s=w/a.shape[1]
    if a.shape[0]*s>.62*PX: s=.62*PX/a.shape[0]
    a=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); a=a[:,::-1] if flip else a; h,q=a.shape[:2]; x=int(cx-q/2); y=int(base-h); x0,x1=max(0,x),min(im.shape[1],x+q)
    if x1<=x0 or y<0: return
    a=a[:,x0-x:x1-x]; im[y:y+h,x0:x1,:3]=im[y:y+h,x0:x1,:3]*(1-a[...,3:])+a[...,:3]*gain
    if im.shape[2]==4: im[y:y+h,x0:x1,3]=np.maximum(im[y:y+h,x0:x1,3],a[...,3])
ss=lambda x,a,b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
STY=[ # wall, shelf, back panel behind the shoes, led, floor, ceiling, poster colours
 dict(wall=(.70,.62,.52),shelf=(.80,.70,.56),panel=(.86,.80,.72),led=(1.,.86,.66),floor=(.42,.29,.18),ceil=(.085,.08,.08),post=[(.62,.03,.03),(.95,.33,.03)]),
 dict(wall=(.055,.05,.05),shelf=(.42,.25,.12),panel=(.17,.115,.075),led=(1.,.74,.42),floor=(.10,.085,.075),ceil=(.02,.02,.02),post=[(.70,.42,.10),(.35,.02,.04)]),
 dict(wall=(.78,.80,.82),shelf=(.92,.93,.94),panel=(.90,.92,.94),led=(1.,.97,.92),floor=(.55,.54,.52),ceil=(.30,.31,.32),post=[(.03,.22,.42),(.62,.03,.20)]),
 dict(wall=(.36,.20,.105),shelf=(.55,.33,.18),panel=(.66,.47,.31),led=(1.,.80,.54),floor=(.27,.17,.10),ceil=(.05,.04,.035),post=[(.03,.17,.14),(.92,.52,.08)])]
def wall(Wm,s,bays,poster,seed):
    r=np.random.default_rng(seed); w,h=int(round(Wm*PX)),870; im=np.empty((h,w,3),np.float32); im[:]=s['wall']; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); names=list(r.permutation(side)); k=0
    bw=w/bays; rows=[.62,1.32,2.02,2.72]                                                       # shelf heights in metres
    for b in range(bays):
        x0,x1=int(b*bw+.07*PX),int((b+1)*bw-.07*PX); y0,y1=int(h-3.42*PX),int(h-.30*PX)
        if b in poster:                                                                        # a tall lit poster with one hero shoe
            c=np.array(s['post'][poster.index(b)%2],np.float32); im[y0:y1,x0:x1]=c*(1.25-.55*np.abs(np.linspace(-1,1,y1-y0))[:,None,None]); im[y0:y0+4,x0:x1]=im[y1-4:y1,x0:x1]=im[y0:y1,x0:x0+4]=im[y0:y1,x1-4:x1]=np.array(s['led'])*1.5; n=names[k%len(names)]; k+=1; a=SH[n]; q=min((x1-x0)*.86/a.shape[1],1.25*PX/a.shape[0]); a=cv2.resize(a,None,fx=q,fy=q,interpolation=cv2.INTER_AREA); ah,aw=a.shape[:2]; X=(x0+x1-aw)//2; Y=(y0+y1-ah)//2; im[Y:Y+ah,X:X+aw]=im[Y:Y+ah,X:X+aw]*(1-a[...,3:])+a[...,:3]*1.15; continue
        im[y0:y1,x0:x1]=s['panel']; im[y0:y1,x0:x0+5]=im[y0:y1,x1-5:x1]=np.array(s['shelf'])*.75
        for z in rows:
            sy=int(h-z*PX); top=int(sy-.70*PX); top=max(top,y0); g=np.exp(-(np.arange(sy-top)[:,None,None])/(.26*PX)); im[top:sy,x0:x1]*=(.52+.95*g[::1])                                                   # light falls from the strip above
            im[top:sy,x0:x1]+=g*np.array(s['led'])*.55; m=max(2,int((x1-x0)/(.50*PX))); fl=r.random()<.5
            for i in range(m): put(im,names[k%len(names)],x0+(x1-x0)*(i+.5)/m,sy-2,.44*PX,fl,1.25); k+=1
            im[sy:sy+9,x0:x1]=np.array(s['shelf'])*1.05; im[sy+9:sy+13,x0:x1]=np.array(s['led'])*2.6                             # shelf edge and its led
    im[int(h-.30*PX):int(h-.10*PX)]*=.55; corner=(.62+.38*ss(np.minimum(xx,w-xx),0,.9*PX))*(.55+.45*ss(yy,0,1.0*PX)); return im*corner[...,None]
def room(i):
    s=STY[i]; A=np.zeros((1750,3240,3),np.float32); B=wall(9.2,s,5,[2],10+i); L=wall(7.,s,4,[1],20+i); R=wall(7.,s,4,[2],30+i); A[:870,:1840]=B; A[:870,1840:3240]=L; A[880:1750,:1400]=R
    f=np.empty((700,920,3),np.float32); f[:]=s['floor']; pl=rng.random((14,920//4+1)); yy,xx=np.mgrid[0:700,0:920]; board=(xx//46); f*=(.82+.36*rng.random(21)[board])[...,None]; f*=np.where((yy//4+board*61)%60==0,.7,1)[...,None]; ref=cv2.GaussianBlur(cv2.resize(B[::-1],(920,435),interpolation=cv2.INTER_AREA),(0,0),7); q=np.zeros_like(f); q[:435]=ref; f=f*1.05+q*np.linspace(.55,.0,700)[:,None,None]; f*=(.6+.55*np.exp(-(((xx-460)/330)**2+((yy-330)/260)**2)))[...,None]; A[880:1580,1400:2320]=f
    c=np.empty((700,920,3),np.float32); c[:]=s['ceil']; led=np.array(s['led'],np.float32)
    for (x0,y0,x1,y1) in ((90,70,830,82),(90,618,830,630),(90,70,102,630),(818,70,830,630)): c[y0:y1,x0:x1]=led*3.2
    c+=cv2.GaussianBlur((c>1).any(2).astype(np.float32),(0,0),26)[...,None]*led*1.1
    for y in (160,270,380,490): 
        for x in (190,325,460,595,730): cv2.circle(c,(x,y),9,tuple(float(v)*3.4 for v in led),-1,cv2.LINE_AA)
    A[880:1580,2320:3240]=c; t=np.empty((150,600,3),np.float32); t[:]=np.array(s['shelf'])*.75; t[:7]=led*2.2; t[60:63]=np.array(s['shelf'])*.4; t*=np.linspace(1.15,.55,150)[:,None,None]; A[1590:1740,1400:2000]=t; return A
for i in range(4):
    a=np.clip(room(i)*(1.0,1.18,1.0,1.10)[i],0,1)**(1/2.2); cv2.imwrite(f'{H}/bl/tex/shop{i}.png',(a[...,::-1]*255+.5).astype(np.uint8))
T=np.zeros((200,1200,4),np.float32); nm=list(np.random.default_rng(3).permutation(side))
for i in range(9): put(T,nm[i],70+i*132,196,120,i%2==0,1.1)
T[...,:3]=np.clip(T[...,:3]/np.maximum(T[...,3:],1e-3),0,1)**(1/2.2); cv2.imwrite(f'{H}/bl/tex/shopt.png',(np.dstack([T[...,2::-1],T[...,3]])*255+.5).astype(np.uint8))
v=np.vstack([np.hstack([cv2.resize(cv2.imread(f'{H}/bl/tex/shop{i}.png'),(1080,583),interpolation=cv2.INTER_AREA) for i in j]) for j in ((0,1),(2,3))]); cv2.imwrite('work/shops.jpg',v)
