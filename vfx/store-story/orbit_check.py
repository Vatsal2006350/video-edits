"""orbit_check.py: proves the sneaker never touches his face and that it only changes between front/behind, or changes photo, while nothing of it touches his outline. prints per frame: overlap with his matte (px), overlap with the face box"""
import numpy as np,cv2,sys
import film2 as M
from tl2 import P2
bad=0; Y_,X_=np.mgrid[0:1920,0:1080]; A_,B_=int(sys.argv[1]),int(sys.argv[2])
def matte(f):
    j=f-1935; t=f/30.; k='A2' if t<P2['A3']['s']-.03 else 'A3' if t<P2['A4']['s']-.02 else 'A4'; i=(M.src(k,t)-M.PL2['W'][1])*30+.5; g=j-M.STJ['g0']; c={'A2':1.36,'A3':1.46,'A4':1.40}[k]; x=(t-P2[k]['s']); c*=1+.018*x; imp=sum(np.exp(-(g-h)/2.4) for h in M.STJ['hit'] if g>=h); q=M.track('W','R',i); dy=9*imp*np.cos(g*2.2); return np.asarray(M.shot('W',i,tuple(q),c,560,610+dy,.52,1.0)[1]).squeeze(),g
prev=None
for f in range(A_,B_):
    a,g=matte(f); z=np.zeros((1920,1080,3),np.float32)+0.; nm='redwhite_1' if g<M.ORB_MID else 'redwhite_2'
    def fn(tm): x,y,s,r=M.orb(tm*30.); return x,y,s,r,1.,1.
    al=M.draw(z.copy()+1000.,nm,fn,g/30.,maxn=30,blur=max(0.,(M.orb(g)[2]-520)/170.)); cov=1-np.clip((al.min(2)-255)/745.,0,1) if False else (np.abs(al-1000).max(2)>8)
    hid=M.ORB_IN<=g<M.ORB_OUT; ov=int((cov&(a>.04)).sum()); vis=int((cov&(a<.5)).sum()); face=((X_-598)/142.)**2+((Y_-562)/188.)**2<1; fc=int((cov&face&(a>.3)).sum()) if not hid else 0
    st=('behind' if hid else 'front'); fl=''
    if prev and prev[0]!=st: fl+=f' SWITCH overlap now {ov} before {prev[1]}'; bad+=(ov>0)+(prev[1]>0)
    if prev and prev[2]!=nm: fl+=f' PHOTO visible px now {vis} before {prev[3]}'; bad+=(vis>300)+(prev[3]>300)
    if fc: fl+=f' FACE {fc}'; bad+=1
    print(f,g,st,nm[-1],'on him',ov,'seen',vis,fl) if fl or f in (A_,B_-1) else None; prev=(st,ov,nm,vis)
print('BAD' if bad else 'CLEAN',bad)
