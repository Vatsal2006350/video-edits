"""cvstrip.py video out.jpg t0 t1 step cols [w]: frame strip without ffmpeg (does not take a queue slot)"""
import cv2,sys,numpy as np
v,o,t0,t1,st,cols=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]); w=int(sys.argv[7]) if len(sys.argv)>7 else 160
c=cv2.VideoCapture(v); a,b=round(t0*30),round(t1*30); c.set(1,a); T=[]
for i in range(a,b):
    ok,f=c.read()
    if not ok: break
    if (i-a)%st==0: f=cv2.resize(f,(w,w*16//9),interpolation=cv2.INTER_AREA); cv2.putText(f,f'{i/30:.2f}',(3,14),0,.42,(0,255,255),1); T.append(f)
T+=[np.zeros_like(T[0])]*(-len(T)%cols); cv2.imwrite(o,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]))
