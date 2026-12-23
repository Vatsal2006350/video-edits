from common import *
import numpy as np
from mathutils import Quaternion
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
