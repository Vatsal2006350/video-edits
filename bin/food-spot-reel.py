#!/usr/bin/env python3
"""Food-spot reel: shop/dish b-roll + his own voiceover + animated Hinglish stickers, a Maps-style search
card, a price tag and a location chip, over a ducked music bed. Every overlay is checked against the Instagram safe box before the render.

    python3 bin/food-spot-reel.py <spec.json> [--preview]      # --preview: overlay sheet only, no render

Spec (all times in reel seconds unless noted):
  slug, out_dir, work_dir, search[]          as bin/spec-reel.py
  segments[]                                 spec-reel segments (src/in/out/speed/zoom/cx/cy/grade/push...)
  music   {file, seek, gain, fade_out}       ducked under the voice with sidechaincompress
  voice[] {src, in, out, at, gain}           his speech, cut straight from a source clip (src seconds in/out)
  live[]  {src, in, out, at, gain}           optional natural sound (sizzle, crunch), same shape
  overlays[] {type, start, end, ...}          types below; drawn into a frame-exact PNG layer
     hook     lines[] (Anton, caps) + script (SignPainter, red), y
              [box "#hex", box_gap] solid label per line; [script_bg "#hex"] script on its own pill below
              (script_dy = gap under the last box). Use boxes over busy rooms: free type was unreadable there.
     sticker  text (emoji allowed), y, [size, bg, fg]          white IG-style pill, pops in
     sub      text, y                                         spoken-line caption, Instrument Serif
     search   queries[{text, t, result, ok}], y               Maps-style search bar that types each query
     price    text, sub, x, y                                 tilted tag
     chip     text, y                                         dark glass location chip
     step     num, text, x, y, [fg, fg2]                      recipe step: Anton number + serif italic word
  shadows    false = flat sprites, no drop shadow (default true)
Every overlay is bbox-checked against the IG safe box (x 59-918, y 278-1536) on its fully-shown frame.
"""
import argparse, importlib.util, json, math, re, shutil, subprocess, sys, tempfile, unicodedata
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
EMOJI_FONT = "/System/Library/Fonts/Apple Color Emoji.ttc"
SIGNPAINTER = "/System/Library/Fonts/Supplemental/SignPainter.ttc"
W, H, FPS = 1080, 1920, 30
SAFE = (59, 278, 918, 1536)

_sr = importlib.util.spec_from_file_location("spec_reel", ROOT / "bin/spec-reel.py")
SR = importlib.util.module_from_spec(_sr)
_sr.loader.exec_module(SR)


def run(*a, **kw):
    subprocess.run([str(x) for x in a], check=True, cwd=ROOT, **kw)


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_back(x, s=1.70158):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_out_cubic(x):
    return 1 - (1 - clamp(x)) ** 3


# ------------------------------------------------------------------ text with inline emoji
_EMOJI_CACHE = {}


def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D) or unicodedata.category(ch) == "So"


def emoji_img(seq, h):
    key = (seq, h)
    if key not in _EMOJI_CACHE:
        im = Image.new("RGBA", (400, 220))
        ImageDraw.Draw(im).text((0, 0), seq, font=ImageFont.truetype(EMOJI_FONT, 160), embedded_color=True)
        im = im.crop(im.getbbox())
        _EMOJI_CACHE[key] = im.resize((round(im.width * h / im.height), h), Image.Resampling.LANCZOS)
    return _EMOJI_CACHE[key]


def runs(s):
    out, cur, emo = [], "", None
    for ch in s:
        e = is_emoji(ch)
        if emo is None or e == emo or (emo and ch in "‍️"):
            cur += ch
            emo = e if emo is None else emo
        else:
            out.append((emo, cur)); cur, emo = ch, e
    if cur:
        out.append((emo, cur))
    return out


