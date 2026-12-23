"""city3.py: the opening and the ending, second build (photoreal). Same camera, clock, counts and captions as city.py.
real skies (Poly Haven), baked dunes with scanned ripples (terrain.py), his store as a 3D room made from the real photo, glass towers that are built floor by floor, 125 lit shops.
mode=open part=A (0-61) | mode=open part=C (94-203) | mode=end (0-103) | mode=cu (one still) | mode=sky* (sky only). RGBA through AgX; the two people are added in 2D (film2) at full quality, here they only throw shadows and reflections."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *; from nod import *
import numpy as np
A=args(); mode=A.get('mode','open'); SKY=mode.startswith('sky'); base=mode.replace('sky','') or 'open'; base={'':'open','_end':'end','_cu':'cu'}.get(base,base); PART=A.get('part','A' if base=='cu' else 'C')
s=reset(int(A.get('spp',72)),int(A.get('res',100)),alpha=not SKY); s.cycles.transparent_max_bounces=32; s.cycles.max_bounces=5; s.cycles.adaptive_threshold=.02; s.render.motion_blur_shutter=.42; random.seed(4); rng=np.random.default_rng(4); bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
cam=json.load(open(HERE+'/bl/cam_A.json')); NIGHT=base=='end'; DESERT=base=='cu' or (base=='open' and PART=='A'); CITY=not DESERT
F0,F1={'open':(0,61) if PART=='A' else (94,203),'end':(0,103),'cu':(0,0)}[base]; TT=lambda f: (f/30. if base!='end' else 20.+f/30.)
if SKY and base=='open': F0,F1=0,203
KF=list(range(F0-1,F1+2)); T1=3.42; ringR=lambda t: (lambda x: 330.*x**1.75+2600.*ss(x,.35,1.)*x)(max(0.,(t-T1)/2.15))                # the wave that turns sand into city, from their feet outwards
_tb=[(T1+i*.01,ringR(T1+i*.01)) for i in range(400)]
def wave_t(r): return next((t for t,R in _tb if R>=r),_tb[-1][0])
RR=(lambda f: ringR(TT(f))) if not NIGHT else (lambda f: 900.)
# ------------------------------------------------ time of day: which real sky (weights), sun lamp, exposure of each
#        day   set   dusk  night | sun: energy colour elevation azimuth(0 = behind the store, -90 = left) | haze 1/metres
TOD=[(0.,  dict(w=(1.,0,0,0),e=9.6,s=(1.,.78,.52),el=17.,az=-84.,hz=1/1900.)),
     (3.40,dict(w=(1.,0,0,0),e=9.6,s=(1.,.78,.52),el=16.,az=-80.,hz=1/1900.)),
     (3.95,dict(w=(.25,.75,0,0),e=5.6,s=(1.,.60,.31),el=9.,az=-60.,hz=1/2100.)),
     (4.40,dict(w=(0,1.,0,0),e=1.5,s=(1.,.42,.16),el=3.5,az=-40.,hz=1/2300.)),
     (4.85,dict(w=(0,.18,.82,0),e=.12,s=(1.,.35,.14),el=1.2,az=-34.,hz=1/2600.)),
     (5.45,dict(w=(0,0,.30,.70),e=.0,s=(1.,.3,.1),el=-3.,az=-30.,hz=1/3200.)),
     (6.10,dict(w=(0,0,.16,.84),e=0.,s=(1.,.3,.1),el=-6.,az=-30.,hz=1/3600.)),
     (99., dict(w=(0,0,.16,.84),e=0.,s=(1.,.3,.1),el=-6.,az=-30.,hz=1/3600.))]
GAIN=dict(day=(1.,1.,1.),set=(.50,.42,.36),dusk=(.115,.105,.115)); ZN,HN=(.0045,.0095,.030),(.050,.062,.098)                     # night: dark blue with the glow of the town along the horizon
def tod(t):
    for (a,p),(b,q) in zip(TOD,TOD[1:]):
        if t<=b: k=ss(t,a,b); return {c:(tuple(lerp(x,y,k) for x,y in zip(p[c],q[c])) if isinstance(p[c],tuple) else lerp(p[c],q[c],k)) for c in p}
    return TOD[-1][1]
sund=lambda d: Vector((math.sin(math.radians(d['az']))*math.cos(math.radians(d['el'])),math.cos(math.radians(d['az']))*math.cos(math.radians(d['el'])),math.sin(math.radians(max(1.,d['el'])))))
AZ=dict(day=-84.,set=-34.,dusk=-30.)                                  # where each sky's own sun sits
def skygroup(kind):
    """kind sky: direction -> colour (lighting + the picture). kind hz: the same but only the band above the horizon, blurred (haze colour)"""
    g=bpy.data.node_groups.new('g_'+kind,'ShaderNodeTree'); g.interface.new_socket('V',in_out='INPUT',socket_type='NodeSocketVector'); g.interface.new_socket('C',in_out='OUTPUT',socket_type='NodeSocketColor'); n=NT(g); gi=n.new('NodeGroupInput'); go=n.new('NodeGroupOutput'); acc=None
    for k,f_ in (('day','day'),('set','set'),('dusk','dusk2')):
        i={'day':0,'set':1,'dusk':2}[k]; r=math.radians(AZ[k]-126.); mp=n.new('ShaderNodeVectorRotate',rotation_type='Z_AXIS'); n.l.new(gi.outputs[0],mp.inputs['Vector']); mp.inputs['Angle'].default_value=r
        if kind=='sky': e=n.new('ShaderNodeTexEnvironment',interpolation='Cubic' if SKY else 'Linear'); e.image=bpy.data.images.load((HERE+'/bl/ext/hdri_%s/%s_puresky_4k.hdr'%((dict(day='syferfontein_18d_clear',set='qwantani_sunset',dusk='qwantani_dusk_2')[k],)*2)) if SKY else T+f'sky_{f_}.hdr',check_existing=True); n.l.new(mp.outputs[0],e.inputs[0]); c=e.outputs[0]
        else: x,y,z=n.xyz(mp.outputs[0]); a=n.m('ADD',.5,n.m('MULTIPLY',n.m('ARCTAN2',y,x),-.5/math.pi)); c=n.tex(T+f'hz_{f_}.hdr',n.cmb(a,.5,0.),cs='Linear Rec.709')
        if kind=='sky' and SKY: c=n.v('MINIMUM',c,(9.,9.,9.))
        if k=='day': zz=n.xyz(gi.outputs[0])[2] if kind=='sky' else None; warm=(1.42,1.13,.84); c=n.v('MULTIPLY',c,n.mix(n.ss(zz,.0,.30),warm,(1.,1.,1.)) if zz is not None else warm)
        c=n.v('MULTIPLY',c,GAIN[k]); c=n.v('SCALE',c,None,n.val(lambda f,i=i: tod(TT(f))['w'][i],KF)); acc=c if acc is None else n.v('ADD',acc,c)
    if kind=='sky':
        x,y,z=n.xyz(gi.outputs[0]); k=n.m('POWER',n.m('MAXIMUM',n.sub(1.,n.m('ABSOLUTE',z)),0.),5.5); nc=n.mix(k,ZN,HN)
    else: nc=n.mix(0.,HN,HN)
    acc=n.v('ADD',acc,n.v('SCALE',nc,None,n.val(lambda f: tod(TT(f))['w'][3],KF))); n.l.new(acc,go.inputs[0]); return g
GS=skygroup('sky')
w=NT(s.world); tc=w.new('ShaderNodeTexCoord'); gn=w.new('ShaderNodeGroup'); gn.node_tree=GS; x,y,z=w.xyz(tc.outputs['Generated']); w.l.new(w.cmb(x,y,w.m('MAXIMUM',z,.012) if not SKY else w.m('MAXIMUM',z,.004)),gn.inputs[0]); w.l.new(gn.outputs[0],w.n['Background'].inputs[0])
# ------------------------------------------------ camera (city.py's, so the plate still matches)
C=Vector((cam['C'][0],-cam['C'][2],cam['C'][1])); Rm=Matrix(cam['R']); toB=lambda v: Vector((v[0],-v[2],v[1])); right=toB(Rm.transposed()@Vector((1,0,0))); down=toB(Rm.transposed()@Vector((0,1,0))); fwd=toB(Rm.transposed()@Vector((0,0,1))); q0=Matrix((right,-down,-fwd)).transposed().to_quaternion(); PD=3.72; cf=cam['f']
at=lambda px,py: C+fwd*PD+right*((px-1080)/cf*PD)+down*((py-1920)/cf*PD)
cm=camera(cf/2160*36,clip=9000); cm.data.clip_start=.05; L0=cm.data.lens; LEADF=at(1500,1880); END_EYE=Vector((0,-118,58)); END_T=Vector((0,0,47)); L1=27.; LOG=[]
def setcam(f,e,q,lens): cm.location=e; cm.rotation_quaternion=q; cm.data.lens=lens; cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f); cm.data.keyframe_insert('lens',frame=f); LOG.append((f,list(e),[list(r) for r in q.to_matrix()],lens))
def pull(u,drift=0.): e=C.lerp(END_EYE,ein(u,1.15) if u<1 else 1); e.z=lerp(C.z,END_EYE.z,ein(u,1.5)); return e+Vector((drift*2.2,0,drift)),q0.slerp(look(END_EYE,END_T),ss(u,0,.8)),lerp(L0,L1,ss(u))
def shotA(t):
    k=eio(cl((t+.10)/1.42),2.15); k=k*.945+.055*cl(t/2.07); P0=Vector((12.2,-39.,4.3)); P1=LEADF+Vector((-.42,-2.42,.02)); e=P0.lerp(P1,k); e.z=lerp(P0.z,P1.z,cl(k*1.35)**.9)+.55*math.sin(math.pi*cl(k*1.1))*(1-k); tg=Vector((-.4,0,3.4)).lerp(LEADF+Vector((-.17,0,-.30)),ss(k,.30,.98)); return e,look(e,tg,-5*math.sin(math.pi*k)),lerp(33.,L0,ss(k))
if base in('open','cu'):
    for f in KF:
        t=f/30.
        if t<2.6: setcam(f,*shotA(max(0.,t)))
        else: x=t-3.13; setcam(f,*pull(eio(cl((x-.16)/2.55),2.35),.30*max(0,t-5.75)))
else:
    for f in KF: t=f/30.; setcam(f,*pull(cl(1-eio(cl((t-.72)/2.35),2.8)),.25*(1-min(1,t/.9))))
if base=='cu':
    e=LEADF+Vector((-.25,-1.9,.25)); tg=e+Vector((float(A.get('dx',-.30)),1.,float(A.get('dz',.13)))); [setcam(f,e,look(e,tg),float(A.get('ln',44))) for f in (0,1)]
def finish(folder):
    fs=[int(x) for x in A['f'].split(',')] if 'f' in A else list(range(int(A.get('a',F0)),int(A.get('b',F1))+1)); out=HERE+'/work/r/'+(A.get('out') or folder); os.makedirs(out,exist_ok=True); json.dump(LOG,open(HERE+f'/bl/campath3_{base}{PART if base=="open" else ""}.json','w'))
    for f in fs:
        if base=='open' and 62<=f<=93 and 'f' not in A: continue
        render(s,out,f,f)
if SKY: s.cycles.samples=24; s.render.use_motion_blur=False; s.cycles.use_denoising=False; finish('sky3_'+base); sys.exit()
if 'cam' in A: finish('x') if A['cam']=='r' else None; json.dump(LOG,open(HERE+f'/bl/campath3_{base}{PART if base=="open" else ""}.json','w')); sys.exit()
# ------------------------------------------------ sun
su=bpy.data.lights.new('sun','SUN'); su.angle=.011; so=bpy.data.objects.new('sun',su); bpy.context.collection.objects.link(so); so.rotation_mode='QUATERNION'
for f in KF: d=tod(TT(f)); su.energy=d['e']; su.color=d['s']; so.rotation_quaternion=(-sund(d)).to_track_quat('-Z','Y'); su.keyframe_insert('energy',frame=f); su.keyframe_insert('color',frame=f); so.keyframe_insert('rotation_quaternion',frame=f)
# ------------------------------------------------ haze: every surface fades into the colour the sky has behind it
GH=skygroup('hz')
def haze(g,sh,amt=1.,clip=None):
    ge=g.new('ShaderNodeNewGeometry'); vd=g.v('SCALE',ge.outputs['Incoming'],None,-1.); n=g.new('ShaderNodeGroup'); n.node_tree=GH; g.l.new(vd,n.inputs[0]); cd=g.new('ShaderNodeCameraData'); hz=g.val(lambda f: -tod(TT(f))['hz']*amt,KF); px,py,pz=g.xyz(ge.outputs['Position']); lowk=g.m('EXPONENT',g.m('MULTIPLY',g.m('MAXIMUM',pz,0.),-1/900.))
    k=g.sub(1.,g.m('EXPONENT',g.mul(cd.outputs['View Distance'],hz,lowk))); lp=g.new('ShaderNodeLightPath'); k=g.m('MULTIPLY',k,lp.outputs['Is Camera Ray']); r=g.shmix(k,sh,g.emit(n.outputs[0],1.)); g.out(r if clip is None else g.shmix(clip,r,g.new('ShaderNodeBsdfTransparent').outputs[0]))
# ------------------------------------------------ sand
def gridmesh(n):
    Z=np.load(T+f'terr_{n}.npz'); X,Y=np.meshgrid(Z['x'],Z['y']); z=Z['z']; m,k=z.shape; me=bpy.data.meshes.new(n); me.vertices.add(m*k); me.vertices.foreach_set('co',np.c_[X.ravel(),Y.ravel(),z.ravel()].astype(np.float32).ravel()); i=np.arange(m*k).reshape(m,k); f=np.c_[i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,1:].ravel(),i[1:,:-1].ravel()]; me.loops.add(len(f)*4); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*4,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); me.update(calc_edges=True); return me
def sandmat(near):
    m,g=newmat('sand_n' if near else 'sand'); b=g.n['Principled BSDF']; ge=g.new('ShaderNodeNewGeometry'); P=ge.outputs['Position']; x,y,z=g.xyz(P); nx,ny,nz=g.xyz(ge.outputs['Normal']); cd=g.new('ShaderNodeCameraData').outputs['View Distance']; P2=g.cmb(x,y,0.)
    W=g.rgb(g.tex(T+'warp.png',g.cmb(g.add(g.mul(x,1/120.),.5),g.add(g.mul(y,1/120.),.5)))); a=g.add(x,g.mul(g.sub(W[0],.5),3.)); c_=g.add(y,g.mul(g.sub(W[1],.5),3.)); th=math.radians(-28.); cs,sn=math.cos(th),math.sin(th); p=g.add(g.mul(a,cs),g.mul(c_,sn)); q=g.add(g.mul(a,-sn),g.mul(c_,cs))
    def rip(img,sz,ox=0.,oy=0.): return g.tex(HERE+f'/bl/ext/{img}/{img}_4K-JPG_Displacement.jpg',g.cmb(g.add(g.mul(p,1/sz),ox),g.sub(1.-oy,g.mul(q,1/sz)),0.),interp='Linear')
    big=g.noise(P2,.022,4.,.55); med=g.noise(P2,.35,4.,.6); fine=g.noise(P2,90.,2.,.6)
    slip=g.ss(nz,.885,.835)                                            # steep avalanche faces: smooth, no ripples
    if near: h1=g.mul(fine,.0016); hs=1.; h=h1; hv=.5
    else:
        r1=g.rgb(g.mix(W[2],rip('Ground097',1.45),rip('Ground098',1.85,.31,.115)))[0]; r2=g.rgb(g.tex(T+'rip_soft.png',g.cmb(g.mul(p,1/11.),g.mul(q,1/11.),0.)))[0]; r3=g.rgb(g.tex(T+'rip_soft.png',g.cmb(g.add(g.mul(p,1/47.),.37),g.add(g.mul(q,1/47.),.11),0.)))[0]; amp=g.mul(g.ss(med,.25,.62,.45,1.15),g.sub(1.,slip)); f1=g.m('EXPONENT',g.mul(cd,-1/55.)); f2=g.mul(g.ss(cd,6.,30.,.35,1.),g.m('EXPONENT',g.mul(cd,-1/330.)))
        h=g.add(g.mul(r1,.021,amp,f1),g.mul(r2,.060,amp,f2),g.mul(r3,.20,amp,g.m('EXPONENT',g.mul(cd,-1/900.))),g.mul(fine,.0014,f1)); hv=g.mix(f1,r2,r1); hv=g.rgb(hv)[0]
    bu=g.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=1.; bu.inputs['Distance'].default_value=1.; g.l.new(h,bu.inputs['Height']); g.l.new(bu.outputs[0],b.inputs['Normal'])
    col=g.mix(g.ss(big,.33,.68),(.665,.330,.112),(.800,.448,.180)); col=g.mix(g.mul(g.ss(med,.3,.7),.35),col,(.80,.50,.25)); col=g.mix(g.mul(slip,.30),col,(.78,.455,.20)); k=g.add(.80,g.mul(hv,.36)); col=g.v('SCALE',col,None,k); g.l.new(col,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.97; b.inputs['Specular IOR Level'].default_value=.12; b.inputs['Diffuse Roughness'].default_value=.6 if 'Diffuse Roughness' in b.inputs else 0
    return m,g,b,(x,y)
GROUND=[]
for n in (('mid','far','near') if not NIGHT else ()):
    me=gridmesh(n); m,g,b,(x,y)=sandmat(n=='near'); sh=b.outputs[0]
    haze(g,sh); me.materials.append(m); GROUND.append(obj(n,me))
# ------------------------------------------------ his store: the real photo folded into a real room (each pixel sits at its own depth), glass in front, plaster building round it
def relief(name,x0,x1,z0,z1,VP,D,room,holes,tables,m,step=.16):
    xv,zv=VP; xL,xR,zF,zC,d=room; xs=set(np.arange(x0,x1+1e-6,step))|{x0,x1}; zs=set(np.arange(z0,z1+1e-6,step))|{z0,z1}; e=.004
    for a,b_,c_,d_ in holes: xs|={a-e,a+e,b_-e,b_+e}; zs|={c_-e,c_+e,d_-e,d_+e}
    for a,b_,c_,d_,_ in tables: xs|={a-e,a+e,b_-e,b_+e}; zs|={c_-e,c_+e,d_-e,d_+e}
    xs=np.array(sorted(x for x in xs if x0<=x<=x1)); zs=np.array(sorted(z for z in zs if z0<=z<=z1)); X,Z=np.meshgrid(xs,zs); S=np.full(X.shape,9.)
    with np.errstate(divide='ignore',invalid='ignore'):
        for num,den in (((xL-xv),(X-xv)),((xR-xv),(X-xv)),((zF-zv),(Z-zv)),((zC-zv),(Z-zv))): q=num/den; S=np.where((q>0)&np.isfinite(q),np.minimum(S,q),S)
    S=np.clip(np.minimum(S,(D+d)/D),1.,None); inside=np.zeros(X.shape,bool)
    for a,b_,c_,d_ in holes: inside|=(X>a)&(X<b_)&(Z>c_)&(Z<d_)
    S=np.where(inside,S,1.)
    for a,b_,c_,d_,dp in tables: S=np.where((X>a)&(X<b_)&(Z>c_)&(Z<d_),1+dp/D,S)
    V=np.c_[(xv+(X-xv)*S).ravel(),((S-1)*D).ravel(),(zv+(Z-zv)*S).ravel()]; a,b_=X.shape; i=np.arange(a*b_).reshape(a,b_); F=np.c_[i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,1:].ravel(),i[1:,:-1].ravel()]; uv=np.c_[((X-x0)/(x1-x0)).ravel(),((Z-z0)/(z1-z0)).ravel()]; me=mesh(name,V.tolist(),F.tolist(),None,m); u=me.uv_layers.new(name='uv'); li=np.zeros(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',uv[li].astype(np.float32).ravel()); return me
def photomat(name,img,light=.55,objcol=False):
    """the camera sees the photo exactly as it is (inverse-AgX texture); as a light source it is only as bright as a lit shop"""
    m,g=newmat(name); g.n.remove(g.n['Principled BSDF']); t=g.tex(img,None,cs='Non-Color',ext='EXTEND'); c=t
    if objcol: c=g.mix(1.,c,g.new('ShaderNodeObjectInfo').outputs['Color'],'MULTIPLY')
    lp=g.new('ShaderNodeLightPath'); cl_=g.v('MINIMUM',c,(1.6,1.6,1.6)); c=g.mix(lp.outputs['Is Camera Ray'],g.v('SCALE',cl_,None,light),c); return m,g,g.emit(c,1.)
H=6.1; gm,g,e=photomat('geo',T+'front_geo_inv.exr',.8); haze(g,e,.5); XP=lambda p: (p-662)/147.55-5; ZP=lambda p: H-p/147.55
geo=obj('geo',relief('geo',-5.,5.,.0,H,(-.818,1.837),8.5,(-3.6,2.875,.36,3.86,7.4),[(XP(849),XP(1671),.36,ZP(291)),(XP(1752),XP(1988),.40,ZP(228))],[(XP(1060),XP(1293),.405,ZP(652),.30),(XP(1415),XP(1656),.43,ZP(688),.50)],gm))
m,g=newmat('pane'); g.n.remove(g.n['Principled BSDF']); tr=g.new('ShaderNodeBsdfTransparent'); gl=g.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.018; fr=g.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.5; lp=g.new('ShaderNodeLightPath'); g.out(g.shmix(g.mul(fr.outputs[0],.42,lp.outputs['Is Camera Ray']),tr.outputs[0],gl.outputs[0])); pane=obj('pane',quad('pane',XP(849),XP(1988),.36,ZP(291),-.014,m)); pane.visible_shadow=False
pm_,g=newmat('plaster'); b=g.n['Principled BSDF']; ge=g.new('ShaderNodeNewGeometry'); x,y,z=g.xyz(ge.outputs['Position']); n1=g.noise(ge.outputs['Position'],.9,6.,.62); n2=g.noise(ge.outputs['Position'],14.,5.,.7); st=g.noise(g.cmb(g.mul(x,2.6),g.mul(y,2.6),g.mul(z,.22)),1.,4.,.6); col=g.mix(g.ss(n1,.3,.72),(.50,.375,.245),(.66,.52,.36)); col=g.mix(g.mul(g.ss(st,.52,.78),.30),col,(.33,.24,.155)); col=g.mix(g.ss(z,1.3,.25,0.,.75),col,(.60,.335,.14)); g.l.new(col,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.93; b.inputs['Specular IOR Level'].default_value=.2; bu=g.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.012; bu.inputs['Strength'].default_value=.8; g.l.new(g.add(g.mul(n2,.7),n1),bu.inputs['Height']); g.l.new(bu.outputs[0],b.inputs['Normal']); haze(g,b.outputs[0])
def bbox(n,x0,x1,y0,y1,z0,z1,m,bev=.03): o=obj(n,box(n,x0,x1,y0,y1,z0,z1,m)); q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=2; return o
bbox('bld',-5.22,-5.0,.02,8.6,-1.5,H+.02,pm_); bbox('bld',5.0,5.22,.02,8.6,-1.5,H+.02,pm_); bbox('bld',-5.22,5.22,8.4,8.6,-1.5,H+.02,pm_); bbox('par',-5.34,5.34,-.10,8.72,H+.02,H+.40,pm_); [bbox(f'wing{i}',x-.13,x+.13,-.09,.4,-1.,H+.02,pm_) for i,x in enumerate((-5.12,5.12))]
# ------------------------------------------------ date palms, leaf by leaf
def palm(x,y,h,seed,z0=0.,sc=1.):
    r=np.random.default_rng(seed); K,n=int(h*11),22; bx,by=r.uniform(-.8,.8),r.uniform(-.4,.5); t=np.linspace(0,1,K+1)[:,None]; j=np.arange(n)[None]; an=2*np.pi*j/n; row=np.arange(K+1)[:,None]; sc_=np.abs(((j/n*7+.5*(row//3%2))%1)-.5)*2; lip=((row%3)/2.); rad=(.205-.045*t+.10*np.exp(-t*9))*(1+.17*lip*(1-sc_)); cx,cy=bx*t*t,by*t*t; V=np.stack([cx+rad*np.cos(an),cy+rad*np.sin(an),h*t+0*an-.4*(t<.001)],-1).reshape(-1,3); i=np.arange((K+1)*n).reshape(K+1,n); F=np.stack([i[:-1],np.roll(i[:-1],-1,1),np.roll(i[1:],-1,1),i[1:]],-1).reshape(-1,4); obj('trunk',mesh('tr',V.tolist(),F.tolist(),None,trunk),(x,y,z0),sc=(sc,)*3)
    top=np.array([bx,by,h]); VV=[];FF=[];CC=[]; nf=58; k0=0
    for q in range(nf):
        u=q/nf; dead=q>=nf-9; az=q*2.39996+r.normal(0,.12); el=np.radians(82-112*u**.92+r.normal(0,5)) if not dead else np.radians(-62+r.normal(0,8)); L=r.uniform(2.5,3.1)*(.72+.28*min(1,u*3)); d=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)]); side=np.array([-np.sin(az),np.cos(az),0.]); m_=60; tt=(np.arange(m_)+.5)/m_; bend=(1.15+.5*np.cos(el))*(.4 if dead else 1.)
        P=top+d*(L*tt)[:,None]+np.array([0,0,-1.])*(bend*L*.40*tt**2.2)[:,None]+side*(r.normal(0,.10)*L*tt**2)[:,None]; T_=np.gradient(P,axis=0); T_/=np.linalg.norm(T_,axis=1)[:,None]; S=np.cross(T_,np.array([0,0,1.])); S/=np.maximum(np.linalg.norm(S,axis=1),1e-3)[:,None]; N=np.cross(S,T_); prof=np.clip(np.minimum(tt/.16,1)*(1-.62*tt**2.6),.08,1)*.47*(L/2.9)
        base_=np.array([.055,.105,.022])*r.uniform(.75,1.35) if not dead else np.array([.30,.20,.10])*r.uniform(.7,1.2); base_=base_*(1 if u>.12 else 1.35)
        for sd in (-1,1):
            ph=np.radians(44+r.normal(0,7,m_)); lift=np.radians((24 if not dead else 5)+r.normal(0,8,m_)); D_=T_*np.cos(ph)[:,None]+(S*sd*np.cos(lift)[:,None]+N*np.sin(lift)[:,None])*np.sin(ph)[:,None]; l_=(prof*r.uniform(.86,1.1,m_))[:,None]; wv=np.cross(D_,N); wv/=np.maximum(np.linalg.norm(wv,axis=1),1e-3)[:,None]; w0=.0125; a0=P-wv*w0*.6; a1=P+wv*w0*.6; M_=P+D_*l_*.55+np.array([0,0,-1])*l_*.05; b0=M_-wv*w0; b1=M_+wv*w0; tip=P+D_*l_+np.array([0,0,-1.])*l_*.22; Q=np.stack([a0,a1,b1,b0,tip],1).reshape(-1,3); VV.append(Q); o=k0+np.arange(m_)*5; FF+=[*np.c_[o,o+1,o+2,o+3].tolist(),*np.c_[o+3,o+2,o+4].tolist()]; k0+=m_*5; CC.append(np.repeat((base_*r.uniform(.8,1.2,(m_,1)))[:, None],5,1).reshape(-1,3))
        w1=.022*(1-.8*tt)[:,None]; Q=np.concatenate([P-S*w1,P+S*w1]); VV.append(Q); o=k0+np.arange(m_-1); FF+=np.c_[o,o+1,o+1+m_,o+m_].tolist(); k0+=2*m_; CC.append(np.repeat((np.array([.17,.17,.055]) if not dead else np.array([.26,.17,.09]))[None],2*m_,0))
    V=np.concatenate(VV); CC=np.concatenate(CC); me=mesh('fr',V.tolist(),FF,None,leaf); at_=me.attributes.new('col','FLOAT_COLOR','POINT'); at_.data.foreach_set('color',np.c_[CC,np.ones(len(CC))].astype(np.float32).ravel()); obj('fronds',me,(x,y,z0),sc=(sc,)*3)
trunk,g=newmat('trunk'); b=g.n['Principled BSDF']; ge=g.new('ShaderNodeNewGeometry'); n1=g.noise(ge.outputs['Position'],9.,5.,.7); g.l.new(g.mix(g.ss(n1,.3,.7),(.105,.062,.034),(.29,.19,.115)),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.95; haze(g,b.outputs[0])
leaf,g=newmat('leaf'); b=g.n['Principled BSDF']; ca=g.attr('col').outputs['Color']; g.l.new(ca,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.42; b.inputs['Specular IOR Level'].default_value=.45; tl=g.new('ShaderNodeBsdfTranslucent'); g.l.new(g.mix(1.,ca,(1.5,1.6,.7),'MULTIPLY'),tl.inputs[0]); haze(g,g.shmix(.32,b.outputs[0],tl.outputs[0]))
PALMS=[(-8.6,-3.4,6.6,1,.25),(9.0,-2.4,7.4,2,.25),(-11.9,1.4,5.4,3,.2),(12.6,3.8,6.1,4,.3),(-15.5,9.,7.8,5,.2)]
PO=[]
if base!='cu' and not NIGHT:
    for a in PALMS: palm(*a[:4],z0=a[4]); PO+=[(o,a) for o in list(bpy.context.collection.objects)[-2:]]
# ------------------------------------------------ the two of them: only shadows and reflections here
pj=json.load(open(T+'ppl2.json')); MM=PD/cf
def shadowcard(name,px0,px1,foot,seqmode):
    m,g=newmat(name); g.n.remove(g.n['Principled BSDF']); t=g.new('ShaderNodeTexImage',extension='CLIP'); im=bpy.data.images.load(T+('ppl2/0001.png' if seqmode else 'ppl2/0203.png'),check_existing=False); t.image=im
    if seqmode: im.source='SEQUENCE'; t.image_user.frame_duration=204; t.image_user.frame_start=0; t.image_user.frame_offset=0; t.image_user.use_auto_refresh=True
    tr=g.new('ShaderNodeBsdfTransparent'); g.out(g.shmix(g.ss(t.outputs[1],.3,.7),tr.outputs[0],g.emit(g.v('SCALE',t.outputs[0],None,.7),1.))); w_=(px1-px0)*MM; hh=(pj['y1']-pj['y0'])*MM; zb=-(pj['y1']-3230)*MM; u0,u1=[(p-pj['x0'])/(pj['x1']-pj['x0']) for p in (px0,px1)]; o=obj(name,quad(name,-w_/2,w_/2,zb,zb+hh,0,m,((u0,0),(u1,0),(u1,1),(u0,1))),foot); o.visible_camera=False; return o
CARDS=[shadowcard('sV',430,1190,(-.60,-6.10,.02),base=='open'),shadowcard('sD',1190,1950,(.36,-6.14,.02),base=='open')]
for o in CARDS:
    o.visible_diffuse=False
    for f in KF:
        d=tod(TT(f)); az=d['az'] if d['e']>.2 else -8.; o.rotation_euler=(0,0,-math.radians(az)+(math.pi if False else 0)); o.keyframe_insert('rotation_euler',frame=f)
if base=='cu':
    for o in bpy.data.objects:
        if o.name.split('.')[0] in('geo','pane','bld','par','wing0','wing1','ac','tank','sV','sD'): o.hide_render=True
    for q,(x,y,h) in enumerate(((-9.5,14,6.8),(-13.2,19,7.6),(2.6,22,6.2))): palm(x,y,h,20+q)
# ------------------------------------------------ 1979: the one white tower in the haze
def tower79():
    m,g=newmat('t79'); b=g.n['Principled BSDF']; tc=g.new('ShaderNodeTexCoord'); x,y,z=g.xyz(tc.outputs['Object']); u=g.add(x,y); fu=g.m('FRACT',g.mul(u,1/3.)); fz=g.m('FRACT',g.mul(z,1/3.7)); win=g.mul(g.ss(g.m('ABSOLUTE',g.sub(fu,.5)),.36,.30),g.ss(g.m('ABSOLUTE',g.sub(fz,.5)),.38,.32)); g.l.new(g.mix(win,(.78,.75,.69),(.10,.11,.12)),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.6; haze(g,b.outputs[0]); o=obj('t79',box('t79',-15,15,-15,15,0,149,m),(-178,1240,0),(0,0,.5)); return o
if DESERT: tower79()
exec(open(HERE+'/bl/city3b.py').read()) if CITY and os.path.exists(HERE+'/bl/city3b.py') else None
finish({'open':'city3','end':'city3_end','cu':'city3_cu'}[base])
