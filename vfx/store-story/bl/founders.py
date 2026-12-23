"""founders.py: 207 frames. the lead live (leadX cards, lip-synced), the second founder pops in on the name, the third founder slams in, the real shoes spiral up into his logo ring, it ignites on 'YourBrand' and the camera dives through it onto the real sign."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *; import shoelib; shoelib.KINV=True; from shoelib import *
A=args(); s=reset(int(A.get('spp',40)),int(A.get('res',100))); s.cycles.transparent_max_bounces=40; s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; random.seed(21); N=207; B0=28.916/2
cm=camera(30); fm=mat('floor',(.022,.030,.036),.07,spec=.6); obj('floor',quad('q',-80,80,-80,80,0,fm),(0,0,0),(math.radians(-90),0,0))
XD,XA=.43,-.52; RR=.80; RC=Vector((0,0,2.86)); FA,FB,FG,FI=68,86,112,184                      # the second founder, the third founder, gather, ignite
# ---- camera
KEYS=[(0,(.62,-1.02,1.42),(XD-.02,0,1.50),-5.),(62,(.34,-1.34,1.40),(XD-.04,0,1.42),0.),(72,(-.02,-2.30,1.16),(0,0,1.62),0.),(104,(.10,-2.42,1.10),(0,0,1.66),1.5),(150,(-.42,-2.62,.92),(0,0,1.86),-2.),(180,(0,-2.70,.95),(0,0,2.02),0.)]
def camat(f):
    for (a,p,t,r),(b,q,u,z) in zip(KEYS,KEYS[1:]):
        if f<=b: k=(eio((f-a)/(b-a),2.6) if b-a<14 else ss(f,a,b)); return Vector(p).lerp(Vector(q),k),Vector(t).lerp(Vector(u),k),lerp(r,z,k)
    p,t,r=KEYS[-1][1:]; k=ein(cl((f-187)/(N-187.)),2.1); e=Vector(p).lerp(RC+Vector((0,-1.716*RR,0)),k); return e,Vector(t).lerp(RC,ss(k,0,.75)),0.
def shake(f): return sum(math.exp(-(f-q)/2.2)*a for q,a in ((FA,.012),(FB,.022),(FI,.012)) if f>=q)
E_=[]
for f in range(0,N+2):
    e,t,r=camat(f); k=shake(f); e=e+Vector((k*math.sin(f*2.3),0,k*math.cos(f*3.1))); E_.append(e); cm.location=e; cm.rotation_quaternion=look(e,t,r); cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f)
# ---- people
def card(n,img,w,h,body,foot,hm,cx,seq=None,st=1.5):
    k=hm/body; m=emitmat(n,img,strength=st,seq=seq,alpha=True,objcol=True,kinv=True); return obj(n,quad(n,-cx*k,(w-cx)*k,-(h-foot)*k,foot*k,0,m))
D=card('leadx',T+'leadX2/0001.png',1200,1640,1430,1592,1.78,1200*.565,(0,N,0),1.0); D.location=(XD,0,0)
aj=json.load(open(T+'founder2.json')); Q=card('f2',T+'founder22.png',aj['w'],aj['h'],aj['bot']-aj['top'],aj['bot'],1.60,(aj['x0']+aj['x1'])/2-60,None,1.)
for f in range(0,N+2):
    e=E_[f]; D.rotation_euler=(0,0,math.atan2(e.x-XD,-(e.y)) if f<186 else 0); D.keyframe_insert('rotation_euler',frame=f)
    x=(f-FA+3)/7.; up=1-math.exp(-max(0,x)*3.4)*math.cos(max(0,x)*4.2); Q.location=(XA,.02,-1.95*(1-up)) if x>0 else (XA,.02,-3); Q.keyframe_insert('location',frame=f); Q.rotation_euler=(0,0,math.atan2(e.x-XA,-(e.y)) if f<186 else 0); Q.keyframe_insert('rotation_euler',frame=f); fl=1+1.6*math.exp(-abs(f-FA)/2.); Q.color=(fl,fl,fl,1); Q.keyframe_insert('color',frame=f)
# ---- the two names, standing behind them like a sign
yl=emitmat('yl',color=(1.,float(A.get('yg',.70)),.012),strength=float(A.get('ys',1.02)),objcol=True); wh=emitmat('wh',color=(1.,.97,.92),strength=1.,objcol=True); sd=mat('side',(.10,.055,.0),.4)
def word(w,m,f0,ex,big,tag=None,ft=None):
    """big=(size,x,y,z) slams toward the wall at f0; tag=(size,x,y,z): from ft it shrinks to a name tag over that person's head. All swept up by the shoes at FG."""
    me=text(w,1.,m,extrude=.05); o=obj('w_'+w,me,(0,0,0),(math.pi/2,0,0))
    for f in range(0,N+2):
        k=(f-f0)/4.; g=0. if k<=-.25 else eout(cl(k+.25)); S,x,y,z=big; h=eio(cl((f-ft)/6.),2.6) if tag else 0.
        if tag: S,x,y,z=[lerp(a,b,h) for a,b in zip(big,tag)]; z+=.30*math.sin(math.pi*h); y-=.5*math.sin(math.pi*h)
        u=ein(cl((f-FG-ex)/11.),2.); sc=S*lerp(1.75,1.,g); e=E_[min(f,N)]; o.location=(x*(1-u)*g+x*u,lerp(-.9,y,g)+u*1.2,z+3.4*u); o.rotation_euler=(math.pi/2-1.5*u,0,(.6 if ex else -.6)*u+(math.atan2(e.x-x,-(e.y-y))*h)); o.scale=(sc,)*3 if g>0 and u<1 else (.0001,)*3; v=1+1.6*math.exp(-max(0,f-f0)/2.5); o.color=(v,v,v,1); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f); o.keyframe_insert('scale',frame=f); o.keyframe_insert('color',frame=f)
