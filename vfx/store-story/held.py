import cv2,sys,numpy as np
c=cv2.VideoCapture(sys.argv[1])
for i in map(int,sys.argv[2:]):
    c.set(1,i-5); p=None; o=[]
    for k in range(i-5,i+6):
        r,f=c.read()
        if not r: break
        g=cv2.resize(cv2.cvtColor(f,6),(270,480)).astype(float)
        if p is not None: o.append(f'{k}:{abs(g-p).mean():.2f}')
        p=g
    print(i,' '.join(o))
