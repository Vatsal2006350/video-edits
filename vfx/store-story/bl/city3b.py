# city3b.py: runs inside city3.py. the sand drains away, 125 lit shops, streets, towers that are built floor by floor
PL=json.load(open(T+'plan.json')); TV=lambda g: g.val(lambda f: TT(f),KF)
def gngroup(name): g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry'); n=NT(g); return g,n,n.new('NodeGroupInput'),n.new('NodeGroupOutput')
if not NIGHT:                                                         # behind the wave the sand sinks through the floor; the last of it lies about in patches
    g,n,gi,go=gngroup('flat'); ps=n.new('GeometryNodeInputPosition'); x,y,z=n.xyz(ps.outputs[0]); r_=n.m('SQRT',n.add(n.mul(x,x),n.m('POWER',n.add(y,6.),2.))); k=n.ss(n.sub(n.val(RR,KF),r_),-5.,n.add(12.,n.mul(r_,.10))); st=n.new('GeometryNodeSetPosition'); n.l.new(gi.outputs[0],st.inputs['Geometry']); n.l.new(n.cmb(0.,0.,n.mul(n.add(z,.55),k,-1.)),st.inputs['Offset']); n.l.new(st.outputs[0],go.inputs[0])
    for o in GROUND: o.modifiers.new('f','NODES').node_group=g
    fh_=int(wave_t(34)*30)
    if fh_>=F0: GROUND[2].hide_render=False; GROUND[2].keyframe_insert('hide_render',frame=fh_-1); GROUND[2].hide_render=True; GROUND[2].keyframe_insert('hide_render',frame=fh_)
    for o,a in PO:
        t0=wave_t(math.hypot(a[0],a[1]+6))
        for f in KF: k=cl((TT(f)-t0-.05)/.30); o.location=(a[0],a[1],a[4]-(a[2]+3.4)*k*k); o.keyframe_insert('location',frame=f)
