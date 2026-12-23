"""His site on a phone, products burst out on 'online', then the camera dives through the screen into opening day. RGBA over plate I. baked frames 1-150 = reel 45.50-50.47"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *
A=args(); s=reset(int(A.get('spp',48)),int(A.get('res',100)),alpha=True,look='None'); s.view_settings.view_transform='Standard'; bpy.context.preferences.addons['cycles'].preferences.kernel_optimization_level='OFF'; from prodlib import *; bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'; random.seed(5)
N=150; LENS=50; cm=camera(LENS); OV=400; s.render.resolution_x=1080+OV; cm.data.sensor_width=36*(1080+OV)/1080; cm.data.shift_x=OV/2/(1080+OV); MASK=A.get('part')=='mask'; D0=10.; hf=18/LENS; PX=lambda x:(x/1080-.5)*2*hf*D0; PZ=lambda y:(.5-y/1920)*2*hf*16/9*D0
W2,H2=1.0,2.166                                                     # half size of the screen (692 x 1499)
def rrect(w,h,r,n=10):
    p=[]
    for cx,cz,a0 in ((w-r,h-r,0),(-w+r,h-r,90),(-w+r,-h+r,180),(w-r,-h+r,270)): p+=[(cx+r*math.cos(math.radians(a0+90*i/n)),cz+r*math.sin(math.radians(a0+90*i/n))) for i in range(n+1)]
    return p
root=bpy.data.objects.new('root',None); bpy.context.collection.objects.link(root)
def slab(w,h,r,y0,y1,m,name): p=rrect(w,h,r); n=len(p); v=[(x,y0,z) for x,z in p]+[(x,y1,z) for x,z in p]; f=[tuple(range(n)),tuple(range(n,2*n))[::-1]]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]; o=obj(name,mesh(name,v,f,None,m),parent=root); return o
metal=mat('metal',(.42,.44,.46),.22,1.); black=mat('black',(.004,.004,.005),.05,spec=.8,coat=1.)
o=slab(W2+.115,H2+.115,.36,-.10,.10,metal,'frame'); b=o.modifiers.new('b','BEVEL'); b.width=.035; b.segments=4; slab(W2+.075,H2+.075,.33,-.108,-.10,black,'bezel'); slab(W2+.07,H2+.07,.33,.10,.106,black,'back')
def screen(m,y): p=rrect(W2,H2,.27); me=mesh('scr',[(x,y,z) for x,z in p],[tuple(range(len(p)))],[((x+W2)/2/W2,(z+H2)/2/H2) for x,z in p],m); return obj('scr',me,parent=root)
site=screen(emitmat('site',T+'site.jpg',strength=1.),-.1085); vid=screen(emitmat('vid',T+'scr/0100.png',strength=1.,seq=(100,60,99)),-.1095)
for f,v in ((1,.001),(108,.001),(109,1.)): vid.scale=(v,1,v); vid.keyframe_insert('scale',frame=f)
isl=slab(.27,.062,.06,-.112,-.109,black,'island'); isl.location=(0,0,H2-.17); 
for f,v in ((1,1.),(108,1.),(116,.001)): isl.scale=(v,1,v); isl.keyframe_insert('scale',frame=f)
home=Vector((PX(735),0,PZ(800))); S0=1.42
for f in range(0,N+2):
    x=f/30.; a=eout(cl((x-.05)/1.05),3.); z=lerp(-11.,home.z,a)+.05*math.sin(x*2.1); yaw=lerp(-7.6,-.36,a)+.07*math.sin(x*1.5); pit=.05*math.sin(x*1.9+.6)+.10*(1-a); k=eio(cl((f-98)/22.),2.6); pop=math.exp(-abs(f-92)/3.)*.05*(f>=90)
    p=Vector((home.x,0,z)).lerp(Vector((0,0,0)),k); root.location=p; root.rotation_euler=(pit*(1-k),lerp(.05,0,k),yaw*(1-k)); sc=S0*(1+pop); root.scale=(sc,)*3; root.keyframe_insert('location',frame=f); root.keyframe_insert('rotation_euler',frame=f); root.keyframe_insert('scale',frame=f)
    dd=cl((f-110)/(141-110.)); full=hf*0+S0*W2/hf*1.0; e=Vector((0,lerp(-D0,-(full+.107*S0),ein(dd,2.1) if dd<1 else 1),0)); cm.location=e; cm.rotation_quaternion=look(e,(0,1,0)); cm.keyframe_insert('location',frame=f); cm.keyframe_insert('rotation_quaternion',frame=f)
import shoelib as SL
F0=88; ORD=['pinkrun','coral','navyslip','blackwhite','copper','greenwedge','whitepump','redwhite','orangecroc']                                                             # 'online' = reel 48.45
s.cycles.transparent_max_bounces=32
for i in range(0 if MASK else 58):
    solo=i<9; n=ORD[i] if solo else SL.NAMES[(i*7+3)%len(SL.NAMES)]; sh=SL.Shoe(n,1.0); a=random.uniform(0,2*math.pi)
    if solo:                                                         # one by one on the half beats while he says when they started: out of the page, a turn in the air, past the lens
        t0=30+i*6.4; sd=(-1,.35,-.7,.1,-1.1,.5,-.4,.2,-.9)[i]; v=Vector((sd*1.5-.35,-5.4,(.9,-1.7,1.9,-2.2,.2,-2.6,2.2,-1.2,1.0)[i])); st=Vector((home.x+random.uniform(-.25,.25),-.30,home.z+random.uniform(-.7,.8))); sc=1.55; life=54; w=random.choice((-1,1))*random.uniform(1.6,3.); grav=1.1
    else:
        t0=F0+random.uniform(0,7); sp=random.uniform(3.2,8.4); v=Vector((math.cos(a)*sp*.66-.55,-random.uniform(2.5,8.2),math.sin(a)*sp*1.02+1.7)); st=Vector((home.x+random.uniform(-.6,.6),-.32,home.z+random.uniform(-1.6,1.6))); sc=random.uniform(.95,1.75); life=70; w=random.uniform(-6.,6.); grav=2.6
    if v.x>.2 and abs(v.z)<1.6: v.x*=-1                               # never across the lead's face
    for f in range(int(t0)-2,min(N,int(t0)+life)):
        t=max(0,(f-t0)/30.); tt=(t*(.42+.95*t)) if solo else (1-math.exp(-t/.33))*.62+t*.22+.95*t**2.2; g=eout(min(1,t/(.26 if solo else .13)),2.); q=st+v*tt+Vector((0,0,-grav*t*t)); e=cm.location if False else Vector((0,-D0,0)); sh.key(f,q,e,sc*lerp(.16,1.,g) if t>0 else .0001,w*tt*1.2+(i if not solo else -.25*sd),0,0,int(max(0,f-t0)/(7 if solo else 3.5)))
area((-5,-7,5),(math.radians(52),0,math.radians(-36)),4,520,(1,.93,.84)); area((6,-3,2),(math.radians(80),0,math.radians(65)),3,260,(.7,.9,1)); area((0,-3,8),(math.radians(20),0,0),5,240); s.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.165,.17,1)
if 'test' in A:
    for f in A['test'].split(','): render(s,HERE+'/work/r/t_phone',int(f),int(f))
else: render(s,HERE+('/work/r/phone_m' if MASK else '/work/r/phone2'),int(A.get('a',1)),int(A.get('b',142)))