def text_sprite(s, font, fill, eh):
    """Render one line with inline colour emoji. Returns RGBA cropped to the advance box."""
    asc, desc = font.getmetrics()
    parts = runs(s)
    w = 0
    for emo, t in parts:
        w += (emoji_img(t, eh).width + 6) if emo else font.getlength(t)
    im = Image.new("RGBA", (int(w) + 4, asc + desc + 4))
    d = ImageDraw.Draw(im)
    x = 0
    for emo, t in parts:
        if emo:
            e = emoji_img(t, eh)
            im.alpha_composite(e, (int(x) + 3, max(0, (asc + desc) // 2 - e.height // 2 + 2)))
            x += e.width + 6
        else:
            d.text((x, 0), t, font=font, fill=fill)
            x += font.getlength(t)
    return im


SHADOWS = True  # spec "shadows": false draws every sprite flat


def shadowed(sprite, blur=14, alpha=0.55, dy=6, pad=40):
    if not SHADOWS:
        return sprite
    im = Image.new("RGBA", (sprite.width + 2 * pad, sprite.height + 2 * pad))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    a = Image.new("L", im.size, 0)
    a.paste(sprite.split()[3], (pad, pad + dy))
    a = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    sh.putalpha(a)
    im.alpha_composite(sh)
    im.alpha_composite(sprite, (pad, pad))
    return im


# ------------------------------------------------------------------ overlay sprites (static parts, cached)
def sprite_sticker(o):
    size = o.get("size", 46)
    font = ImageFont.truetype(str(FONTS / o.get("font", "Inter-SemiBold.ttf")), size)
    lines = o["text"].split("\n")
    rows = [text_sprite(l, font, o.get("fg", "#111111"), round(size * 1.05)) for l in lines]
    px, py, gap = 30, 18, round(size * 0.18)
    bw = max(r.width for r in rows) + 2 * px
    bh = sum(r.height for r in rows) + gap * (len(rows) - 1) + 2 * py
    im = Image.new("RGBA", (bw, bh))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=o.get("radius", 22), fill=o.get("bg", "#ffffff"))
    y = py
    for r in rows:
        im.alpha_composite(r, ((bw - r.width) // 2, y)); y += r.height + gap
    return shadowed(im, blur=16, alpha=0.35, dy=8)


def sprite_sub(o):
    size = o.get("size", 66)
    font = ImageFont.truetype(str(FONTS / o.get("font", "InstrumentSerif-Regular.ttf")), size)
    rows = [text_sprite(l, font, o.get("fg", "#fffaf2"), round(size * 0.9)) for l in o["text"].split("\n")]
    bw = max(r.width for r in rows)
    bh = sum(r.height for r in rows) - 6
    im = Image.new("RGBA", (bw, bh))
    y = 0
    for r in rows:
        im.alpha_composite(r, ((bw - r.width) // 2, y)); y += r.height - 6
    if o.get("halo"):  # tight dark edge + soft glow: thin light script stays legible on white tiles / steel
        im = shadowed(im, blur=3, alpha=0.9, dy=1, pad=12)
        return shadowed(im, blur=18, alpha=0.75, dy=2, pad=30)
    return shadowed(im, blur=10, alpha=0.85, dy=3, pad=30)


def hook_layers(o):
    """Anton caps lines + a red SignPainter script word overprinted across the last line."""
    size = o.get("size", 150)
    anton = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), size)
    lines = [text_sprite(l, anton, o.get("fg", "#fff6e8"), round(size * 0.8)) for l in o["lines"]]
    script = None
    if o.get("script"):
        sf = ImageFont.truetype(SIGNPAINTER, o.get("script_size", round(size * 0.95)), index=0)
        script = text_sprite(o["script"], sf, o.get("script_color", "#e8322b"), round(size * 0.6))
    if o.get("box"):  # solid label behind each line (IG text-box look): legible on any wall, no shadow needed
        lines = [boxed(l, o["box"], round(size * 0.2), round(size * 0.14), round(size * 0.1)) for l in lines]
    if script and o.get("script_bg"):
        ss = o.get("script_size", round(size * 0.95))
        script = boxed(script, o["script_bg"], round(ss * 0.32), round(ss * 0.16), round(ss * 0.5))
    return [shadowed(l, blur=18, alpha=0.6, dy=6) for l in lines], (shadowed(script, blur=12, alpha=0.5, dy=4) if script else None)


def boxed(sprite, fill, px, py, radius):
    """Crop a text sprite to its ink and put it on a solid rounded box."""
    ink = sprite.crop(sprite.getbbox())
    im = Image.new("RGBA", (ink.width + 2 * px, ink.height + 2 * py))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=radius, fill=fill)
    im.alpha_composite(ink, (px, py))
    return im


def pin_icon(h, color=(234, 67, 53)):
    s = 4
    im = Image.new("RGBA", (h * s, h * s))
    d = ImageDraw.Draw(im)
    r = h * s * 0.32
    cx, cy = h * s / 2, h * s * 0.36
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    d.polygon([(cx - r * 0.86, cy + r * 0.5), (cx + r * 0.86, cy + r * 0.5), (cx, h * s * 0.96)], fill=color)
    d.ellipse((cx - r * 0.4, cy - r * 0.4, cx + r * 0.4, cy + r * 0.4), fill=(255, 255, 255))
    return im.resize((h, h), Image.Resampling.LANCZOS)


def glass_icon(h):
    s = 4
    im = Image.new("RGBA", (h * s, h * s))
    d = ImageDraw.Draw(im)
    r = h * s * 0.3
    d.ellipse((h * s * 0.12, h * s * 0.12, h * s * 0.12 + 2 * r, h * s * 0.12 + 2 * r), outline=(95, 99, 104), width=int(h * s * 0.1))
    d.line((h * s * 0.62, h * s * 0.62, h * s * 0.9, h * s * 0.9), fill=(95, 99, 104), width=int(h * s * 0.11))
    return im.resize((h, h), Image.Resampling.LANCZOS)


def draw_search(o, t):
    """Maps-style search card at time t. Generic UI (no third-party logo): search pill + result row per query."""
    reg = ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), 40)
    small = ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), 33)
    cw = o.get("w", 680)
    card = Image.new("RGBA", (cw, 640))
    d = ImageDraw.Draw(card)
    qs = [q for q in o["queries"] if t >= q["t"]]
    if not qs:
        return None
    q = qs[-1]
    # search pill
    d.rounded_rectangle((0, 0, cw - 1, 110), radius=55, fill="#ffffff")
    card.alpha_composite(glass_icon(46), (34, 32))
    typed_n = int(clamp((t - q["t"]) / max(0.05, q.get("type_dur", 0.9))) * len(q["text"]))
    typed = q["text"][:typed_n]
    d.text((100, 28), typed, font=reg, fill="#202124")
    if typed_n < len(q["text"]) or (t * 2) % 1 < 0.5:
        cx = 100 + reg.getlength(typed) + 4
        d.rectangle((cx, 30, cx + 3, 80), fill="#1a73e8")
    # results: one row per query already finished typing
    y = 132
    for qq in o["queries"]:
        if t < qq["t"] + qq.get("type_dur", 0.9) + 0.15:
            continue
        k = ease_out_cubic((t - (qq["t"] + qq.get("type_dur", 0.9) + 0.15)) / 0.25)
        row = Image.new("RGBA", (cw, 120))
        rd = ImageDraw.Draw(row)
        ok = qq.get("ok", True)
        rd.rounded_rectangle((0, 0, cw - 1, 112), radius=28, fill="#ffffff" if ok else "#fff1f0")
        row.alpha_composite(pin_icon(60, (234, 67, 53) if ok else (150, 150, 150)), (26, 26))
        title_color = "#202124" if ok else "#8a8a8a"
        rd.text((104, 16), qq["text"], font=reg, fill=title_color)
        if not ok:
            tw = reg.getlength(qq["text"])
            rd.line((102, 42, 108 + tw, 42), fill="#d93025", width=5)
        rd.text((104, 64), qq.get("result", ""), font=small, fill="#5f6368" if ok else "#d93025")
        badge = emoji_img("✅" if ok else "❌", 52)
        row.alpha_composite(badge, (cw - badge.width - 26, 30))
        row.putalpha(row.split()[3].point(lambda v: int(v * k)))
        card.alpha_composite(row, (0, int(y + (1 - k) * 30)))
        y += 128
    return shadowed(card.crop((0, 0, cw, max(118, y))), blur=18, alpha=0.4, dy=8)


