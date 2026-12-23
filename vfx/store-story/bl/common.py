import bpy,math,json,sys,os,random
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=HERE+'/bl/tex/'
DIN='/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf'
def args(): 
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; return dict(x.split('=',1) for x in a)
def reset(samples=48,res=100,alpha=False,look='AgX - Medium High Contrast',blur=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=(d.type=='METAL')
    p.kernel_optimization_level='OFF'                       # background shader compiles crashed the phone scene and turned single boxes black
    s.cycles.device='GPU'; s.cycles.samples=samples; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.03; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'
    try: s.cycles.denoising_use_gpu=True
    except Exception: pass
    s.cycles.max_bounces=6; s.cycles.glossy_bounces=3; s.cycles.transparent_max_bounces=16; s.cycles.sample_clamp_indirect=6
    s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.resolution_percentage=res; s.render.fps=30; s.render.film_transparent=alpha; s.render.use_persistent_data=os.environ.get('PD','1')=='1'
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA' if alpha else 'RGB'; s.render.image_settings.compression=20
    s.view_settings.view_transform='AgX' if look.startswith('AgX') else 'Standard'
    try: s.view_settings.look=look
    except Exception as e: print('look',e)
    s.render.use_motion_blur=blur; s.render.motion_blur_shutter=.5
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.004,.006,.01,1); bg.inputs[1].default_value=1
    return s
def mat(name,color=(.5,.5,.5),rough=.5,metal=0.,emit=None,strength=1.,spec=.5,coat=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec; b.inputs['Coat Weight'].default_value=coat
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=strength
    return m
def kinv_nodes(m,src):
    """undoes what the Khronos PBR Neutral view does to a photo (it subtracts up to .04 and rolls off above .76), so a real photo comes out as it went in"""
    n=m.node_tree.nodes; l=m.node_tree.links
    def M(op,a,b=None,c=None):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: l.new(v,q.inputs[i])
        return q.outputs[0]
    sp=n.new('ShaderNodeSeparateColor'); l.new(src,sp.inputs[0]); r,g,b=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    q=M('MINIMUM',M('MAXIMUM',M('MAXIMUM',r,g),b),.965); hi=M('GREATER_THAN',q,.76); k=M('ADD',M('MULTIPLY',hi,M('DIVIDE',M('ADD',.52,M('DIVIDE',.0576,M('SUBTRACT',1.,q))),q)),M('SUBTRACT',1.,hi))
    r,g,b=[M('MULTIPLY',c,k) for c in (r,g,b)]; y=M('MAXIMUM',M('MINIMUM',M('MINIMUM',r,g),b),0.); lo=M('LESS_THAN',y,.04); d=M('ADD',M('MULTIPLY',lo,M('SUBTRACT',M('SQRT',M('DIVIDE',y,6.25)),y)),M('MULTIPLY',M('SUBTRACT',1.,lo),.04))
    co=n.new('ShaderNodeCombineColor'); [l.new(M('ADD',c,d),co.inputs[i]) for i,c in enumerate((r,g,b))]; return co.outputs[0]
def emitmat(name,img=None,color=(1,1,1),strength=1.,objcol=False,seq=None,alpha=False,sat=1.,val=1.,kinv=False):
    """Emission material. objcol: multiplied by the object's colour (so one keyframe switches a shop on)."""
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); o=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); e.inputs[1].default_value=strength; src=None; tx=None
    if img:
        tx=n.new('ShaderNodeTexImage'); im=bpy.data.images.load(img,check_existing=True); tx.image=im; tx.extension='EXTEND'
        if seq: im.source='SEQUENCE'; tx.image_user.frame_duration=seq[1]; tx.image_user.frame_start=seq[0]; tx.image_user.frame_offset=seq[2]; tx.image_user.use_auto_refresh=True
        src=tx.outputs[0]
        if sat!=1 or val!=1: h=n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; h.inputs['Value'].default_value=val; l.new(src,h.inputs['Color']); src=h.outputs[0]
    if objcol:
        oi=n.new('ShaderNodeObjectInfo'); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
        if src: l.new(src,mx.inputs[6])
        else: mx.inputs[6].default_value=(*color,1)
        l.new(oi.outputs['Color'],mx.inputs[7]); src=mx.outputs[2]
    if src and kinv: src=kinv_nodes(m,src)
    if src: l.new(src,e.inputs[0])
    else: e.inputs[0].default_value=(*color,1)
    out=e.outputs[0]
    if alpha and tx:
        t=n.new('ShaderNodeBsdfTransparent'); x=n.new('ShaderNodeMixShader'); l.new(tx.outputs[1],x.inputs[0]); l.new(t.outputs[0],x.inputs[1]); l.new(out,x.inputs[2]); out=x.outputs[0]
    l.new(out,o.inputs[0]); return m
def mesh(name,v,f,uv=None,m=None):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); 
    if uv:
        u=me.uv_layers.new(name='uv'); 
        for i,c in enumerate(uv): u.data[i].uv=c
    me.update()
    if m: me.materials.append(m)
    return me
def obj(name,me,loc=(0,0,0),rot=(0,0,0),sc=(1,1,1),parent=None):
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=sc; o.parent=parent; return o
def quad(name,x0,x1,z0,z1,y=0,m=None,uv=((0,0),(1,0),(1,1),(0,1))): return mesh(name,[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[(0,1,2,3)],uv,m)
def box(name,x0,x1,y0,y1,z0,z1,m=None):
    v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]; return mesh(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],None,m)
def text(s,size,m,font=DIN,extrude=0.,align='CENTER',bevel=0.,res=3):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=bpy.data.fonts.load(font,check_existing=True); c.size=size; c.extrude=extrude; c.bevel_depth=bevel; c.align_x=align; c.align_y='CENTER'; c.resolution_u=res; c.materials.append(m)
    o=bpy.data.objects.new('t',c); bpy.context.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); return me
def area(loc,rot,size,power,color=(1,1,1),sy=None):
    l=bpy.data.lights.new('a','AREA'); l.energy=power; l.size=size; l.color=color
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('a',l); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; return o
def camera(lens=45,clip=2000):
    c=bpy.data.cameras.new('c'); c.sensor_fit='HORIZONTAL'; c.sensor_width=36; c.lens=lens; c.clip_end=clip; c.clip_start=.01; o=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(o); bpy.context.scene.camera=o; o.rotation_mode='QUATERNION'; return o
def look(eye,tgt,roll=0.):
    f=(Vector(tgt)-Vector(eye)).normalized(); q=f.to_track_quat('-Z','Y'); return q@Matrix.Rotation(math.radians(roll),4,'Z').to_quaternion()
def cl(x,a=0.,b=1.): return max(a,min(b,x))
def ss(x,a=0.,b=1.): x=cl((x-a)/(b-a)); return x*x*(3-2*x)
def eio(x,p=3): x=cl(x); return .5*(2*x)**p if x<.5 else 1-.5*(2*(1-x))**p
def eout(x,p=3): return 1-(1-cl(x))**p
def ein(x,p=3): return cl(x)**p
def lerp(a,b,t): return a+(b-a)*t
def render(s,out,a,b,step=1):
    os.makedirs(out,exist_ok=True); import time
    for f in range(a,b+1,step):
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p) and os.path.getsize(p)>1000: continue
        t=time.time(); s.frame_set(f); s.render.filepath=p[:-4]+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p[:-4]+'.tmp.png',p); print(f'FRAME {f} {time.time()-t:.1f}s',flush=True)
