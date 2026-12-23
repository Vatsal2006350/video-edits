"""djmix.py: worked example of a DJ switch from song A (148.3 bpm) to song B (89.8 bpm). -> work/djmix.wav, drop at DROP seconds.
Bring your own two songs: music/song_a.wav, music/song_b.mp3, and their demucs stems as work/stems/a_vocals.wav, b_vocals.wav, b_drums.wav, b_bass.wav, b_other.wav.
Every time below (F0, KD, CUE, C0 ..) was measured on one pair of songs: measure yours and replace them.
 0 .. -4 beats  A untouched
 -4 beats       high-pass sweep up on A, its chant looped 1/2, 1/4, 1/8, and a reverse swell cut from B's own drop
 last moment    A echoes out, B's vocal cue alone
 drop           B's title word on the downbeat, full record, 2 bars
 bar 3          B instrumental with A's chant on top, stretched to B's tempo and pitched to B's key, so the reel loops"""
import numpy as np, soundfile as sf, subprocess, os
from pathlib import Path
D=Path(__file__).resolve().parent; W=D/'work'; ST=W/'stems'; SR=44100; M=D/'music'
def dec(p,o):
    if not o.exists(): subprocess.run(['afconvert','-f','WAVE','-d',f'LEI16@{SR}',str(p),str(o)],check=True)
    y,sr=sf.read(o,always_2d=True); assert sr==SR; return y[:,:2]
songa=dec(M/'song_a.wav',ST/'song_a.wav'); songb=dec(M/'song_b.mp3',ST/'song_b.wav')
stem=lambda n: sf.read(ST/f'{n}.wav',always_2d=True)[0]
fv=stem('a_vocals'); kv=stem('b_vocals'); kd,kb,ko=stem('b_drums'),stem('b_bass'),stem('b_other')
# exact kick transients
def kick(y,a,b):
    z=np.abs(y[int(a*SR):int(b*SR)]).mean(1); h=44; e=z[:len(z)//h*h].reshape(-1,h).max(1); return a+np.argmax(e>.35*e.max())*h/SR
F0,FB=44.537,60/148.3; FD=kick(songa,49.36,49.42) if False else 49.370
KD=kick(kd,27.30,27.50); K0=kick(kd,11.2,11.6); BAR=(KD-K0)/6; DROP=FD-F0; DUR=DROP+3*BAR
s=lambda t:int(round(t*SR)); N=s(DUR); mix=np.zeros((N,2)); dn=s(DROP)
cut=lambda y,a,b: y[s(a):s(b)].copy()
def fade(y,i=.004,o=.004):
    a,b=s(i),s(o); y=y.copy()
    if a: y[:a]*=np.linspace(0,1,a)[:,None]
    if b: y[-b:]*=np.linspace(1,0,b)[:,None]
    return y
def add(y,t,g=1.):
    i=s(t); j=min(N,i+len(y)); 
    if i<0: y=y[-i:]; i=0
    mix[i:j]+=y[:j-i]*g
def hpf(y,fc): # 2-pole sweepable high-pass (state variable), fc = array per sample
    o=np.zeros_like(y); g=np.tan(np.pi*np.clip(fc,20,9000)/SR); k=1.2
    for c in range(2):
        a=b=0.; x=y[:,c]; r=o[:,c]
        for n in range(len(x)):
            G=g[n]; h=(x[n]-(k+G)*a-b)/(1+k*G+G*G); bp=G*h+a; a=G*h+bp; lp=G*bp+b; b=G*bp+lp; r[n]=h
    return o
def stretch(y,ratio,semi):
    sf.write(W/'_a.wav',y,SR); subprocess.run(['rubberband','-3','-q','-F','-t',str(ratio),'-p',str(semi),str(W/'_a.wav'),str(W/'_b.wav')],check=True)
    r=sf.read(W/'_b.wav',always_2d=True)[0]; [os.remove(W/x) for x in('_a.wav','_b.wav')]; return r
CUE=kick(kv,26.80,27.0)-.012; CUEL=KD-CUE; tr=DROP-4*FB; tc=DROP-CUEL    # roll start, vocal cue start
# 1. A, clean, then sweeping
tv=2.97; add(fade(cut(songa,F0,F0+tv),.03,0),0); nov=songa[s(10):s(10)+len(fv)]-fv   # the verse vocal stops here, the roll takes over
q=cut(nov,F0-10+tv,F0-10+tr); add(q,tv)
sw=cut(nov,F0-10+tr,F0-10+tc); u=np.linspace(0,1,len(sw)); add(fade(hpf(sw,40*(1600/40)**(u**1.3))*(1-.45*u)[:,None],0,.03),tr)
# 2. loop roll of his 'A'
sy=kick(fv,27.42-10,27.62-10)-.006; t=tr; steps=[.5,.5]+[.25]*4+[.125]*40; k=0
while t<tc-.02:
    d=min(steps[k]*FB,tc-t); g=1.0+.45*(t-tr)/(tc-tr); add(fade(cut(fv,sy,sy+d*.94),.002,.008),t,g); t+=steps[k]*FB; k+=1
# echo tail of the last A under the cue
e=fade(cut(fv,sy,sy+FB*.5),.002,.05)
for q in range(1,4): add(hpf(e,np.full(len(e),500.)),tc+(q-1)*FB*.5,.55*.5**(q-1)) if tc+(q-1)*FB*.5+len(e)/SR<DROP-.03 else None
# 3. reverse swell from B's drop
rv=hpf(cut(kd+ko*2,K0,K0+1.35)[::-1],np.full(s(K0+1.35)-s(K0),350.)); u=np.linspace(0,1,len(rv)); add(fade(rv*(u**2)[:,None],0,.03),DROP-.035-len(rv)/SR,.55)
# 4. the cue, then the record
add(fade(cut(kv,CUE,KD),.006,.004),tc,1.35)
G=.92; body=cut(songb,KD,KD+2*BAR); add(fade(body,0,.004),DROP,G)
inst=cut(kd+kb+ko,KD+2*BAR,KD+3*BAR); add(fade(inst,.004,.004),DROP+2*BAR,G)
C0=23.47+8*FB-10; ch=stretch(cut(fv,C0-.06,C0+8*FB),BAR/(8*FB),-2); lead=.06*BAR/(8*FB); add(fade(ch,.01,.02),DROP+2*BAR-lead,1.25)
pk=np.abs(mix).max(); lim=np.tanh(mix/1.05)*1.05 if pk>1 else mix; lim*=.94/np.abs(lim).max(); sf.write(W/'djmix.wav',lim,SR)
print(f'A drop {FD:.3f}  B bar1 kick {KD:.4f} drop {K0:.4f} bpm {240/BAR:.2f}  cue {CUE:.3f} ({CUEL:.3f}s)  DROP {DROP:.4f} BAR {BAR:.4f} DUR {DUR:.3f} peak {pk:.2f}')
