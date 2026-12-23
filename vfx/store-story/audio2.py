"""audio2.py: v2 sound. Voice pieces from tl2.P2, music from 82.60 (drop on the glass at 39.10, second drop on 'YOUR LINE TWO' at 87.29), ducking, one sound per visible event. -> work/voice2.wav work/bed2.wav work/mix2.wav"""
_s=open('audio.py').read(); exec(_s[_s.index('import subprocess,os'):_s.index('# ---- voice. one level')])
_b=_s[_s.index("fx=np.zeros((N,2)"):_s.index("W(1.42,-15)")]                     # put, hit, glass, breaker, W from the first version
from tl2 import *; from tl2 import nt as _nt
END=END2; DROP=DROP2; N=int(round(END*SR)); tt=np.arange(N)/SR; o=lambda t: (lambda v: v if v is not None else (_ for _ in ()).throw(ValueError(f'moment {t} is gone')))(_nt(t))
BT=lambda n: DROP+n*BEAT                                                       # beat n after the drop
# ---- voice
voice=np.zeros((N,2),np.float32); SP=[]; V={k:dec(f"work/v/{p['clip']}.wav",p["a"],p["z"]-p["a"],"highpass=f=90,equalizer=f=300:t=q:w=1:g=-2,equalizer=f=3800:t=q:w=1.2:g=2") for k,p in P2.items()}
GR=dict(O1='OV',O2='OV',O4='OV',O3='OD',F1='F',F2='F',F3='F',F4='F',F5='F',A1='AV',A2='AD',A3='AD',A4='AD'); grp=lambda k: GR.get(k,k.rstrip('abcdef'))
G={g:.135/lvl(np.concatenate([V[k] for k in V if grp(k)==g])) for g in {grp(k) for k in V}}
for k,p in P2.items():
    own=.135/lvl(V[k]) if len(V[k])>.3*SR else G[grp(k)]; x=V[k]*(G[grp(k)]**.35*own**.65); x=np.tanh(x*1.15)/1.15; x=fade(x,.010,.022); i=int(round(p["s"]*SR)); L=min(len(x),N-i); voice[i:i+L]+=x[:L]; SP.append((p["s"],p["s"]+len(x)/SR))
voice*=np.interp(tt,[o(52.60),o(52.70),o(53.02),o(53.10)],[1,1.75,1.75,1])[:,None]          # he swallows the last word
# ---- music
mu=dec(os.environ.get("MUSIC","raw/music.mp3"),SONG2,END+.3)[:N]; a,b=int((DROP+.2)*SR),int((DROP+5.6)*SR); bed=np.zeros((N,2),np.float32); bed[:len(mu)]=mu*(.185/rms(mu[a:b]))
g=np.ones(N); Q=10**(-17.5/20); M=[]
for s,e in SP:
    if M and s-M[-1][1]<.5: M[-1][1]=e
    else: M.append([s,e])
