"""shoeclean.py: second pass on the product cut-outs. Removes the compression specks that cling to the outline, smooths the contour, and refills the outer band with colour from inside the shoe."""
import cv2,numpy as np,glob,os,sys
os.makedirs('cut/shoe0',exist_ok=True)
E=lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
def clean(p):
    q='cut/shoe0/'+os.path.basename(p)
    if not os.path.exists(q): os.rename(p,q)
    a=cv2.imread(q,-1); A=cv2.copyMakeBorder(a,6,6,6,6,cv2.BORDER_CONSTANT); z=2; A=cv2.resize(A,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC); c=A[...,:3].astype(np.float32); m=(A[...,3]>128).astype(np.uint8)
    # the shop's own cut-out left white teeth along the edge: light, colourless pixels in the outer band whose neighbours further in are darker or coloured
    def ref(d,t):
        inn=(d>=t).astype(np.uint8); dd,lab=cv2.distanceTransformWithLabels(1-inn,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(inn>0); lut=np.zeros((lab.max()+1,2),int); lut[lab[ys,xs]]=np.c_[ys,xs]; return cv2.GaussianBlur(c,(0,0),1.5)[lut[lab][...,0],lut[lab][...,1]],dd
    for t,band in ((9,11),(7,8)):
        d=cv2.distanceTransform(m,cv2.DIST_L2,5); r,dd=ref(d,t); g=c.mean(2); sat=c.max(2)-c.min(2); rs=r.max(2)-r.min(2); halo=(d<band)&(d>0)&(g>150)&((g-r.mean(2)>20)|(rs-sat>34))&(sat<np.maximum(46,rs*.62))&(dd<16); m[halo]=0; m=cv2.morphologyEx(m,cv2.MORPH_OPEN,E(5)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,E(5))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,E(3)); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,E(7)); n,l,st,_=cv2.connectedComponentsWithStats(m); 
    for i in range(1,n):
        if st[i,4]<500: m[l==i]=0
    s=cv2.GaussianBlur(m.astype(np.float32),(0,0),2.4); al=np.clip((s-.50)/.34,0,1); al=al*al*(3-2*al); d=cv2.distanceTransform((s>.5).astype(np.uint8),cv2.DIST_L2,5); inn=(d>=6).astype(np.uint8)
    _,lab=cv2.distanceTransformWithLabels(1-inn,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(inn>0); lut=np.zeros((lab.max()+1,2),int); lut[lab[ys,xs]]=np.c_[ys,xs]; dd=cv2.distanceTransform(1-inn,cv2.DIST_L2,5); src=c[lut[lab][...,0],lut[lab][...,1]]; src=cv2.GaussianBlur(src,(0,0),1.2); k=np.clip((6-d)/4.,0,1)*(dd<9); c=c*(1-k[...,None])+src*k[...,None]
    o=np.dstack([c,al*255]); o=cv2.resize(o,None,fx=1/z,fy=1/z,interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8); ys,xs=np.where(o[...,3]>8); o=o[ys.min():ys.max()+1,xs.min():xs.max()+1]; cv2.imwrite(p,o); return o
if __name__=='__main__':
    fs=sorted(set('cut/shoe/'+os.path.basename(x) for x in glob.glob('cut/shoe0/*.png')+glob.glob('cut/shoe/*.png'))); 
    for p in fs: clean(p)
    print(len(fs),'cleaned')
