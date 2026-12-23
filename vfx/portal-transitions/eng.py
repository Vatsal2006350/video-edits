"""Portal engine: camera falls THROUGH a flat object in the shot (passport, poster, phone screen).
Everything is a homography: quad Q in the outer plate -> its place on screen, moving to the full frame.
Clip(plate).at(t) gives BGR frames of the 60 fps working plates; Out() pipes to ffmpeg."""
import cv2, numpy as np, subprocess, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent; ROOT = D.parents[1]; W, H, FPS = 1080, 1920, 30
def F(n, s):
    """repo font if it is there (fonts are not shipped), else a system face"""
    for p in (str(ROOT/'fonts'/n), '/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(p, s)
        except OSError: pass
    return ImageFont.load_default(size=s)
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
smooth = lambda x: (lambda u: u*u*(3-2*u))(clamp(x))
eo = lambda x: 1-(1-clamp(x))**3
ei = lambda x: clamp(x)**3
def eio(x, p=2.6): x = clamp(x); return x**p/(x**p+(1-x)**p)

class Clip:
    def __init__(s, name): s.c = cv2.VideoCapture(str(D/'plates'/f'{name}.mp4')); s.n = int(s.c.get(7)); s.pos = -1; s.buf = {}
    def at(s, t):
        i = int(clamp(round(t*60), 0, s.n-1))
        if i in s.buf: return s.buf[i]
        if i <= s.pos or i-s.pos > 90: s.c.set(cv2.CAP_PROP_POS_FRAMES, i); s.pos = i-1
        while s.pos < i:
            ok, f = s.c.read()
            if not ok: s.n = s.pos+1; return s.buf[max(s.buf)]
            s.pos += 1
        s.buf[i] = f
        for k in sorted(s.buf)[:-5]: del s.buf[k]
        return f

def blend(c, t, fps=60): # sub-frame blend for near-still slow motion; fps = the SOURCE rate (30 fps clips repeat frames in a 60 plate)
    x = t*fps; i = math.floor(x); a = x-i; f = c.at(i/fps); return f if a < .02 else cv2.addWeighted(f, 1-a, c.at((i+1)/fps), a, 0)
def uniq(c, name): # indices of really new frames in a 60 fps plate (iPhone clips are VFR / 30 fps, so some repeat)
    p = D/'work'/f'u_{name}.npy'
    if not p.exists():
        v = cv2.VideoCapture(str(D/'plates'/f'{name}.mp4')); L = [0]; last = None; i = 0
        while True:
            ok, f = v.read()
            if not ok: break
            g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
            if last is not None and np.abs(g-last).mean() > .45: L.append(i)
            if last is None or L[-1] == i: last = g
            i += 1
        (D/'work').mkdir(exist_ok=True); np.save(p, np.array(L))
    return np.load(p)
_dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); _fc = {}
def slow(c, U, i): # true slow motion: optical-flow in-between of the two real frames around plate index i
    k = int(clamp(np.searchsorted(U, i, 'right')-1, 0, len(U)-2)); u0, u1 = int(U[k]), int(U[k+1]); a = clamp((i-u0)/(u1-u0)); A0 = c.at(u0/60)
    if a < .03: return A0
    A1 = c.at(u1/60)
    if a > .97: return A1
    key = (id(c), k)
    if key not in _fc:
        g = [cv2.cvtColor(cv2.resize(x, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for x in (A0, A1)]
        if len(_fc) > 3: _fc.clear()
        up = lambda f: cv2.resize(f, (A0.shape[1], A0.shape[0]))*4
        _fc[key] = (up(_dis.calc(g[0], g[1], None)), up(_dis.calc(g[1], g[0], None)))
    f, b = _fc[key]; y, x = np.mgrid[0:A0.shape[0], 0:A0.shape[1]].astype(np.float32); R = lambda im, fl, s: cv2.remap(im, x-fl[..., 0]*np.float32(s), y-fl[..., 1]*np.float32(s), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(R(A0, f, a), 1-a, R(A1, b, 1-a), a, 0)
class Trk: # tracked surface (track.py): homography ref -> plate frame index i (float)
    def __init__(s, n): z = np.load(D/'work'/f'{n}.npz'); s.f0 = int(z['f0']); s.q = z['q']; s.r = s.at(float(z['ref']))
    def at(s, i): x = clamp(i-s.f0, 0, len(s.q)-1); k = min(int(x), len(s.q)-2); return np.float32(s.q[k]+(s.q[k+1]-s.q[k])*(x-k))
    def pts(s, P, i): return cv2.perspectiveTransform(np.float32(P).reshape(-1,1,2), cv2.getPerspectiveTransform(s.r, s.at(i))).reshape(-1,2)
def spline(P, n=14): # Catmull-Rom through points
    P = np.float32(P); Q = np.vstack([P[:1], P, P[-1:]]); O = []
    for i in range(len(P)-1):
        a, b, c, d = Q[i:i+4]
        for u in np.linspace(0, 1, n, endpoint=False): O.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    return np.float32(O+[P[-1]])
A = lambda *p: np.float32(p)
def rect(x0, y0, x1, y1): return A((x0,y0),(x1,y0),(x1,y1),(x0,y1))
def hom(a, b): return cv2.getPerspectiveTransform(np.float32(a), np.float32(b))
def warp(im, M, border=cv2.BORDER_REFLECT_101, interp=cv2.INTER_LINEAR, size=(W, H)): return cv2.warpPerspective(im, M, size, flags=interp, borderMode=border)
def fit(im, cx=.5, cy=.5, z=1., asp=W/H, ang=0):
    """crop rect (quad) of aspect asp inside im; z zooms in; ang rotates in degrees"""
    h, w = im.shape[:2]; ch = min(h, w/asp)/z; cw = ch*asp
    x = clamp(cx*w, cw/2, w-cw/2); y = clamp(cy*h, ch/2, h-ch/2); q = rect(x-cw/2, y-ch/2, x+cw/2, y+ch/2)
    if ang: c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); q = (q-A(x,y))@np.float32([[c,s],[-s,c]])+A(x,y)
    return np.float32(q)
SCR = rect(0, 0, W, H)
def view(im, q): return warp(im, hom(q, SCR), interp=cv2.INTER_AREA if (q[1,0]-q[0,0]) > 1500 else cv2.INTER_LINEAR)

def fillrect(asp): # full-screen target for a portal of aspect asp (covers the frame, centred)
    if asp >= W/H: w = H*asp; return rect((W-w)/2, 0, (W+w)/2, H)
    h = W/asp; return rect(0, (H-h)/2, W, (H+h)/2)
def dive(Q0, Q1, p):
    """constant-rate zoom between screen quads: weight follows log scale"""
    s0 = np.linalg.norm(Q0[3]-Q0[0]); s1 = np.linalg.norm(Q1[3]-Q1[0]); s = s0*(s1/s0)**p
    w = (s-s0)/(s1-s0); return np.float32(Q0+(Q1-Q0)*w)
def poly(pts, M=None, size=(W, H), blur=1.2):
    p = np.float32(pts).reshape(-1,1,2)
    if M is not None: p = cv2.perspectiveTransform(p, M)
    m = np.zeros((size[1], size[0]), np.uint8); cv2.fillPoly(m, [np.int32(np.round(np.clip(p, -30000, 30000)*16))], 255, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0,0), blur) if blur else m
def over(bg, fg, m): a = (m.astype(np.float32)/255)[..., None]; return np.clip(bg*(1-a)+fg*a, 0, 255).astype(np.uint8)
def mb(fn, t, on, n=7, sh=.62): # sub-frame motion blur when `on`
    if not on: return fn(t)
    acc = np.zeros((H, W, 3), np.float32)
    for k in range(n): acc += fn(t+(k/(n-1)-.5)*sh/FPS)
    return (acc/n).astype(np.uint8)

# ---- looks
def lut(pts): x, y = zip(*pts); return np.clip(np.interp(np.arange(256), np.array(x)*255, np.array(y)*255), 0, 255).astype(np.uint8)
CURVE = lut([(0,0),(.1,.07),(.35,.34),(.65,.68),(.9,.93),(1,1)])
VIG = None
def grade(im, sat=1.1, temp=0., gain=1., vig=.22, curve=True):
    global VIG
    if curve: im = cv2.LUT(im, CURVE)
    f = im.astype(np.float32)
    g = f@np.float32([.114,.587,.299]); f = g[...,None]+(f-g[...,None])*sat
    f *= np.float32([1-temp, 1, 1+temp])*gain
    if vig:
        if VIG is None:
            y, x = np.mgrid[0:H, 0:W].astype(np.float32); VIG = ((x/W-.5)**2*1.1+(y/H-.5)**2*1.3)
        f *= (1-vig*VIG*2)[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)
def flash(im, a, col=(255,255,255)): return im if a <= .01 else np.clip(im*(1-a)+np.float32(col)*a, 0, 255).astype(np.uint8)
def shake(q, t, t0, amp): d = t-t0; return q if d < 0 or d > .5 else q+A(math.sin(d*70)*amp*math.exp(-d*11), math.cos(d*83)*amp*math.exp(-d*11))

# ---- type
_c = {}
def label(txt, size=50, y=1080, style='white', font='Inter-Bold.ttf', emoji='', key=None):
    """solid IG-style box caption (no shadows). returns RGBA np (H,W,4) premade"""
    k = (txt, size, y, style, font, emoji)
    if k in _c: return _c[k]
    f = F(font, size); lay = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(lay); lines = txt.split('\n')
    fg, bg = {'white': ('#101010','#ffffff'), 'black': ('#ffffff','#0b0b0b'), 'red': ('#ffffff','#c8102e'), 'none': ('#ffffff', None)}[style]
    lh = round(size*1.42); em = None
    if emoji:
        e = Image.new('RGBA', (200*len(emoji), 200)); ImageDraw.Draw(e).text((0,0), emoji, font=ImageFont.truetype('/System/Library/Fonts/Apple Color Emoji.ttc', 160), embedded_color=True)
        e = e.crop(e.getbbox()); em = e.resize((round(e.width*size*1.02/e.height), round(size*1.02)), Image.LANCZOS)
    B = []
    for i, s in enumerate(lines):
        w = f.getlength(s)+((em.width+size*.25) if em and i == len(lines)-1 else 0); B.append((540-w/2, y+i*lh, w))
    if 'Anton' in font:
        x, yy, w = B[0]; bb = f.getbbox(lines[0]); d.rounded_rectangle((x-size*.3, yy+bb[1]-size*.2, x+w+size*.3, yy+bb[3]+size*.2), size*.18, fill=bg)
    elif bg:
        for x, yy, w in B: d.rounded_rectangle((x-size*.42, yy-size*.2, x+w+size*.42, yy+size*1.26), size*.28, fill=bg)
    for i, (s, (x, yy, w)) in enumerate(zip(lines, B)):
        d.text((x, yy), s, font=f, fill=fg)
        if em and i == len(lines)-1: lay.alpha_composite(em, (round(x+w-em.width), round(yy+size*.1)))
    bb = lay.getchannel('A').getbbox(); assert 59 <= bb[0] and bb[2] <= 1021 and bb[2]-bb[0] <= 760 and 278 <= bb[1] and bb[3] <= 1536, (txt, bb)
    a = np.array(lay); _c[k] = a; return a
def put(im, L, a=1., dy=0, z=1.):
    if a <= .01: return im
    if dy or z != 1:
        ys, xs = np.where(L[...,3] > 0); cx, cy = (xs.min()+xs.max())/2, (ys.min()+ys.max())/2
        L = cv2.warpAffine(L, np.float32([[z,0,cx*(1-z)],[0,z,cy*(1-z)+dy]]), (W, H))
    m = L[...,3].astype(np.float32)/255*a; b = im.astype(np.float32); b += (L[...,2::-1].astype(np.float32)-b)*m[...,None]; return np.clip(b,0,255).astype(np.uint8)
def pop(t, t0, t1, d=.16): # (alpha, zoom) for a caption; full on frame 0 when t0<=0
    if t < t0 or t >= t1: return 0, 1
    u = 1 if t0 <= 0 else clamp((t-t0)/d); v = clamp((t1-t)/.12); return min(1, u*1.6)*v, .86+.14*(1+1.6*(u-1)**3+.6*(u-1)**2 if u < 1 else 1)

class Out:
    def __init__(s, path): s.p = subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','14','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',str(path)], stdin=subprocess.PIPE)
    def w(s, f): s.p.stdin.write(np.ascontiguousarray(f).tobytes())
    def close(s): s.p.stdin.close(); assert s.p.wait() == 0
def run(frame, dur, name, argv):
    """--stills t,t.. -> sheet; else full silent render to work/<name>_v.mp4"""
    (D/'work').mkdir(exist_ok=True)
    if '--stills' in argv:
        ts = [float(x) for x in argv[argv.index('--stills')+1].split(',')]; T = []
        for t in ts: f = cv2.resize(frame(t), (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(f, f'{t:.2f}', (4,16), 0, .5, (0,255,255), 1); T.append(f)
        T += [np.zeros_like(T[0])]*(-len(T)%7); cv2.imwrite(str(D/'work'/f'{name}_stills.jpg'), np.vstack([np.hstack(T[i:i+7]) for i in range(0, len(T), 7)])); return
    o = Out(D/'work'/f'{name}_v.mp4')
    for i in range(round(dur*FPS)): o.w(frame(i/FPS))
    o.close()
