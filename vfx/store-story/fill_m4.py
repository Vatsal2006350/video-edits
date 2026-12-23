"""fill_m4.py: a few film frames at the start or end of a shot lay just outside the range matte4.py cut out (USED), so they fell back to the old mask and the outline changed for a moment.
Cuts out only those plate frames and keeps them as clean/x4/<plate>_<frame>_k.png (key) and _m.png (mask); look.Plate reads them before the videos. Overlap frames on both sides prove they line up."""
import sys,os,cv2,numpy as np,time
import matte4 as M
M.FC['C']=dict(L=M.FC['C']['L'],R=[[f,x-13,y,88] for f,x,y in ((0,1294,1954),(12,1296,1957),(24,1294,1963),(36,1297,1966),(50,1296,1961),(100,1296,1947),(190,1290,1936))])          # the lead is missing in faces.json for this shot
JOBS=[('B',109,119,111,117),('C',6,15,7,13),('C',47,55,50,53),('D',208,218,210,216),('E',9,18,10,16),('E',83,90,85,88),('I',180,187,182,185),('Q',11,26,12,24),('Q',123,132,125,131)]                 # plate, first, last+1, keep from, keep to
class W:
    def __init__(s,n,a0): s.n,s.i,s.q,s.f=n,a0,0,{}; s.stdin=s
    def write(s,b):
        z=np.frombuffer(b,np.uint8).reshape(M.SH,M.SW,3)
        if s.q==0: s.f[s.i]=[z.copy(),None]; s.q=1
        else: s.f[s.i][1]=z[...,0].copy(); s.q=0; s.i+=1
    def close(s): pass
    def wait(s): return 0
for n,a0,a1,lo,hi in JOBS:
    if len(sys.argv)>1 and n not in sys.argv[1:]: continue
    t=time.time(); w=W(n,a0); M.writer2=lambda out: ([open(f'{out}_{x}.tmp.mp4','w').close() for x in ('m4','key4')],w)[1]; M.run(n,a0,a1,'fill')
    v,k=cv2.VideoCapture(f'clean/{n}_m4.mp4'),cv2.VideoCapture(f'clean/{n}_key4.mp4'); u=M.USED[n]; d=[]
    for i in range(a0+1,a1-1):                                            # frames both have: they must be the same picture
        if u[0]+1<=i<=u[1]-1:
            v.set(1,i); k.set(1,i); a,b=v.read()[1][...,0].astype(int),k.read()[1].astype(int); d.append((i,round(float(np.abs(a-w.f[i][1]).mean()),3),round(float(np.abs(b-w.f[i][0]).mean()),2)))
    for i in range(lo,hi+1): cv2.imwrite(f'clean/x4/{n}_{i:04d}_k.png',w.f[i][0],[cv2.IMWRITE_PNG_COMPRESSION,1]); cv2.imwrite(f'clean/x4/{n}_{i:04d}_m.png',w.f[i][1],[cv2.IMWRITE_PNG_COMPRESSION,1])
    print(n,lo,hi,'kept | overlap (frame, mask diff, key diff)',d,round(time.time()-t),'s',flush=True)
print('FILL DONE')
