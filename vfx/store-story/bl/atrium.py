"""125 numbered stores around his one. 9 columns x 14 floors = 126 bays; bay 0 is YourBrand. mode=open (reel frames 36-111) | end."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *
A=args(); mode=A.get('mode','open'); s=reset(int(A.get('spp',48)),int(A.get('res',100))); cam=json.load(open(HERE+'/bl/cam_A.json')); random.seed(4)
R=41.; NC,NF=9,14; SW,FH=10.,7.1; DA=(SW+.75)/R
def bay(c,f): th=(c-4)*DA; return Vector((R*math.sin(th),-(R-R*math.cos(th)),f*FH)),-th
inside=[emitmat(f'in{i}',T+'inside.jpg',strength=st,objcol=True,sat=sa) for i,(st,sa) in enumerate([(1.5,1.15),(1.7,1.),(1.35,1.25)])]
sign=emitmat('sign',color=(1,1,1),strength=7,objcol=True); line=emitmat('line',color=(1.,.86,.66),strength=5,objcol=True)
geo=emitmat('geo',T+'front_geo.png',strength=1.5,sat=1.08)
fas=[mat(f'f{i}',c,.35,.0,spec=.6) for i,c in enumerate([(.030,.028,.03),(.16,.022,.03),(.36,.13,.012),(.022,.05,.13),(.03,.085,.045),(.30,.28,.25),(.10,.03,.10),(.045,.05,.055)])]
fase=[emitmat(f'fe{i}',color=c,strength=1.25,objcol=True) for i,c in enumerate([(.055,.05,.05),(.60,.035,.03),(.95,.30,.02),(.62,.50,.34),(.30,.02,.025),(.80,.16,.02),(.11,.09,.075),(.85,.70,.48)])]
wall=mat('wall',(.035,.037,.042),.45); slab=mat('slab',(.10,.10,.105),.25)
H=6.1; Zf=4.35                                                     # fascia from 4.35 to 6.1
qi=quad('qi',-4.6,4.6,.05,Zf,.0); fl=quad('fl',-4.6,4.6,.05,Zf,.0,uv=((1,0),(0,0),(0,1),(1,1)))
ims=[]
for m in inside:
    for q in (qi,fl): x=q.copy(); x.materials.append(m); ims.append(x)
fb=[box(f'fb{i}',-5,5,-.35,.3,Zf,H,m) for i,m in enumerate(fase)]; pl=[box(f'pl{i}',-5,-4.6,-.35,.3,0,Zf,m) for i,m in enumerate(fase)]; pr=[box(f'pr{i}',4.6,5,-.35,.3,0,Zf,m) for i,m in enumerate(fase)]
sl=box('sl',-5.5,5.5,-1.5,1.5,H,FH,slab); led=box('led',-5.5,5.5,-1.56,-1.5,H+.42,H+.56,line); back=quad('bk',-5.6,5.6,0,FH,1.2,wall)
lights=[]; k=0; order=[]
for f in range(NF):
    for c in range(NC):
        p,rz=bay(c,f)
        def add(me,on=None,dy=0,dz=0): 
            o=obj('o',me,p+Matrix.Rotation(rz,3,'Z')@Vector((0,dy,dz)),(0,0,rz)); 
            if on is not None: on.append(o)
            return o
        add(back)
        if f<NF: add(sl)
        if (c,f)==(4,0): 
            g=obj('geo',quad('g',-5,5,0,H,.0,geo),p,(0,0,rz)); G=[]; add(led,G); GL=G; continue
        k+=1; on=[]; i=random.randrange(8); add(random.choice(ims),on,dy=.12); add(fb[i],on); add(pl[i],on); add(pr[i],on); add(led,on); add(text(str(k),2.05,sign,extrude=.05),on,dy=-.42,dz=(Zf+H)/2-.12)
        for o in on:
            if o.data.name.startswith('t'): o.rotation_euler=(math.pi/2,0,rz)
        order.append((((c-4)*1.15)**2+(f*.80)**2,k,on))
print('stores',k)
assert k==125
# floor: the mall's polished beige tile, very reflective
fm=mat('floor',(.30,.27,.235),.09,spec=.6,coat=.6); n=fm.node_tree.nodes; l=fm.node_tree.links; br=n.new('ShaderNodeTexBrick'); br.offset=0; br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=1.2; br.inputs['Row Height'].default_value=1.2; br.inputs['Mortar Size'].default_value=.006; br.inputs['Color1'].default_value=(.30,.27,.235,1); br.inputs['Color2'].default_value=(.27,.245,.215,1); br.inputs['Mortar'].default_value=(.05,.045,.04,1); tc=n.new('ShaderNodeTexCoord'); l.new(tc.outputs['Object'],br.inputs['Vector']); l.new(br.outputs['Color'],n['Principled BSDF'].inputs['Base Color'])
obj('floor',quad('fq',-160,160,-260,40,0,fm),(0,0,0),(math.radians(-90),0,0)).location=(0,0,0)
# people card on the solved camera's axis
C=Vector((cam['C'][0],-cam['C'][2],cam['C'][1])); Rm=Matrix(cam['R']); toB=lambda v: Vector((v[0],-v[2],v[1]))
right=toB(Rm.transposed()@Vector((1,0,0))); down=toB(Rm.transposed()@Vector((0,1,0))); fwd=toB(Rm.transposed()@Vector((0,0,1)))
q0=Matrix((right,-down,-fwd)).transposed().to_quaternion()
d=float(A.get('pd',3.72)); hw=d*1080/cam['f']; hh=d*1920/cam['f']; c0=C+fwd*d; seq=(36,76,35) if mode=='open' else None
pm=emitmat('ppl',T+('ppl/0036.png' if mode=='open' else 'ppl/0074.png'),strength=1.,seq=seq,alpha=True)
v=[c0-right*hw+down*hh,c0+right*hw+down*hh,c0+right*hw-down*hh,c0-right*hw-down*hh]; obj('ppl',mesh('p',v,[(0,1,2,3)],((0,0),(1,0),(1,1),(0,1)),pm))
cm=camera(cam['f']/2160*36); L0=cm.data.lens
order.sort(); 
END_EYE=Vector((0,-86,25)); END_T=Vector((0,-14,33)); L1=32.
def setcam(f,u,lz,drift=0.):
    """u 0 = the phone's own position, 1 = the whole atrium"""
    e=C.lerp(END_EYE,u); e.z=lerp(C.z,END_EYE.z,ein(u,1.35)); qe=look(END_EYE,END_T); q=q0.slerp(qe,ss(u,.0,.75)); cm.location=e+Vector((drift*3,0,drift*1.2)); cm.rotation_quaternion=q; cm.data.lens=lerp(L0,L1,ss(u)); 
    cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f); cm.data.keyframe_insert('lens',frame=f)