for s,e in M: g=np.minimum(g,np.interp(tt,[s-.18,s-.01,e-.01,e+.2],[1,Q,Q,1]))
g*=np.interp(tt,[0,6.5,7.1],[1.42,1.42,1.]); g*=np.interp(tt,[DROP-.24,DROP-.16,DROP-.012,DROP],[1,0,0,1]); g*=np.interp(tt,[END-.40,END-.02],[1,0]); bed*=g[:,None]
exec(_b)
sub=lambda t,db: hit("energy/impact_sub.wav",t,db); punch=lambda t,db,c=None: hit("energy/impact_punch.wav",t,db,cut=c); pop_=lambda t,db,f="pop": hit(f"energy/{f}.wav",t,db,cut=.18)
CC=json.load(open("bl/count_city3.json")); CE=json.load(open("bl/count_city3_end.json"))
# opening: tower alone, 1990, the pull back, the years, 125
W(2.05,-16.5); sub(2.10,-16.5); punch(2.40,-19,.35); W(3.24,-12,"whoosh_long")
for q in range(12): hit(f"energy/tick{1+q%3}.wav",3.84+.036*q,-27,cut=.05)
punch(4.18,-19,.3); W(4.92,-17)
cc=[j for j in range(1,204) if CC[min(len(CC)-1,j)]>CC[min(len(CC)-1,j-1)] and j/30>4.8]
for q,j in enumerate(cc): hit(f"energy/tick{1+q%3}.wav",j/30.,-29+4*q/max(1,len(cc)),cut=.05,pan=rng.uniform(-.5,.5))
sub(5.92,-12); hit("energy/ding.wav",5.96,-27)
# the story (same events as v1, new clock)
for t,d,f in ((6.70,-17,"whoosh_short"),(8.52,-12,"whoosh_long"),(11.66,-14,"whoosh_long"),(13.56,-16,"whoosh_short"),(15.54,-16,"whoosh_short"),(14.60,-21,"whoosh_short"),(23.60,-21,"whoosh_short"),(33.40,-21,"whoosh_short"),(17.28,-18,"whoosh_short"),(19.66,-18,"whoosh_short"),(21.98,-20,"whoosh_short")): W(o(t),d,f)
sub(o(12.45),-14)
for q in range(28): hit("energy/tick2.wav",o(15.55)+.95*(1-(1-q/27)**(1/1.6)),-25,cut=.05)
sub(o(16.50),-16); punch(o(18.62),-15)
for t in (23.90,24.22,24.54,24.86,25.18,25.50,25.82): breaker(o(t),-13)
# his own idea: shoes leave the shelves and float, then drop when nobody believes in it
W(o(21.78),-20); W(o(22.15),-24); W(o(24.02),-18)
for q,t_ in enumerate((21.62,21.80,21.98,22.20,22.45)): pop_(o(t_),-29,"pop_hi" if q%2 else "pop_lo")
for q,t_ in enumerate((24.50,24.63,24.74,24.92)): hit("energy/pop_lo.wav",o(t_),-22+q%2*-3,cut=.12,pan=(-.4,.3,-.1,.4)[q])
sub(o(27.18),-19); sub(o(29.32),-16)
for t,d in ((31.35,-13),(32.59,-14),(34.06,-13),(35.01,-14)): breaker(o(t),d,True)
put(glass(26,.18,-21,1),o(35.12)); put(glass(34,.22,-19,2),o(35.54)); put(glass(60,.30,-12,3),o(35.97))
# the drop
put(glass(420,1.7,-7,4),DROP); hit("cine/boom.wav",DROP,-7,cut=1.6); hit("energy/riser.wav",DROP-.02,-17,"end")
W(41.03,-13,"whoosh_long"); W(42.0,-13,"whoosh")
for k in range(4): W(T0('real')+k*BEAT,-14 if k else -12,"whoosh_short" if k else "whoosh"); hit("energy/pop.wav",T0('real')+k*BEAT+.10,-23,cut=.2)
# founders
F0_=T0('found'); fb=lambda f: F0_+f/30.
W(F0_+.10,-13,"whoosh_long"); W(fb(65),-17); punch(fb(68),-15,.4); punch(fb(86),-13,.4); W(fb(124),-18,"whoosh_long"); hit("energy/riser.wav",fb(183.5),-21,"end"); sub(fb(184),-9); hit("energy/ding.wav",fb(184),-22); W(fb(203),-12,"whoosh_long")
# online: shoes leave the page one by one, then all of them on the word
W(o(45.85),-17,"whoosh")
for q in range(9): pop_(o(45.50)+(29.5+6.4*q)/30.,-27,"pop_hi" if q%2 else "pop_lo")
hit("energy/pop.wav",o(48.42),-14); W(o(48.52),-14,"whoosh_long"); W(o(50.05),-16,"whoosh_long")
W(o(53.84),-17); W(T0('house')+.05,-18)
HT=json.load(open("bl/house_t.json"))
for q,h in enumerate(HT): t=o((1677+h)/30.); hit("energy/pop_lo.wav",t,-20,cut=.15,pan=(-.5 if q%2==0 else .5) if q<8 else 0); punch(t,-23 if q<12 else -15,.25)
for q in range(4): pop_(o((1677+HT[-1]+4.5+2.6*q)/30.),-19,"pop_hi" if q%2 else "pop")
# advice: the boxes land on his words, the sneaker takes the steps
J=json.load(open("bl/steps_t.json")); A0=T0('adv'); ab=lambda f: A0+(J['g0']+f)/30.
W(A0+.06,-15); W(A0+1.18,-21); W(A0+3.20,-19); W(P2['A2']['s']-.02,-15)
for q,h in enumerate(J['hit']): W(ab(h)-.10,-20); punch(ab(h),-13,.35); hit("energy/pop_lo.wav",ab(h)+.01,-17,cut=.2)
for h in J['hop']: pop_(ab(h),-24,"pop_lo")
W(ab(128),-19); W(ab(146),-24); W(ab(171),-13,"whoosh_long")                   # past his chest, round behind his head, past the lens
# the discount: two tags leave his screen on "30" and "50", a camera push, +10%, the typed comment. nothing else
for t_,d in ((75.72,-17),(76.10,-16)): hit("energy/pop.wav",t_,d,cut=.25); W(t_+.20,-20); pop_(t_+.40,-25,"pop_lo")
W(77.08,-21); W(79.10,-16); punch(o(63.55),-12); sub(o(63.55),-13); W(80.12,-22)
for q in range(8): hit(f"key{1+q%3}.wav",o(66.42)+.075*q,-20,cut=.12)
hit("energy/click_ui.wav",o(66.42)+.62,-17); W(82.92,-20); hit("energy/swipe_up.wav",o(68.72),-18); W(84.52,-19); W(86.04,-14,"whoosh_long")
# lights out in 125 stores that are not his, one light on
E0=T0('end'); off=[j for j in range(1,len(CE)) if CE[j]<CE[j-1]]
for j in off: hit(f"energy/tick{1+j%3}.wav",E0+j/30.,-26,cut=.05,pan=rng.uniform(-.4,.4))
if off: breaker(E0+off[-1]/30.,-12)
breaker(DROPB,-11,True); hit("cine/boom.wav",DROPB,-11,cut=1.4); W(E0+2.35,-13,"whoosh_long")
cl_=dec("raw/applause.mp4",7.0,3.7); cl_=fade(cl_*(.013/rms(cl_)),.35,.4); put(cl_,o(50.5))                  # applause from the day itself
out=bed+fx; out*=np.interp(tt,[o(51.62),o(51.86),o(53.16),o(53.16)+.39],[1,.42,.42,1])[:,None]
# effects never cover a word: anything under speech is held 9 dB below the voice
env=lambda x,ms: np.sqrt(np.convolve((x.mean(1)**2),np.ones(int(ms*SR/1000))/int(ms*SR/1000),'same')+1e-12)
ve=env(voice,60); oe=env(out,30); lim=np.where(ve>.03,ve*10**(-7.5/20)/np.maximum(oe,1e-6),1.); lim=np.minimum(lim,1.); k=int(.012*SR); lim=np.convolve(np.pad(lim,(k,k),'edge'),np.ones(2*k+1)/(2*k+1),'valid'); out*=lim[:,None]
out=np.where(np.abs(out)>.7,np.sign(out)*(.7+.25*np.tanh((np.abs(out)-.7)/.25)),out); save(voice,"work/voice2.wav"); save(out,"work/bed2.wav"); mix=np.tanh((voice+out)*.95)/.95; save(mix,"work/mix2.wav"); print("len",round(len(mix)/SR,2),"peak",round(float(np.abs(mix).max()),2),"events off",len(off))
for (s,e),k in zip(SP,P2): a,b=int(s*SR),int(e*SR); v=20*np.log10(lvl(voice[a:b])); m=20*np.log10(rms(bed[a:b])+1e-6); x=20*np.log10(rms(out[a:b])+1e-6); print(f"{k:4s} {s:6.2f} voice {v:.1f} music {m:.1f} all {x:.1f} -> {v-m:.1f}/{v-x:.1f}",end=' | ')
print(); r=lambda a,b: round(20*np.log10(rms(out[int(a*SR):int(b*SR)])+1e-6),1); print('bed level: 39.1-44.8',r(39.1,44.8),'open gap',r(6.5,6.8),'end drop',r(87.3,89.1))
