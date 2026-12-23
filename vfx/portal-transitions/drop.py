import subprocess,numpy as np,sys # drop.py file t : loudness step (all / bass) at the payoff in the exported file
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32); t=float(sys.argv[2]); h=480
n=len(x)//h; X=np.abs(np.fft.rfft(x[:n*h].reshape(n,h)*np.hanning(h),2048,axis=1))[:,:6].sum(1); d=20*np.log10(X+1e-3); a=round(t*100); b=d[a-40:a-3].mean()
on=[i for i in range(a-15,a+25) if d[i]>b+12]; print('payoff',t,'bass',d[a-40:a-3].mean().round(1),'->',d[a+2:a+25].mean().round(1),'onset',on[0]/100 if on else None)
