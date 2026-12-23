"""shoelib.py: his real product photos as cards for Blender. No fake 3D shape: a flat, colour-true photo that always turns towards the camera, tumbling by swapping between the real studio angles."""
from common import *
import glob
from mathutils import Quaternion
SH=HERE+'/cut/shoe/'
ALL=dict(blackmule=(1,2,3),brownslide=(1,2,3),burgslide=(1,2,3),copper=(1,2,3),coral=(1,2,3),darksand=(1,2,3),mauve=(1,2,3),navyheel=(1,2,3),navywedge=(1,2,3),olive=(1,2,3),orangecroc=(1,2,3),pinkkid=(1,2,3),redslide=(1,2,3),roseheel=(1,2,3),tanmule=(1,2,3),whitegum=(1,2,3),greenwedge=(1,2,3),redwhite=(1,2,3),skygum=(1,2,3),tanslip=(1,2,3),whitepump=(1,2,3),blackwhite=(1,2,3),navygum=(1,2,3),navyslip=(1,2,3),orangekid=(1,2,3),pinksand=(1,2,3),rosegold=(1,2,3),pinkrun=(1,2,3),bluerun=(1,))
BRAND=dict(brand_b='navyheel mauve orangecroc roseheel copper blackwhite'.split(),brand_d='redwhite skygum whitegum navygum'.split(),brand_e='navywedge olive redslide'.split(),brand_c='coral tanmule'.split(),brand_a2='pinkkid pinksand burgslide'.split(),brand_a='navyslip orangekid tanslip darksand'.split(),yourbrand='blackmule brownslide greenwedge whitepump bluerun pinkrun'.split())
KINV=False                                                       # set True in scenes that use the Khronos view
NAMES=[n for n in ALL if n not in('bluerun',)]+['bluerun']; _s={}
def shoemesh(n,k=1,strength=1.,sat=1.10):
    """plane, longest side 1, facing -y, upright in z. Object colour multiplies it (depth dimming, fades)."""
    key=(n,k,strength)
    if key in _s: return _s[key]
    m=emitmat(f's_{n}_{k}',SH+f'{n}_{k}.png',strength=strength,objcol=True,alpha=True,sat=sat,kinv=KINV); w,h=bpy.data.images[f'{n}_{k}.png'].size; q=1./max(w,h); me=quad(f'{n}_{k}',-w*q/2,w*q/2,-h*q/2,h*q/2,0,m); _s[key]=me; return me
def kf(o,f,loc=None,rot=None,sc=None):
    if loc is not None: o.location=loc; o.keyframe_insert('location',frame=f)
    if rot is not None: o.rotation_mode='QUATERNION'; o.rotation_quaternion=rot; o.keyframe_insert('rotation_quaternion',frame=f)
    if sc is not None: o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc; o.keyframe_insert('scale',frame=f)
def rq(ax,a): return Quaternion(Vector(ax).normalized(),a)
def face(p,eye,roll=0.,yaw=0.,pitch=0.):
    """rotation that turns a -y facing card at p towards eye, then rolls it in its own plane and leans it a little"""
    d=Vector(eye)-Vector(p); q=d.normalized().to_track_quat('-Y','Z') if d.length>1e-6 else Quaternion(); return q@rq((0,1,0),roll)@rq((0,0,1),yaw)@rq((1,0,0),pitch)
class Shoe:
    """one shoe = up to 3 angle cards; angle(f) picks which real photo is shown, so it tumbles like a stop-motion turntable"""
    def __init__(s,n,strength=1.): s.n=n; s.k=ALL[n]; s.o=[obj('sh',shoemesh(n,k,strength),(0,0,-50)) for k in s.k]
    def key(s,f,p,eye,size,roll=0.,yaw=0.,pitch=0.,ang=0,col=(1,1,1)):
        a=int(ang)%len(s.o)
        for i,o in enumerate(s.o):
            kf(o,f,p,face(p,eye,roll,yaw,pitch),size if i==a else .0001); o.color=(*col,1); o.keyframe_insert('color',frame=f)
def constant_scale(objs):
    """angle swaps must be hard cuts: scale keys are stepped"""
    for o in objs:
        ac=o.animation_data.action; fcs=ac.layers[0].strips[0].channelbags[0].fcurves if hasattr(ac,'layers') else ac.fcurves
        for fc in fcs:
            if fc.data_path=='scale':
                for k in fc.keyframe_points: k.interpolation='CONSTANT'
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
