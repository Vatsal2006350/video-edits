"""Shared picture helpers for the compositor: clip reader, RVM sprites, floor/wall type, blur, grade, writer."""
import cv2, numpy as np, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
H0=Path(__file__).resolve().parent; FONTS=H0.parents[1]/"fonts"; W,H=1080,1920; FPS=30
cl=lambda x,a=0.,b=1.: np.minimum(b,np.maximum(a,x))
def ss(x,a=0.,b=1.): x=cl((x-a)/(b-a)); return x*x*(3-2*x)
def eio(x,p=3): x=cl(x); return np.where(x<.5,.5*(2*x)**p,1-.5*(2*(1-x))**p) if isinstance(x,np.ndarray) else (.5*(2*x)**p if x<.5 else 1-.5*(2*(1-x))**p)
def eout(x,p=3): return 1-(1-cl(x))**p
def ein(x,p=3): return cl(x)**p
class Clip:
    """Frame reader with a small cache; forward reads are sequential, jumps seek."""
    def __init__(s,p,size=None,keep=6): s.c=cv2.VideoCapture(str(p)); s.n=int(s.c.get(7)); s.pos=0; s.size=size; s.cache={}; s.keep=keep
    def __getitem__(s,i):
        i=int(np.floor(cl(i,0,s.n-1)+1e-3))                               # 26.9999 is frame 27, not 26
        if i in s.cache: return s.cache[i]
        if i<s.pos or i>s.pos+40: s.c.set(1,i); s.pos=i
        while s.pos<=i:
            ok,f=s.c.read(); s.pos+=1
            if not ok: f=s.cache[max(s.cache)] if s.cache else np.zeros((H,W,3),np.uint8); break
        if s.size and ok: f=cv2.resize(f,s.size,interpolation=cv2.INTER_AREA)
        s.cache[i]=f
        while len(s.cache)>s.keep: s.cache.pop(next(iter(s.cache)))
        return f
class Matte(Clip):
    def __getitem__(s,i): f=super().__getitem__(i); return f[...,0] if f.ndim==3 else f
def sim(s,cx,cy,tx,ty,r=0.):
    """2x3: scale s and rotate r (deg) about (cx,cy), then land that point on (tx,ty)."""
    a=np.radians(r); c,d=s*np.cos(a),s*np.sin(a); return np.array([[c,-d,tx-c*cx+d*cy],[d,c,ty-d*cx-c*cy]],np.float32)
def warp(im,M,size=(W,H),border=cv2.BORDER_REPLICATE,q=cv2.INTER_LINEAR):
    return cv2.warpAffine(im,M,size,flags=q,borderMode=border)
def warpP(im,M,size=(W,H),border=cv2.BORDER_CONSTANT): return cv2.warpPerspective(im,M,size,flags=cv2.INTER_LINEAR,borderMode=border)
def zoomblur(f,c,amt,k=14):
    if amt<.002: return f
    a=np.zeros(f.shape,np.float32)
    for i in range(k): a+=warp(f,sim(1+amt*i/(k-1),c[0],c[1],c[0],c[1])).astype(np.float32).reshape(f.shape)
    return a/k
def over(bg,fg,a): a=a[...,None] if a.ndim==2 else a; return bg*(1-a)+fg*a
_rng=np.random.default_rng(7)
def noise(w,h,scales=((6,1.),(18,.8),(60,.6)),seed=1):
    r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32)
    for s,g in scales: o+=g*cv2.resize(r.random((h//s+3,w//s+3)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
    o-=o.min(); return o/o.max()
def font(n,s):
    """repo font if it is there (fonts are not shipped), else a system face"""
    for p in (str(n) if str(n).startswith("/") else str(FONTS/n),"/System/Library/Fonts/Helvetica.ttc","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try: return ImageFont.truetype(p,s)
        except OSError: pass
    return ImageFont.load_default(size=s)
def textmask(lines,fn,w,h,gap=.06,fit=True,stretch=None):
    """Lines set solid into a w x h block (each line stretched to the full width, block filled top to bottom)."""
    out=np.zeros((h,w),np.uint8); weights=[l[1] if isinstance(l,tuple) else 1 for l in lines]; lines=[l[0] if isinstance(l,tuple) else l for l in lines]
    g=int(h*gap); avail=h-g*(len(lines)-1); y=0
    for t,wt in zip(lines,weights):
        lh=int(avail*wt/sum(weights)); f=font(fn,400); b=f.getbbox(t); im=Image.new("L",(b[2]-b[0],b[3]-b[1])); ImageDraw.Draw(im).text((-b[0],-b[1]),t,font=f,fill=255)
        a=np.asarray(im); out[y:y+lh]=cv2.resize(a,(w,lh),interpolation=cv2.INTER_AREA); y+=lh+g
    return out
def rough(m,amt=.35,seed=3):
    """Brush-worn edge and a few dry gaps, so painted type is not a clean vector."""
    a=cv2.GaussianBlur(m,(0,0),2.2).astype(np.float32)/255; n=noise(m.shape[1],m.shape[0],((3,.7),(9,1.),(40,.5)),seed)
    return cl((a-.5+(n-.5)*amt)*6+.5)*(1-.16*(noise(m.shape[1],m.shape[0],((2,1.),(30,1.2)),seed+5)>.62))
def white_balance(f,k=.55):
    """Pull the tint out of bright, low-saturation areas (the corridor's green/pink whites) and leave skin alone."""
    f=f.astype(np.float32); l=f.max(2,keepdims=True); mn=f.min(2,keepdims=True); sat=(l-mn)/np.maximum(l,1)
    w=ss(l,120,200)*(1-ss(sat,.10,.24))*k; g=f.mean(2,keepdims=True); return f*(1-w)+(g*np.array([.992,.998,1.006],np.float32))*w
def curve(f,pts):
    x=np.linspace(0,255,256); xs,ys=zip(*pts); y=np.interp(x/255,xs,ys)*255; return cv2.LUT(np.clip(f,0,255).astype(np.uint8),y.astype(np.float32).reshape(256,1)) if False else np.interp(np.clip(f,0,255),x,y).astype(np.float32)
def vig(amt=.18):
    y,x=np.mgrid[0:H,0:W].astype(np.float32); r=np.sqrt(((x-W/2)/(W*.72))**2+((y-H*.46)/(H*.66))**2); return (1-amt*ss(r,.55,1.25))[...,None].astype(np.float32)
class Writer:
    def __init__(s,p,crf=10,size=(W,H)): s.p=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{size[0]}x{size[1]}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf",str(crf),"-pix_fmt","yuv420p","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709",str(p)],stdin=subprocess.PIPE); s.n=0
    def add(s,f): s.p.stdin.write(np.clip(f,0,255).astype(np.uint8).tobytes()); s.n+=1
    def close(s): s.p.stdin.close(); s.p.wait(); return s.n
def sheet(p,frames,cols=6,h=640):
    fs=[cv2.resize(np.clip(f,0,255).astype(np.uint8),(int(f.shape[1]*h/f.shape[0]),h),interpolation=cv2.INTER_AREA) for f in frames]; r=[]
    for i in range(0,len(fs),cols):
        x=fs[i:i+cols]; x+= [np.zeros_like(fs[0])]*(cols-len(x)); r.append(np.hstack(x))
    cv2.imwrite(str(p),np.vstack(r),[1,88])