if mode=='open':
    F0,F1=36,111
    for f in range(F0-1,F1+2):
        x=(f-F0)/30.; u=eio(cl(x/1.55),3.4)*.93+.07*cl(x/2.5) if x>0 else 0; setcam(f,cl(u),0,.35*max(0,x-1.2))
    on_at=[(F0+7+38*(i/124)**.72) for i in range(125)]
else:
    F0,F1=1,int(A.get('n',84))
    for f in range(F0-1,F1+2):
        x=(f-F0)/(F1-F0); u=1-eio(cl((x-.10)/.90),2.6); setcam(f,cl(u*.97+.03*(1-x)) if x<1 else 0,0,.3*(1-x))
    on_at=[(F0+6+42*(1-i/124)**.8) for i in range(125)]
def key(o,f,v): o.color=(v,v*(.97 if v<1 else 1),v*(.93 if v<1 else 1),1); o.keyframe_insert('color',frame=f)
for (dd,kk,on),t in zip(order,on_at):
    t=t+random.uniform(-1.2,1.2)
    for o in on:
        if mode=='open': key(o,t-1,.012); key(o,t,1.9); key(o,t+2,.5); key(o,t+5,1.)
        else: key(o,t-1,1.); key(o,t,.15); key(o,t+1.5,.8); key(o,t+3,.008)
json.dump([sum(1 for t in on_at if t<=f) for f in range(0,130)],open(HERE+f'/bl/count_{mode}.json','w'))
for o in GL: o.color=(1,1,1,1)
area((0,-60,130),(0,0,0),60,26000,(.75,.85,1.)); 
if 'test' in A: 
    for f in A['test'].split(','): render(s,HERE+f'/work/r/t_{mode}',int(f),int(f))
else: render(s,HERE+f'/work/r/{mode}',int(A.get('a',F0)),int(A.get('b',F1)))
