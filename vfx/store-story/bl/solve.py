"""Camera solve: where was the phone for a plate, relative to the storefront plane (10 m x 6.1 m)? -> bl/cam_<n>.json"""
import cv2,json,sys,numpy as np
sys.path.insert(0,'.'); from fx import Clip,Matte
im=cv2.imread('bl/tex/7365.png'); k=im.shape[1]/1050
Q=np.float32([(160,281),(935,301),(940,772),(165,779)])*k
def solve(n,i):
    f=Clip(f'clean/{n}_key.mp4')[i]; m=Matte(f'clean/{n}_m.mp4')[i]; m=255-cv2.dilate(cv2.resize(m,(1080,1920)),np.ones((25,25)))
    a=cv2.resize(im,None,fx=.3,fy=.3,interpolation=cv2.INTER_AREA); b=cv2.resize(f,(1080,1920),interpolation=cv2.INTER_AREA)
    s=cv2.SIFT_create(9000); ka,da=s.detectAndCompute(cv2.cvtColor(a,6),None); kb,db=s.detectAndCompute(cv2.cvtColor(b,6),m)
    # facade-plane features only: inside the sign band and the glass edges of the reference
    M=[x for x,y in cv2.BFMatcher().knnMatch(da,db,k=2) if x.distance<.72*y.distance]
    A=np.float32([ka[x.queryIdx].pt for x in M])/.3; B=np.float32([kb[x.trainIdx].pt for x in M])*2
    R=cv2.getPerspectiveTransform(Q,np.float32([(0,0),(10,0),(10,6.1),(0,6.1)])); P=cv2.perspectiveTransform(A[None],R)[0]
    keep=(P[:,1]<1.55)&(P[:,1]>.05)&(P[:,0]>1.5)&(P[:,0]<8.5)
    H,inl=cv2.findHomography(P[keep],B[keep],cv2.RANSAC,8.); inl=inl.ravel().astype(bool); O=P[keep][inl]; I=B[keep][inl]
    print(n,i,'matches',len(M),'facade',keep.sum(),'inliers',inl.sum())
    best=None
    for fx in ([int(sys.argv[2])] if len(sys.argv)>2 else range(2400,3700,50)):
        K=np.array([[fx,0,1080],[0,fx,1920],[0,0,1.]]); X=np.c_[O[:,0]-5,6.1-O[:,1],np.zeros(len(O))].astype(np.float64)
        ok,r,t=cv2.solvePnP(X,I.astype(np.float64),K,None,flags=cv2.SOLVEPNP_ITERATIVE); p,_=cv2.projectPoints(X,r,t,K,None); e=np.sqrt(((p[:,0]-I)**2).sum(1)).mean()
        if best is None or e<best[0]: best=(e,fx,r,t)
    e,fx,r,t=best; R3=cv2.Rodrigues(r)[0]; C=(-R3.T@t).ravel()   # world: x right, y up, z toward viewer is... facade z=0
    d=dict(f=fx,err=float(e),R=R3.tolist(),t=t.ravel().tolist(),C=C.tolist()); json.dump(d,open(f'bl/cam_{n}.json','w')); print('  f',fx,'err px',round(e,2),'cam',C.round(2))
    K=np.array([[fx,0,1080],[0,fx,1920],[0,0,1.]]); c=np.float64([(-5,6.1,0),(5,6.1,0),(5,0,0),(-5,0,0)]); p,_=cv2.projectPoints(c,r,t,K,None); g=f.copy(); cv2.polylines(g,[p.astype(int)],True,(0,255,255),8); print('  corners',p[:,0].round().tolist()); return cv2.resize(g,(540,960),interpolation=cv2.INTER_AREA)
cv2.imwrite('work/solve.jpg',np.hstack([solve('A',i) for i in (int(sys.argv[1]),)]+[solve('C',30)]))
