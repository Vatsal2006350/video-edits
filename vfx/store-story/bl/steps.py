"""steps.py: the advice. Three giant shoeboxes drop in as steps on HARD WORK / DEDICATION / POSITIVITY, a real sneaker hops up them and leaps into the lens on 'places'. RGBA over plate W. frame 0 = advice scene frame 110."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *; from shoelib import *
A=args(); s=reset(int(A.get('spp',44)),int(A.get('res',100)),alpha=True,look='None'); s.view_settings.view_transform='Khronos PBR Neutral'; s.cycles.transparent_max_bounces=24; random.seed(6)
sys.path.insert(0,HERE); from tl2 import P2,T0
G0=110; N=178; tt=lambda k,c: (P2[k]['s']+c-P2[k]['a']-T0('adv'))*30-G0                          # clip second inside a voice piece -> frame of this scene
HIT=[tt('A2',11.02),tt('A2',11.64),tt('A3',13.54)]; GO=tt('A4',15.05); OUT=tt('A4',16.62); print('hits',HIT,GO,OUT)
LENS=50; cm=camera(LENS); D0=12.; hf=18/LENS; u=2*hf*D0/1080; PX=lambda x:(x-540)*u; PZ=lambda y:(960-y)*u                       # px at the plane y=0
FNT=DIN; W3=[('HARD WORK',(.92,.50,.0),(.03,.02,.02),846,158),('DEDICATION',(.0,.27,.36),(1,1,1),716,150),('POSITIVITY',(.80,.035,.10),(1,1,1),586,142)]
def rbox(w,h,d,m,bev=.05): o=obj('bx',box('bx',-w/2,w/2,-d/2,d/2,-h/2,h/2,m)); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; return o
cx=489; tops=[]; DEP=1.30; zb=PZ(1528)                            # real steps: each box stands on the lid of the one below, one step further back
for j,(w_,c,tc,pw,ph) in enumerate(W3):
    yd=j*DEP*.62; sc=(D0+yd)/D0; X=PX(cx)*sc; w,h=pw*u*sc,ph*u*sc; ZC=zb+h/2; zb+=h; m=mat(f'b{j}',c,.40,spec=.45,coat=.3); o=rbox(w,h*1.0,DEP,m); lid=rbox(w*1.022,h*.23,DEP*1.02,m); lid.parent=o; lid.location=(0,0,h*.39); t=text(w_,1.,emitmat(f't{j}',color=tc,strength=.98),font=FNT,extrude=.006); xs=[q.co.x for q in t.vertices]; zs=[q.co.y for q in t.vertices]; k=h*.52/(max(zs)-min(zs)); kx=min(w*.86/(max(xs)-min(xs)),k*1.22); see=.02+.10*(j>0); obj('t',t,(-(max(xs)+min(xs))/2*kx,-DEP/2-.03,-h*(.135-see*.35)-(max(zs)+min(zs))/2*k),(math.pi/2,0,0),(kx,k,1),parent=o)
    P=Vector((X,yd,ZC)); tops.append((X,yd-DEP*.30,ZC+h/2*1.02))
    for f in range(-1,N+2):
        x=(f-HIT[j])/30.; k_=cl(1+x/.26); zf=P.z+9.5*(1-k_)**1.7*(k_<1); b=(math.exp(-x/.10)*math.cos(x*34)*.16 if x>0 else 0); oth=sum(.05*math.exp(-(f-HIT[q])/2.)*math.cos((f-HIT[q])*1.5) for q in range(j+1,3) if f>=HIT[q]); lv=ein(cl((f-GO-3-1.5*(2-j))/11.),2.2); o.location=(P.x,P.y,zf+oth-6.5*lv); o.scale=(1+max(0,b)*.35,1+max(0,b)*.35,1-b*.55) if k_>0 and lv<1 else (.0001,)*3; o.rotation_mode='XYZ'; o.rotation_euler=((1-k_)*.5*(1 if j%2 else -1),0,(1-k_)*.35*(1 if j%2 else -1)); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f); o.keyframe_insert('rotation_euler',frame=f)
cm.location=(0,-D0,0); cm.rotation_quaternion=look((0,-D0,0),(0,0,0)); EY=Vector((0,-D0,0))
# the sneaker: real studio photos, hop by hop
sh=Shoe('redwhite',1.02); SZ=350*u; kh=.62*SZ/2                                                  # about 300 px long
way=[(HIT[0]-12,Vector((PX(-240),-.6,PZ(1500)))),(HIT[0]+5,Vector((tops[0][0]-1.35,tops[0][1],tops[0][2]+kh*.86))),(HIT[1]+7,Vector((tops[1][0]+.95,tops[1][1],tops[1][2]+kh*.86))),(HIT[2]+7,Vector((tops[2][0]-.55,tops[2][1],tops[2][2]+kh*.86)))]
fly=[(GO,way[-1][1]),(GO+13,Vector((PX(860),2.2,PZ(760)))),(GO+24,Vector((PX(420),3.4,PZ(300)))),(OUT+7,Vector((PX(480),-D0+.75,PZ(960)*.05)))]
HOP=9.
for f in range(-1,N+2):
    p=way[0][1]; roll=0; sq=1.; ang=0; air=0
    for n in range(1,len(way)):
        f1,q=way[n]; k=(f-(f1-HOP))/HOP; q0=way[n-1][1]
        if k>=1: p=q; e=(f-f1); sq=1-.22*math.exp(-e/2.)*math.cos(e*1.1); air=0
        elif k>0: p=q0.lerp(q,k)+Vector((0,-.2*math.sin(math.pi*k),1.9*4*k*(1-k)*.5)); roll=-.55*math.sin(math.pi*k)*(1 if q.x>q0.x else -1); air=1; break
        else: break
    if f>GO:
        for (a,pa),(b,pb) in zip(fly,fly[1:]):
            if f<=b or b==fly[-1][0]: k=cl((f-a)/(b-a)); k=ss(k) if b!=fly[-1][0] else ein(k,1.7); p=pa.lerp(pb,k)+(Vector((0,0,1.1*math.sin(math.pi*k))) if b!=fly[-1][0] else Vector((0,0,0))); break
        t=(f-GO)/30.; roll=-1.0*math.sin(t*3.1); ang=int(t*30/4.) if f<OUT-6 else 0; sq=1.
    sh.key(f,p,EY,(SZ,SZ,SZ*sq) if f>way[1][0]-HOP-1 else .0001,roll,0,0,ang)
constant_scale([o for o in sh.o[1:]])
area((-6,-9,6),(math.radians(55),0,math.radians(-34)),5,1500,(1,.97,.92)); area((7,-7,3),(math.radians(70),0,math.radians(48)),4,620,(.94,.97,1)); area((0,-4,9),(math.radians(20),0,0),6,640); s.world.node_tree.nodes['Background'].inputs[0].default_value=(.15,.145,.14,1)
json.dump(dict(hit=HIT,go=GO,out=OUT,g0=G0,n=N,hop=[w[0] for w in way[1:]]),open(HERE+'/bl/steps_t.json','w'))
if 'test' in A:
    for f in A['test'].split(','): render(s,HERE+'/work/r/t_steps',int(f),int(f))
else: render(s,HERE+'/work/r/steps',int(A.get('a',0)),int(A.get('b',N-1)))
