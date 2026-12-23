"""Spec-driven reel builder.

    python3 bin/spec-reel.py <spec.json> [--preview --out x.mp4]

A spec lists segments (clip or still, in/out, speed, framing, grade, audio gain),
the transition into each segment, held captions (font, style, timing, end) and an
optional music bed. Output: master + _IG + phone mirror + safe-box sheet in
spec["out_dir"]. Existing exports are never overwritten.

Spec keys beyond the concert builder:
  out_dir   export folder (default ~/Downloads/reel-batch/<spec dir name>)
  work_dir  scratch folder (default .work/<spec dir name>)
  search    folders searched for segment "src" (default ~/Downloads + work_dir/raw)
Segment keys: src, in, out (clip) | src + dur (still: .heic/.jpg/.png, EXIF-rotated),
  zoom cx cy push fit speed transpose grade vignette grain audio lufs afade_out into{type,d}
  A segment slowed below 0.95x has its own audio muted (atempo-stretched room sound warbles).
  "push" > 0 pushes in, < 0 pulls out over the segment.
  "stab": N stabilises the span with vidstab (N = smoothing frames, 20-60; 45 turns a handheld walk into a
  glide). Find steady or smooth spans first with bin/steady-spans.py.
Caption "hidden": true = not drawn (the overlay layer draws the words, e.g. word-by-word reveal), still re-heard
  by speech-qc when "spoken".
Caption styles: plain, shadow, box, glow, epic (no box: optional "gradient" [top, mid, bottom] fill, dark
  "stroke" outline, tight + deep black shadow; for big title type, e.g. Cinzel Decorative).
  Captions take start/end/fade_in/fade_out; "variation" sets variable-font axes (e.g. [700] for weight).
Speech: before rendering, bin/speech_gate.py refuses any talking segment / voice piece cut inside a word, crossfaded over
  a word, or overlapping another voice; after the master, bin/speech-qc.py re-hears captions marked "spoken": true.
Voiceover: "voice": [{"file", "start", "gain", "af", "from": {"src", "in", "out"}}] mixes cleaned takes in at reel times (duck the bed with
  music "volume_expr"). "caption_words" captions are expanded by the caller.
Grades: none clean cool warm red neon dream mono bw lux (teal shadows, gold highlights) karak karakhaze (tame orange-red indoor wood)
  luxgold (warmer, for interiors) night (deep blue, for dark auditoriums) luxlift (lux with lifted
  mids for dark glasses/phone footage in auditoriums).
"""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = Path.home() / "Downloads/reel-batch/spec-reel"
WORK = ROOT / ".work/spec-reel"
SEARCH = [Path.home() / "Downloads"]
STILL = (".heic", ".jpg", ".jpeg", ".png")
EMOJI_FONT = "/System/Library/Fonts/Apple Color Emoji.ttc"
FPS = 30
DIGESTS = ROOT / ".work/sha256-cache.json"