def sprite_price(o):
    anton = ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), o.get("size", 120))
    sub = ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), 36)
    tw = anton.getlength(o["text"])
    sw = sub.getlength(o.get("sub", ""))
    w = int(max(tw, sw) + 150)
    h = round(o.get("size", 120) * 1.3 + 110) if o.get("sub") else round(o.get("size", 120) * 1.3 + 40)
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.polygon([(0, h / 2), (60, 0), (w - 1, 0), (w - 1, h - 1), (60, h - 1)], fill=o.get("bg", "#ffd23f"))
    d.ellipse((34, h / 2 - 13, 60, h / 2 + 13), fill=(0, 0, 0, 0))
    d.text((95, 18), o["text"], font=anton, fill="#141414")
    if o.get("sub"):
        d.text((99, 30 + o.get("size", 120) * 1.3), o["sub"], font=sub, fill="#141414")
    im = im.rotate(o.get("angle", -6), resample=Image.Resampling.BICUBIC, expand=True)
    return shadowed(im, blur=18, alpha=0.5, dy=10)


def sprite_chip(o):
    font = ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), o.get("size", 40))
    rows = [text_sprite(l, font, "#ffffff", round(o.get("size", 40) * 1.05)) for l in o["text"].split("\n")]
    bw = max(r.width for r in rows) + 64
    bh = sum(r.height for r in rows) + 40
    im = Image.new("RGBA", (bw, bh))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=30, fill=(18, 18, 22, 205))
    y = 20
    for r in rows:
        im.alpha_composite(r, (32, y)); y += r.height
    return shadowed(im, blur=14, alpha=0.4, dy=6)


