"""ktrack.py: follows three things in plate K so effects can sit on them: the store's LED screen, the red mule on the table, the shelves behind them. Writes work/ktrack.json (3x3 per frame, 4K pixels, relative to the reference frame)."""
import cv2,json,numpy as np,sys
from look import *
SC=.5
def regmask(poly,M,shape,sub=None):
    m=np.zeros(shape,np.uint8); p=cv2.perspectiveTransform(np.float32(poly)[None]*1.,np.float32(M))[0]*SC; cv2.fillPoly(m,[p.astype(np.int32)],255); return m
def run(c,mk,poly,ref,a,b,kind,people=True):
    out={ref:np.eye(3)}
    for d,end in ((1,b),(-1,a)):
        M=np.eye(3); prev=cv2.cvtColor(cv2.resize(c[ref],None,fx=SC,fy=SC,interpolation=cv2.INTER_AREA),6); i=ref
        while i!=end:
            i+=d; g=cv2.cvtColor(cv2.resize(c[i],None,fx=SC,fy=SC,interpolation=cv2.INTER_AREA),6); m=regmask(poly,M,prev.shape)
            if people: q=cv2.resize(mk[i-d],(prev.shape[1],prev.shape[0])); m[cv2.dilate(q,np.ones((25,25),np.uint8))>20]=0
            p=cv2.goodFeaturesToTrack(prev,500,.006,7,mask=m); ok=False
            if p is not None and len(p)>=8:
                n,st,_=cv2.calcOpticalFlowPyrLK(prev,g,p,None,winSize=(31,31),maxLevel=5); r,sb,_=cv2.calcOpticalFlowPyrLK(g,prev,n,None,winSize=(31,31),maxLevel=5); k=(st[:,0]>0)&(sb[:,0]>0)&(np.abs(r-p).max((1,2))<1.); P,N=p[k,0]/SC,n[k,0]/SC
                if len(P)>=8:
                    if kind=='H' and len(P)>=30: T,inl=cv2.findHomography(P,N,cv2.RANSAC,2.5)
                    else: T,inl=cv2.estimateAffinePartial2D(P,N,ransacReprojThreshold=2.5); T=None if T is None else np.vstack([T,[0,0,1]])
                    if T is not None: M=T@M; M/=M[2,2]; ok=True
            if not ok: print('lost',i,0 if p is None else len(p))
            out[i]=M.copy(); prev=g
    return out
if __name__=='__main__':
    c=Clip('clean/K_bg.mp4',keep=2); P=Plate('K'); mk=P.m; w=sys.argv[1]; J=dict(
      screen=([(266,1225),(968,1230),(930,2660),(262,2585)],190,148,262,'H',False),
      mule=([(700,2750),(1880,2790),(1880,3830),(700,3830)],205,150,264,'H',False),
      wall=([(1130,900),(2150,900),(2150,2620),(1130,2620)],190,148,264,'S',True),
      shelf=([(0,0),(2160,0),(2160,3300),(0,3300)],420,262,min(P.len-1,480),'S',True))[w]
    poly,ref,a,b,kind,pe=J; o=run(c,mk,poly,ref,a,b,kind,pe); json.dump({str(k):v.tolist() for k,v in o.items()},open(f'work/ktrack_{w}.json','w')); print(w,len(o),'ref',ref)
