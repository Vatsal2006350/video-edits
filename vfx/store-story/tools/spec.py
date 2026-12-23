"""spec.py out.jpg clip a b [clip a b ..] : spectrogram strips with a 0.1 s ruler, to place speech cuts by eye."""
import numpy as np,wave,cv2,sys
R=[]
A=sys.argv[2:]
for k in range(0,len(A),3):
    c,a,b=A[k],float(A[k+1]),float(A[k+2]); w=wave.open(f'work/v/{c}.wav'); sr=w.getframerate(); ch=w.getnchannels(); w.setpos(int(a*sr)); x=np.frombuffer(w.readframes(int((b-a)*sr)),np.int16).reshape(-1,ch).mean(1)/32768; PX=1900; n=1024; pos=np.linspace(0,len(x)-n-1,PX).astype(int); S=np.array([np.abs(np.fft.rfft(x[p:p+n]*np.hanning(n)))[:210] for p in pos]).T; S=20*np.log10(S+1e-4); S=np.clip((S-S.max()+62)/62,0,1); im=cv2.resize((S[::-1]*255).astype(np.uint8),(PX,300),interpolation=cv2.INTER_LINEAR); im=cv2.applyColorMap(im,cv2.COLORMAP_INFERNO)
    e=np.array([np.sqrt((x[p:p+n]**2).mean()) for p in pos]); e=20*np.log10(e/np.percentile(e,97)+1e-5); g=np.zeros((90,PX,3),np.uint8)
    for i in range(PX-1): cv2.line(g,(i,int(np.clip(-e[i]/55,0,1)*88)),(i+1,int(np.clip(-e[i+1]/55,0,1)*88)),(120,255,120),1)
    r=np.zeros((34,PX,3),np.uint8)
    t=np.ceil(a*10)/10
    while t<b:
        X=int((t-a)/(b-a)*PX); big=abs(t*2-round(t*2))<.01; cv2.line(r,(X,0),(X,14 if big else 6),(255,255,255),1); cv2.line(im,(X,0),(X,300),(90,90,90),1); 
        cv2.putText(r,f'{t:.1f}',(X+2,28),0,.42,(255,255,255),1) if (b-a)<4 or big else None
        t=round(t+.1,3)
    cv2.putText(im,c,(6,20),0,.6,(255,255,255),2); R+= [im,g,r]
cv2.imwrite(sys.argv[1],np.vstack(R),[1,90])
