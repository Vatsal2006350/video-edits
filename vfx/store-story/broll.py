from fx import *
_c={}
def op(n,t,pos=None):
    """Opening-day frame (720x1280) at t seconds, upscaled, gently graded."""
    c=_c.setdefault(n,Clip(f'raw/opening/IMG_{n}.mp4',keep=8)); f=c[t*30+.001]; f=cv2.resize(f,(W,H),interpolation=cv2.INTER_CUBIC).astype(np.float32); b=cv2.GaussianBlur(f,(0,0),1.8); f=f+(f-b)*.55; g=f.mean(2,keepdims=True); f=g+(f-g)*1.14; return curve(f,[(0,0),(.12,.09),(.5,.53),(.86,.92),(1,1)])
