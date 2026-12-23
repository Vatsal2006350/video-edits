"""nod.py: short node writing. g=NT(material) ; g.m('ADD',a,b) ; g.tex(path,vec) ..."""
import bpy
class NT:
    def __init__(s,m): s.t=m.node_tree if hasattr(m,'node_tree') else m; s.n=s.t.nodes; s.l=s.t.links
    def new(s,ty,**k):
        n=s.n.new(ty)
        for a,b in k.items(): setattr(n,a,b)
        return n
    def put(s,v,i):
        if v is None: return
        if hasattr(v,'is_output'): s.l.new(v,i)
        else:
            try: i.default_value=v
            except Exception: i.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 else (v,)*len(i.default_value)
    def m(s,op,a,b=None,c=None,cl=False):
        n=s.new('ShaderNodeMath',operation=op,use_clamp=cl); [s.put(v,n.inputs[i]) for i,v in enumerate((a,b,c))]; return n.outputs[0]
    def add(s,*a): 
        o=a[0]
        for b in a[1:]: o=s.m('ADD',o,b)
        return o
    def mul(s,*a):
        o=a[0]
        for b in a[1:]: o=s.m('MULTIPLY',o,b)
        return o
    def sub(s,a,b): return s.m('SUBTRACT',a,b)
    def ss(s,x,a,b,lo=0.,hi=1.):
        n=s.new('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); s.put(x,n.inputs['Value']); s.put(a,n.inputs['From Min']); s.put(b,n.inputs['From Max']); n.inputs['To Min'].default_value=lo; n.inputs['To Max'].default_value=hi; return n.outputs[0]
    def xyz(s,v): n=s.new('ShaderNodeSeparateXYZ'); s.l.new(v,n.inputs[0]); return n.outputs
    def cmb(s,x=0.,y=0.,z=0.): n=s.new('ShaderNodeCombineXYZ'); [s.put(v,n.inputs[i]) for i,v in enumerate((x,y,z))]; return n.outputs[0]
    def rgb(s,v): n=s.new('ShaderNodeSeparateColor'); s.l.new(v,n.inputs[0]); return n.outputs
    def v(s,op,a,b=None,sc=None):
        n=s.new('ShaderNodeVectorMath',operation=op); s.put(a,n.inputs[0]); s.put(b,n.inputs[1])
        if sc is not None: s.put(sc,n.inputs['Scale'])
        return n.outputs['Value'] if op in('LENGTH','DOT_PRODUCT','DISTANCE') else n.outputs[0]
    def mix(s,f,a,b,mode='MIX',cl=False):
        n=s.new('ShaderNodeMix',data_type='RGBA',blend_type=mode,clamp_result=cl); s.put(f,n.inputs[0]); s.put(a,n.inputs[6]); s.put(b,n.inputs[7]); return n.outputs[2]
    def shmix(s,f,a,b): n=s.new('ShaderNodeMixShader'); s.put(f,n.inputs[0]); s.l.new(a,n.inputs[1]); s.l.new(b,n.inputs[2]); return n.outputs[0]
    def tex(s,path,vec,cs='Non-Color',ext='REPEAT',interp='Linear',both=False):
        n=s.new('ShaderNodeTexImage',interpolation=interp,extension=ext); im=bpy.data.images.load(path,check_existing=True); im.colorspace_settings.name=cs; n.image=im; s.put(vec,n.inputs[0]); return n if both else n.outputs[0]
    def noise(s,vec,scale,detail=3.,rough=.5,dim='3D'): n=s.new('ShaderNodeTexNoise',noise_dimensions=dim); s.put(vec,n.inputs['Vector']); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough; return n.outputs[0]
    def white(s,vec): n=s.new('ShaderNodeTexWhiteNoise',noise_dimensions='3D'); s.put(vec,n.inputs['Vector']); return n
    def emit(s,c,k=1.): n=s.new('ShaderNodeEmission'); s.put(c,n.inputs[0]); s.put(k,n.inputs[1]); return n.outputs[0]
    def attr(s,name,ty='GEOMETRY'): return s.new('ShaderNodeAttribute',attribute_name=name,attribute_type=ty)
    def val(s,fn,KF,name=None):
        v=s.new('ShaderNodeValue'); 
        if name: v.name=name
        a=[fn(f) for f in KF]
        if max(a)-min(a)<1e-9: v.outputs[0].default_value=a[0]; return v.outputs[0]
        for f,x in zip(KF,a): v.outputs[0].default_value=x; v.outputs[0].keyframe_insert('default_value',frame=f)
        return v.outputs[0]
    def out(s,sh): s.l.new(sh,[n for n in s.n if n.type=='OUTPUT_MATERIAL'][0].inputs[0])
def newmat(name): m=bpy.data.materials.new(name); m.use_nodes=True; return m,NT(m)
