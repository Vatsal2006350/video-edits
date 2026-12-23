"""track.py <plate> <ref_frame> <f0> <f1> <x0,y0,x1,y1> <out> [step] [model] : homography ref->frame for each plate frame (SIFT + RANSAC in a box, smoothed)."""
import cv2,numpy as np,sys
from pathlib import Path
D=Path(__file__).resolve().parent
name,ref,f0,f1,box,out=sys.argv[1:7]; ref,f0,f1=int(ref),int(f0),int(f1); step=int(sys.argv[7]) if len(sys.argv)>7 else 1; model=sys.argv[8] if len(sys.argv)>8 else 'h'
c=cv2.VideoCapture(str(D/'plates'/f'{name}.mp4')); c.set(1,f0); G={}
for i in range(f0,f1+1):
    ok,f=c.read()
    if not ok: f1=i-1; break
    if (i-f0)%step==0 or i==ref: G[i]=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
h,w=G[ref].shape; S=1080/w; x0,y0,x1,y1=[float(v) for v in box.split(',')]
small=lambda g:cv2.resize(g,None,fx=S,fy=S,interpolation=cv2.INTER_AREA)
sf=cv2.SIFT_create(4000,contrastThreshold=.015); m=np.zeros(small(G[ref]).shape,np.uint8); m[int(y0):int(y1),int(x0):int(x1)]=255
k0,d0=sf.detectAndCompute(small(G[ref]),m); P0=np.float32([k.pt for k in k0]); bf=cv2.BFMatcher(); idx=sorted(G); C=np.float32([[x0,y0],[x1,y0],[x1,y1],[x0,y1]]).reshape(-1,1,2); R={}; inl=[]
for i in idx:
    k,d=sf.detectAndCompute(small(G[i]),None); M=bf.knnMatch(d0,d,2); g=[a for a,b in M if a.distance<.75*b.distance]
    a=P0[[q.queryIdx for q in g]]; b=np.float32([k[q.trainIdx].pt for q in g])
    if len(g)<8: inl.append((i,0)); continue
    if model=='a': A,ms=cv2.estimateAffinePartial2D(a,b,ransacReprojThreshold=2.5); H=np.vstack([A,[0,0,1]]) if A is not None else None
    else: H,ms=cv2.findHomography(a,b,cv2.RANSAC,3)
    n=int(ms.sum()) if ms is not None else 0; inl.append((i,n))
    if n>=8 and H is not None: R[i]=cv2.perspectiveTransform(C,H).reshape(-1,2)
ks=sorted(R); Q=np.stack([R[k] for k in ks]); al=np.arange(f0,f1+1); O=np.stack([np.interp(al,ks,Q[:,a,b]) for a in range(4) for b in (0,1)],1)
K=np.exp(-np.arange(-4,5)**2/(2*1.6**2)); K/=K.sum(); P=np.pad(O,((4,4),(0,0)),'edge'); O=np.stack([np.convolve(P[:,j],K,'valid') for j in range(8)],1).reshape(-1,4,2)/S
np.savez(D/'work'/out,f0=f0,ref=ref,box=C.reshape(-1,2)/S,q=O); print(out,len(ks),'of',len(idx),'min inliers',min(n for _,n in inl),inl[::max(1,len(inl)//8)])
