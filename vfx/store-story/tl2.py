"""tl2.py: the v2 cut. v1 scenes keep their own frame numbers ("old" frames); SEG says where each piece sits now. Voice pieces are cut on the waveform (tools/spec.py)."""
from tl import P as OLD, BEAT, F, PL as PL1
SEG=[('open',204,None),('s1',969,120),('shat',58,1089),('zoom',58,None),('real',58,None),('found',207,None),('s4',249,1355),('house',132,1614),('adv',288,None),('s6',361,1757),('end',104,None)]
ST={}; _n=0
for n,l,o in SEG: ST[n]=(_n,l,o); _n+=l
N2=_n; END2=N2/30; DROP2=ST['shat'][0]/30; SONG2=121.70-DROP2; DROPB=DROP2+25*4*BEAT      # the song's second drop: 'YOUR LINE TWO'
def seg(i):
    for n,(s,l,o) in ST.items():
        if s<=i<s+l: return n,i-s,(None if o is None else o+i-s)
    return 'end',ST['end'][1]-1,None
def nt(t):
    """old v1 second -> new second (None when that moment is gone)"""
    for n,(s,l,o) in ST.items():
        if o is not None and o/30-1e-6<=t<(o+l)/30: return t+(s-o)/30
    return None
T0=lambda n: ST[n][0]/30
# new speech: name -> clip, in, out, seconds after the scene starts
NEW=dict(O1=('open',7371,.28,2.175,.02),O2=('open',7371,3.035,3.155,1.915),O3=('open',7371,9.06,10.11,2.04),O4=('open',7371,4.44,7.80,3.13),
 F1=('found',7376,41.17,43.27,.08),F2=('found',7376,43.79,44.80,2.24),F3=('found',7376,45.85,46.42,3.32),F4=('found',7376,46.70,48.28,3.92),F5=('found',7376,48.84,50.03,5.55),
 A1=('adv',7377,3.56,7.55,.04),A2=('adv',7377,10.94,12.49,4.12),A3=('adv',7377,13.05,14.62,5.72),A4=('adv',7377,14.77,16.95,7.33))
P2={}
for k,(g,c,a,z,o) in NEW.items(): s=T0(g)+o; P2[k]=dict(clip=c,a=a,z=z,s=round(s,3),e=round(s+z-a,3))
for k,p in OLD.items():
    s=nt(p['s']+1e-3)
    if s is not None: P2[k]=dict(clip=p['clip'],a=p['a'],z=p['z'],s=round(s-1e-3,3),e=round(s-1e-3+p['z']-p['a'],3))
P2=dict(sorted(P2.items(),key=lambda x:x[1]['s']))
PL2=dict(PL1,O=(7371,8.9),Q=(7377,3.1),W=(7377,9.9),X=(7376,40.8))
if __name__=='__main__':
    for n,(s,l,o) in ST.items(): print(f'{n:6s} f{s:5d} {s/30:6.2f}s  {l/30:5.2f}s')
    print('total',N2,round(END2,2),'drop',round(DROP2,2),'song from',round(SONG2,2)); q=list(P2.items())
    for (k,p),(k2,p2) in zip(q,q[1:]+[(None,None)]): print(f"{k:4s} {p['s']:6.2f}-{p['e']:6.2f}"+('' if p2 is None else f"  gap {p2['s']-p['e']:+.2f}"),end=' | ')