word('FOUNDER 1',yl,FA,4,(1.0,0,.62,2.36),(.26,XA,.0,1.74),FB-5); word('FIRST',wh,FB-3,5,(.26,XD,.0,1.90)); word('+ FOUNDER 3',yl,FB,0,(.98,-.02,.62,2.66))   # the big name leaves first, so the small ones never cross it
# ---- LED frame on the floor, pulsing with the beat
warm=emitmat('warm',color=(1,.90,.72),strength=1.6,objcol=True); lp=frame_loop(3.5,2.9,.035,warm,0) if 'frame_loop' in globals() else None
if lp is None:
    v=[];fc=[];w,h,t=3.5,2.9,.035
    for (x0,x1,z0,z1) in ((-w/2,w/2,h/2-t,h/2),(-w/2,w/2,-h/2,-h/2+t),(-w/2,-w/2+t,-h/2,h/2),(w/2-t,w/2,-h/2,h/2)): b=len(v); v+=[(x0,0,z0),(x1,0,z0),(x1,0,z1),(x0,0,z1)]; fc.append((b,b+1,b+2,b+3))
    lp=obj('loop',mesh('lp',v,fc,None,warm))
lp.rotation_euler=(math.radians(90),0,0); lp.location=(0,0,.012)
for f in range(0,N+2): b=max(0,f)/B0; v=.6+1.1*math.exp(-(b-int(b))*2.4); lp.color=(v,v,v,1); lp.keyframe_insert('color',frame=f)
# ---- his ring: three arcs and three dots
lime=emitmat('lime',color=(.58,.90,.035),strength=1.05,objcol=True); arcs=[(98.6,187),(214,309),(339,428)]; ringo=[]
for a0,a1 in arcs:
    c=bpy.data.curves.new('arc','CURVE'); c.dimensions='3D'; c.bevel_depth=.0367*RR/.8; sp=c.splines.new('POLY'); q=[math.radians(lerp(a0,a1,i/24)) for i in range(25)]; sp.points.add(24)
    for i,t in enumerate(q): sp.points[i].co=(RR*math.cos(t),0,RR*math.sin(t),1)
    c.materials.append(lime); o=bpy.data.objects.new('arc',c); bpy.context.collection.objects.link(o); o.location=RC; ringo.append(o)
for t in (98.6,214,339): bpy.ops.mesh.primitive_uv_sphere_add(radius=.0995*RR/.8,location=RC+Vector((RR*math.cos(math.radians(t)),0,RR*math.sin(math.radians(t)))),segments=24,ring_count=12); o=bpy.context.object; o.data.materials.append(lime); ringo.append(o)
for o in ringo:
    for f,v in ((0,0),(FI-1,0),(FI,3.2),(FI+2,1.0),(FI+3,2.2),(FI+6,1.05),(N,1.15)): o.color=(v,v,v,1); o.keyframe_insert('color',frame=f); kf(o,f,sc=.001 if v==0 else 1.)