GRADES = {
    "none": "",
    "clean": "eq=contrast=1.05:saturation=1.06:gamma=0.98",
    "cool": "eq=contrast=1.08:saturation=1.04:gamma=0.97,colorbalance=bs=0.05:bm=0.03:rh=-0.02",
    "warm": "eq=contrast=1.07:saturation=1.08:gamma=0.98,colorbalance=rs=0.04:rm=0.03:bs=-0.03",
    "red": "eq=contrast=1.06:saturation=1.0:gamma=1.02,curves=master='0/0 0.1/0.07 0.5/0.52 1/0.98'",
    "neon": "eq=contrast=1.1:saturation=1.02:gamma=0.95,colorbalance=rh=0.03:bh=0.04,curves=master='0/0 0.15/0.08 0.6/0.6 1/1'",
    "dream": "eq=contrast=1.04:saturation=1.12:gamma=1.0,colorbalance=bs=0.06:bm=0.04",
    "mono": "hue=s=0,eq=contrast=1.12:gamma=0.97,curves=master='0/0 0.1/0.06 0.55/0.55 1/0.98'",
    "lux": "eq=contrast=1.09:saturation=1.05:gamma=0.97,colorbalance=rs=-0.03:bs=0.05:rh=0.05:gh=0.02:bh=-0.04,curves=master='0/0.02 0.12/0.08 0.55/0.56 1/0.97'",
    "luxgold": "eq=contrast=1.08:saturation=1.08:gamma=0.98,colorbalance=rs=0.01:bs=0.02:rm=0.03:bm=-0.02:rh=0.06:gh=0.03:bh=-0.05,curves=master='0/0.02 0.12/0.08 0.55/0.56 1/0.97'",
    "luxlift": "eq=brightness=0.035:contrast=1.06:saturation=1.1:gamma=1.14,colorbalance=rs=-0.02:bs=0.04:rh=0.05:gh=0.02:bh=-0.04,curves=master='0/0.02 0.12/0.1 0.55/0.6 1/0.98'",
    # karak / karakhaze: indoor warm-wood scenes that tonemap too orange-red:
    # pull red/orange saturation, tame the cyan window view; karakhaze adds a haze-cut contrast curve
    "karak": "huesaturation=colors=r:saturation=-0.45:hue=6:strength=3:lightness=1,huesaturation=colors=c+b:saturation=-0.25:strength=2:lightness=1,eq=contrast=1.06:saturation=0.97:gamma=1.01,colorbalance=rs=-0.03:bs=0.03:rm=-0.04:bm=0.02:rh=0.02:gh=0.025:bh=-0.02,curves=master='0/0.02 0.12/0.09 0.55/0.57 1/0.98'",
    "karakhaze": "huesaturation=colors=r:saturation=-0.45:hue=6:strength=3:lightness=1,huesaturation=colors=c+b:saturation=-0.2:strength=2:lightness=1,eq=contrast=1.14:saturation=1.02:gamma=0.96,colorbalance=rs=-0.03:bs=0.03:rm=-0.04:bm=0.02:rh=0.02:gh=0.025:bh=-0.02,curves=master='0/0.01 0.15/0.08 0.5/0.47 0.85/0.85 1/0.97'",
    # window: selfie against a bright airport/plane window that tonemaps near-white:
    # pull the top of the curve down, keep skin warm
    "window": "curves=master='0/0 0.25/0.18 0.6/0.5 0.9/0.82 1/0.94',eq=contrast=1.08:saturation=1.16,colorbalance=rs=0.03:rm=0.04:bm=-0.02:bh=-0.03",
    "night":"eq=contrast=1.12:saturation=1.06:gamma=0.95,colorbalance=bs=0.07:gs=0.01:rh=0.04:bh=-0.02,curves=master='0/0 0.15/0.07 0.6/0.6 1/0.98'",
    # clublift: dark phone clips in clubs / night cars that the HLG tonemap leaves near-black
    "clublift": "curves=master='0/0 0.06/0.11 0.2/0.36 0.5/0.69 0.8/0.91 1/0.99',eq=saturation=0.94",
    # monosoft: B&W for a backlit face by a bright window: shadows lifted, sky held
    "monosoft": "hue=s=0,curves=master='0/0 0.08/0.13 0.3/0.43 0.6/0.66 0.9/0.83 1/0.93',eq=contrast=1.08",
    "bw": "hue=s=0,eq=contrast=1.28:brightness=-0.02:gamma=0.92,curves=master='0/0 0.18/0.08 0.5/0.48 0.85/0.9 1/1'",
}
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
           "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=limited,format=yuv420p")


def run(*args, **kw):
    subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kw)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=color_transfer,r_frame_rate", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return s.get("color_transfer", ""), float(num) / float(den)


def find(name):
    for d in SEARCH:
        if (d / name).exists():
            return d / name
    raise FileNotFoundError(name)


def check_denylist(path):
    cache = json.loads(DIGESTS.read_text()) if DIGESTS.exists() else {}
    key = f"{path}|{path.stat().st_size}|{int(path.stat().st_mtime)}"
    if key not in cache:
        with path.open("rb") as fh:
            cache[key] = hashlib.file_digest(fh, "sha256").hexdigest()
        DIGESTS.parent.mkdir(parents=True, exist_ok=True)
        DIGESTS.write_text(json.dumps(cache, indent=1))
    listed = ROOT / "FOOTAGE-DENYLIST.md"  # optional: file names or SHA-256 sums that must never be used
    deny = listed.read_text().casefold() if listed.exists() else ""
    if path.stem.casefold() in deny or cache[key] in deny:
        raise SystemExit(f"Footage denylist match: {path.name}")
    return cache[key]


