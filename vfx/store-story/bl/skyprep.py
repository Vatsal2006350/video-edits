"""skyprep.py: from the Poly Haven skies: lighting maps with the sun disc taken out (a lamp replaces it) and the horizon colour per direction (for the haze)"""
import cv2,numpy as np,glob,os
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N=dict(day='syferfontein_18d_clear',aft='qwantani_late_afternoon',set='qwantani_sunset',dusk1='qwantani_dusk_1',dusk2='qwantani_dusk_2')
for k,n in N.items():
    im=cv2.imread(glob.glob(f'{H}/bl/ext/hdri_{n}/*.hdr')[0],cv2.IMREAD_UNCHANGED).astype(np.float32); h,w=im.shape[:2]; l=im.max(2,keepdims=True); cap=dict(day=3.,aft=3.,set=9.,dusk1=9.,dusk2=9.)[k]; im=im*np.minimum(1,cap/np.maximum(l,1e-6))
    cv2.imwrite(f'{H}/bl/tex/sky_{k}.hdr',cv2.resize(im,(2048,1024),interpolation=cv2.INTER_AREA))
    a=int(h*(90-7.)/180); b=int(h*(90-.6)/180); st=im[a:b].mean(0,keepdims=True); st=np.concatenate([st]*3,1); st=cv2.blur(st,(w//24,1)); st=cv2.blur(st,(w//24,1))[:,w:2*w]; cv2.imwrite(f'{H}/bl/tex/hz_{k}.hdr',np.repeat(cv2.resize(st,(512,1),interpolation=cv2.INTER_AREA),8,0)); print(k,st.mean((0,1))[::-1].round(3),'zenith',im[int(h*.1):int(h*.2)].mean((0,1))[::-1].round(3))
