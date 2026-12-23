"""demo.py: a dive through a tilted card into a second world, with drawn pictures instead of footage.
uv run --with opencv-python-headless --with numpy --with pillow python demo.py  ->  work/demo_stills.jpg (add --video for work/demo_v.mp4)"""
import sys; from eng import *
def world(c0,c1,n):
    g=np.linspace(0,1,H,dtype=np.float32)[:,None,None]; im=np.repeat(np.float32(c0)*(1-g)+np.float32(c1)*g,W,1).astype(np.uint8)
    for k in range(n): cv2.circle(im,(int(W*(k+.5)/n),int(H*(.35+.3*(k%2)))),70,(255,255,255),6,cv2.LINE_AA)
    return im
desk,beach=world((40,46,60),(16,18,26),0),world((230,170,70),(90,170,240),5)
CARD=A((330,640),(790,700),(730,1330),(280,1250))                       # the flat object, as marked on the real frame: tl, tr, br, bl
def frame(t):
    p=eio((t-.5)/.9,2.2); Q=dive(CARD,SCR,p) if p>0 else CARD               # its corners fly to the corners of the screen
    base=warp(desk,hom(CARD,Q)); inside=warp(beach,hom(SCR,Q)); return over(base,inside,poly(SCR,hom(SCR,Q)))
if __name__=='__main__': run(lambda t: mb(frame,t,.5<t<1.4),2.,'demo',[] if '--video' in sys.argv else ['--stills','0,.5,.8,.95,1.05,1.2,1.5'])