fl=bpy.data.lights.new('fl','POINT'); fl.color=(.75,1.,.3); fl.shadow_soft_size=.8; flo=bpy.data.objects.new('fl',fl); bpy.context.collection.objects.link(flo); flo.location=RC+Vector((0,-.6,0))
for f,v in ((0,0),(FI-1,0),(FI,1000),(FI+7,190),(N,200)): fl.energy=v; fl.keyframe_insert('energy',frame=f)
# ---- real shoes: burst past the lens, orbit behind them, then spiral into the ring
M=int(A.get('m',104))
for i in range(M):
    n=NAMES[(i*5)%len(NAMES)]; k=1+(i//len(NAMES))%len(ALL[n]); o=obj('p',shoemesh(n,k,.98)); a0=random.uniform(0,2*math.pi); r0=random.uniform(1.75,3.3); h0=random.uniform(.12,3.7); w=random.uniform(.55,.95)*2.0/r0; sc=random.uniform(.26,.42); rl=random.uniform(-.6,.6); wr=random.uniform(-1.6,1.6); ta=2*math.pi*i/M; dl=random.uniform(0,30); jit=random.uniform(-.05,.05); st=Vector((random.uniform(-.5,.5),random.uniform(-.7,-.2),random.uniform(.9,2.1)))
    pv=None; J=[]
    for f in range(0,N+2):
        e=E_[min(f,N)]; t=f/30.; th=a0+w*t*(1+.10*t); p=Vector((r0*math.cos(th),.95+r0*.80*math.sin(th),.15+(h0+.10*t*3)%3.9))
        if p.y<.45: p.y=.45+(.45-p.y)*.35                                                       # never between the lens and a face
        b=1-math.exp(-t/.13); p=(e+(p-e)*.02+st*.9).lerp(p,b) if t<1.2 else p
        u=eio(cl((f-FG-dl)/34.),2.3); al=ta+jit+.9*(1-eout(cl((f-FG-dl)/60.),2.)); T1=RC+Vector((RR*math.cos(al),jit*1.6+.02,RR*math.sin(al))); rad=0
        if u>0: sw=th+3.4*u; mid=Vector((lerp(r0,RR,u)*math.cos(lerp(sw,al,u)),lerp(.95+r0*.8*math.sin(sw),jit,u),lerp(p.z,T1.z,u))); p=p.lerp(mid,ss(u,0,.35)).lerp(T1,ss(u,.45,1.))
        if pv is not None and f>8 and (p-pv).length>.9: J.append(f-1)                               # looped from the ceiling back to the floor: not visible while it travels
        pv=p.copy()
        g=1. if f<FI-1 else max(.0002,1-(f-FI+1)/4.); d=(p-e).length; dim=cl(1.18-.085*d,.45,1.05); ig=1+1.6*math.exp(-abs(f-FI)/1.6); kf(o,f,p,face(p,e,rl+wr*t*(1-.8*u),.30*math.sin(t*1.4+i),0),lerp(sc,.215,u)*g*(cl(t/.10) if t<.1 else 1)); o.color=(dim*ig,)*3+(1,); o.keyframe_insert('color',frame=f)
    for f in J: kf(o,f,sc=.0001)
    constant_scale([o])
for l in (area((-3.4,-3.6,4.2),(math.radians(48),0,math.radians(-42)),2.5,330,(1,.93,.82)),area((3.6,.8,3.2),(math.radians(72),0,math.radians(100)),2.5,330,(.35,.85,1.)),area((0,4,4),(math.radians(-50),0,0),4,330,(.4,.9,1.))): l.visible_glossy=False; l.visible_camera=False
wn=s.world.node_tree.nodes; wl=s.world.node_tree.links; tc=wn.new('ShaderNodeTexCoord'); sx=wn.new('ShaderNodeSeparateXYZ'); rp=wn.new('ShaderNodeValToRGB'); wl.new(tc.outputs['Generated'],sx.inputs[0]); wl.new(sx.outputs[2],rp.inputs[0]); wl.new(rp.outputs[0],wn['Background'].inputs[0]); e_=rp.color_ramp.elements; e_[0].position=0.; e_[0].color=(.018,.15,.185,1); e_[1].position=.60; e_[1].color=(.002,.008,.014,1)
if 'test' in A:
    for f in A['test'].split(','): render(s,HERE+'/work/r/t_founders',int(f),int(f))
else: render(s,HERE+'/work/r/founders',int(A.get('a',0)),int(A.get('b',N-1)))