# ------------------------------------------------ floor of the square: dark polished granite
def disc(name,cx,cy,r,z,m,n=160): return obj(name,mesh(name,[(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n),z) for i in range(n)],[tuple(range(n))],None,m))
m,g=newmat('granite'); b=g.n['Principled BSDF']; ge=g.new('ShaderNodeNewGeometry'); x,y,z=g.xyz(ge.outputs['Position']); q=g.cmb(g.mul(x,1/1.2),g.mul(y,1/1.2)); GR='/bl/ext/Granite001A/Granite001A_2K-JPG_'; c=g.tex(HERE+GR+'Color.jpg',g.cmb(g.mul(x,.42),g.mul(y,.42)),cs='sRGB'); ro=g.rgb(g.tex(HERE+GR+'Roughness.jpg',g.cmb(g.mul(x,.42),g.mul(y,.42))))[0]; wn_=g.white(g.cmb(g.m('FLOOR',g.mul(x,1/1.2)),g.m('FLOOR',g.mul(y,1/1.2)))); jx=g.m('ABSOLUTE',g.sub(g.m('FRACT',g.mul(x,1/1.2)),.5)); jy=g.m('ABSOLUTE',g.sub(g.m('FRACT',g.mul(y,1/1.2)),.5)); jo=g.ss(g.m('MAXIMUM',jx,jy),.4935,.4965)
c=g.mix(1.,c,(.40,.36,.33),'MULTIPLY'); c=g.v('SCALE',c,None,g.add(.90,g.mul(wn_.outputs['Value'],.2))); g.l.new(g.mix(jo,c,(.02,.018,.016)),b.inputs['Base Color']); g.l.new(g.add(.085,g.mul(ro,.16),g.mul(wn_.outputs['Value'],.015),g.mul(jo,.4)),b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value=.55
nx=g.v('ADD',ge.outputs['Normal'],g.v('SCALE',g.v('SUBTRACT',wn_.outputs['Color'],(.5,.5,.5)),None,.0016)); g.l.new(g.v('NORMALIZE',nx),b.inputs['Normal']); haze(g,b.outputs[0]); disc('plaza',0,-44,93,0.,m)
# ------------------------------------------------ town floor
NG=lambda g,a=4.45,b_=5.2: g.val(lambda f: ss(TT(f),a,b_)*(1. if not NIGHT else lerp(1.,.10,ss(f/30.,.35,1.15))),KF)
m,g=newmat('town'); b=g.n['Principled BSDF']; tc=g.new('ShaderNodeUVMap'); c=g.tex(T+'ground_col.jpg',tc.outputs[0],cs='sRGB'); g.l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.72; g.l.new(g.v('SCALE',g.tex(T+'ground_glow.jpg',tc.outputs[0],cs='sRGB'),None,g.mul(NG(g),2.4)),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1.; haze(g,b.outputs[0]); m.cycles.emission_sampling='NONE'; obj('town',mesh('town',[(-480,10,-.03),(480,10,-.03),(480,1290,-.03),(-480,1290,-.03)],[(0,1,2,3)],((0,0),(1,0),(1,1),(0,1)),m))
m,g=newmat('outer'); b=g.n['Principled BSDF']; b.inputs['Base Color'].default_value=(.19,.145,.10,1); b.inputs['Roughness'].default_value=.9; haze(g,b.outputs[0]); obj('outer',mesh('outer',[(-7000,-3000,-.07),(7000,-3000,-.07),(7000,9000,-.07),(-7000,9000,-.07)],[(0,1,2,3)],None,m))
# ------------------------------------------------ shops: 13 columns, 125 numbered + his
R=50.; NC=13; FL=[15,15,13,11,6,2,2,2,6,11,13,15,15]; assert sum(FL)==126; SW,FH=10.,7.1; DA=(SW+.75)/R; CC=6; Zf=4.35
def inmat(i,k,alpha=False):
    m,g=newmat(f'in{i}'); g.n.remove(g.n['Principled BSDF']); t=g.tex(T+(f'shop{i}_inv.exr' if not alpha else 'shopt_inv.exr'),None,ext='EXTEND'); c=g.mix(1.,t,g.new('ShaderNodeObjectInfo').outputs['Color'],'MULTIPLY'); lp=g.new('ShaderNodeLightPath'); c=g.mix(lp.outputs['Is Camera Ray'],g.v('SCALE',g.v('MINIMUM',c,(1.5,1.4,1.2)),None,1.5),g.v('SCALE',c,None,k)); e=g.emit(c,1.); m.cycles.emission_sampling='NONE'
    if alpha: al=g.tex(T+'shopt.png',None,ext='EXTEND',both=True); e=g.shmix(al.outputs[1],g.new('ShaderNodeBsdfTransparent').outputs[0],e)
    g.out(e); return m
inside=[inmat(i,k) for i,k in enumerate((.74,1.05,.66,.92))]; tabm=inmat('t',1.1,True)
def shopmesh(i):                                                  # a real room: walls full of his shoes, floor, ceiling with spots, a display table
    q=[]; U=lambda x,y: (x/3240.,1-y/1750.); W2,D_=4.6,7.2; Q=lambda P,x0,y0,x1,y1,mi=0: q.append((P,[U(x0,y1),U(x1,y1),U(x1,y0),U(x0,y0)],mi))
    Q([(-W2,D_,0),(W2,D_,0),(W2,D_,Zf),(-W2,D_,Zf)],2,2,1838,868); Q([(-W2,0,0),(-W2,D_,0),(-W2,D_,Zf),(-W2,0,Zf)],1842,2,3238,868); Q([(W2,D_,0),(W2,0,0),(W2,0,Zf),(W2,D_,Zf)],2,882,1398,1748)
    Q([(-W2,-.02,.0),(W2,-.02,.0),(W2,D_,.0),(-W2,D_,.0)],1402,882,2318,1578); Q([(-W2,D_,Zf),(W2,D_,Zf),(W2,0,Zf),(-W2,0,Zf)],2322,882,3238,1578)
    Q([(-1.7,2.3,0),(1.7,2.3,0),(1.7,2.3,.78),(-1.7,2.3,.78)],1402,1592,1998,1738); Q([(-1.7,2.3,.78),(1.7,2.3,.78),(1.7,3.6,.78),(-1.7,3.6,.78)],1402,1610,1998,1640); Q([(-1.7,3.6,0),(-1.7,2.3,0),(-1.7,2.3,.78),(-1.7,3.6,.78)],1402,1690,1500,1738); Q([(1.7,2.3,0),(1.7,3.6,0),(1.7,3.6,.78),(1.7,2.3,.78)],1402,1690,1500,1738)
    for y,x0,x1 in ((2.55,0,9),(3.25,9,0)): q.append(([(-1.65,y,.78),(1.65,y,.78),(1.65,y,1.33),(-1.65,y,1.33)],[(x0/9.09,0),(x1/9.09,0),(x1/9.09,1),(x0/9.09,1)],1))
    v=[p for P,_,_ in q for p in P]; me=mesh('unit',v,[tuple(range(4*k,4*k+4)) for k in range(len(q))],[u for _,u_,_ in q for u in u_],inside[i]); me.materials.append(tabm)
    for p,(_,_,mi) in zip(me.polygons,q): p.material_index=mi
    return me
ims=[shopmesh(i) for i in (0,1,2,3,3,0)]
FC=[(.045,.042,.045),(.55,.030,.028),(.90,.28,.02),(.62,.50,.34),(.28,.02,.025),(.76,.15,.02),(.10,.08,.065),(.85,.72,.52)]
def facia(i,c):
    m,g=newmat(f'fa{i}'); b=g.n['Principled BSDF']; oc=g.new('ShaderNodeObjectInfo').outputs['Color']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=.28; b.inputs['Coat Weight'].default_value=.4; g.l.new(g.mix(1.,(*c,1),oc,'MULTIPLY'),b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.55; m.cycles.emission_sampling='NONE'; return m
fas=[facia(i,c) for i,c in enumerate(FC)]; sign=emitmat('sign',color=(1,1,1),strength=2.6,objcol=True); line=emitmat('line',color=(1.,.80,.56),strength=7,objcol=True); soff=emitmat('soff',color=(1.,.80,.58),strength=9,objcol=True); pan_=emitmat('pan',color=(1.,.66,.36),strength=.85,objcol=True); pan_.cycles.emission_sampling='NONE'; sign.cycles.emission_sampling='NONE'; line.cycles.emission_sampling='NONE'
gm,g=newmat('grc'); b=g.n['Principled BSDF']; tc=g.new('ShaderNodeTexCoord'); n1=g.noise(tc.outputs['Object'],1.1,5.,.6); g.l.new(g.mix(g.ss(n1,.3,.7),(.56,.54,.50),(.70,.68,.64)),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.55; haze(g,b.outputs[0])
met=mat('rail',(.55,.55,.56),.25,1.); m,g=newmat('bal'); g.n.remove(g.n['Principled BSDF']); fr=g.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.5; gl=g.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.02; tr=g.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.965,.985,.98,1); g.out(g.shmix(g.m('MINIMUM',g.mul(fr.outputs[0],.55),.10),tr.outputs[0],gl.outputs[0])); balm=m
def multi(name,boxes):
    """several boxes with their own materials in one mesh"""
    v=[];f=[];mi=[];ms=[]
    for (x0,x1,y0,y1,z0,z1,m) in boxes:
        k=len(v); v+=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]; f+=[tuple(k+i for i in q) for q in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
        if m not in ms: ms.append(m)
        mi+=[ms.index(m)]*6
    me=mesh(name,v,f); [me.materials.append(m) for m in ms]; [setattr(p,'material_index',i) for p,i in zip(me.polygons,mi)]; return me
shell=multi('shell',[(-5.38,5.38,-2.3,7.6,6.60,FH,gm),(-5.38,-4.6,-.28,7.6,0,6.6,gm),(4.6,5.38,-.28,7.6,0,6.6,gm),(-5.38,5.38,7.35,7.6,0,FH,gm)]); rail=multi('rail',[(-5.36,5.36,-2.24,-2.20,.02,1.02,balm),(-5.36,5.36,-2.26,-2.18,1.02,1.08,met),*[(x-.02,x+.02,-2.24,-2.20,0,1.04,met) for x in (-5.34,-2.7,0,2.7,5.34)]])
fb=[box(f'fb{i}',-4.6,4.6,-.26,-.02,Zf,6.6,m) for i,m in enumerate(fas)]; led=box('led',-5.38,5.38,-2.34,-2.30,6.74,6.82,line); so_=box('so',-4.5,4.5,-1.30,-1.12,6.575,6.598,soff); roof=multi('roof',[(-5.38,5.38,-2.3,-2.05,FH,FH+.9,gm),(-5.38,5.38,7.35,7.6,FH,FH+.9,gm),(-2.6,.2,2.6,4.6,FH,FH+1.5,mat('hv',(.45,.45,.44),.5)),(1.4,3.6,3.,5.,FH,FH+1.2,mat('hv2',(.50,.50,.48),.5))])
endc={sd:multi(f'end{sd}',[(sd*5.38,sd*5.43,-2.3,7.6,6.74,6.82,line),(sd*5.38,sd*5.42,.9,3.1,1.2,5.4,pan_),(sd*5.38,sd*5.42,4.3,6.5,1.2,5.4,pan_)]) for sd in (-1,1)}; num=0; order=[]; col_t={}
for c in range(NC):
    th=(c-CC)*DA; p=Vector((R*math.sin(th),-(R-R*math.cos(th)),0)); e=bpy.data.objects.new(f'col{c}',None); bpy.context.collection.objects.link(e); e.location=p; e.rotation_euler=(0,0,-th); n=FL[c]; hh=n*FH; t0=4.20+.090*abs(c-CC)+(.02 if c>CC else 0); dur=1.00+.012*n; col_t[c]=(t0,dur,hh)
    for f in (KF if not NIGHT else KF[:1]):
        k=1. if NIGHT else cl((TT(f)-t0)/dur); k=1-(1-k)**2.6; z=-(hh+2.2)*(1-k); e.location=(p.x,p.y+(11.*(1-ss(k,.72,1.)) if c==CC else 0),z); e.keyframe_insert('location',frame=f)
    obj('o',roof,(0,0,hh-FH),(0,0,0),parent=e)
    for fr in range(n):
        if (c,fr)==(CC,0): continue
        num+=1; on=[]; i=random.randrange(8); mir=-1. if random.random()<.45 else 1.
        def add(m_,o_=None,sx=1.):
            o=obj('o',m_,(0,0,fr*FH),(0,0,0),(sx,1,1),parent=e)
            if o_ is not None: o_.append(o)
            return o
        add(shell); add(random.choice(ims),on,mir); add(fb[i],on); add(led,on); add(so_,on)
        if fr>0: add(rail)
        if c in (0,NC-1): add(endc[-1 if c==0 else 1],on)
        order.append([((c-CC)*1.15)**2+(fr*.80)**2,c,fr,on])
order.sort(key=lambda x:x[0]); print('stores',num); assert num==125
for k_,o_ in enumerate(order): _,c,fr,on=o_; e=bpy.data.objects[f'col{c}']; on.append(obj('t',text(str(k_+1),1.95,sign,extrude=.05),(0,-.34,fr*FH+(Zf+6.6)/2-.08),(math.pi/2,0,0),parent=e))
WARM={m.name for m in inside}|{tabm.name}
def key(o,f,v): w=o.data.materials and o.data.materials[0].name in WARM; o.color=(v*1.04,v*.94,v*.82,1) if w else (v,v*(.97 if v<1 else 1),v*(.93 if v<1 else 1),1); o.keyframe_insert('color',frame=f)
seen=[]
for k_,(_,c,fr,on) in enumerate(order):
    t0,dur,hh=col_t[c]; x=1-(1-cl(1-(fr*FH+3.)/(hh+2.2)))**(1/2.6); ts=t0+x*dur; seen.append(ts)            # the moment this floor clears the ground
    if NIGHT: t=(6.+27*(1-k_/124)**.8)+random.uniform(-1.2,1.2); fr_=[(-1,1.),(t-1,1.),(t,.15),(t+1.5,.8),(t+3,.006)]
    else: t=ts*30+random.uniform(0,3); fr_=[(-1,.30),(t-1,.30),(t,1.5),(t+2,.7),(t+5,1.)]
    for o in on:
        for f,v in fr_: key(o,f,v)
if base=='open': seen.sort(); json.dump([sum(1 for t in seen if t<=f/30.) for f in range(0,205)],open(HERE+'/bl/count_city3.json','w'))
if NIGHT: off=sorted((6.+27*(1-k/124)**.8) for k in range(125)); json.dump([125-sum(1 for t in off if t<=f) for f in range(0,105)],open(HERE+'/bl/count_city3_end.json','w'))
# ------------------------------------------------ towers
class Tw:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.A=[];s.B=[]
    def prism(s,P,z0,z1,A_,B_,P2=None,cap=True):
        """P: outline (counter-clockwise), P2: outline at the top (same count) for tapers and twists"""
        P2=P if P2 is None else P2; n=len(P); k=len(s.v); s.v+=[(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P2]; L=0.
        for i in range(n):
            j=(i+1)%n; d=math.hypot(P[j][0]-P[i][0],P[j][1]-P[i][1]); s.f.append((k+i,k+j,k+n+j,k+n+i)); s.uv+=[(L,z0),(L+d,z0),(L+d,z1),(L,z1)]; s.A.append(A_); s.B.append(B_); L+=d
        if cap: s.f.append(tuple(k+n+i for i in range(n))); s.uv+=[(0.,z1)]*n; s.A.append(A_); s.B.append((.16,.15,.14,3.))
tw=Tw(); rt=np.random.default_rng(12); CR=[]; BEAC=[]
rect=lambda x,y,w,d,a: [(x+math.cos(a)*u-math.sin(a)*v,y+math.sin(a)*u+math.cos(a)*v) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
def ngon(x,y,rx,ry,n,a=0.): return [(x+math.cos(a)*rx*math.cos(q)-math.sin(a)*ry*math.sin(q),y+math.sin(a)*rx*math.cos(q)+math.cos(a)*ry*math.sin(q)) for q in (2*math.pi*i/n for i in range(n))]
def rrect(x,y,w,d,a,r,n=4):
    o=[]
    for cx,cy,q0 in ((w/2-r,-d/2+r,-90),(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180)): o+=[(cx+r*math.cos(math.radians(q0+90*i/n)),cy+r*math.sin(math.radians(q0+90*i/n))) for i in range(n+1)]
    return [(x+math.cos(a)*u-math.sin(a)*v,y+math.sin(a)*u+math.cos(a)*v) for u,v in o]
GLS=[(.16,.25,.31),(.11,.20,.27),(.22,.29,.32),(.10,.15,.20),(.26,.24,.20),(.13,.26,.26),(.30,.34,.37)]; STN=[(.58,.47,.34),(.64,.56,.45),(.50,.42,.33),(.68,.63,.55),(.44,.35,.27)]
def tower(x,y,w,d,h,a):
    dist=math.hypot(x,y); sd=float(rt.random()); hi=h>70; t0=(3.62+.55*float(rt.random())+.00035*dist) if hi else wave_t(dist)-.12+.25*float(rt.random()); dur=(.95+.0016*h+.25*float(rt.random())) if hi else .42; A_=(t0,dur,h/1000,sd); st=(0. if rt.random()<.66 else 1. if rt.random()<.6 else 2.) if hi else (2. if rt.random()<.62 else 1. if rt.random()<.5 else 0.); B_=(*(GLS[int(rt.integers(7))] if st<1.5 else STN[int(rt.integers(5))]),st); q=rt.random()
    if not hi: tw.prism(rect(x,y,w,d,a),-.5,h,A_,B_); tw.prism(rect(x+w*.1,y,w*.35,d*.35,a),h,h+3.2,A_,(.5,.48,.45,3.)); return
    if q<.30: tw.prism(rrect(x,y,w,d,a,min(w,d)*.22),-.5,h,A_,B_)
    elif q<.55: tw.prism(rect(x,y,w,d,a),-.5,h*.62,A_,B_); tw.prism(rect(x,y,w*.78,d*.78,a),h*.62,h*.88,A_,B_); tw.prism(rect(x,y,w*.52,d*.52,a),h*.88,h,A_,B_)
    elif q<.75: tw.prism(rect(x,y,w,d*.62,a),-.5,h,A_,B_); tw.prism(rect(x+w*.12,y+d*.2,w*.6,d*.7,a),-.5,h*.86,A_,B_)
    elif q<.88: tw.prism(ngon(x,y,w/2,d/2,20,a),-.5,h,A_,B_)
    else: tw.prism(rect(x,y,w,d,a),-.5,h*.80,A_,B_); tw.prism(rect(x,y,w,d,a),h*.80,h,A_,B_,rect(x,y,w*.12,d*.7,a))
    if h>120: s_=min(w,d); tw.prism(ngon(x,y,1.1,1.1,6),h,h+s_*.55,A_,(.6,.6,.6,3.),ngon(x,y,.25,.25,6)); BEAC.append((x,y,h+s_*.55,t0+dur))
    if h>105 and len(CR)<15 and rt.random()<.5: CR.append((x,y,h,t0,dur,float(rt.uniform(0,6.28)),w,d))
for q in PL['b']: tower(*q)
for sx_ in (-1,1):
    for x,y,w,d,h in ((67,-24,15,17,62),(70,2,17,16,88),(90,22,20,18,104),(112,52,22,20,122),(88,-34,18,18,54),(118,4,22,22,84),(140,70,24,22,140)): tower(sx_*x,y,w,d,h+7*(sx_+1),sx_*.12)
def khalifa(x,y,t0,dur):
    H_=828.; A_=(t0,dur,H_/1000,.37); B_=(.46,.52,.58,4.); L_=[60,54,47,41,35,29,23,17]
    for j in range(3):
        a=math.radians(90+120*j+8); z0=-.5
        for k in range(8):
            z1=95+20.8*(3*k+j); w=11.5-.55*k; n=9; o=[(0.,-w),(L_[k]-w,-w)]+[(L_[k]-w+w*math.cos(q),w*math.sin(q)) for q in np.linspace(-math.pi/2,math.pi/2,n)[1:-1]]+[(L_[k]-w,w),(0.,w)]; tw.prism([(x+math.cos(a)*u-math.sin(a)*v,y+math.sin(a)*u+math.cos(a)*v) for u,v in o],z0,z1,A_,B_); z0=z1
    for r0,z0,z1,st in ((14.5,-.5,601.,4.),(9.5,601.,636.,4.),(6.4,636.,690.,3.),(3.8,690.,752.,3.),(1.9,752.,828.,3.)): tw.prism(ngon(x,y,r0,r0,12),z0,z1,A_,(*B_[:3],st),None if z1<800 else ngon(x,y,.4,.4,12))
    BEAC.append((x,y,828,t0+dur)); CR.append((x,y,600,t0,dur*.74,1.,20,20))
def arab(x,y,t0,dur,sc=1.):                                         # the sail
    A_=(t0,dur,.321*sc,.61); N_=30
    def sec(z): k=z/300.; return max(.6,46*(1-k**1.75)**.72)
    for i in range(N_):
        z0,z1=300*i/N_,300*(i+1)/N_; w0,w1=sec(z0),sec(z1-1e-3); f=lambda w: [(x+sc*(26-w),y-sc*3.),(x+sc*(26-w*.55),y-sc*(6.+w*.10)),(x+sc*26,y-sc*7.),(x+sc*28,y+sc*14.),(x+sc*(26-w*.35),y+sc*16.),(x+sc*(26-w),y+sc*3.)]
        tw.prism(f(w0),z0*sc-(.5 if i==0 else 0),z1*sc,A_,(.78,.77,.74,1.) if i%3 else (.12,.30,.36,0.),f(w1),cap=i==N_-1)
    for i in range(24): z0,z1=321*i/24,321*(i+1)/24; b0,b1=[31+9*math.sin(math.pi*min(1,z/300.))**.9 for z in (z0,z1)]; tw.prism(ngon(x+sc*b0,y,sc*1.7,sc*1.7,8),z0*sc,z1*sc,A_,(.80,.80,.78,3.),ngon(x+sc*b1,y,sc*1.7,sc*1.7,8))
    tw.prism(ngon(x+sc*4,y,sc*13,sc*13,18),212*sc,216*sc,A_,(.8,.8,.78,3.)); BEAC.append((x+31*sc,y,321*sc,t0+dur))
def emirates(x,y,h,t0,dur,fl):
    A_=(t0,dur,h/1000,.21+.3*fl); B_=(.34,.39,.43,0.); tr=lambda k: [(x+q*k*fl,y+r_*k) for q,r_ in ((-24,-14),(24,-14),(0,27))][::(1 if fl>0 else -1)]; tw.prism(tr(1.),-.5,h*.74,A_,B_); P=tr(1.); c=P[1] if fl>0 else P[1]; tw.prism(P,h*.74,h*.93,A_,B_,[(c[0]+(p[0]-c[0])*.10,c[1]+(p[1]-c[1])*.10) for p in P]); tw.prism(ngon(c[0]*.94+x*.06,c[1]*.94+y*.06,1.3,1.3,8),h*.88,h,A_,(.7,.7,.7,3.),ngon(c[0]*.94+x*.06,c[1]*.94+y*.06,.3,.3,8)); BEAC.append((c[0],c[1],h,t0+dur))
def frame(x,y,t0,dur):
    A_=(t0,dur,.150,.83); G=(.80,.52,.14,5.); [tw.prism(rect(x+s_*42,y,10.5,8,0),-.5,150,A_,G) for s_ in (-1,1)]; tw.prism(rect(x,y,73.4,8,0),140,150,A_,G); tw.prism(rect(x,y,73.4,9,0),-.5,9,A_,G)
def twist(x,y,h,t0,dur):
    A_=(t0,dur,h/1000,.48); n=46
    for i in range(n): tw.prism(rect(x,y,33,33,math.radians(90*i/n)),h*i/n-(.5 if i==0 else 0),h*(i+1)/n,A_,(.60,.60,.59,1.),rect(x,y,33,33,math.radians(90*(i+1)/n)),cap=i==n-1)
khalifa(27,1124,3.70,1.75); arab(-104,800,3.62,1.15); emirates(-226,954,355,3.72,1.2,1); emirates(-166,1016,309,3.82,1.15,-1); frame(96,300,4.02,.85); twist(205,708,306,3.88,1.2)
tw.prism(rect(120,930,80,24,.1),-.5,250,(3.8,1.2,.328,.66),(.22,.28,.31,0.)); tw.prism(rect(120,930,80,24,.1),250,328,(3.8,1.2,.328,.66),(.22,.28,.31,0.),rect(120,930,34,20,.1))
print('towers faces',len(tw.f)); me=bpy.data.meshes.new('tw'); me.from_pydata(tw.v,[],tw.f); u=me.uv_layers.new(name='uv'); u.data.foreach_set('uv',np.asarray(tw.uv,np.float32).ravel())
for n_,a in (('A',tw.A),('B',tw.B)): at_=me.attributes.new(n_,'FLOAT_COLOR','FACE'); at_.data.foreach_set('color',np.asarray(a,np.float32).ravel())
me.update(); fm,g=newmat('facade'); b=g.n['Principled BSDF']; uv=g.new('ShaderNodeUVMap'); u_,_,_=g.xyz(uv.outputs[0]); ge=g.new('ShaderNodeNewGeometry'); z=g.xyz(ge.outputs['Position'])[2]; A1=g.attr('A'); t0_,du_,h_=g.rgb(A1.outputs['Color'])[:3]; sd=A1.outputs['Alpha']; h_=g.mul(h_,1000.); B1=g.attr('B'); tint=B1.outputs['Color']; sty=B1.outputs['Alpha']; tv=TV(g)
pr=g.m('DIVIDE',g.sub(tv,t0_),du_,cl=True); ez=g.sub(1.,g.m('POWER',g.sub(1.,pr),2.1)); Hc=g.sub(g.mul(h_,ez,1.03),.6); Hg=g.sub(Hc,g.mul(g.m('MINIMUM',g.mul(h_,.22),42.),g.ss(pr,1.,.80))); cut=g.m('GREATER_THAN',z,Hc); isg=g.m('LESS_THAN',z,Hg)
bw=g.add(1.5,g.mul(g.m('FRACT',g.mul(sd,7.13)),1.1)); uu=g.m('DIVIDE',u_,bw); iu=g.m('FLOOR',uu); fu=g.m('ABSOLUTE',g.sub(g.m('FRACT',uu),.5)); vv=g.mul(z,1/3.85); iv=g.m('FLOOR',vv); fv=g.m('FRACT',vv); is_=lambda k: g.m('COMPARE',sty,float(k),.4); s0,s1,s2,s3,s4,s5=[is_(k) for k in range(6)]
rn=g.white(g.cmb(iu,iv,g.mul(sd,53.))); r1=g.rgb(rn.outputs['Color']); rm=g.white(g.cmb(g.m('FLOOR',g.mul(iu,1/3.)),iv,g.add(g.mul(sd,91.),7.))); q1=g.rgb(rm.outputs['Color'])
mull=g.m('MAXIMUM',g.m('GREATER_THAN',fu,.455),g.m('LESS_THAN',fv,.07)); band=g.m('MAXIMUM',g.m('GREATER_THAN',fv,.60),g.m('LESS_THAN',fv,.06)); pun=g.m('MAXIMUM',g.m('GREATER_THAN',fu,.29),g.m('MAXIMUM',g.m('GREATER_THAN',fv,.72),g.m('LESS_THAN',fv,.24))); op=g.m('MINIMUM',g.add(g.mul(g.add(s0,s4),mull),g.mul(s1,band),g.mul(s2,pun),s3,s5),1.); spn=g.mul(g.add(s0,s4),g.m('GREATER_THAN',fv,.78)); win=g.mul(g.sub(1.,op),g.sub(1.,spn))
g.l.new(g.v('SCALE',g.mix(s2,tint,(.07,.10,.13)),None,g.add(.65,g.mul(r1[0],.7))),b.inputs['Base Color']); b.inputs['Metallic'].default_value=.62; b.inputs['Roughness'].default_value=.07; b.inputs['Specular IOR Level'].default_value=.7; g.l.new(g.v('NORMALIZE',g.v('ADD',ge.outputs['Normal'],g.v('SCALE',g.v('SUBTRACT',rn.outputs['Color'],(.5,.5,.5)),None,.030))),b.inputs['Normal'])
o1=g.new('ShaderNodeBsdfPrincipled'); g.l.new(g.mix(s1,g.mix(g.add(s2,s3,s5),(.26,.27,.29),tint),(.70,.69,.66)),o1.inputs['Base Color']); o1.inputs['Roughness'].default_value=.42; g.l.new(g.mul(g.add(s0,s4,s3,s5),.55),o1.inputs['Metallic'])
frac=g.mul(g.add(.16,g.mul(g.m('FRACT',g.mul(sd,3.31)),.34)),g.add(1.,g.mul(s2,.25))); lit=g.mul(win,g.m('LESS_THAN',rm.outputs['Value'],frac),g.m('GREATER_THAN',tv,g.add(4.62,g.mul(q1[1],1.0)))); dim=g.val((lambda f: 1.) if not NIGHT else (lambda f: lerp(1.,.12,ss(f/30.,.35,1.15))),KF); lc=g.mix(g.ss(q1[2],.62,.86),g.mix(q1[2],(1.,.52,.22),(1.,.78,.50)),(.80,.90,1.)); nightk=g.val(lambda f: lerp(.16,1.,ss(TT(f),4.75,6.1)),KF); em=g.emit(lc,g.mul(lit,dim,nightk,g.add(.16,g.mul(g.m('POWER',q1[0],2.6),2.3))))
spk=g.white(g.cmb(iu,iv,g.m('FLOOR',g.mul(tv,15.)))); sp=g.emit((1.,.96,.90),g.mul(s4,g.m('GREATER_THAN',spk.outputs['Value'],.985),g.sub(1.,op),g.val(lambda f: 16.*ss(TT(f),5.0,5.5),KF),dim)); crown=g.mul(g.m('GREATER_THAN',h_,70.),g.m('GREATER_THAN',z,g.sub(h_,5.)),g.m('GREATER_THAN',g.m('FRACT',g.mul(sd,9.7)),.5),g.m('LESS_THAN',sty,2.5)); cr=g.emit(g.mix(g.m('GREATER_THAN',g.m('FRACT',g.mul(sd,17.3)),.6),(1.,.78,.48),(.55,.78,1.)),g.mul(crown,NG(g,4.7,5.3),2.2)); dg=g.m('MAXIMUM',g.m('GREATER_THAN',g.m('ABSOLUTE',g.sub(g.m('FRACT',g.mul(g.add(u_,z),1/7.)),.5)),.40),g.m('GREATER_THAN',g.m('ABSOLUTE',g.sub(g.m('FRACT',g.mul(g.sub(u_,z),1/7.)),.5)),.40)); ge_=g.emit((1.,.55,.13),g.mul(s5,g.add(.22,g.mul(dg,1.0)),NG(g,4.8,5.8))); as0=g.new('ShaderNodeAddShader'); g.l.new(cr,as0.inputs[0]); g.l.new(ge_,as0.inputs[1]); cr=as0.outputs[0]; as1=g.new('ShaderNodeAddShader'); as2=g.new('ShaderNodeAddShader'); as3=g.new('ShaderNodeAddShader'); g.l.new(g.shmix(op,b.outputs[0],o1.outputs[0]),as1.inputs[0]); g.l.new(em,as1.inputs[1]); g.l.new(as1.outputs[0],as2.inputs[0]); g.l.new(sp,as2.inputs[1]); g.l.new(as2.outputs[0],as3.inputs[0]); g.l.new(cr,as3.inputs[1])
cb=g.new('ShaderNodeBsdfPrincipled'); f4=g.m('ABSOLUTE',g.sub(g.m('FRACT',g.mul(u_,1/6.)),.5)); hole=g.mul(g.m('LESS_THAN',f4,.42),g.m('GREATER_THAN',fv,.16)); g.l.new(g.mix(hole,g.v('SCALE',(.46,.43,.39),None,g.add(.8,g.mul(r1[1],.35))),(.035,.03,.028)),cb.inputs['Base Color']); cb.inputs['Roughness'].default_value=.9; wl=g.emit((1.,.80,.50),g.mul(hole,g.m('LESS_THAN',r1[2],.035),.55)); as4=g.new('ShaderNodeAddShader'); g.l.new(cb.outputs[0],as4.inputs[0]); g.l.new(wl,as4.inputs[1])
haze(g,g.shmix(isg,as4.outputs[0],as3.outputs[0]),1.,clip=cut); fm.cycles.emission_sampling='NONE'; me.materials.append(fm); SKYL=obj('towers',me)
# ------------------------------------------------ cranes ride on the tops while they grow
def cranemesh():
    v=[];f=[]
    def bar(a,b,w):
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); s1_=d.orthogonal().normalized()*w; s2_=d.cross(s1_).normalized()*w; k=len(v); v.extend(tuple(p+q) for p in (a,b) for q in (s1_,s2_,-s1_,-s2_)); f.extend([(k+i,k+(i+1)%4,k+4+(i+1)%4,k+4+i) for i in range(4)])
    for x in (-1,1):
        for y in (-1,1): bar((x,y,-14),(x,y,34),.16)
    for i in range(12): z0,z1=-14+i*4,-10+i*4; s_=1 if i%2 else -1; bar((-s_,-1,z0),(s_,-1,z1),.10); bar((-1,s_,z0),(-1,-s_,z1),.10); bar((s_,1,z0),(-s_,1,z1),.10); bar((1,-s_,z0),(1,s_,z1),.10)
    for y in (-.9,.9): bar((-17,y,34),(56,y,34),.16)
    bar((-17,0,36),(54,0,36),.14); [bar((-17+i*4,(-.9 if i%2 else .9),34),(-15+i*4,0,36),.09) for i in range(18)]; [bar((-15+i*4,0,36),(-13+i*4,(.9 if i%2 else -.9),34),.09) for i in range(17)]; bar((0,0,34),(0,0,43),.35); bar((0,0,43),(44,0,36),.09); bar((0,0,43),(-15,0,36),.09); bar((-14,0,30.5),(-14,0,34),1.6); bar((2.2,0,31),(2.2,0,34),1.1); bar((38,0,34),(38,0,14),.07); return mesh('crane',v,f,None,crm)
crm,g=newmat('crane'); b=g.n['Principled BSDF']; b.inputs['Base Color'].default_value=(.78,.50,.05,1); b.inputs['Roughness'].default_value=.5; haze(g,b.outputs[0]); cme=cranemesh() if not NIGHT else None
if not NIGHT:
    for (x,y,h,t0,dur,a,w,d) in CR:
        o=obj('crane',cme,(x+w*.3,y,0),(0,0,a))
        for f in KF: pr_=cl((TT(f)-t0)/dur); hh=h*(1-(1-pr_)**2.1); k=1-ss(pr_,.90,.985); o.location.z=hh-6-60*(1-k); o.scale=(max(.001,k),)*3 if pr_>.03 else (.001,)*3; o.rotation_euler=(0,0,a+.55*(TT(f)-t0)); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f); o.keyframe_insert('rotation_euler',frame=f)
# ------------------------------------------------ street lamps, traffic, beacons
def dots(name,pts,r,m): v=[];f=[]; [ (v.extend([(x+r,y,z),(x-r,y,z),(x,y+r,z),(x,y-r,z),(x,y,z+r),(x,y,z-r)]),f.extend([(k+a,k+b_,k+c) for a,b_,c in ((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))])) for k,(x,y,z) in ((6*i,p) for i,p in enumerate(pts))]; return obj(name,mesh(name,v,f,None,m))
def glowmat(name,c,k,a=4.45,b_=5.1): m,g=newmat(name); g.n.remove(g.n['Principled BSDF']); w=NG(g,a,b_); g.out(g.shmix(g.m('MINIMUM',g.mul(w,6.),1.),g.new('ShaderNodeBsdfTransparent').outputs[0],g.emit(c,g.mul(w,k)))); m.cycles.emission_sampling='NONE'; return m
ld=dots('lamps',[(x,y,8.6) for x,y,c in PL['lamps'] if y>40],.42,glowmat('lampm',(1.,.70,.38),22.)); bd=dots('beac',[(x,y,z+1.) for x,y,z,_ in BEAC],1.5,glowmat('beacm',(1.,.05,.03),9.,5.0,5.4))
ax=np.array(PL['axis']); dax=np.gradient(ax,axis=0); dax/=np.linalg.norm(dax,axis=1)[:,None]; nn=np.c_[dax[:,1],-dax[:,0]]; Ls=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ax,axis=0),axis=1))]; v=[];f=[];uvs=[]
for q,off in enumerate((3.4,6.8,10.2,13.6,-3.4,-6.8,-10.2,-13.6)):
    k=len(v); a_=ax+nn*(off-.55); b1_=ax+nn*(off+.55); 
    for i in range(3,len(ax)): v+=[(a_[i][0],a_[i][1],.8),(b1_[i][0],b1_[i][1],.8)]
    m_=len(ax)-3
    for i in range(m_-1): f.append((k+2*i,k+2*i+1,k+2*i+3,k+2*i+2)); uvs+=[(q,Ls[i+3]),(q,Ls[i+3]),(q,Ls[i+4]),(q,Ls[i+4])]