def sprite_step(o):
    """Recipe step label: big Anton number + Instrument Serif italic word, left-aligned."""
    num = text_sprite(o["num"], ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), o.get("size", 150)), o.get("fg", "#ffffff"), 10)
    lab = text_sprite(o["text"], ImageFont.truetype(str(FONTS / "InstrumentSerif-Italic.ttf"), round(o.get("size", 150) * 0.58)),
                      o.get("fg2", "#fff3dc"), round(o.get("size", 150) * 0.42))
    gap = 22
    im = Image.new("RGBA", (num.width + gap + lab.width, num.height))
    im.alpha_composite(num, (0, 0))
    im.alpha_composite(lab, (num.width + gap, num.height - lab.height - round(num.height * 0.12)))
    return shadowed(im, blur=14, alpha=0.7, dy=5)


# ------------------------------------------------------------------ per-frame layer
class Layer:
    def __init__(self, overlays):
        self.ov = overlays
        self.cache = {}

    def static(self, i, o):
        if i not in self.cache:
            self.cache[i] = {"sticker": sprite_sticker, "sub": sprite_sub, "price": sprite_price,
                             "chip": sprite_chip, "hook": hook_layers, "step": sprite_step}[o["type"]](o)
        return self.cache[i]

    def place(self, frame, spr, cx, y, scale=1.0, alpha=1.0, dy=0.0):
        if scale != 1.0:
            spr = spr.resize((max(1, round(spr.width * scale)), max(1, round(spr.height * scale))), Image.Resampling.BICUBIC)
        if alpha < 1.0:
            spr = spr.copy(); spr.putalpha(spr.split()[3].point(lambda v: int(v * alpha)))
        frame.alpha_composite(spr, (int(cx - spr.width / 2), int(y - spr.height / 2 + dy)))

    def frame(self, t, scrims=True):
        fr = Image.new("RGBA", (W, H))
        for i, o in enumerate(self.ov):
            s, e = o["start"], o["end"]
            if not (s <= t < e):
                continue
            k_in = (t - s) / o.get("in", 0.22)
            k_out = clamp((e - t) / o.get("out", 0.16))
            cx = o.get("x", 540)
            typ = o["type"]
            if typ == "search":
                spr = draw_search(o, t)
                if spr:
                    a = ease_out_cubic(k_in) * k_out
                    # the card grows downward as results appear: anchor its TOP edge at o["y"]
                    self.place(fr, spr, cx, o["y"] + spr.height / 2, scale=0.94 + 0.06 * ease_out_back(k_in), alpha=a)
                continue
            spr = self.static(i, o)
            if typ == "hook":
                lines, script = spr
                y = o["y"]
                if scrims and o.get("scrim", 0):  # soft dark pad behind the whole hook block, fades with it
                    bh = round(o.get("size", 150) * o.get("lead", 0.98) * len(lines) + (script.height if script else 0) + 40)
                    sc_im = Image.new("L", (W, H), 0)
                    ImageDraw.Draw(sc_im).rounded_rectangle((90, y + 10, W - 90, y + bh), radius=80, fill=int(255 * o["scrim"]))
                    sc_im = sc_im.filter(ImageFilter.GaussianBlur(60)).point(lambda v: int(v * clamp(k_in * 1.5) * k_out))
                    black = Image.new("RGBA", (W, H), (0, 0, 0, 255)); black.putalpha(sc_im)
                    fr.alpha_composite(black)
                for j, l in enumerate(lines):
                    kj = clamp((t - s - j * 0.09) / 0.32)
                    self.place(fr, l, cx, y + l.height / 2, alpha=ease_out_cubic(kj) * k_out, dy=(1 - ease_out_cubic(kj)) * 60)
                    y += (l.height + o.get("box_gap", 8)) if o.get("box") else round(o.get("size", 150) * o.get("lead", 0.98))
                if script:
                    ks = clamp((t - s - o.get("script_delay", 0.3)) / 0.35)
                    if ks > 0:
                        sc = script.copy()
                        m = Image.new("L", sc.size, 0)
                        ImageDraw.Draw(m).rectangle((0, 0, int(sc.width * ease_out_cubic(ks)), sc.height), fill=255)
                        a = Image.composite(sc.split()[3], Image.new("L", sc.size, 0), m)
                        sc.putalpha(a.point(lambda v: int(v * k_out)))
                        fr.alpha_composite(sc, (int(cx - sc.width / 2 + o.get("script_dx", 0)), int(y + o.get("script_dy", -40))))
                continue
            if typ in ("sticker", "price", "chip"):
                sc = 0.55 + 0.45 * ease_out_back(k_in) if typ != "chip" else 1.0
                dy = 0 if typ != "chip" else (1 - ease_out_cubic(k_in)) * 40
                self.place(fr, spr, cx, o["y"], scale=sc, alpha=clamp(k_in * 2) * k_out, dy=dy)
            elif typ == "step":  # left-anchored at x, slides in from the left with the cut
                k = ease_out_cubic(k_in)
                sp = spr.copy(); sp.putalpha(sp.split()[3].point(lambda v: int(v * clamp(k_in * 2) * k_out)))
                fr.alpha_composite(sp, (int(o.get("x", 40) - (1 - k) * 60), int(o["y"] - sp.height / 2)))
            elif typ == "sub":
                self.place(fr, spr, cx, o["y"], alpha=clamp(k_in * 1.6) * k_out, dy=(1 - ease_out_cubic(k_in)) * 14)
        return fr


