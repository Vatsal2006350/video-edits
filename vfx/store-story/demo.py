"""demo.py: checks the compositor without any footage. A drawn room and a drawn person go through the same calls the film uses.
./py.sh demo.py  ->  out/demo.jpg (a title behind the person, a card orbiting them, bloom, grain, caption)"""
import math,cv2,numpy as np
from pathlib import Path
from fx import *; from cap import *; from fin import *; import pops
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
room=np.stack([60+50*yy/H,46+34*yy/H,40+22*yy/H],-1); room+=120*np.exp(-(((xx-540)/420)**2+((yy-520)/300)**2))[...,None]*np.float32([.55,.8,1.])
m=np.zeros((H,W),np.uint8); cv2.ellipse(m,(540,860),(150,195),0,0,360,255,-1,cv2.LINE_AA); cv2.ellipse(m,(540,1620),(390,560),0,180,360,255,-1,cv2.LINE_AA); m[1620:,150:931]=255
occ=cv2.GaussianBlur(m,(0,0),1.5).astype(np.float32)/255                      # 1 where the person is
person=np.stack([70-20*yy/H,62-14*yy/H,58-8*yy/H],-1)+70*np.exp(-(((xx-430)/200)**2+((yy-820)/300)**2))[...,None]
card=np.zeros((300,460,4),np.uint8); cv2.rectangle(card,(14,14),(446,286),(60,120,255,255),-1,cv2.LINE_AA); cv2.circle(card,(230,150),86,(255,255,255,255),-1,cv2.LINE_AA); card=pops.Spr(card)
orbit=lambda t: (540+430*math.cos(2*math.pi*t),900-150*math.sin(2*math.pi*t),300+60*-math.sin(2*math.pi*t),.12,1.,1.)
def frame(t):
    f=puthero(room.copy(),'125',470,540,640); behind=math.sin(2*math.pi*t)>0
    if behind: f=pops.draw(f,card,orbit,t)
    f=over(f,person,occ)
    if not behind: f=pops.draw(f,card,orbit,t)
    f=grain(bloom(f,th=190),int(t*30)); return put(f,*caption('Title *behind* the person,|card *around* them'),540,1380)
if __name__=='__main__':
    Path('out').mkdir(exist_ok=True); F=[frame(t) for t in (0.,.15,.25,.4,.6,.75,.9)]
    cv2.imwrite('out/demo.jpg',np.hstack([cv2.resize(np.clip(f,0,255).astype(np.uint8),(405,720),interpolation=cv2.INTER_AREA) for f in F])); print('out/demo.jpg')
