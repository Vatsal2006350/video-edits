"""facetrk2.py <tmp> plate ..: face boxes every 5 frames for new plates, added to work/faces.json (L = left person, R = right person)"""
import cv2,json,subprocess,sys,glob,numpy as np
T=sys.argv[1]; J=json.load(open('work/faces.json'))
for n in sys.argv[2:]:
    c=cv2.VideoCapture(f'clean/{n}_key.mp4'); N=int(c.get(7)); i=0
    while True:
        ok,f=c.read()
        if not ok: break
        if i%5==0: cv2.imwrite(f'{T}/{n}_{i:04d}.jpg',cv2.resize(f,(1080,1920),interpolation=cv2.INTER_AREA))
        i+=1
    o=subprocess.run(['cut/faces']+sorted(glob.glob(f'{T}/{n}_*.jpg')),capture_output=True,text=True).stdout; P=[(int(json.loads(l)['f'][:-4].split('_')[1]),b) for l in o.splitlines() for b in json.loads(l)['b'] if b[2]>.035]
    xs=np.array([b[0] for _,b in P]); mid=(np.percentile(xs,15)+np.percentile(xs,85))/2; J[n]={}
    for s,sel in (('L',xs<mid),('R',xs>=mid)):
        q=[P[k] for k in range(len(P)) if sel[k]]; big=np.median([b[2] for _,b in q]); q=[(i,b) for i,b in q if b[2]>big*.7]; J[n][s]=[[i,round(b[0]*2160,1),round(b[1]*3840,1),round(b[2]*2160,1)] for i,b in q]
    print(n,N,{s:(len(v),v[0],v[-1]) for s,v in J[n].items()})
json.dump(J,open('work/faces.json','w'))
