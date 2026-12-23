"""Exactly 50,000 people (200 x 250). Queue of 29, the lead is number 30, camera shoots up, the crowd is his portrait. reel frames 261-396."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *
import numpy as np
A=args(); s=reset(int(A.get('spp',48)),int(A.get('res',100))); s.render.use_persistent_data=False; s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; F0,F1=261,398; col=np.load(T+'crowd3.npy').astype(np.float32)/255; NX,NY=200,250; SY=1.42
lin=np.where(col<=.04045,col/12.92,((col+.055)/1.055)**2.4)
CI,RI=118,176                                                   # his cell: over the heart
def pos(c,r): return ((c-CI)*1.,-(r-RI)*SY,0.)                    # his cell is the origin
V=[pos(c,r) for r in range(NY) for c in range(NX)]; me=mesh('pts',V,[]); assert len(V)==50000; print('people',len(V))
at=me.attributes.new('col','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.c_[lin.reshape(-1,3),np.ones(50000)].astype(np.float32).ravel())
rng=np.random.default_rng(3); d=np.array([math.hypot(v[0],v[1]) for v in V]); r=(d/260.)**.62+rng.random(50000)*.05; idx=lambda c,rr: rr*NX+c
for c in range(CI-29,CI): r[idx(c,RI)]=-9
r[idx(CI,RI)]=99
for i,v in enumerate(V):
    if -16<v[1]<-.4 and abs(v[0])<1.3-v[1]*.75: r[i]+=.46*(1-abs(v[1]+5)/12.)                 # nobody walks into the lens while it lifts off
at=me.attributes.new('r','FLOAT','POINT'); at.data.foreach_set('value',r.astype(np.float32)); at=me.attributes.new('rot','FLOAT','POINT'); at.data.foreach_set('value',(rng.random(50000)*.9-.45).astype(np.float32))
# one person: legs, coat, shoulders, head (lathe profile, ~ 200 tris)
def lathe(pr,n=10,sx=1.,sy=1.):
    v=[];f=[]
    for z,rad in pr: v+=[(rad*sx*math.cos(2*math.pi*i/n),rad*sy*math.sin(2*math.pi*i/n),z) for i in range(n)]
    for j in range(len(pr)-1): f+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    f.append(tuple(range((len(pr)-1)*n,len(pr)*n))); return v,f
pm=bpy.data.materials.new('person'); pm.use_nodes=True; n=pm.node_tree.nodes; l=pm.node_tree.links; at=n.new('ShaderNodeAttribute'); at.attribute_type='INSTANCER'; at.attribute_name='col'; b=n['Principled BSDF']; b.inputs['Roughness'].default_value=.55; mxn=n.new('ShaderNodeMix'); mxn.data_type='RGBA'; mxn.inputs[7].default_value=(.60,.60,.58,1); l.new(at.outputs['Color'],mxn.inputs[6]); l.new(mxn.outputs[2],b.inputs['Base Color']); l.new(mxn.outputs[2],b.inputs['Emission Color'])
for f_,v_ in ((F0,1.),(326,1.),(356,0.)): mxn.inputs[0].default_value=v_; mxn.inputs[0].keyframe_insert('default_value',frame=f_)              # plain white mannequins at eye level; from above they take on his colours
pass; es=b.inputs['Emission Strength']; es.default_value=.22; es.keyframe_insert('default_value',frame=316); es.default_value=1.25; es.keyframe_insert('default_value',frame=352)
def person_mesh():                                                    # smooth mannequin: skeleton + skin + one subdivision (legs, arms, shoulders, neck, head)
    J=dict(hip=(0,0,.93,.150,.115),bel=(0,.005,1.10,.140,.105),che=(0,.0,1.30,.172,.120),nek=(0,.012,1.475,.056,.056),jaw=(0,-.005,1.565,.078,.088),hea=(0,-.005,1.680,.092,.104),top=(0,0,1.775,.050,.058))
    for sd,q in ((-1,'l'),(1,'r')): J.update({q+'h':(sd*.088,0,.86,.090,.095),q+'k':(sd*.098,-.012*sd,.48,.062,.066),q+'a':(sd*.105,.01,.095,.044,.050),q+'t':(sd*.118,-.13,.040,.040,.032),q+'s':(sd*.185,.0,1.390,.066,.062),q+'e':(sd*.248,.022,1.115,.045,.045),q+'w':(sd*.252,-.045,.885,.034,.036),q+'f':(sd*.246,-.070,.790,.030,.036)})
    K=list(J); E=[('hip','bel'),('bel','che'),('che','nek'),('nek','jaw'),('jaw','hea'),('hea','top')]
    for q in 'lr': E+=[('hip',q+'h'),(q+'h',q+'k'),(q+'k',q+'a'),(q+'a',q+'t'),('che',q+'s'),(q+'s',q+'e'),(q+'e',q+'w'),(q+'w',q+'f')]
    me=bpy.data.meshes.new('sk'); me.from_pydata([J[k][:3] for k in K],[(K.index(a),K.index(b)) for a,b in E],[]); o=bpy.data.objects.new('sk',me); bpy.context.collection.objects.link(o); m=o.modifiers.new('s','SKIN'); m.branch_smoothing=.6; m.use_smooth_shade=True
    if not me.skin_vertices: bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.mesh.customdata_skin_add()
    for i,k in enumerate(K): v=me.skin_vertices[0].data[i]; v.radius=J[k][3:]; v.use_root=(k=='hip')
    sb=o.modifiers.new('u','SUBSURF'); sb.levels=2; sb.render_levels=2; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); r_=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); r_.materials.clear(); r_.materials.append(pm); print('person faces',len(r_.polygons)); return r_
P=obj('person',person_mesh(),(0,0,-50)); P.hide_render=True
for p in P.data.polygons: p.use_smooth=True
g=bpy.data.node_groups.new('g','GeometryNodeTree'); g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('T',in_out='INPUT',socket_type='NodeSocketFloat'); g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry')
N=g.nodes; L=g.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput'); mp=N.new('GeometryNodeMeshToPoints'); ip=N.new('GeometryNodeInstanceOnPoints'); oi=N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value=P; oi.inputs['As Instance'].default_value=True
na=N.new('GeometryNodeInputNamedAttribute'); na.data_type='FLOAT'; na.inputs[0].default_value='r'; nb=N.new('GeometryNodeInputNamedAttribute'); nb.data_type='FLOAT'; nb.inputs[0].default_value='rot'
su=N.new('ShaderNodeMath'); su.operation='SUBTRACT'; mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs['From Max'].default_value=.10; cx=N.new('ShaderNodeCombineXYZ')
L.new(gi.outputs[0],mp.inputs[0]); L.new(mp.outputs[0],ip.inputs['Points']); L.new(oi.outputs['Geometry'],ip.inputs['Instance']); vt=N.new('ShaderNodeValue'); vt.name='T'; L.new(vt.outputs[0],su.inputs[0]); L.new([x for x in na.outputs if x.enabled][0],su.inputs[1]); L.new(su.outputs[0],mr.inputs['Value']); L.new(mr.outputs[0],ip.inputs['Scale']); L.new([x for x in nb.outputs if x.enabled][0],cx.inputs[2]); L.new(cx.outputs[0],ip.inputs['Rotation']); L.new(ip.outputs[0],go.inputs[0])
O=obj('crowd',me); md=O.modifiers.new('gn','NODES'); md.node_group=g; key=[i.identifier for i in g.interface.items_tree if i.name=='T'][0]
def T_(f,v): vt.outputs[0].default_value=v; vt.outputs[0].keyframe_insert('default_value',frame=f)
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
T_(F0,0.0); T_(313,0.0); T_(362,1.27)
fm=mat('floor',(.028,.030,.034),.12,spec=.5); obj('floor',quad('q',-700,700,-700,700,0,fm),(0,0,0),(math.radians(-90),0,0))
# the lead, live cut-out, 1.78 m tall at his cell; fades to his own coloured figure once the camera is above him
W0,H0_=194,524; ht=2.06; wd=ht*W0/H0_; dm=emitmat('lead',T+'lead30b/0261.png',strength=1.0,seq=(261,80,260),alpha=True,kinv=True); D=obj('lead',quad('d',-wd/2,wd/2,-.08,ht-.08,0,dm),(0,-.16,0))
fj=json.load(open(T+'lead30.json')); fz=lambda f: fj[0][int(cl(f-261,0,79))]; fx=lambda f: fj[1][int(cl(f-261,0,79))]
for f in range(F0-1,F1+2): D.location=(-(fx(f)/388*wd-wd/2)*.55,-.16,-(ht*(1-fz(f)/1048)-.08)+.004); D.keyframe_insert('location',frame=f)          # feet stay planted in the ring
yl=emitmat('y',color=(1.,.70,.012),strength=1.05); ring=[]; 
bpy.ops.mesh.primitive_torus_add(major_radius=.70,minor_radius=.024,location=(0,0,.03),major_segments=64); Rg=bpy.context.object; Rg.data.materials.append(yl)
num=obj('n30',text('30',1.0,yl,extrude=.04),(0,.02,2.42),(math.pi/2,0,0))
# numbers over the 29 in front of him
wm=emitmat('wm',color=(1,1,1),strength=1.6)
for q in range(1,30): 
    if q%1==0: obj('nn',text(str(q),.34,wm),(q-30,0,2.12),(math.pi/2,0,0))
for o,f0 in ((D,342),(num,332)):
    o.scale=(1,1,1); o.keyframe_insert('scale',frame=f0); o.scale=(.001,.001,.001); o.keyframe_insert('scale',frame=f0+4)
sp=bpy.data.lights.new('s','SPOT'); sp.energy=1500; sp.spot_size=.35; sp.color=(1,.85,.55); so=bpy.data.objects.new('s',sp); bpy.context.collection.objects.link(so); so.location=(0,-1.2,9); so.rotation_euler=(math.radians(8),0,0)
su=bpy.data.lights.new('sun','SUN'); su.energy=2.6; su.angle=.08; sn=bpy.data.objects.new('sun',su); bpy.context.collection.objects.link(sn); sn.visible_glossy=False; sn.rotation_euler=(math.radians(38),math.radians(-28),0)
ar=area((-14,-7,5),(math.radians(62),0,0),20,1100,(.75,.88,1.),4); ar.visible_glossy=False; ar.visible_camera=False; ar.data.keyframe_insert('energy',frame=316); ar.data.energy=0; ar.data.keyframe_insert('energy',frame=338)
wn=s.world.node_tree.nodes; wl=s.world.node_tree.links; tc=wn.new('ShaderNodeTexCoord'); sx=wn.new('ShaderNodeSeparateXYZ'); rp=wn.new('ShaderNodeValToRGB'); wl.new(tc.outputs['Generated'],sx.inputs[0]); wl.new(sx.outputs[2],rp.inputs[0]); wl.new(rp.outputs[0],wn['Background'].inputs[0]); e_=rp.color_ramp.elements; e_[0].position=0.; e_[0].color=(.012,.075,.095,1); e_[1].position=.34; e_[1].color=(.002,.005,.009,1)
cm=camera(35); cxw=-(CI-99.5); cyw=(RI-124.5)*SY; TOP=Vector((cxw,cyw,0)); LENS=40; DTOP=100/(18/LENS)*1.0
for f in range(F0-1,F1+2):
    x=(f-F0)/30.; a=eout(cl(x/.95),3.2); e0=Vector((lerp(-31,.05,a),lerp(-2.3,-2.95,a),lerp(1.35,.95,a)-.05*ss(x,.9,1.7))); e0.y+=.35*ss(x,.9,1.75); t0=Vector((e0.x*(1-a)*.0+lerp(-24,0,a),0,lerp(1.2,1.30,a)))
    u=eio(cl((x-1.68)/1.95),3.0); pull=1.055-.055*ss(x,3.2,4.5)                               # boom-up starts on "and now the company"
    eT=Vector((TOP.x,TOP.y-14*(1-ss(u,.5,1)),DTOP*pull)); h=math.exp(lerp(math.log(max(.3,e0.z+1.)),math.log(eT.z),u))-1.*(1-u); e=Vector((lerp(e0.x,eT.x,ss(u,.25,1)),lerp(e0.y,eT.y,ss(u,.15,1)),h))
    q0=look(e0,t0,-3*(1-a)); q1=Matrix(((1,0,0),(0,1,0),(0,0,1))).to_quaternion(); q=q0.slerp(q1,ss(u,.05,.62)); 
    if u>0: q=q@Matrix.Rotation(math.radians(-16*math.sin(math.pi*ss(u))),4,'Z').to_quaternion()
    cm.location=e; cm.rotation_quaternion=q; cm.data.lens=lerp(34,LENS,ss(u)); cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f); cm.data.keyframe_insert('lens',frame=f)
if 'test' in A:
    for f in A['test'].split(','): render(s,HERE+'/work/r/t_crowd',int(f),int(f))
else: render(s,HERE+'/work/r/'+(A.get('out') or 'crowd2'),int(A.get('a',F0)),int(A.get('b',F1)))
