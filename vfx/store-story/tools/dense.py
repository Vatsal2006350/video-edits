"""dense.py in.mp4 outprefix step [a b] : every <step>-th frame, 9x4 per sheet, 270x480 tiles with frame numbers. sequential decode."""
import cv2,sys,numpy as np
c=cv2.VideoCapture(sys.argv[1]); st=int(sys.argv[3]); a=int(sys.argv[4]) if len(sys.argv)>4 else 0; b=int(sys.argv[5]) if len(sys.argv)>5 else int(c.get(7)); i=0; T=[]; n=0
if a: c.set(1,a); i=a
def flush():
    global T,n
    if not T: return
    while len(T)%9: T.append(np.zeros((480,270,3),np.uint8))
    cv2.imwrite(f'{sys.argv[2]}_{n}.jpg',np.vstack([np.hstack(T[k:k+9]) for k in range(0,len(T),9)]),[1,88]); n+=1; T=[]
while i<b:
    ok=c.grab()
    if not ok: break
    if (i-a)%st==0:
        f=cv2.resize(c.retrieve()[1],(270,480),interpolation=cv2.INTER_AREA); cv2.putText(f,f'{i} {i/30:.1f}',(4,16),0,.5,(0,0,0),3); cv2.putText(f,f'{i} {i/30:.1f}',(4,16),0,.5,(0,255,255),1); T.append(f)
        if len(T)==36: flush()
    i+=1
flush(); print(n,'sheets')
