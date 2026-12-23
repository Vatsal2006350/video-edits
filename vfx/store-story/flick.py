"""flick.py <folder>...: finds 3D frames that rendered wrong: blocks that jump away from both neighbours in time and come back (up to 6 frames long)."""
import sys,cv2,glob,numpy as np; from multiprocessing import Pool
def g(p):
    a=cv2.imread(p,-1)
    if a is None: return None
    b=a[...,:3].astype(np.float32)*(a[...,3:].astype(np.float32)/255 if a.shape[2]==4 else 1); return cv2.resize(b,(27,48),interpolation=cv2.INTER_AREA)
if __name__=='__main__':
    for d in sys.argv[1:]:
        L=sorted(p for p in glob.glob(f'work/r/{d}/*.png') if p[-8:-4].isdigit())
        with Pool(4) as P: X=P.map(g,L,8)
        bad=[L[i][-8:-4] for i,x in enumerate(X) if x is None]; X=np.array([x for x in X if x is not None]); n=len(X); hit={}
        for w in range(1,7):
            for i in range(1,n-w):
                a,b=X[i-1],X[i+w]; still=np.abs(a-b).max(2)<9; seg=X[i:i+w]; dv=np.abs(seg-(a+b)/2).max(3).min(0); q=(dv>45)&still
                if q.sum()>=5: hit[(i,i+w-1)]=int(q.sum())
        print(d,n,'unreadable',bad,'glitches',hit)
