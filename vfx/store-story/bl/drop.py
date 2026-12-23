"""The drop. scene=shatter (62 f) | spin (6 shoes) | tornado (76 f). Real cut-outs of his products as puffed 3D meshes."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *
import numpy as np
A=args(); SC=A['scene']; std=SC=='shatter'; s=reset(int(A.get('spp',56)),int(A.get('res',100)),look='None' if std else 'AgX - Medium High Contrast'); s.cycles.transparent_max_bounces=40; random.seed(11); rng=np.random.default_rng(5)
PR=json.load(open(T+'prod/index.json'))
def prodmat(n,em=.42):
    m=bpy.data.materials.new('p_'+n); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T+f'prod/{n}.png',check_existing=True); t.extension='EXTEND'
    L.new(t.outputs[0],b.inputs['Base Color']); L.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=em; b.inputs['Roughness'].default_value=.38; b.inputs['Coat Weight'].default_value=.35; b.inputs['Coat Roughness'].default_value=.18; L.new(t.outputs[1],b.inputs['Alpha']); return m
_c={}
def product(n,em=.42,flat=1.):
    """Puffed double-sided mesh, longest side 1, facing -y, upright in z."""
    if (n,em,flat) in _c: return _c[(n,em,flat)]
    z=np.load(T+f'prod/{n}.npz'); h=z['h']*flat; al=z['a']; R,C=h.shape; k=1./max(R,C); vid={}; v=[]; uv=[]; f=[]; fu=[]
    for side in (-1,1):
        for r in range(R):
            for c in range(C):
                if al[r,c]: vid[(side,r,c)]=len(v); v.append(((c-(C-1)/2)*k,side*h[r,c]*(1 if side<0 else .55),((R-1)/2-r)*k)); uv.append((c/(C-1),1-r/(R-1)))
        for r in range(R-1):
            for c in range(C-1):
                q=[(side,r,c),(side,r+1,c),(side,r+1,c+1),(side,r,c+1)]
                if all(x in vid for x in q): q=q if side<0 else q[::-1]; ids=[vid[x] for x in q]; f.append(tuple(ids)); fu+=[uv[i] for i in ids]
    me=mesh(n,v,f,fu,prodmat(n,em)); 
    for p in me.polygons: p.use_smooth=True
    _c[(n,em,flat)]=me; return me
def kf(o,f,loc=None,rot=None,sc=None):
    if loc is not None: o.location=loc; o.keyframe_insert('location',frame=f)
    if rot is not None: o.rotation_mode='QUATERNION'; o.rotation_quaternion=rot; o.keyframe_insert('rotation_quaternion',frame=f)
    if sc is not None: o.scale=(sc,)*3; o.keyframe_insert('scale',frame=f)
from mathutils import Quaternion
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
def rq(ax,a): return Quaternion(Vector(ax).normalized(),a)
def frame_loop(w,h,t,m,y):                                          # a rectangle of LED strip, like the one in his ceiling
    v=[];f=[]
    for (x0,x1,z0,z1) in ((-w/2,w/2,h/2-t,h/2),(-w/2,w/2,-h/2,-h/2+t),(-w/2,-w/2+t,-h/2,h/2),(w/2-t,w/2,-h/2,h/2)): b=len(v); v+=[(x0,0,z0),(x1,0,z0),(x1,0,z1),(x0,0,z1)]; f.append((b,b+1,b+2,b+3))
    return obj('loop',mesh('lp',v,f,None,m),(0,y,0))
names=PR['good']; hero=PR['hero']; import shoelib as SL
B0=28.916/2                                                        # frames per beat (30*60/124.5)
if SC=='shatter':
    N=58; LENS=35; cm=camera(LENS); hf=18/LENS; vf=hf*16/9; CY=-10.; GD=3.
    fr=emitmat('front',T+'lastframe.png',strength=1.); ed=mat('edge',(.6,.95,1.),.08,spec=.8,emit=(.45,.9,1.),strength=1.1); sh=json.load(open(T+'shards.json'))
    P=[]                                                            # shards: extruded polygons with the last frame on both faces
    for g in sh:
        p=g['p']; cx,cz=g['c']; n=len(p); W2=GD*hf; H2=GD*vf; X=lambda q:((q[0]-.5)*2*W2-cx_,0,(.5-q[1])*2*H2-cz_); cx_=(cx-.5)*2*W2; cz_=(.5-cz)*2*H2; th=.022
        v=[(X(q)[0],-th/2,X(q)[2]) for q in p]+[(X(q)[0],th/2,X(q)[2]) for q in p]; f=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        me=bpy.data.meshes.new('s'); me.from_pydata(v,[],f); u=me.uv_layers.new(name='uv'); 
        for po in me.polygons:
            for li in po.loop_indices: vi=me.loops[li].vertex_index%n; u.data[li].uv=(p[vi][0],1-p[vi][1])
        me.materials.append(fr); me.materials.append(ed)
        for po in me.polygons[2:]: po.material_index=1
        me.update(); P.append((obj('s',me,(cx_,CY+GD,cz_)),Vector((cx_,CY+GD,cz_)),g))
    IMP=Vector((.10,CY+GD,.35))
    tau=lambda f: (lambda x: .55*(1-math.exp(-x/.16))+.060*x)(f/30.)   # violent first frames, then almost frozen
    for o,c0,g in P:
        r=c0-IMP; d=r.length+.25; out=Vector((r.x,0,r.z)).normalized() if r.length>.01 else Vector((0,0,1)); 
        v=out*random.uniform(1.6,4.6)/(d**.35)+Vector((0,random.uniform(-6.5,1.8)*(1.1/(.5+d)),random.uniform(-.3,.5))); ax=(random.uniform(-1,1),random.uniform(-.3,.3),random.uniform(-1,1)); w=random.uniform(3,13)/(.5+math.sqrt(g['a']*40))
        for f in range(0,N+3): x=max(0,f-1); t=tau(x); kf(o,f,c0+v*t,rq(ax,w*t))
    for i in range(330):                                            # glass dust
        o=obj('d',mesh('d',[(0,0,.02),(.018,0,-.01),(-.015,0,-.012)],[(0,1,2)],None,ed)); v=Vector((random.gauss(0,1),random.uniform(-2.6,1.),random.gauss(0,1.5)))*random.uniform(1.,4.5); ax=(random.random(),random.random(),1); w=random.uniform(8,40); sc=random.uniform(.5,1.9)
        for f in range(0,N+3,2): t=tau(max(0,f-1)); kf(o,f,IMP+v*t*1.1,rq(ax,w*t),sc if f>0 else .001)
    warm=emitmat('warm',color=(1,.90,.72),strength=6,objcol=True); teal=emitmat('teal',color=(.05,.62,.72),strength=6,objcol=True); lime=emitmat('lime',color=(.72,1.,.12),strength=5,objcol=True)
    for i in range(12):
        y=-4+i*4.6; o=frame_loop(9.5,17,.16,(warm,warm,teal,warm,lime)[i%5],y); o.rotation_euler=(0,math.radians(i*7-10),0)
        for f in range(0,N+3): 
            b=max(0,f-1)/B0; e=math.exp(-(b-int(b))*2.6); v=.55+1.0*e+.8*math.exp(-abs(f-3-i*1.1)/1.6); o.color=(v,v,v,1); o.keyframe_insert('color',frame=f); o.rotation_euler=(0,math.radians(i*7-10+f*.35),0); o.keyframe_insert('rotation_euler',frame=f)
    HY=17.5; g2=lambda f:(lambda x: 1-math.exp(-x/.15))(max(0,f-1)/30.)
    for i in range(96):                                             # the shoes that were behind the glass
        n=SL.NAMES[(i*5)%len(SL.NAMES)]; ak=SL.ALL[n][i%len(SL.ALL[n])]; a=random.uniform(0,2*math.pi); y=random.uniform(-7.5,15); rr=random.uniform(1.15,1.9) if i%3 else random.uniform(2.1,4.2); tgt=Vector((rr*math.cos(a)*1.0,y,rr*math.sin(a)*1.55)); o=obj('p',SL.shoemesh(n,ak,1.02),(0,0,0)); a0=random.uniform(-.6,.6); w=random.uniform(-2.2,2.2); sc=random.uniform(.80,1.45); yw=random.uniform(-.45,.45); src=Vector((0,2.5,0)); dr=Vector((tgt.x,-1.2,tgt.z))*.05
        for f in range(0,N+3): k=g2(f); p_=src.lerp(tgt,k)+dr*(f/30.); kf(o,f,p_,rq((0,1,0),a0+w*tau(max(0,f-1))*1.6)@rq((0,0,1),yw*math.cos(1.7*tau(max(0,f-1))+i)),sc*min(1,.15+k*1.1)); dm_=max(.35,1.05-.032*max(0,p_.y+6)); o.color=(dm_,dm_,dm_,1); o.keyframe_insert('color',frame=f)
    # hero sandal: the full 7362 frame as a flat relief that lands exactly on the footage framing
    HD=2.6; hw=HD*hf; hh=HD*vf; I=PR['heroframe']; hm=product('crossh',.95,.35); ho=obj('hero',hm); L_=max(I['w'],I['h']); S=L_/1080*2*hw; cxh=((I['x']+I['w']/2)/1080-.5)*2*hw; czh=(.5-(I['y']+I['h']/2)/1920)*2*hh
    for f in range(0,N+3): 
        k=eio(cl((f-20)/38.),2.2); kf(ho,f,(cxh,HY,czh),rq((.25,.1,1),(1-k)*-2.3),S)
    CE=Vector((0,HY-HD,0))
    for f in range(0,N+3):
        x=max(0,f-1); u=.13*ss(x,0,16)+.12*ss(x,8,44)+.75*ein(cl((x-40)/(N-3-40.)),2.4); y=lerp(CY,CE.y,cl(u)); sw=math.sin(math.pi*cl(x/55.)); e=Vector((.55*sw*(1 if x<60 else 0),y,-.35*sw)); 
        cm.location=e; cm.rotation_quaternion=look(e,e+Vector((-.055*sw,1,.03*sw)),-15*math.sin(math.pi*ss(x,2,56))); cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f)
    area((-5,-6,6),(math.radians(50),0,math.radians(-35)),5,700,(1,.93,.82)); area((5,2,5),(math.radians(50),0,math.radians(50)),5,600,(.6,.9,1.)); area((0,12,8),(math.radians(20),0,0),8,900)
    F=(1,N)
if SC=='spin':
    L_=PR['spin']; F0=[round(i*B0/2*1.0) for i in range(len(L_)+1)]; N=F0[-1]; cm=camera(50)
    cols=[(.90,.52,.02),(.015,.28,.33),(.82,.13,.10),(.045,.10,.46),(.86,.78,.66),(.70,.05,.22),(.90,.52,.02),(.015,.28,.33)]
    for i,n in enumerate(L_):
        X=i*60.; m=mat(f'bg{i}',cols[i%8],.55); a,b=F0[i],F0[i+1]
        v=[];fc=[];K=22
        for j in range(K+1):                                       # cyclorama sweep
            t=j/K; 
            if t<.4: p=(-9+ t/.4*9.,-1.25)
            elif t<.6: q=(t-.4)/.2*math.pi/2; p=(0+2.5*math.sin(q),-1.25+2.5*(1-math.cos(q)))
            else: p=(2.5,1.25+(t-.6)/.4*12)
            v+=[(X-14,p[0],p[1]),(X+14,p[0],p[1])]
        fc=[(2*j,2*j+1,2*j+3,2*j+2) for j in range(K)]; me=mesh('cyc',v,fc,None,m); 
        for p in me.polygons: p.use_smooth=True
        obj('cyc',me); o=obj('p',product(n,.30)); sg=1 if i%2 else -1; S=PR['size'].get(n,2.25)*1.34
        for f in range(a,b+2):
            x=cl((f+1-a)/(b-a)); an=lerp(-1.25,1.25,.5+.5*math.copysign(abs(2*x-1)**1.9,2*x-1))*sg; kf(o,f+1,(X,-2.2,.12+.10*math.sin(x*3)),rq((.12*sg,0,1),an),S*(1+.10*(1-abs(2*x-1))))
        for f in range(a,b): x=(f-a)/(b-a); e=Vector((X+.35*sg*(x-.5),-8.4+.8*x,.25)); cm.location=e; cm.rotation_quaternion=look(e,(X,-2.2,.05),4*sg*(x-.5)); cm.keyframe_insert('location',frame=f+1); cm.keyframe_insert('rotation_quaternion',frame=f+1)
        area((X-3.5,-6,4.5),(math.radians(48),0,math.radians(-32)),3,420,(1,.96,.9)); area((X+4,-4,2),(math.radians(75),0,math.radians(60)),2.5,160,(.8,.9,1)); area((X,-1,5),(math.radians(10),0,0),2,160)
    for fc in (cm.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if hasattr(cm.animation_data.action,'layers') else cm.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation='CONSTANT'
    s.render.use_motion_blur=False; F=(1,N)
if SC=='tornado':
    N=78; cm=camera(30); fm=mat('floor',(.022,.030,.036),.07,spec=.6); obj('floor',quad('q',-80,80,-80,80,0,fm),(0,0,0),(math.radians(-90),0,0))
    dm=emitmat('lead',T+'leadH/0001.png',strength=1.55,seq=(1,80,0),alpha=True); W0,H0_=PR['leadH']; ht=PR['leadHt']; wd=ht*W0/H0_; D=obj('lead',quad('d',-wd/2,wd/2,-PR['leadOff'],ht-PR['leadOff'],0,dm))
    warm=emitmat('warm',color=(1,.90,.72),strength=5,objcol=True); lp=frame_loop(3.1,3.1,.035,warm,0); lp.rotation_euler=(math.radians(90),0,0); lp.location=(0,0,.012)
    lime=emitmat('lime',color=(.50,1.,.03),strength=2.6,objcol=True); wt=emitmat('wt',color=(1,1,1),strength=5,objcol=True)
    RC=Vector((0,0,2.92)); RR=.74; M=120
    # logo: three arcs with a dot between each (his ring), shoes land on it, then it ignites
    arcs=[(98.6,187),(214,309),(339,428)]; dots=[98.6,214,339]
    ringo=[]
    for a0,a1 in arcs:
        c=bpy.data.curves.new('arc','CURVE'); c.dimensions='3D'; c.bevel_depth=.034; sp=c.splines.new('POLY'); q=[math.radians(lerp(a0,a1,i/24)) for i in range(25)]; sp.points.add(24)
        for i,t in enumerate(q): sp.points[i].co=(RR*math.cos(t),0,RR*math.sin(t),1)
        c.materials.append(lime); o=bpy.data.objects.new('arc',c); bpy.context.collection.objects.link(o); o.location=RC; ringo.append(o)
    for t in dots: bpy.ops.mesh.primitive_uv_sphere_add(radius=.092,location=RC+Vector((RR*math.cos(math.radians(t)),0,RR*math.sin(math.radians(t)))),segments=24,ring_count=12); o=bpy.context.object; o.data.materials.append(lime); ringo.append(o)
    for o in ringo:
        for f,v in ((1,0),(54,0),(57,2.6),(62,1.0),(N,1.15)): o.color=(v,v,v,1); o.keyframe_insert('color',frame=f); kf(o,f,sc=.001 if v==0 else 1.)
    for i in range(M):
        n=names[(i*7)%len(names)]; o=obj('p',product(n,.5)); h0=random.uniform(.10,3.9); r0=.80+.36*h0*random.uniform(.8,1.25)+random.uniform(0,.5); a0=random.uniform(0,2*math.pi); w=random.uniform(.8,1.15)*(5.2/(.9+r0*.55)); sc=random.uniform(.26,.46); ta=math.radians(360*i/M); jit=random.uniform(-.05,.05); dl=random.uniform(0,6); ax=(random.uniform(-.6,.6),random.uniform(-.6,.6),1); wr=random.uniform(-6,6); up=random.uniform(.25,.7)
        for f in range(0,N+2):
            t=f/30.; th=a0+w*(t+.35*t*t); hh=.15+(h0+up*t*1.3)%4.0; rr=(.80+.36*hh)*(r0/(.80+.36*h0)); p=Vector((rr*math.cos(th),rr*math.sin(th),hh)); q=rq(ax,wr*t+a0)
            k=eio(cl((f-34-dl)/15.),2.6); T1=RC+Vector((RR*math.cos(ta+jit),jit*2,RR*math.sin(ta+jit))); 
            if k>0: rad=lerp(rr,0,k); p=p.lerp(T1,k)+Vector((0,-.6*math.sin(math.pi*k),0)); q=q.slerp(rq((0,1,0),-(ta-math.pi/2)),k)
            g=1. if f<53 else max(.001,1-(f-53)/4.); kf(o,f,p,q,lerp(sc,.20,k)*g*min(1,(f+2)/5.))
    fl=bpy.data.lights.new('fl','POINT'); fl.color=(.75,1.,.3); fl.shadow_soft_size=.8; flo=bpy.data.objects.new('fl',fl); bpy.context.collection.objects.link(flo); flo.location=RC+Vector((0,-.6,0))
    for f,v in ((1,0),(53,0),(56,900),(63,170),(N,190)): fl.energy=v; fl.keyframe_insert('energy',frame=f)
    for f in range(0,N+2):
        x=f/N; az=math.radians(lerp(-62,0,eout(cl(f/50.),2.2))); R=lerp(4.7,3.25,ss(x,0,.62)); z=lerp(.35,1.05,ss(x,0,.7)); e=Vector((R*math.sin(az),-R*math.cos(az),z)); tg=Vector((0,0,lerp(1.45,1.72,ss(x,0,.6)))); 
        k=ein(cl((f-60)/(N-60.)),2.2); e=e.lerp(RC+Vector((0,-1.27,0)),k); tg=tg.lerp(RC,ss(k,0,.8)); cm.location=e; cm.rotation_quaternion=look(e,tg,lerp(-9,0,eout(cl(f/50.)))); cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f)
        D.rotation_euler=(0,0,math.atan2(e.x,-e.y) if k<.02 else 0); D.keyframe_insert('rotation_euler',frame=f)
        b=max(0,f)/B0; v=.6+1.3*math.exp(-(b-int(b))*2.4); lp.color=(v,v,v,1); lp.keyframe_insert('color',frame=f)
    for l in (area((-3.4,-3.6,4.2),(math.radians(48),0,math.radians(-42)),2.5,330,(1,.93,.82)),area((3.6,.8,3.2),(math.radians(72),0,math.radians(100)),2.5,330,(.35,.85,1.)),area((0,4,4),(math.radians(-50),0,0),4,330,(.4,.9,1.)),area((0,-5,1.2),(math.radians(86),0,0),2.5,120,(1,.95,.88))): l.visible_glossy=False; l.visible_camera=False
    wn=s.world.node_tree.nodes; wl=s.world.node_tree.links; tc=wn.new('ShaderNodeTexCoord'); sx=wn.new('ShaderNodeSeparateXYZ'); rp=wn.new('ShaderNodeValToRGB'); wl.new(tc.outputs['Generated'],sx.inputs[0]); wl.new(sx.outputs[2],rp.inputs[0]); wl.new(rp.outputs[0],wn['Background'].inputs[0]); e_=rp.color_ramp.elements; e_[0].position=0.; e_[0].color=(.016,.13,.16,1); e_[1].position=.55; e_[1].color=(.002,.007,.012,1)
    F=(1,N)
print('N',N)
if 'test' in A:
    for f in A['test'].split(','): render(s,HERE+f'/work/r/t_{SC}',int(f),int(f))
else: render(s,HERE+f'/work/r/{SC}2',int(A.get('a',F[0])),int(A.get('b',F[1])))
