"""House of 13 brands: 13 shoeboxes fly in and stack into walls + a gable around the two of them. RGBA, sits between plate J and the people. baked frame 1 = reel 55.95"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *; from mathutils import Quaternion
A=args(); s=reset(int(A.get('spp',48)),int(A.get('res',100)),alpha=True,look='AgX - Medium High Contrast'); bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'; random.seed(2)
N=int(A.get('n',84)); LENS=50; cm=camera(LENS); D0=12.; hf=18/LENS; u=2*hf*D0/1080                 # world units per px at the stack plane
PX=lambda x:(x-540)*u; PZ=lambda y:(960-y)*u
import shoelib as SL; SL.KINV=True
s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; s.cycles.transparent_max_bounces=24; LG=HERE+'/raw/v2/logos/'
# (name, box colour, text colour or logo file, shoe that jumps out). order = the order they land in
B=[('BRAND 1',(0.9, 0.2, 0.01),(1,1,1),None),
   ('BRAND 2',(0.7, 0.33, 0.24),(1,1,1),None),
   ('BRAND 3',(0.93, 0.5, 0.62),(1,1,1),None),
   ('BRAND 4',(0.02, 0.42, 0.2),(1,1,1),None),
   ('BRAND 5',(0.0, 0.27, 0.36),(1,1,1),'pinkrun'),
   ('BRAND 6',(0.01, 0.01, 0.012),(1,1,1),'copper'),
   ('BRAND 7',(0.96, 0.56, 0.0),(1,1,1),'redwhite'),
   ('BRAND 8',(0.05, 0.45, 0.86),(1,1,1),'navyslip'),
   ('BRAND 9',(0.62, 0.86, 0.05),(1,1,1),None),
   ('BRAND 10',(0.1, 0.045, 0.02),(1,1,1),None),
   ('BRAND 11',(0.3, 0.05, 0.52),(1,1,1),None),
   ('BRAND 12',(0.02, 0.05, 0.24),(1,1,1),None),
   ('BRAND 13',(0.72, 0.015, 0.03),(1,1,1),None)]
BW,BH,BD=236,150,.95                                                 # px, px, depth
slots=[(500+(c-1.5)*213,1462-rw*142,0) for rw in range(2) for c in range(4)]                    # the counter, in front of them
RF=[(-400,452,.40),(-206,376,.26),(0,340,0),(206,376,-.26),(400,452,-.40)]; slots+=[(500+a,b,-c) for a,b,c in RF]   # the roof, behind their heads
order=list(range(8))+[8,12,9,11,10]                               # slots 0-3 front row, 4-7 on top of them (these four open), then the roof
fd=[mat(f'b{i}',b[1],.42,spec=.45,coat=.25) for i,b in enumerate(B)]; FNT=str(HERE)+'/../../fonts/Montserrat-ExtraBold.ttf'
def rbox(w,h,d,m,bev=.035): 
    o=obj('bx',box('bx',-w/2,w/2,-d/2,d/2,-h/2,h/2,m)); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; return o
# landing times (baked frames): evenly to '13 brands' at reel 56.81-57.35
T0=[2+i*2.6 for i in range(13)]; ORDS={4:0,7:1,5:2,6:3}
for j,si in enumerate(order):
    x,y,r=slots[si]; nm,c,tc,shoe=B[j]; w,h=((209,138) if si<8 else (208,126)); w*=u; h*=u; o=rbox(w,h,BD,fd[j]); hid=(A.get('part')=='roof')==(si<8); o.hide_render=hid; hg=bpy.data.objects.new('hg',None); bpy.context.collection.objects.link(hg); hg.parent=o; hg.location=(0,BD*.515,h*.26); lid=rbox(w*1.03,h*.27,BD*1.03,fd[j]); lid.parent=hg; lid.hide_render=hid; lid.location=(0,-BD*.515,h*.115);
    if isinstance(tc,str):
        im=bpy.data.images.load(LG+tc+'.png',check_existing=True); iw,ih=im.size; k=min(w*.80/iw,h*.50/ih)*(1.12 if tc in('brsport',) else 1); to=obj('t',quad('lg',-iw*k/2,iw*k/2,-ih*k/2,ih*k/2,0,emitmat('lg'+tc,LG+tc+'.png',strength=1.,alpha=True,kinv=True)),(0,-BD/2-.02,-h*.125),parent=o)
    else:
        t=text(nm,1.,emitmat('t'+str(j),color=tc,strength=.95),font=FNT,extrude=.004); xs=[v.co.x for v in t.vertices]; ww=max(xs)-min(xs); k=min(w*.80/ww,h*.40); to=obj('t',t,(0,-BD/2-.02,-h*.13),(math.pi/2,0,0),(k,k,k),parent=o)
    to.hide_render=hid
    if shoe:                                                         # lid flips back, the real shoe springs out and hangs there, turning through its real angles
        TO=T0[12]+3+ORDS[j]*2.6; S_=SL.Shoe(shoe,1.0); [setattr(q,'hide_render',hid) for q in S_.o]; W0,H0_=bpy.data.images[f'{shoe}_1.png'].size; sw=w*1.10; hh=sw*H0_/max(W0,H0_)
        for f in range(0,N+2):
            a=f-TO; op=0 if a<=0 else 1-math.exp(-a/2.2)*math.cos(a*.75); hg.rotation_euler=(-1.95*op,0,0); hg.keyframe_insert('rotation_euler',frame=f)
            b_=0 if a<=1 else 1-math.exp(-(a-1)/3.4)*math.cos((a-1)*.55); p_=Vector((PX(x),-.06,PZ(y)))+Vector((0,-.12*b_,lerp(-h*.30,h*.5+hh*.5+18*u+5*u*math.sin(f*.16+j),b_))); ang=int(a/3.) if 0<a<10 else 0
            S_.key(f,p_,Vector((PX(x),-D0,PZ(y)*.2)),sw*lerp(.55,1.,cl(b_)) if a>1 else .0001,.10*math.sin(f*.13+j*1.7)*cl(b_)+.5*math.exp(-max(0,a)/4.)*(1 if j%2 else -1),0,0,ang)
    P=Vector((PX(x),0,PZ(y))); st=Vector((P.x*random.uniform(.6,1.6)+random.uniform(-1,1),-random.uniform(6.5,8.5),P.z+random.choice((-1,1))*random.uniform(3.,6.))); q1=rq=Quaternion((0,1,0),r); ax=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-1,1))).normalized(); TL=T0[j]; fl=11.
    for f in range(0,N+2):
        k=cl((f-TL+fl)/fl); e=1-(1-k)**2.4 if k<1 else 1; af=f-TL; b=math.exp(-af/3.2)*math.cos(af*1.25)*.10 if af>0 else 0; p=st.lerp(P,e)+Vector((0,0,1.3*math.sin(math.pi*e)*(1-e))); o.location=p+Vector((0,b*1.2,0)); o.rotation_mode='QUATERNION'; o.rotation_quaternion=q1@Quaternion(ax,(1-e)*6.5+b*.45); v=.001 if k<=0 else 1.; o.scale=(v,)*3; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f); o.keyframe_insert('scale',frame=f)
if A.get('part')=='counter':                                       # white display table, like the ones in his store
    pl=rbox(884*u,470*u,BD*1.06,mat('plinth',(.86,.86,.85),.35,spec=.4),.05)
    for f in range(0,N+2): k=cl((f+3)/7.); e=1-(1-k)**3; pl.location=(PX(500),0,PZ(1535+235)-(1-e)*4.2); pl.keyframe_insert('location',frame=f)
cm.location=(0,-D0-BD/2,0); cm.rotation_quaternion=look((0,-D0,0),(0,0,0))
area((-6,-8,6),(math.radians(55),0,math.radians(-36)),5,1050,(1,.97,.93)); area((7,-6,3),(math.radians(70),0,math.radians(50)),4,460,(.94,.97,1)); area((0,-5,9),(math.radians(25),0,0),6,460); s.world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.125,.12,1)
json.dump(T0,open(HERE+'/bl/house_t.json','w'))
if 'test' in A:
    for f in A['test'].split(','): render(s,HERE+'/work/r/t_h'+A['part'],int(f),int(f))
else: render(s,HERE+'/work/r/h_'+A['part']+'2',int(A.get('a',1)),int(A.get('b',N)))
