"""agxinv.py: makes 'inverse' textures: shown by Blender through AgX (Medium High Contrast) they come out exactly like the photo. blender -b -P bl/agxinv.py -- in.png out.exr [in out ..]"""
import bpy,sys,numpy as np,os
import PyOpenColorIO as O
cfg=O.Config.CreateFromFile(os.path.join(bpy.utils.resource_path('LOCAL'),'datafiles','colormanagement','config.ocio')); print('views',list(cfg.getViews('sRGB'))[:8]); LOOK='AgX - Medium High Contrast'
t=O.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'); g=O.LegacyViewingPipeline(); g.setDisplayViewTransform(t); g.setLooksOverrideEnabled(True); g.setLooksOverride(LOOK); cpu=g.getProcessor(cfg).getDefaultCPUProcessor()
def F(x): a=np.ascontiguousarray(x.reshape(-1,3).astype(np.float32)).copy(); cpu.applyRGB(a); return a.reshape(x.shape)
lin=lambda c: np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def inv(tg,n=60):
    tg=np.clip(tg,.004,.985).astype(np.float32); L=lin(tg)+1e-4; x=L.copy()
    for i in range(n): o=np.clip(F(x),.002,.9995); x=np.clip(x*((L+2e-4)/(lin(o)+2e-4))**(1.15 if i<30 else .8),1e-5,40.)
    return x,np.abs(F(x)-tg)
a=sys.argv[sys.argv.index('--')+1:]
if __name__=='__main__':
    for i,o in zip(a[::2],a[1::2]):
        im=bpy.data.images.load(os.path.abspath(i)); w,h=im.size; im.colorspace_settings.name='Non-Color'; p=np.empty(w*h*im.channels,np.float32); im.pixels.foreach_get(p); p=p.reshape(h,w,im.channels); rgb=p[...,:3]; x,e=inv(rgb); print(i,w,h,'error mean/255',round(float(e.mean()*255),2),'99%',round(float(np.percentile(e,99)*255),1),'max linear',round(float(x.max()),1),'99.5%',round(float(np.percentile(x,99.5)),2))
        out=bpy.data.images.new('o',w,h,alpha=True,float_buffer=True); q=np.ones((h,w,4),np.float32); q[...,:3]=x; out.pixels.foreach_set(q.ravel()); out.file_format='OPEN_EXR'; out.filepath_raw=os.path.abspath(o); out.save()
