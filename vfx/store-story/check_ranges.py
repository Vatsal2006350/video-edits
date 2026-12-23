"""check_ranges.py: which frames of every shot does the film really show, and does each one have the new cut-out?
A shot whose cut-out range is a few frames too short falls back to the old mask right at the cut, and the outline changes for a moment. Run it after any timeline change:  ./py.sh check_ranges.py"""
import sys,os; sys.path.insert(0,'.')
import film2 as F, film as V, look as Lk
class Stop(Exception): pass
rec=[]
def spy(self,i,M): rec.append((self.n,int(i),bool(self.clean))); raise Stop
V.Plate.layers=spy
USED=dict(A=(5,237),D=(12,210),E=(15,85),B=(9,111),C=(12,50),Q=(23,125),W=(30,214),I=(27,182)); R={}; bad=0            # what matte4.py cut out; everything else must be in clean/x4 (fill_m4.py)
have={(f[0],int(f[2:6])) for f in os.listdir('clean/x4') if f.endswith('_m.png')} if os.path.isdir('clean/x4') else set()
for f in list(range(204,354))+list(range(491,1173))+list(range(1554,1803))+list(range(1935,2223)):
    rec.clear()
    try: F.frame2(f)
    except Stop: pass
    for n,i,c in rec: R.setdefault((n,c),[]).append((i,f))
for (n,c),v in sorted(R.items()):
    u=USED.get(n); out=[f for i,f in v if u and not u[0]<=i<=u[1] and (n,i) not in have]; bad+=len(out); print(n,'new cut-out' if c else 'OLD MASK','film',v[0][1],'-',v[-1][1],'| frames without a new cut-out:',out or 'none')
print('RANGES','PASS' if not bad else f'FAIL {bad} frames')
