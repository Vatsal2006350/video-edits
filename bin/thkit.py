#!/usr/bin/env python3
"""thkit -- talking-head reel kit (base cut + RVM matte -> grade, words behind the head, cards, captions).

A reel script supplies a Style (grade, behind-word painter, caption painter) and a cards(canvas, t) function;
the kit owns everything that must be identical across reels: frame-indexed compositing (no ffmpeg overlay
chains), head tracking from the matte, word anchors, safe-box placement, stills sheets, encoding.

    import thkit as K
    R = K.Reel('videos/yc-young/work', fixes={'high-goat': 'high-growth'})
    R.render(style, cards, out='picture.mp4')   or   R.stills(style, cards, [0, 5, 10])

Rules baked in (from the ManyChat v1 -> v2 notes): behind words sit in the band above the head (hair may
cross the bottom edge, the face never covers letters), everything centred on x 540 and <= 724 wide,
one caption baseline per font, a hold on the last clean frame if the speaker reaches for the camera.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
CX = 540; MAXW = 724
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')


def F(name, size, index=0):
    p = name if name.startswith('/') else os.path.join(FONTS, name)
    return ImageFont.truetype(p, size, index=index, layout_engine=ImageFont.Layout.RAQM)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return 3 * x * x - 2 * x * x * x
def spring(t, f=2.1, z=0.5):
    if t <= 0: return 0.0
    w = 2 * math.pi * f; wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t))
def win(t, a, b, fin=0.18, fout=0.22):
    if t < a or t > b + fout: return 0.0
    return min(ease((t - a) / fin), 1 - ease((t - b) / fout) if t > b else 1.0)
def tw(f, s): b = f.getbbox(s); return b[2] - b[0]
def fade(im, v):
    if v >= 1: return im
    a = np.array(im); a[..., 3] = (a[..., 3] * clamp(v)).astype(np.uint8); return Image.fromarray(a)


def with_shadow(im, blur=28, off=18, op=150):
    pad = blur * 2
    sh = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = Image.new('L', sh.size, 0); a.paste(im.split()[3].point(lambda v: v * op // 255), (pad, pad + off))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur))); sh.alpha_composite(im, (pad, pad)); return sh, pad


def put(canvas, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.01: return
    if scale != 1.0: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    canvas.alpha_composite(fade(im, alpha), (int(cx - im.width / 2), int(cy - im.height / 2)))


def put_top(canvas, im, top, alpha=1.0, shadow=True, cx=CX):
    if shadow:
        sh, pad = with_shadow(im); put(canvas, sh, cx, top - pad + sh.height / 2, 1.0, 0, alpha)
    else:
        put(canvas, im, cx, top + im.height / 2, 1.0, 0, alpha)


def rgb_reader(path, n):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=W * H * 12)
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.kill()


def gray_reader(path, n):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                         stdout=subprocess.PIPE, bufsize=W * H * 4)
    for _ in range(n):
        b = p.stdout.read(W * H)
        if len(b) < W * H: break
        yield np.frombuffer(b, np.uint8).reshape(H, W)
    p.kill()


class Reel:
    def __init__(self, work, fixes=None, hold_after=None, extend=0.0):
        self.work = work
        cut = json.load(open(os.path.join(work, 'cut.json')))
        self.NB = cut['frames']; self.N = self.NB + int(round(extend * FPS)); self.dur = self.N / FPS
        self.speech_end = self.NB / FPS
        ws = json.load(open(os.path.join(work, 'voice.words.json')))['words']
        fixes = fixes or {}
        merged = []
        for w in ws:   # whisper splits hyphenated words: "co" "-founders." -> "co-founders."
            if merged and w['w'].startswith('-'):
                merged[-1] = dict(merged[-1], w=merged[-1]['w'] + w['w'], end=w['end'])
            else:
                merged.append(dict(w))
        self.words = []
        for w in merged:
            w = dict(w); core = w['w'].strip('.,?!'); tail = w['w'][len(w['w'].rstrip('.,?!')):]
            if core in fixes: w['w'] = fixes[core] + tail
            self.words.append(w)
        self.alpha = os.path.join(work, 'base_alpha_r50.mkv')
        self.base = os.path.join(work, 'base.mp4')
        self.hold_after = hold_after
        ht = os.path.join(work, 'headtop.json')
        if not os.path.exists(ht):
            tops = []
            for a in gray_reader(self.alpha, self.NB):
                rows = (a[:, 330:750] > 128).sum(axis=1); idx = np.nonzero(rows > 25)[0]
                tops.append(int(idx[0]) if len(idx) else 480)
            json.dump(tops, open(ht, 'w'))
        t = np.array(json.load(open(ht)), float); t = np.concatenate([t, np.full(self.N - len(t), t[-1])])
        self.tops = np.array([np.median(t[max(0, k - 7):k + 8]) for k in range(len(t))])

    # -- anchors: exact word match (prefix matching once bound 'You' to "you're")
    def at(self, word, nth=1):
        k = 0
        for w in self.words:
            if w['w'].lower().strip('.,?!') == word.lower():
                k += 1
                if k == nth: return w['start']
        raise SystemExit(f'anchor not found: {word}#{nth}')

    def head_top(self, s, e, pct=15):
        seg = self.tops[int(s * FPS):max(int(s * FPS) + 1, int(e * FPS))]
        return float(np.percentile(seg, pct))

    # -- caption groups: <= 4 words / 22 chars, break on punctuation and pauses
    def groups(self, maxw=4, maxc=22, gap=0.45):
        out, cur = [], []
        for k, w in enumerate(self.words):
            cur.append(w); nxt = self.words[k + 1] if k + 1 < len(self.words) else None
            if (len(cur) >= maxw or w['w'][-1] in '.,?!' or nxt is None or nxt['start'] - w['end'] > gap
                    or len(' '.join(x['w'] for x in cur)) > maxc):
                out.append(cur); cur = []
        return out

    def frame(self, style, cards, rgb, alpha, t):
        a = (alpha.astype(np.float32) / 255)[..., None]
        room, person = style.grade(rgb.astype(np.float32) / 255, a, t)
        beh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); style.behind(beh, t)
        b = np.asarray(beh, np.float32) / 255
        room = room * (1 - b[..., 3:]) + b[..., :3] * b[..., 3:]
        out = room * (1 - a) + person * a
        out = style.post(out, t)                      # whole-picture finishing (vignette, bars, grain, light)
        front = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        shake = cards(front, t) or 0
        style.caption(front, t)
        f = np.asarray(front, np.float32) / 255
        out = out * (1 - f[..., 3:]) + f[..., :3] * f[..., 3:]
        out = style.final(out, t)
        o = (np.clip(out, 0, 1) * 255).astype(np.uint8)
        if shake: o = np.roll(o, (shake if int(t * 30) % 2 else -shake, shake // 2), axis=(1, 0))
        return o

    def _frames(self):
        hold = int(self.hold_after * FPS) if self.hold_after else None; held = None
        last = None
        for i, (rgb, al) in enumerate(zip(rgb_reader(self.base, self.NB), gray_reader(self.alpha, self.NB))):
            if hold is not None and i == hold: held = (rgb.copy(), al.copy())
            if hold is not None and i > hold: rgb, al = held
            last = (rgb, al); yield i, rgb, al
        for i in range(self.NB, self.N):   # tail: the last frame held under whatever the reel draws over it
            yield i, last[0], last[1]

    def stills(self, style, cards, ts, out='stills.jpg', size=(360, 640)):
        want = sorted(int(round(x * FPS)) for x in ts); outs = []
        for i, rgb, al in self._frames():
            if i in want: outs.append(Image.fromarray(self.frame(style, cards, rgb, al, i / FPS)).resize(size))
            if i >= want[-1]: break
        cols = min(6, len(outs)); sheet = Image.new('RGB', (size[0] * cols, size[1] * ((len(outs) + cols - 1) // cols)))
        for k, im in enumerate(outs):
            d = ImageDraw.Draw(im); s = size[0] / W
            d.rectangle((59 * s, 278 * s, 918 * s, 1536 * s), outline=(0, 255, 255))
            sheet.paste(im, ((k % cols) * size[0], (k // cols) * size[1]))
        p = os.path.join(self.work, out); sheet.save(p); return p

    def render(self, style, cards, out='picture.mp4'):
        p = os.path.join(self.work, out)
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                                '-c:v', 'libx264', '-crf', '13', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                                '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', p], stdin=subprocess.PIPE)
        n = 0
        for i, rgb, al in self._frames():
            enc.stdin.write(self.frame(style, cards, rgb, al, i / FPS).tobytes()); n += 1
            if i % 150 == 0: print('frame', i, flush=True)
        enc.stdin.close(); enc.wait()
        if n != self.N: raise SystemExit(f'rendered {n} of {self.N} frames')
        print('picture', p, n, 'frames'); return p


def caption_layer(groups, t, toks_fn, cy, gap=16):
    """Generic caption placement: toks_fn(group, t) -> list of (text, font, fill, stroke, pad, yoff, box)."""
    gi = None
    for k, g in enumerate(groups):
        nxt = groups[k + 1][0]['start'] if k + 1 < len(groups) else None
        end = nxt if (nxt is not None and nxt - g[-1]['end'] < 0.8) else g[-1]['end'] + 0.35
        if g[0]['start'] - 0.05 <= t < end: gi = k; break
    if gi is None: return None, None
    g = groups[gi]; toks = toks_fn(g, t)
    widths = [tw(f, s) + 2 * pad for s, f, _, _, pad, _, _ in toks]
    total = sum(widths) + gap * (len(toks) - 1)
    lay = Image.new('RGBA', (max(W, total + 40), 240), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x = lay.width / 2 - total / 2
    for (s, f, fill, stroke, pad, yoff, box), ww in zip(toks, widths):
        bb = f.getbbox('Hxg'); yy = 120 - (bb[1] + bb[3]) // 2 + yoff
        if box:   # highlight box behind the active word
            d.rounded_rectangle((x - 4, yy + bb[1] - 12, x + ww + 4, yy + bb[3] + 8), 12, fill=box)
        d.text((x + pad, yy), s, font=f, fill=fill, stroke_width=stroke[0], stroke_fill=stroke[1])
        x += ww + gap
    if total > MAXW: lay = lay.resize((int(lay.width * MAXW / total), int(lay.height * MAXW / total)), Image.LANCZOS)
    return lay, g