def safe_check(layer, overlays):
    bad = []
    for o in overlays:
        t = min(o["end"] - 0.05, o["start"] + max(0.6, o.get("check_at", 0.6)))
        if o["type"] == "search":
            t = o["end"] - 0.1
        bb = layer.frame(t, scrims=False).split()[3].point(lambda v: 255 if v > 40 else 0).getbbox()
        ok = bb and bb[0] >= SAFE[0] and bb[1] >= SAFE[1] and bb[2] <= SAFE[2] and bb[3] <= SAFE[3]
        print(f"  {o['type']:8} {o.get('text', o.get('lines', ''))!s:.44} bbox {bb} {'ok' if ok else 'OUTSIDE SAFE BOX'}")
        if not ok:
            bad.append(o)
    return bad


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--preview", action="store_true", help="overlay check sheet only")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text())
    global SHADOWS
    SHADOWS = spec.get("shadows", True)
    slug = spec["slug"]
    out_dir = Path(spec["out_dir"]).expanduser()
    work = Path(spec.get("work_dir", ROOT / ".work" / slug)).expanduser()
    if not work.is_absolute():
        work = ROOT / work
    work.mkdir(parents=True, exist_ok=True)
    SR.SEARCH = [Path(d).expanduser() for d in spec.get("search", [])] + [Path.home() / "Downloads"]
    master, upload = out_dir / f"{slug}.mp4", out_dir / f"{slug}_IG.mp4"
    if master.exists() or upload.exists():
        sys.exit(f"{slug}: export exists; choose a new slug")
    for seg in spec["segments"]:
        SR.check_denylist(SR.find(seg["src"]))
    layer = Layer(spec["overlays"])
    print("safe-box check:")
    bad = safe_check(layer, spec["overlays"])
    if args.preview:
        times = spec.get("check_times") or sorted({round(o["start"] + 0.7, 2) for o in spec["overlays"]})
        tiles = []
        for t in times:
            im = Image.new("RGBA", (W, H), (60, 60, 60, 255))
            d = ImageDraw.Draw(im)
            d.rectangle(SAFE, outline=(0, 255, 0, 255), width=4)
            im.alpha_composite(layer.frame(t))
            d.text((20, 20), f"{t:.2f}s", fill="yellow", font=ImageFont.truetype(str(FONTS / "Inter-Bold.ttf"), 60))
            tiles.append(im.convert("RGB").resize((360, 640)))
        cols = 6
        sheet = Image.new("RGB", (cols * 360, math.ceil(len(tiles) / cols) * 640))
        for k, tl in enumerate(tiles):
            sheet.paste(tl, ((k % cols) * 360, (k // cols) * 640))
        sheet.save(work / "overlay_sheet.jpg", quality=85)
        print(work / "overlay_sheet.jpg")
        return
    if bad:
        sys.exit("overlays outside the IG safe box; fix the spec")

    with tempfile.TemporaryDirectory(dir=work, prefix="build-") as tmp:
        tmp = Path(tmp)
        parts = [SR.render_segment(i, s, tmp, False) for i, s in enumerate(spec["segments"])]
        transitions = [{"type": "cut"}] + [s.get("into", {"type": "cut"}) for s in spec["segments"][1:]]
        jv, ja = SR.join(parts, transitions, tmp)
        total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", jv],
                                     capture_output=True, text=True).stdout)
        n = round(total * FPS)
        print(f"picture {total:.2f}s {n} frames")

        # audio: music bed ducked by voice (+ optional live sound)
        def clip_audio(c, name):
            src = SR.find(c["src"])
            p = work / name
            # trim inside the graph and pad with whole_dur: an input-side -t ends the output at the clip's end
            # even with apad
            run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", c["in"], "-i", src, "-vn",
                "-af", f"atrim=0:{c['out'] - c['in']:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                       f"highpass=f=80,{c.get('af', 'loudnorm=I=-16:TP=-2:LRA=7')},aresample=48000,"  # loudnorm outputs 192 kHz
                       f"afade=t=in:d=0.04,afade=t=out:st={c['out'] - c['in'] - 0.08:.3f}:d=0.08,volume={c.get('gain', 1.0)},"
                       f"adelay={int(c['at'] * 1000)}|{int(c['at'] * 1000)},apad=whole_dur={total:.3f}", "-c:a", "pcm_s24le", p)
            return p
        vos = [clip_audio(v, f"vo{k}.wav") for k, v in enumerate(spec.get("voice", []))]
        lives = [clip_audio(v, f"live{k}.wav") for k, v in enumerate(spec.get("live", []))]
        m = spec["music"]
        inputs = ["-ss", m.get("seek", 0), "-i", Path(m["file"]).expanduser()]
        for p in vos + lives:
            inputs += ["-i", p]
        g = [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},afade=t=in:d=0.05,"
             f"afade=t=out:st={total - m.get('fade_out', 1.2):.3f}:d={m.get('fade_out', 1.2)},volume={m.get('gain', 0.55)},"
             # house override: compress the music bed. A dynamic song (Achchi Lagti Ho) hit -1.1 dBTP in the IG copy
             f"acompressor=threshold=0.125:ratio=3:attack=8:release=200:makeup=1.4,apad=whole_dur={total:.3f}[mus]"]
        if vos:
            vl = "".join(f"[{k + 1}:a]" for k in range(len(vos)))
            g.append(f"{vl}amix=inputs={len(vos)}:normalize=0,asplit=2[vo][key]")
            g.append(f"[mus][key]sidechaincompress=threshold=0.03:ratio={m.get('duck_ratio', 6)}:attack=15:release=350[duck]")
            mixl, cnt = "[duck][vo]", 2
        else:
            mixl, cnt = "[mus]", 1
        for k in range(len(lives)):
            mixl += f"[{len(vos) + k + 1}:a]"; cnt += 1
        # duration=first ended wherever the sidechain branch hit EOF (20.9-21.8 s on a 22.0 s reel, varying run
        # to run). Mix to the longest input, pad, then cut to the picture length.
        g.append(f"{mixl}amix=inputs={cnt}:normalize=0:duration=longest,alimiter=limit=0.84:attack=1:release=60,"
                 f"loudnorm=I=-14:TP=-3:LRA=11,aresample=48000,"  # true-peak safe before export-ig (reel 04 hit -1.1 dBTP)
                 f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[a]")
        mix = work / "mix.m4a"  # kept for inspection
        run("ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(g), "-map", "[a]",
            "-t", f"{total:.3f}", "-ar", "48000", "-c:a", "aac", "-b:a", "256k", mix)

        # overlay layer, frame-exact; empty frames share one blank PNG
        ld = tmp / "layer"
        ld.mkdir()
        blank = tmp / "blank.png"
        Image.new("RGBA", (W, H)).save(blank)
        for i in range(n):
            t = i / FPS
            dst = ld / f"frame_{i:05d}.png"
            if any(o["start"] <= t < o["end"] for o in spec["overlays"]):
                layer.frame(t).save(dst, compress_level=1)
            else:
                dst.symlink_to(blank)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "phone").mkdir(exist_ok=True)
        run("python3", "bin/composite-layers.py", "--base", jv, "--out", master, "--audio", mix, "--frames", n,
            "--op", f"layer:{ld}")
    for f in (master,):
        durs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=duration", "-of", "csv=p=0", f],
                              capture_output=True, text=True).stdout.split()
        if abs(float(durs[0]) - float(durs[-1])) > 0.1:
            sys.exit(f"{f.name}: video/audio durations differ {durs}")
    # bright, dense music beds overshoot in the IG AAC encode; spec "ig_limit" lowers export-ig's limiter
    # (reel 04 on Upside Down: default 0.77 gave -0.9 dBTP, 0.6 gives -2.9 at -14.4 LUFS)
    env = dict(__import__("os").environ, IG_LIMIT=str(spec.get("ig_limit", 0.77)))
    run("bash", "bin/export-ig.sh", master, upload, env=env)
    run("python3", "bin/reel-qc.py", "master", master, "--ig", upload)
    run("ffmpeg", "-nostdin", "-v", "error", "-i", upload, "-vf", "scale=608:1080", "-c:v", "libx264",
        "-crf", 26, "-c:a", "copy", "-movflags", "+faststart", out_dir / "phone" / master.name)
    marks = spec.get("safe_marks") or [0.6, total / 2, total - 0.8]
    run("python3", "bin/ig-safe.py", "view", upload, out_dir / f"{slug}_safe.jpg", *[f"{x:.2f}" for x in marks])
    print(f"done {slug} {total:.2f}s -> {master}")


if __name__ == "__main__":
    main()
