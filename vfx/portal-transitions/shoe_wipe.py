"""shoe_wipe.py: phone on the floor, his leg swings over the lens, and the trailing edge of the shoe uncovers the next world.
Worked example: plates/aisle7137.mp4 is the plane clip, the five clips in SH are the payoff. EDGE = where the shoe edge sits on each frame of the wipe (share of the width).
Cut the audio so the drop falls on frame N0."""
import sys; from eng import *
N0=145; BK=60/90.; pl=Clip('aisle7137'); UP=uniq(pl,'aisle7137'); CAP="THE only transition\nI need"; W0,H0=1440,2560
def pidx(f):
    i=50+2*f if f<=90 else 230+(338-230)*(f-90)/52 if f<142 else 338+2*(f-142)
    return int(UP[np.abs(UP-i).argmin()])
def plane(f):
    u=clamp((f-132)/12)**2; z=1.0+.03*smooth(f/90)*(1-smooth((f-90)/30))+.75*u; cx=.5-.08*u
    q=fit(pl.at(0),.5,.5,z); w=q[1,0]-q[0,0]; h=q[3,1]-q[0,1]; x=clamp(cx*W0-w/2,0,W0-w); y=clamp((.5+.05*u)*H0-h/2,0,H0-h)
    return grade(view(pl.at(pidx(f)/60),rect(x,y,x+w,y+h)),1.10,-.012,1.0,.14)
EDGE={145:.87,146:.62,147:.40,148:.21,149:.05}; _tx=None
def tex(x): # his real shoe (plate 344, everything left of x=.38), mirrored so it is wide enough, right end at the wipe edge
    global _tx
    if _tx is None: s=grade(view(pl.at(344/60),fit(pl.at(0))),1.10,-.012,.80,0)[:,:int(.37*W)]; _tx=np.hstack([s,s[:,::-1],s])
    e=round(x*W); L=_tx.shape[1]; o=np.zeros((H,W,3),np.uint8); a=max(0,e-L); o[:,a:max(e,1)]=_tx[:,L-(e-a):] if e>a else 0; o[:,e:]=_tx[:,-1:]; o[:,:a]=_tx[:,:1]; return o
def shoe(x):
    P=[(x-.012,1.03),(x-.010,.80),(x,.60),(x-.004,.44),(x-.028,.325),(x-.085,.235),(x-.18,.185),(x-.33,.168),(x-.48,.19),(x-.62,.26),(x-.72,.40),(x-.775,.60),(x-.775,1.03)]
    m=cv2.GaussianBlur(poly(spline([(a*W,b*H) for a,b in P]),blur=2),(0,0),sigmaX=17,sigmaY=3)
    return np.maximum(m,np.uint8(255*np.clip((.42*W-np.arange(W))/60,0,1))[None]) if x>.8 else m
#   start  clip     idx  idx/frame cx0 cx1  cy  zoom
SH=[(0,  'pose',   180, 1.20, .50,.50,.47,1.03),
    (40, 'side',    96, 1.20, .50,.50,.50,1.05),
    (80, 'near7235',144, .90, .53,.63,.50,1.45),
    (160,'kiss4',   76, 1.30, .47,.47,.50,1.00),
    (200,'dance',  176, 1.10, .52,.52,.50,1.00)]
C={s[1]:Clip(s[1]) for s in SH}; U={n:uniq(c,n) for n,c in C.items()}; END=N0+240; DUR=END/30
def world(f):
    g=f-N0; d=g/30; k=max(j for j in range(len(SH)) if SH[j][0]<=g); a,n,i0,sp,c0,c1,cy,z0=SH[k]; ln=(SH[k+1][0] if k<len(SH)-1 else 240)-a; u=(g-a)/ln
    im=slow(C[n],U[n],i0+(g-a)*sp); e=d%BK; z=z0+.02+(.05 if n=='near7235' else .03)*u+.05*math.exp(-e*9)+(.04*math.exp(-d*8) if d<.5 else 0)
    q=fit(im,c0+(c1-c0)*smooth(u),cy,z)
    if d<.4: q=shake(q,d,0,16)
    im=grade(view(im,q),1.10,.0,1.06,.18); return flash(im,.30*math.exp(-(g-a)/30*14)) if k else im
def frame(t):
    f=round(t*30); im=plane(f) if f<N0 else over(world(f),tex(EDGE[f]),shoe(EDGE[f])) if f in EDGE else world(f)
    return put(im,label(CAP,60,292,emoji='❤️'))
if __name__=='__main__': run(frame,DUR,'r9',sys.argv)