m,g=newmat('cars'); g.n.remove(g.n['Principled BSDF']); uv=g.new('ShaderNodeUVMap'); ln,vl,_=g.xyz(uv.outputs[0]); away=g.m('LESS_THAN',ln,3.5); sg=g.sub(g.mul(away,2.),1.); ph=g.add(g.mul(g.sub(vl,g.mul(TV(g),sg,g.add(75.,g.mul(g.m('FRACT',g.mul(ln,.37)),40.)))),1/15.),g.mul(ln,3.7)); cell=g.white(g.cmb(g.m('FLOOR',ph),ln,3.)); fr=g.m('FRACT',ph); sh=g.mul(g.m('POWER',g.mix(away,g.sub(1.,fr),fr) if False else g.add(g.mul(away,fr),g.mul(g.sub(1.,away),g.sub(1.,fr))),2.5),g.m('GREATER_THAN',cell.outputs['Value'],.38)); g.out(g.shmix(g.m('GREATER_THAN',g.mul(sh,NG(g,4.3,4.9)),.015),g.new('ShaderNodeBsdfTransparent').outputs[0],g.emit(g.mix(away,(1.,.88,.66),(1.,.05,.02)),g.mul(sh,NG(g,4.3,4.9),g.add(9.,g.mul(away,3.)))))); m.cycles.emission_sampling='NONE'; obj('cars',mesh('cars',v,f,uvs,m))
if not NIGHT:
    for o in (ld,): o.hide_render=True; o.keyframe_insert('hide_render',frame=int(4.3*30)); o.hide_render=False; o.keyframe_insert('hide_render',frame=int(4.3*30)+1)
