"""ppl2.py: the pair from plate A, cropped at full 4K, one RGBA per reel frame of the new opening (file = frame+1) + the still for the end. Hair-level mattes (m4), edges re-coloured from inside, thin sun rim on their left."""
import sys,os,json,cv2; sys.path.insert(0,'.'); from look import *; from tl2 import P2
X0,Y0,X1,Y1=430,1480,1950,3560; key=Clip('clean/A_key4.mp4',keep=2); M=Matte('clean/A_m4.mp4',keep=2); sel=['O1','O4']      # O2 is one tiny word: jumping to it showed as a hitch in the wide shot, so O1's picture simply runs on
def ct(f):
    t=f/30.; k=[k for k in sel if t>=P2[k]['s']-.06 or k=='O1'][-1]; return P2[k]['a']+max(0,t-P2[k]['s'])
def card(i,out,rim=1.,small=False):
    k=skin(key[i][Y0:Y1,X0:X1].astype(np.float32)).clip(0,255); a=M[i][Y0:Y1,X0:X1].astype(np.float32)/255; a=ss(cv2.GaussianBlur(a,(0,0),.8),.10,.95)
    n,l,st,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8)); ok=np.isin(l,[q for q in range(1,n) if st[q,4]>30000]); a=a*cv2.dilate(ok.astype(np.uint8),np.ones((7,7)))
    core=cv2.erode((a>.97).astype(np.uint8),np.ones((5,5))).astype(np.float32); s=k*core[...,None]; o=k*core[...,None]; done=core>0
    for r in (5,9,17,33): bs=cv2.blur(s,(r,r)); bw=cv2.blur(core,(r,r)); m=(~done)&(bw>1e-3); o[m]=(bs/np.maximum(bw,1e-4)[...,None])[m]; done|=m
    e=cv2.GaussianBlur(core,(0,0),1.2)[...,None]; o=o*(1-e)+k*e
    if rim>0: sh=cv2.warpAffine(cv2.GaussianBlur(a,(0,0),13),np.float32([[1,0,20],[0,1,9]]),(a.shape[1],a.shape[0])); r=cl(a-sh)*ss(a,.3,.98); o=255-(255-o)*(1-rim*.15*r[...,None]*np.array([.55,.78,1.],np.float32))     # a wide soft wrap of light: a thin bright rim reads as an outline
    im=np.dstack([o,a*255]).clip(0,255).astype(np.uint8)
    if small: im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    cv2.imwrite(out,im,[cv2.IMWRITE_PNG_COMPRESSION,1])
if __name__=='__main__':
    os.makedirs('bl/tex/ppl4',exist_ok=True); os.path.exists('bl/tex/ppl2.json') or json.dump(dict(x0=X0,y0=Y0,x1=X1,y1=Y1),open('bl/tex/ppl2.json','w')); a,b=int(sys.argv[1]),int(sys.argv[2])
    for f in [f for f in range(a,b) if not 62<=f<94]: i=int(ct(f)*30+.5); (len(sys.argv)<4 and os.path.exists(f'bl/tex/ppl4/{f+1:04d}.png')) or card(i,f'bl/tex/ppl4/{f+1:04d}.png',small=f>120)
    print('done',a,b,ct(a),ct(b-1))
