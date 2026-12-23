"""audio.py: voice cut, music bed (drop on the glass), ducking, event sounds. -> work/voice.wav work/bed.wav work/mix.wav"""
import subprocess,os,wave,json,numpy as np; from pathlib import Path; from tl import *
SR=48000; D=Path.home()/"Downloads"; R=Path(__file__).resolve().parents[2]; N=int(END*SR); tt=np.arange(N)/SR; BK=lambda f:(f+BAKE)/30.
def dec(f,a,d,af=None): r=subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",str(a),"-t",str(d),"-i",str(f),"-vn"]+(["-af",af] if af else [])+["-ac","2","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2).copy()
def save(x,p):
    with wave.open(str(p),"wb") as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(x,-1,1)*32767).astype("<i2").tobytes())
def lvl(x): m=x.mean(1);h=480;e=np.sqrt((m[:len(m)//h*h].reshape(-1,h)**2).mean(1));return e[e>np.percentile(e,60)].mean()
rms=lambda x: float(np.sqrt((x**2).mean()))
def fade(x,i,o): n,m=min(len(x),int(i*SR)),min(len(x),int(o*SR)); x[:n]*=np.linspace(0,1,n)[:,None]; x[-m:]*=np.linspace(1,0,m)[:,None]; return x
# ---- voice. one level per take so a phrase never jumps
voice=np.zeros((N,2),np.float32); SP=[]; V={}; G={}
for k,p in P.items(): V[k]=dec(f"work/v/{p['clip']}.wav",p["a"],p["z"]-p["a"],"highpass=f=90,equalizer=f=300:t=q:w=1:g=-2,equalizer=f=3800:t=q:w=1.2:g=2"); 
grp=lambda k: k.rstrip('abcdef')
for g in {grp(k) for k in V}: G[g]=.135/lvl(np.concatenate([V[k] for k in V if grp(k)==g]))
G['P1']=None
for k,p in P.items():
    x=V[k]*((G[grp(k)]**.35*(.135/lvl(V[k]))**.65) if G[grp(k)] else .135/lvl(V[k])); x=np.tanh(x*1.15)/1.15; x=fade(x,.010,.022); i=int(round(p["s"]*SR)); L=min(len(x),N-i); voice[i:i+L]+=x[:L]; SP.append((p["s"],p["s"]+len(x)/SR))
voice*=np.interp(tt,[52.60,52.70,53.02,53.10],[1,1.75,1.75,1])[:,None]          # he swallows the last word
# ---- music
mu=dec(os.environ.get("MUSIC","raw/music.mp3"),SONG0,END+.2)[:N]; a,b=int((DROP+.2)*SR),int((DROP+8)*SR); bed=np.zeros((N,2),np.float32); bed[:len(mu)]=mu*(.185/rms(mu[a:b]))
g=np.ones(N); Q=10**(-17.5/20); M=[]
for s,e in SP:
    if M and s-M[-1][1]<.5: M[-1][1]=e
    else: M.append([s,e])
for s,e in M: g=np.minimum(g,np.interp(tt,[s-.18,s-.01,e-.01,e+.2],[1,Q,Q,1]))
g*=np.interp(tt,[36.02,36.10,DROP-.012,DROP],[1,.0,.0,1]); g*=np.interp(tt,[END-.35,END],[1,0]); bed*=g[:,None]
# ---- events
bed*=np.interp(tt,[50.3,50.5,53.1,53.3],[1,.8,.8,1])[:,None]
fx=np.zeros((N,2),np.float32); K=R/"sfx"; _d={}; rng=np.random.default_rng(4)
def put(x,t): i=int(t*SR); j=max(0,-i); L=min(len(x)-j,N-max(i,0)); fx[max(i,0):max(i,0)+max(L,0)]+=x[j:j+max(L,0)]
def hit(f,t,db,peak=None,cut=None,pan=0.):
    if f not in _d: _d[f]=dec(K/f,0,8)
    x=_d[f]; x=fade(x[:int(cut*SR)].copy(),.001,min(.3,cut*.6)) if cut else x.copy(); x*=10**(db/20)/np.abs(x).max(); x=x*np.array([1-max(0,pan),1+min(0,pan)],np.float32); pk=int(np.abs(x).mean(1).argmax()) if peak=="peak" else (len(x) if peak=="end" else 0); put(x,t-pk/SR)
def glass(n,dur,db,seed,lo=2200,hi=11000,noise=.5):
    r=np.random.default_rng(seed); L=int((dur+.5)*SR); y=np.zeros((L,2)); 
    for i in range(n):
        t0=0 if i<n*.12 else dur*r.random()**2.2; d=r.uniform(.012,.11); m=int(d*6*SR); t=np.arange(m)/SR; f=r.uniform(lo,hi); s=(np.sin(2*np.pi*f*t)+.6*np.sin(2*np.pi*f*r.uniform(1.3,1.9)*t+1))*np.exp(-t/d)*r.uniform(.2,1)*(1-.7*t0/dur); p=r.uniform(.2,.8); i0=int(t0*SR); s=s[:L-i0]; y[i0:i0+len(s)]+=np.stack([s*(1-p),s*p],1)
    m=int(.09*SR); nz=np.diff(r.normal(size=m+1))*np.exp(-np.arange(m)/SR/.018); y[:m]+=nz[:,None]*noise*np.abs(y).max()*.35; return (y*10**(db/20)/np.abs(y).max()).astype(np.float32)
def breaker(t,db,on=False):                                         # a bank of store lights: relay clack and a low thump, tube ring when it comes on
    m=int(.5*SR); u=np.arange(m)/SR; x=np.sin(2*np.pi*(62+40*np.exp(-u/.02))*u)*np.exp(-u/.10)+.5*np.diff(rng.normal(size=m+1))*np.exp(-u/.004)
    if on: x=x+.12*np.sin(2*np.pi*120*u)*np.exp(-u/.25)*(1+np.sign(np.sin(2*np.pi*17*u)))*.5+.05*np.sin(2*np.pi*4100*u)*np.exp(-u/.12)
    put((x/np.abs(x).max()*10**(db/20))[:,None]*np.ones((1,2),np.float32),t)
W=lambda t,db,f="whoosh_short": hit(f"energy/{f}.wav",t,db,"peak")
W(1.42,-15); W(1.95,-14,"whoosh_long")
CN=json.load(open("bl/count_open.json")); CE=json.load(open("bl/count_end.json"))
for j in range(1,len(CN)):
    for q in range(min(3,CN[j]-CN[j-1])): hit(f"energy/tick{1+(j+q)%3}.wav",BK(j)+q*.011,-34+3*j/len(CN),cut=.05,pan=rng.uniform(-.5,.5))
hit("energy/impact_sub.wav",BK(next(k for k,v in enumerate(CN) if v>=125)),-15)
W(4.02,-17); W(5.46,-15); W(6.70,-17); W(8.86,-12,"whoosh_long"); W(11.66,-14,"whoosh_long"); hit("energy/impact_sub.wav",12.45,-14); W(13.56,-16)
W(15.54,-16); W(14.60,-21); W(23.60,-21); W(33.40,-21); W(54.92,-21)
for q in range(28): hit("energy/tick2.wav",15.55+.95*(1-(1-q/27)**(1/1.6)),-25,cut=.05)
hit("energy/impact_sub.wav",16.50,-16); W(17.28,-18); hit("energy/impact_punch.wav",18.62,-15); W(19.66,-18); W(21.98,-20)
for t in (23.90,24.22,24.54,24.86,25.18,25.50,25.82): breaker(t,-13)
hit("energy/impact_sub.wav",27.18,-19); hit("energy/impact_sub.wav",29.32,-16)
for t,d in ((31.35,-13),(32.59,-14),(34.06,-13),(35.01,-14)): breaker(t,d,True)
put(glass(26,.18,-21,1),35.12); put(glass(34,.22,-19,2),35.54); put(glass(60,.30,-12,3),35.97)
put(glass(420,1.7,-7,4),DROP); hit("cine/boom.wav",DROP,-7,cut=1.6); hit("energy/riser.wav",DROP-.02,-17,"end")
for k in (0,1,2): W((1147+29*k)/30.,-13,"whoosh" if k else "whoosh_long")
for k in range(6): hit("energy/whip.wav",(1234+7.23*k)/30.,-21,cut=.2)
W(1300/30.,-15,"whoosh_long"); W(1322/30.,-16,"whoosh_long"); hit("energy/impact_sub.wav",1331/30.,-9); hit("energy/ding.wav",1331/30.,-22); W(45.16,-13)
W(45.80,-17,"whoosh"); hit("energy/pop.wav",48.42,-15); W(48.50,-15); W(50.05,-16,"whoosh_long"); W(52.08,-24); W(52.88,-25); W(53.84,-17); W(55.94,-17)
HT=json.load(open("bl/house_t.json"))
for q,h in enumerate(HT): t=(1677+h)/30.; hit("energy/pop_lo.wav",t,-20,cut=.15,pan=(-.5 if q%2==0 else .5) if q<8 else 0); hit("energy/impact_punch.wav",t,-23 if q<12 else -15,cut=.25)
W(58.66,-17); W(59.80,-17); W(60.75,-19); W(63.28,-18); hit("energy/impact_punch.wav",63.55,-13); hit("energy/impact_sub.wav",63.55,-15)
W(65.66,-19)
for q in range(8): hit(f"key{1+q%3}.wav",66.42+.075*q,-20,cut=.12)
hit("energy/swipe_up.wav",68.72,-18); W(67.42,-19); W(70.64,-13,"whoosh_long")
off=[j for j in range(1,len(CE)) if CE[j]<CE[j-1]]
for j in off: hit(f"energy/tick{1+j%3}.wav",(2117+j)/30.,-27,cut=.05,pan=rng.uniform(-.4,.4))
if off: breaker((2117+off[-1])/30.,-12); hit("energy/impact_sub.wav",(2117+off[-1])/30.+.04,-14)
# applause from the day itself under the ribbon
cl_=dec("raw/applause.mp4",7.0,3.7); cl_=fade(cl_*(.013/rms(cl_)),.35,.4); put(cl_,50.5)
out=bed+fx; out*=np.interp(tt,[51.62,51.86,53.16,53.55],[1,.42,.42,1])[:,None]          # clear air round 'in the Your Mall'
out=np.where(np.abs(out)>.7,np.sign(out)*(.7+.25*np.tanh((np.abs(out)-.7)/.25)),out); save(voice,"work/voice.wav"); save(out,"work/bed.wav"); mix=np.tanh((voice+out)*.95)/.95; save(mix,"work/mix.wav"); print("peak",round(float(np.abs(mix).max()),2))
for (s,e),k in zip(SP,P): a,b=int(s*SR),int(e*SR); v=20*np.log10(lvl(voice[a:b])); m=20*np.log10(rms(bed[a:b])+1e-6); x=20*np.log10(rms(out[a:b])+1e-6); print(f"{k:4s} {s:6.2f} voice {v:.1f} music {m:.1f} all {x:.1f} -> {v-m:.1f}/{v-x:.1f} dB")