# ---------------------------------------------------------------- captions
def emoji_image(ch, height):
    im = Image.new("RGBA", (200, 200))
    ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype(EMOJI_FONT, 160), embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((round(im.width * height / im.height), height), Image.Resampling.LANCZOS)


def caption_png(cap, path):
    """Render one caption layer (1080x1920 RGBA). Styles: plain, shadow, box, glow."""
    font = ImageFont.truetype(str(ROOT / "fonts" / cap["font"]), cap["size"])
    if "variation" in cap:
        font.set_variation_by_axes(cap["variation"])
    lines, style = cap["lines"], cap.get("style", "shadow")
    track = cap.get("tracking", 0)
    fill = cap.get("color", "#fffaf2")
    lead = cap.get("leading", 1.12)
    emoji = cap.get("emoji")
    ascent, descent = font.getmetrics()
    line_h = round(cap["size"] * lead)
    eh = round(cap["size"] * cap.get("emoji_scale", 0.98))

    def width(s):
        if not track:
            return font.getlength(s)
        return sum(font.getlength(c) for c in s) + track * (len(s) - 1)

    def draw_line(draw, x, y, s, color):
        if not track:
            draw.text((x, y), s, font=font, fill=color)
            return
        for c in s:
            draw.text((x, y), c, font=font, fill=color)
            x += font.getlength(c) + track

    text = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(text)
    boxes = []
    y = cap["y"]
    for i, s in enumerate(lines):
        last = i == len(lines) - 1
        w = width(s) + ((eh * 1.0 + cap["size"] * 0.22) if (emoji and last and not cap.get("emoji_line")) else 0)
        x = 540 - w / 2
        boxes.append((x, y, w))
        draw_line(d, x, y, s, fill)
        if emoji and last and not cap.get("emoji_line"):
            em = emoji_image(emoji, eh)
            ex = round(x + width(s) + cap["size"] * 0.22)
            ey = round(y + ascent - eh * 0.92)
            text.alpha_composite(em, (ex, max(0, ey)))
        y += line_h
    if emoji and cap.get("emoji_line"):
        em = emoji_image(emoji, eh)
        text.alpha_composite(em, (540 - em.width // 2, round(y + 6)))

    layer = Image.new("RGBA", (1080, 1920))
    if style == "box":
        pad_x, pad_y, r = cap.get("pad_x", 26), cap.get("pad_y", 14), cap.get("radius", 18)
        bg = Image.new("RGBA", (1080, 1920))
        bd = ImageDraw.Draw(bg)
        for x, y0, w in boxes:
            bd.rounded_rectangle((x - pad_x, y0 + cap.get("box_dy", 0) - pad_y + cap["size"] * 0.08, x + w + pad_x,
                                  y0 + cap.get("box_dy", 0) + cap["size"] * 1.12 + pad_y), r, fill=cap.get("box", "#ffffff"))
        layer.alpha_composite(bg)
    elif style == "glow":
        a = text.getchannel("A")
        for radius, strength, col in ((22, 1.0, cap.get("glow", "#ff9ad5")), (7, 1.0, cap.get("glow", "#ff9ad5"))):
            g = Image.new("RGBA", (1080, 1920), col)
            g.putalpha(a.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * 1.6 * strength))))
            layer.alpha_composite(g)
    elif style == "epic":  # no box: gradient fill, dark outline, tight + deep black shadow (big title type)
        a = text.getchannel("A")
        if cap.get("gradient"):  # per-line vertical gradient, top -> bottom colours
            cols = [tuple(int(c.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) for c in cap["gradient"]]
            grad = Image.new("RGB", (1080, 1920), cols[0])
            gp = grad.load()
            for x0b, y0b, wb in boxes:
                top, h = int(y0b + cap["size"] * 0.12), max(1, int(cap["size"] * 0.95))
                for yy in range(max(0, top - 10), min(1920, top + h + 30)):
                    f = min(1.0, max(0.0, (yy - top) / h)) * (len(cols) - 1)
                    i0 = min(int(f), len(cols) - 2)
                    t = f - i0
                    c = tuple(int(cols[i0][k] + (cols[i0 + 1][k] - cols[i0][k]) * t) for k in range(3))
                    for xx in range(max(0, int(x0b) - 10), min(1080, int(x0b + wb) + 10)):
                        gp[xx, yy] = c
            filled = grad.convert("RGBA")
            filled.putalpha(a)
            text = filled
        sw = cap.get("stroke", 4)
        if sw:
            st = Image.new("RGBA", (1080, 1920), cap.get("stroke_color", "#140a02"))
            st.putalpha(a.filter(ImageFilter.MaxFilter(sw * 2 + 1)).point(lambda v: int(v * 0.92)))
            layer.alpha_composite(st)
        for blur, alpha, dy in ((cap.get("shadow_blur", 24), 0.9, 10), (5, 0.95, 5)):
            sh = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            sh.putalpha(a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(blur)).point(lambda v, al=alpha: min(255, int(v * al * 1.3))))
            base = Image.new("RGBA", (1080, 1920))
            base.alpha_composite(sh, (0, dy))
            base.alpha_composite(layer)
            layer = base
    elif style in ("shadow", "plain"):
        if style == "shadow":
            a = text.getchannel("A")
            sh = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            sh.putalpha(a.filter(ImageFilter.GaussianBlur(cap.get("shadow_blur", 10))).point(lambda v: int(v * 0.75)))
            layer.alpha_composite(sh, (0, 3))
    layer.alpha_composite(text)
    x0, y0, x1, y1 = layer.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    if not (59 <= x0 < x1 <= 918 and x1 - x0 <= 724 and 278 <= y0 < y1 <= 1536):
        raise SystemExit(f"Caption outside IG safe box {cap['lines']}: {(x0, y0, x1, y1)}")
    if cap.get("scrim"):  # soft full-width darkening behind the text; not text, so not bound-checked
        strength = cap["scrim"]
        top, bot = y0 - 170, y1 + 170
        mid = (y0 + y1) / 2
        sc = Image.new("L", (1, 1920))
        for yy in range(max(0, int(top)), min(1920, int(bot))):
            f = 1 - abs(yy - mid) / ((bot - top) / 2)
            sc.putpixel((0, yy), int(255 * strength * max(0.0, f) ** 0.8))
        scrim = Image.new("RGBA", (1080, 1920), (0, 0, 0, 255))
        scrim.putalpha(sc.resize((1080, 1920)))
        scrim.alpha_composite(layer)
        layer = scrim
    layer.save(path)
    return (x0, y0, x1, y1)