# ------------------------------------------------ dust: along the wave, and where the columns break through
if not NIGHT:
    pf=emitmat('puff',T+'puff.png',strength=1.,objcol=True,alpha=True); pq=quad('pq',-1,1,-1,1,0,pf); pf.cycles.emission_sampling='NONE'
    for im_ in bpy.data.images:
        if im_.name.startswith('puff'): im_.alpha_mode='CHANNEL_PACKED'
    def dcol(t): k=ss(t,3.7,4.4); n=ss(t,4.6,5.3); return [lerp(lerp(a,b_,k),c,n) for a,b_,c in zip((.62,.40,.215),(.50,.255,.120),(.085,.066,.060))]
    def puff(X,Y,Z,st_,life,s0,vx,vy,up,k0=1.):
        fs=[f for f in KF if st_*30-1<=f<=(st_+life)*30+1]; o=obj('pf',pq,(0,0,0))
        if not fs: o.hide_render=True; return
        ro=random.uniform(-.5,.5)
        for f in fs: x=cl((TT(f)-st_)/life); v_=s0*(.35+1.9*eout(x,2.2)); o.location=(X+vx*x,Y+vy*x,Z+v_*.62+up*x); o.scale=(v_*1.35,v_,v_) if 0<x<1 else (.0001,)*3; o.rotation_euler=(0,ro*x,0); o.color=(*dcol(TT(f)),1); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f); o.keyframe_insert('color',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    for q in range(230):
        r_=6+150*random.random()**1.25; a=random.uniform(0,2*math.pi); X,Y=r_*math.cos(a),-6+r_*math.sin(a)
        if Y<-13 and abs(X)<5: continue
        puff(X,Y,-.2,wave_t(r_)+random.uniform(-.05,.06),random.uniform(.40,.80),.55+r_*.030*random.uniform(.6,1.3),math.cos(a)*(2+r_*.05),math.sin(a)*(2+r_*.05),.5)
    for c in range(NC):
        t0,dur,hh=col_t[c]; th=(c-CC)*DA; px_,py_=R*math.sin(th),-(R-R*math.cos(th))
        for q in range(9): a=random.uniform(-5.5,5.5); puff(px_+a*math.cos(th),py_-3.-a*math.sin(th)-random.uniform(0,2.2),-.2,t0+random.uniform(-.02,dur*.7),random.uniform(.5,.9),random.uniform(1.4,2.6),a*.25,-1.,.8)
ar=area((0,-60,150),(0,0,0),70,1,(.72,.84,1.)); ar.visible_glossy=False
for f in KF: ar.data.energy=14000*ss(TT(f),5.0,5.9); ar.data.keyframe_insert('energy',frame=f)
fd=bpy.data.lights.new('flood','SUN'); fd.angle=.35; fd.color=(1.,.80,.58); fo=bpy.data.objects.new('flood',fd); bpy.context.collection.objects.link(fo); fo.rotation_mode='QUATERNION'; fo.rotation_quaternion=Vector((.42,.80,.22)).to_track_quat('-Z','Y'); rc=bpy.data.collections.new('rc'); rc.objects.link(SKYL); fo.light_linking.receiver_collection=rc; bc=bpy.data.collections.new('bc'); bc.objects.link(SKYL); fo.light_linking.blocker_collection=bc
for f in KF: fd.energy=(1. if not NIGHT else lerp(1.,.10,ss(f/30.,.35,1.15)))*.10*ss(TT(f),4.6,5.5); fd.keyframe_insert('energy',frame=f)