# ---------------------------------------------------------------- segments
def still_jpg(src, work):
    """HEIC/JPG -> upright JPG (EXIF orientation applied) in the work dir."""
    from PIL import ImageOps
    tmp = work / f"{src.stem}_raw.jpg"
    run("sips", "-s", "format", "jpeg", "-s", "formatOptions", "95", src, "--out", tmp, stdout=subprocess.DEVNULL)
    out = work / f"{src.stem}_still.jpg"
    ImageOps.exif_transpose(Image.open(tmp)).convert("RGB").save(out, quality=95)
    return out


def render_still(i, seg, work, preview):
    src = still_jpg(find(seg["src"]), work)
    dur = seg["dur"]
    z, cx, cy = seg.get("zoom", 1.0), seg.get("cx", 0.5), seg.get("cy", 0.5)
    W, H = (540, 960) if preview else (1080, 1920)
    if seg.get("fit") == "letterbox":  # whole photo across the width, over a blurred dimmed copy (no one cut off)
        ph = Image.open(src).convert("RGB")
        bw, bh = W * 2, H * 2
        bg = ph.copy()
        sc = max(bw / bg.width, bh / bg.height)
        bg = bg.resize((round(bg.width * sc), round(bg.height * sc)), Image.Resampling.LANCZOS)
        bg = bg.crop(((bg.width - bw) // 2, (bg.height - bh) // 2, (bg.width - bw) // 2 + bw, (bg.height - bh) // 2 + bh))
        bg = bg.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.45))
        fw = round(bw * seg.get("fit_width", 1.0))
        fg = ph.resize((fw, round(ph.height * fw / ph.width)), Image.Resampling.LANCZOS)
        bg.paste(fg, ((bw - fg.width) // 2, round((bh - fg.height) * seg.get("fit_y", 0.5))))
        src = work / f"lb{i:02d}.jpg"
        bg.save(src, quality=95)
        z, cx, cy = 1.0, 0.5, 0.5
    p = seg.get("push", 0.06)
    n = round(dur * FPS)
    # zoompan on an oversampled frame so the push is smooth; never scale:-1 + zoompan s= (it stretches)
    sw, sh = round(W * z * 2 / 2) * 2, round(H * z * 2 / 2) * 2
    zexpr = f"1+{abs(p)}*on/{n}" if p >= 0 else f"{1 + abs(p)}-{abs(p)}*on/{n}"
    chain = [f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos",
             f"crop={W * 2}:{H * 2}:(iw-{W * 2})*{cx}:(ih-{H * 2})*{cy}",
             f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS}"]
    g = GRADES[seg.get("grade", "clean")]
    if g:
        chain.append(g)
    if seg.get("vignette", True):
        chain.append("vignette=angle=PI/5")
    if seg.get("grain"):
        chain.append(f"noise=alls={seg['grain']}:allf=t")
    chain.append("setsar=1,format=yuv420p")
    v, a = work / f"s{i:02d}.mp4", work / f"s{i:02d}.wav"
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", src, "-vf", ",".join(chain),
        "-frames:v", n, "-c:v", "libx264", "-preset", "veryfast" if preview else "medium", "-crf", 23 if preview else 13,
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", v)
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-t", f"{n / FPS:.4f}", "-c:a", "pcm_s24le", a)
    return v, a, n / FPS


def render_segment(i, seg, work, preview):
    src = find(seg["src"])
    if src.suffix.lower() in STILL:
        return render_still(i, seg, work, preview)
    trc, fps = probe(src)
    speed = seg.get("speed", 1.0)
    dur_src = seg["out"] - seg["in"]
    dur = dur_src / speed
    z, cx, cy = seg.get("zoom", 1.0), seg.get("cx", 0.5), seg.get("cy", 0.5)
    chain = []
    if seg.get("transpose"):
        chain.append(f"transpose={seg['transpose']}")
    W, H = (540, 960) if preview else (1080, 1920)
    sw, sh = round(W * z / 2) * 2, round(H * z / 2) * 2
    fit = seg.get("fit")  # whole frame kept, black bars (landscape clips stay landscape); zoom/cx/cy/push/stab are ignored
    chain.append(f"scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos" if fit
                 else f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos")
    if seg.get("stab") and not fit:  # two-pass vidstab on the scaled frame, before the crop, so the crop has margin
        trf = work / f"s{i:02d}.trf"
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", seg["in"], "-t", dur_src, "-i", src,
            "-vf", ",".join(chain + [f"vidstabdetect=shakiness=8:accuracy=15:result={trf}"]), "-f", "null", "-")
        chain.append(f"vidstabtransform=input={trf}:smoothing={int(seg['stab'])}:optzoom=1:zoomspeed=0.2:interpol=bicubic")
    if not fit:
        chain.append(f"crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*{cy}")
    if trc == "arib-std-b67":
        chain.append(TONEMAP)
    if seg.get("push") and not fit:  # slow push-in over the segment
        p = seg["push"]
        expr = f"(1+{p}*t/{dur})" if p >= 0 else f"(1+{-p}-{-p}*t/{dur})"
        chain.append(f"scale={W}*{expr}:-2:eval=frame,crop={W}:{H}")
    if speed != 1.0:
        chain.append(f"setpts=PTS/{speed}")
    chain.append(f"fps={FPS}")
    g = GRADES[seg.get("grade", "clean")]
    if g:
        chain.append(g)
    if seg.get("vignette", True):
        chain.append("vignette=angle=PI/5")
    if seg.get("grain"):
        chain.append(f"noise=alls={seg['grain']}:allf=t")
    if fit:
        chain.append(f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black")
    chain.append("setsar=1,format=yuv420p")
    v = work / f"s{i:02d}.mp4"
    a = work / f"s{i:02d}.wav"
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", seg["in"], "-t", dur_src, "-i", src,
        "-vf", ",".join(chain), "-an", "-frames:v", round(dur * FPS), "-c:v", "libx264",
        "-preset", "veryfast" if preview else "medium", "-crf", 23 if preview else 13,
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", v)
    gain = seg.get("audio", 1.0)
    if speed < 0.95 and gain > 0:  # atempo-stretched room sound warbles like buffering
        print(f"seg {i} {seg['src']}: slowed to {speed}x, its own audio is muted (use voice/music over slow-mo)")
        gain = 0
    af = ["highpass=f=50"]
    if speed != 1.0:
        af.append(f"atempo={speed}" if 0.5 <= speed <= 2 else "atempo=0.5")
    if gain > 0:
        af.append(f"loudnorm=I={seg.get('lufs', -18)}:TP=-2:LRA=9")
        af.append(f"volume={gain}")
    else:
        af.append("volume=0")
    af.append("aresample=48000")
    af.append(f"apad,atrim=0:{dur:.4f}")
    fo = seg.get("afade_out", 0.03)  # a longer tail fade lets a last word ring out instead of stopping dead
    af.append(f"afade=t=in:d=0.02,afade=t=out:st={dur - fo:.4f}:d={fo}")
    if gain <= 0:  # muted: never open the clip's own audio (some iPhone .mov tracks have no decoder)
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{round(dur * FPS) / FPS:.4f}", "-c:a", "pcm_s24le", a)
        return v, a, round(dur * FPS) / FPS
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", seg["in"], "-t", dur_src, "-i", src,
        "-map", "0:a:0", "-ac", "2", "-af", ",".join(af), "-c:a", "pcm_s24le", a)
    return v, a, round(dur * FPS) / FPS


def join(parts, transitions, work):
    """Chain segments with cut / fade / fadeblack / fadewhite transitions."""
    n = len(parts)
    args, fv, fa = [], [], []
    for v, a, _ in parts:
        args += ["-i", v]
    for v, a, _ in parts:
        args += ["-i", a]
    for k in range(n):
        fv.append(f"[{k}:v]settb=AVTB,setpts=PTS-STARTPTS,fps={FPS}[n{k}]")
    cur_v, cur_a, cur_d = "[n0]", f"[{n}:a]", parts[0][2]
    for k in range(1, n):
        t = transitions[k] if k < len(transitions) else {"type": "cut"}
        nv, na, nd = f"[n{k}]", f"[{n + k}:a]", parts[k][2]
        ov, oa = f"[v{k}]", f"[a{k}]"
        if t["type"] == "cut":
            fv.append(f"{cur_v}{nv}concat=n=2:v=1:a=0,settb=AVTB,fps={FPS}{ov}")
            fa.append(f"{cur_a}{na}concat=n=2:v=0:a=1{oa}")
            cur_d = cur_d + nd
        else:
            d = t.get("d", 0.4)
            fv.append(f"{cur_v}{nv}xfade=transition={t['type']}:duration={d}:offset={cur_d - d:.4f}{ov}")
            fa.append(f"{cur_a}{na}acrossfade=d={d}:c1=tri:c2=tri{oa}")
            cur_d = cur_d + nd - d
        cur_v, cur_a = ov, oa
    out_v, out_a = work / "joined.mp4", work / "joined.wav"
    graph = ";".join(fv + fa) if n > 1 else f"[0:v]null[vv];[{n}:a]anull[aa]"
    if n == 1:
        cur_v, cur_a = "[vv]", "[aa]"
    run("ffmpeg", "-nostdin", "-v", "error", "-y", *args, "-filter_complex", graph,
        "-map", cur_v, "-c:v", "libx264", "-preset", "medium", "-crf", 13, "-r", FPS, out_v,
        "-map", cur_a, "-c:a", "pcm_s24le", out_a)
    return out_v, out_a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--preview", action="store_true", help="half-res fast render to scratch, no exports")
    ap.add_argument("--out", help="preview output path")
    args = ap.parse_args()
    spec_path = Path(args.spec)
    if not spec_path.exists() and not spec_path.is_absolute():
        spec_path = HERE / spec_path
    spec = json.loads(spec_path.read_text())
    slug = spec["slug"]
    global OUT, WORK, SEARCH
    group = spec_path.resolve().parent.parent.name if spec_path.parent.name == "specs" else spec_path.resolve().parent.name
    OUT = Path(spec.get("out_dir", f"~/Downloads/reel-batch/{group}")).expanduser()
    WORK = Path(spec.get("work_dir", ROOT / ".work" / group)).expanduser()
    if not WORK.is_absolute():
        WORK = ROOT / WORK
    SEARCH = [Path(d).expanduser() if Path(d).expanduser().is_absolute() else ROOT / d
              for d in spec.get("search", [])] + [WORK / "raw", Path.home() / "Downloads"]
    master, upload = OUT / f"{slug}.mp4", OUT / f"{slug}_IG.mp4"
    if not args.preview and (master.exists() or upload.exists()):
        raise SystemExit(f"{slug}: export exists; choose a new slug")
    for seg in spec["segments"]:
        print(f"{seg['src']}: {check_denylist(find(seg['src']))[:16]}", flush=True)
    # speech gate BEFORE any rendering: no cut inside a word, no two voices at once, no fade over a word
    import speech_gate
    problems = speech_gate.check(spec, find)
    if problems and not spec.get("allow_speech_cuts"):
        for p in problems:
            print("SPEECH CUT:", p)
        raise SystemExit(f"{slug}: {len(problems)} speech problem(s); fix the cut points (see bin/speech_gate.py)")
    DIGESTS.parent.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix=f"build-{slug}-") as tmp:
        work = Path(tmp)
        parts = [render_segment(i, s, work, args.preview) for i, s in enumerate(spec["segments"])]
        transitions = [{"type": "cut"}] + [s.get("into", {"type": "cut"}) for s in spec["segments"][1:]]
        jv, ja = join(parts, transitions, work)
        total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                      "-of", "csv=p=0", jv], capture_output=True, text=True).stdout)
        cap_s = float(spec.get("max_duration", 59.0))   # 59 s by default; a spec may allow up to 90 s
        if total > cap_s:
            raise SystemExit(f"{slug}: {total:.2f}s is over {cap_s:.0f}s (set max_duration in the spec)")
        # captions
        inputs, chain, last = ["-i", jv, "-i", ja], [], "[0:v]"
        idx = 2
        for c, cap in enumerate(spec.get("captions", [])):
            if cap.get("hidden"):  # drawn by the spec's own overlay layer; kept here for speech-qc only
                continue
            png = work / f"cap{c}.png"
            bb = caption_png(cap, png)
            print(f"caption {c} {cap['lines']} bbox {bb}", flush=True)
            if args.preview:
                im = Image.open(png).resize((540, 960), Image.Resampling.LANCZOS)
                im.save(png)
            s, e = cap.get("start", 0.0), min(cap.get("end", total), total)
            fi, fo = cap.get("fade_in", 0.3), cap.get("fade_out", 0.25)
            inputs += ["-loop", "1", "-t", f"{total:.3f}", "-i", png]
            fade = f"[{idx}:v]format=rgba"
            if fi >= 0.05:  # a fade from t=0 would leave frame 0 (the cover) without the hook
                fade += f",fade=t=in:st={s}:d={fi}:alpha=1"
            if e < total - 0.05:
                fade += f",fade=t=out:st={e - fo}:d={fo}:alpha=1"
            chain.append(f"{fade}[c{c}]")
            chain.append(f"{last}[c{c}]overlay=format=auto:enable='gte(t,{s})*lt(t,{e})'[o{c}]")
            last = f"[o{c}]"
            idx += 1
        if spec.get("overlay"):  # one full-length RGBA layer (30 fps, starts at 0) over everything: handwriting, counters
            inputs += ["-i", str(Path(spec["overlay"]).expanduser())]
            size = ",scale=540:960" if args.preview else ""
            chain.append(f"[{idx}:v]format=rgba{size}[ovl]")
            chain.append(f"{last}[ovl]overlay=format=auto:eof_action=pass[oovl]")
            last = "[oovl]"
            idx += 1
        # audio: live + optional music bed
        music = spec.get("music")
        if music:
            inputs += ["-ss", str(music["seek"]), "-i", str(Path(music["file"]).expanduser())]
            md = total - music.get("start", 0)
            chain.append(
                f"[{idx}:a]aresample=48000,atrim=0:{md:.3f},afade=t=in:d={music.get('fade_in', 0.6)},"
                f"afade=t=out:st={md - music.get('fade_out', 1.5):.3f}:d={music.get('fade_out', 1.5)},"
                f"volume={music.get('gain', 0.5)},volume='{music.get('volume_expr', '1')}':eval=frame,adelay={int(music.get('start', 0) * 1000)}|{int(music.get('start', 0) * 1000)},"
                f"apad,atrim=0:{total:.3f}[mus]")
            vol_expr = music.get("live_volume", "1")
            chain.append(f"[1:a]volume='{vol_expr}':eval=frame[live]")
            idx += 1
            # voiceover takes: [{"file", "start" (reel s), "gain", "af" (extra filters)}], already cleaned/levelled
            labels = ["[live]", "[mus]"]
            for v, vo in enumerate(spec.get("voice", [])):
                vsrc = str((ROOT / vo["file"]) if not str(vo["file"]).startswith(("/", "~")) else Path(vo["file"]).expanduser())
                ms = int(vo["start"] * 1000)
                af = vo.get("af", "")
                # place each take on its own full-length track first: with 8+ delayed inputs in one graph ffmpeg 7.1
                # dropped the delay of a late take and it played at 0:00
                placed = work / f"vo{v}.wav"
                if af:  # own pass: dynaudnorm in the same chain as adelay/apad/atrim cut the placed take short and it
                    # went silent in the mix
                    pre = work / f"vo{v}_af.wav"
                    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", vsrc, "-af",
                        f"aresample=48000,aformat=channel_layouts=stereo,{af}", "-c:a", "pcm_s24le", pre)
                    vsrc = str(pre)
                run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", vsrc, "-af",
                    f"aresample=48000,aformat=channel_layouts=stereo,"
                    f"volume={vo.get('gain', 1.0)},adelay={ms}|{ms},apad,atrim=0:{total:.3f}", "-c:a", "pcm_s24le", placed)
                inputs += ["-i", placed]
                chain.append(f"[{idx}:a]anull[vo{v}]")
                labels.append(f"[vo{v}]")
                idx += 1
            chain.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,highpass=f=40,lowpass=f=15500,alimiter=limit=0.84:attack=1:release=60[aout]")
        else:
            chain.append(f"[1:a]afade=t=out:st={total - 0.35:.3f}:d=0.35,highpass=f=40,lowpass=f=15500,alimiter=limit=0.84:attack=1:release=60[aout]")
        chain.append(f"{last}null[vout]")
        if args.preview:
            dest = Path(args.out) if args.out else Path("/tmp") / f"{slug}_preview.mp4"
            run("ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chain),
                "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", 24, "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", dest)
            print(f"preview {dest} {total:.2f}s")
            return
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "phone").mkdir(exist_ok=True)
        run("ffmpeg", "-nostdin", "-v", "error", *inputs, "-filter_complex", ";".join(chain),
            "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}", "-r", FPS,
            "-c:v", "libx264", "-preset", "slow", "-crf", 15, "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", master)
        shutil.copy(work / "cap0.png", OUT / f"{slug}_caption.png") if (work / "cap0.png").exists() else None
    if not args.preview and any(c.get("spoken") for c in spec.get("captions", [])):
        qc = subprocess.run(["uvx", "--from", "mlx-whisper", "python", "bin/speech-qc.py", str(master), str(spec_path)],
                            cwd=ROOT)
        if qc.returncode:
            bad = WORK / f"{slug}_speechfail.mp4"
            shutil.move(master, bad)
            raise SystemExit(f"{slug}: speech QC failed, master moved to {bad}; nothing exported")
    run("bash", "bin/export-ig.sh", master, upload)
    run("python3", "bin/reel-qc.py", "master", master, "--ig", upload)
    run("ffmpeg", "-nostdin", "-v", "error", "-i", upload, "-vf", "scale=608:1080", "-c:v", "libx264",
        "-crf", 26, "-c:a", "copy", "-movflags", "+faststart", OUT / "phone" / master.name)
    marks = spec.get("safe_marks") or [0.4, total / 2, total - 0.5]
    run("python3", "bin/ig-safe.py", "view", upload, OUT / f"{slug}_safe.jpg", *[f"{m:.2f}" for m in marks])
    print(f"done {slug} {total:.2f}s")


if __name__ == "__main__":
    main()
