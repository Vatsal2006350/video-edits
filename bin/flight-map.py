#!/usr/bin/env python3
"""In-flight-map style road trip animation (the screen on the seat-back): dark navy map with the real
coastline, the real road route, a small car emoji driving it, distance-to-destination countdown and a progress
bar. Two modes:

  full  1080x1920 frames -> <out>/full.mp4  (journey from overview, follow-cam zoom, back out, pin)
  mini  a rounded square widget with alpha -> <out>/mini.mov (ProRes 4444) + overlay.json, to sit in a corner
        while drive footage plays; "progress" keys let the car advance across several clips

    python3 bin/flight-map.py <spec.json>

Spec: route (OSRM JSON), land (Natural Earth ne_10m_land subset), mode, dur, fps, out,
  start {label, lonlat}, end {label, sub, lonlat}, title [a, b], subtitle,
  cities [{name, lonlat}], seas [{name, lonlat}], areas [{name, lonlat}],
  progress [[t, frac], ...] (default: 0 at t_go, 1 at t_arrive), t_go, t_arrive,
  mini {x, y, size} (inside the IG safe box), zoom (follow-cam zoom factor).
Facts on screen come from the route file only (road km); nothing else is claimed.
"""
import json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "fonts"
SEA, SEA2, LAND, COAST = (9, 21, 38), (14, 31, 54), (27, 42, 61), (78, 108, 140)
GRID, CITY, SEA_T, AMBER = (20, 37, 58), (205, 218, 232), (96, 128, 165), (245, 194, 107)
DIM, WHITE = (110, 136, 164), (244, 247, 251)
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"
BASE_K = 1500  # base map px per degree of longitude (frames upsample a little at full zoom)
WIN = (54.3, 23.7, 57.3, 27.0)  # padded so the overview camera never leaves the base


def font(name, s):
    return ImageFont.truetype(str(F / name), int(s))


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def interp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1
            return v0 + (v1 - v0) * u
    return keys[-1][1]


class Base:
    """High-res base map rendered once; frames crop + resize it for a camera (center lon/lat, px/deg)."""
    def __init__(self, land_path, latc, dem=None):
        self.cos = math.cos(math.radians(latc))
        lon0, lat0, lon1, lat1 = WIN
        self.w = int((lon1 - lon0) * BASE_K)
        self.h = int((lat1 - lat0) * BASE_K / self.cos)
        land = json.loads(Path(land_path).read_text())
        mask = Image.new("L", (self.w, self.h), 0)
        md = ImageDraw.Draw(mask)
        for f in land["features"]:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                xs = [c[0] for c in poly[0]]; ys = [c[1] for c in poly[0]]
                if max(xs) < lon0 or min(xs) > lon1 or max(ys) < lat0 or min(ys) > lat1:
                    continue
                md.polygon([self.xy(*c) for c in poly[0]], fill=255)
                for hole in poly[1:]:
                    md.polygon([self.xy(*c) for c in hole], fill=0)
        # sea: gentle vertical gradient
        sea = Image.linear_gradient("L").resize((self.w, self.h))
        img = Image.composite(Image.new("RGB", (self.w, self.h), SEA2), Image.new("RGB", (self.w, self.h), SEA), sea)
        # faint lat/lon grid every 0.25 deg
        d = ImageDraw.Draw(img)
        q = 0.25
        lo = math.ceil(lon0 / q) * q
        while lo < lon1:
            x = self.xy(lo, lat0)[0]; d.line([(x, 0), (x, self.h)], fill=GRID, width=3); lo += q
        la = math.ceil(lat0 / q) * q
        while la < lat1:
            y = self.xy(lon0, la)[1]; d.line([(0, y), (self.w, y)], fill=GRID, width=3); la += q
        # shore glow on the sea side, then land, then a crisp coast line
        glow = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(28))
        img.paste(Image.new("RGB", img.size, (24, 52, 84)), (0, 0), glow.point(lambda v: int(v * 0.55)))
        landtex = Image.effect_noise((self.w // 4, self.h // 4), 10).resize((self.w, self.h)).point(lambda v: int(v * 0.10))
        landimg = Image.merge("RGB", [ImageChops.add(Image.new("L", img.size, c), landtex) for c in LAND])
        img.paste(landimg, (0, 0), mask)
        if dem:  # real relief: Copernicus GLO-90 heights -> NW-lit hillshade, applied on land only
            import numpy as np
            z = np.load(dem["npy"]).astype(np.float32)
            dl0, dla0, dl1, dla1 = dem["bounds"]
            cell_y = 111320.0 * (dla1 - dla0) / z.shape[0]
            cell_x = 111320.0 * self.cos * (dl1 - dl0) / z.shape[1]
            gy, gx = np.gradient(z * dem.get("exaggerate", 2.0), cell_y, cell_x)
            slope = np.arctan(np.hypot(gx, gy))
            aspect = np.arctan2(-gx, gy)
            az, alt = math.radians(315), math.radians(45)
            shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
            factor = np.clip(1 + 1.15 * (shade - math.sin(alt)) + 0.00012 * z, 0.45, 1.9)
            fimg = Image.fromarray(np.clip(factor * 100, 0, 255).astype(np.uint8), "L")
            x0, y0 = self.xy(dl0, dla1); x1, y1 = self.xy(dl1, dla0)
            fimg = fimg.resize((int(x1 - x0), int(y1 - y0)), Image.Resampling.BILINEAR)
            full = Image.new("L", img.size, 100)
            full.paste(fimg, (int(x0), int(y0)))
            arr = np.asarray(img).astype(np.float32) * (np.asarray(full).astype(np.float32)[..., None] / 100.0)
            lit = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
            img.paste(lit, (0, 0), mask)
        edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(7)), mask)
        img.paste(Image.new("RGB", img.size, COAST), (0, 0), edge)
        self.img = img

    def xy(self, lon, lat):
        return ((lon - WIN[0]) * BASE_K, (WIN[3] - lat) * BASE_K / self.cos)

    def view(self, clon, clat, k, W, H):
        """Crop for a camera centred on (clon, clat) at k px/deg (output), returned at W x H."""
        s = BASE_K / k
        cx, cy = self.xy(clon, clat)
        box = (cx - W / 2 * s, cy - H / 2 * s, cx + W / 2 * s, cy + H / 2 * s)
        return self.img.resize((W, H), Image.Resampling.BICUBIC, box=box)


def car_sprite(size):
    em = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    ImageDraw.Draw(em).text((0, 0), "\U0001F699", font=ImageFont.truetype(EMOJI, 160), embedded_color=True)
    em = em.crop(em.getbbox())
    r = size / em.width
    return em.resize((size, int(em.height * r)), Image.Resampling.LANCZOS)


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    base_dir = Path(sys.argv[1]).parent
    rp = lambda p: Path(p) if Path(p).is_absolute() else base_dir / p
    route = json.loads(rp(spec["route"]).read_text())["routes"][0]
    coords = route["geometry"]["coordinates"]
    km_total = route["distance"] / 1000
    fps, dur, mode = spec.get("fps", 30), spec["dur"], spec.get("mode", "full")
    out = rp(spec["out"]); out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("f_*.png"):
        old.unlink()
    latc = sum(c[1] for c in coords) / len(coords)
    if mode == "zoom":
        return render_zoom(spec, rp, route, coords, km_total, fps, dur, out, latc)
    dem = spec.get("dem")
    if dem:
        dem = dict(dem, npy=str(rp(dem["npy"])))
    base = Base(rp(spec["land"]), latc, dem)
    print("base map", base.w, base.h, flush=True)
    # cumulative distance along the route (in degrees, cos-scaled) for constant-speed travel
    cum = [0.0]
    for a, b in zip(coords, coords[1:]):
        cum.append(cum[-1] + math.hypot((b[0] - a[0]) * base.cos, b[1] - a[1]))
    L = cum[-1]

    def at(frac):
        want = frac * L
        lo, hi = 0, len(cum) - 1
        while lo < hi - 1:
            mid = (lo + hi) // 2
            if cum[mid] < want: lo = mid
            else: hi = mid
        seg = cum[hi] - cum[lo] or 1
        u = (want - cum[lo]) / seg
        a, b = coords[lo], coords[hi]
        return (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])), hi

    t_go, t_arr = spec.get("t_go", 0.7), spec.get("t_arrive", dur - 1.3)
    prog = spec.get("progress") or [[t_go, 0.0], [t_arr, 1.0]]
    car_big, car_small = car_sprite(78), car_sprite(50)
    sx_, sy_ = spec["start"]["lonlat"]; ex_, ey_ = spec["end"]["lonlat"]
    ov_c = ((sx_ + ex_) / 2, (sy_ + ey_) / 2 + 0.02)

    if mode == "full":
        W, H, SS = 1080, 1920, 2
        k0 = spec.get("k0", 560)
    else:
        size = spec["mini"]["size"]; W = H = size; SS = 2
        k0 = spec.get("k0", 700)
    n = int(round(dur * fps))
    for i in range(n):
        t = i / fps
        frac = smooth(interp(prog, t)) if len(prog) == 2 else interp(prog, t)
        frac = min(max(frac, 0.0), 1.0)
        (clon, clat), idx = at(frac)
        if mode == "full":
            z = smooth((t - t_go + 0.2) / 1.0) * (1 - smooth((t - t_arr + 0.1) / 1.0))
            zoom = 1 + (spec.get("zoom", 1.0)) * z
            cam = (ov_c[0] + (clon - ov_c[0]) * z, ov_c[1] + (clat - ov_c[1]) * z - 0.0)
        else:
            zoom = 1.0
            cam = (clon, clat)
        k = k0 * zoom
        Wp, Hp = W * SS, H * SS
        img = base.view(cam[0], cam[1], k * SS, Wp, Hp).convert("RGBA")
        def P(lon, lat):
            return (Wp / 2 + (lon - cam[0]) * k * SS, Hp / 2 - (lat - cam[1]) * k * SS / base.cos)
        lay = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        lab_scale = 1.0 if mode == "full" else 0.72
        for a in spec.get("seas", []):
            d.text(P(*a["lonlat"]), a["name"], font=font("InstrumentSerif-Italic.ttf", 40 * SS * lab_scale), fill=SEA_T + (255,), anchor="mm")
        for a in spec.get("areas", []):
            d.text(P(*a["lonlat"]), " ".join(a["name"].upper()), font=font("Inter-SemiBold.ttf", 17 * SS * lab_scale), fill=(84, 108, 134, 255), anchor="mm")
        for c in spec.get("cities", []):
            x, y = P(*c["lonlat"]); r = 4 * SS * lab_scale
            d.ellipse([x - r, y - r, x + r, y + r], fill=CITY + (255,))
            d.text((x + 10 * SS * lab_scale, y), c["name"].upper(), font=font("Inter-SemiBold.ttf", 19 * SS * lab_scale), fill=CITY + (210,), anchor="lm")
        # route: remaining dashed, travelled solid amber with glow
        pts = [P(*c) for c in coords]
        for j in range(max(idx - 1, 0), len(pts) - 1, 6):
            d.line([pts[j], pts[min(j + 3, len(pts) - 1)]], fill=DIM + (200,), width=int(3 * SS * lab_scale))
        done = pts[:idx] + [P(clon, clat)]
        if frac > 0 and len(done) > 1:
            g = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
            ImageDraw.Draw(g).line(done, fill=AMBER + (150,), width=int(18 * SS * lab_scale), joint="curve")
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(10 * SS)))
            d.line(done, fill=AMBER + (255,), width=int(6 * SS * lab_scale), joint="curve")
        # start marker
        x, y = P(sx_, sy_); r = 8 * SS * lab_scale
        d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE + (255,), outline=AMBER + (255,), width=int(3 * SS))
        d.text((x - 14 * SS * lab_scale, y + 20 * SS * lab_scale), spec["start"]["label"].upper(), font=font("Inter-Bold.ttf", 22 * SS * lab_scale), fill=WHITE + (255,), anchor="rm")
        # destination: pulsing ring, then label once arrived
        x, y = P(ex_, ey_)
        pulse = (t * 1.1) % 1.0
        rr = (10 + 26 * pulse) * SS * lab_scale
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=AMBER + (int(220 * (1 - pulse)),), width=int(3 * SS))
        r = 8 * SS * lab_scale
        d.ellipse([x - r, y - r, x + r, y + r], fill=AMBER + (255,))
        arrived = smooth((t - t_arr) / 0.6) if mode == "full" else (1.0 if frac >= 0.999 else 0.0)
        if arrived > 0 and mode == "full":  # the mini widget is too small for the label; its pin says it
            a = int(255 * arrived)
            # label stack above the pin, shifted inland (left) so it never runs off the right edge
            lx_, rise = x - 150 * SS * lab_scale, (1 - arrived) * 14 * SS
            d.text((lx_, y - 96 * SS * lab_scale + rise), spec["end"]["label"], font=font("InstrumentSerif-Regular.ttf", 58 * SS * lab_scale), fill=WHITE + (a,), anchor="ms")
            if spec["end"].get("sub"):
                d.text((lx_, y - 52 * SS * lab_scale + rise), spec["end"]["sub"], font=font("InstrumentSerif-Italic.ttf", 32 * SS * lab_scale), fill=AMBER + (a,), anchor="ms")
            d.line([(x, y - 14 * SS * lab_scale), (x - 34 * SS * lab_scale, y - 40 * SS * lab_scale)], fill=AMBER + (a,), width=int(2 * SS))
        img.alpha_composite(lay)
        # car: flip to face the direction of travel; tiny bob
        car = car_big if mode == "full" else car_small
        a0, _ = at(max(min(frac, 0.996) - 0.002, 0.0)); a1, _ = at(min(max(frac, 0.004) + 0.002, 1.0))
        if a1[0] - a0[0] > 0:  # the emoji faces left; flip it when heading east
            car = car.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if mode == "full" and arrived > 0:  # park: fade the car so the destination label reads clean
            car = car.copy(); car.putalpha(car.getchannel("A").point(lambda v: int(v * (1 - arrived))))
        cs = car.resize((car.width * SS, car.height * SS), Image.Resampling.LANCZOS)
        x, y = P(clon, clat)
        bob = math.sin(t * 18) * 1.2 * SS if 0 < frac < 1 else 0
        sh = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([x - cs.width * 0.42, y - 4 * SS, x + cs.width * 0.42, y + 10 * SS], fill=(0, 0, 0, int(150 * (1 - (arrived if mode == "full" else 0)))))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * SS)))
        img.alpha_composite(cs, (int(x - cs.width / 2), int(y - cs.height + 6 * SS + bob)))
        km_left = km_total * (1 - frac)
        if mode == "full":
            hud(img, spec, km_total, km_left, frac, t, SS)
            img = img.resize((W, H), Image.Resampling.LANCZOS).convert("RGB")
            img.save(out / f"f_{i:04d}.png")
        else:
            img = mini_chrome(img.resize((W, H), Image.Resampling.LANCZOS), spec, km_left, frac)
            img.save(out / f"f_{i:04d}.png")
        if i % 30 == 0:
            print(f"frame {i}/{n}", flush=True)
    if mode == "full":
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(fps), "-i", str(out / "f_%04d.png"),
                        "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                        "-color_primaries", "bt709", "-color_trc", "bt709", str(out / "full.mp4")], check=True)
        print(json.dumps({"video": str(out / "full.mp4"), "km": round(km_total, 1)}))
    else:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(fps), "-i", str(out / "f_%04d.png"),
                        "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", str(out / "mini.mov")], check=True)
        m = spec["mini"]; pad = 30
        bb = (m["x"], m["y"], m["x"] + m["size"], m["y"] + m["size"] + 56)
        assert 59 <= bb[0] and bb[2] <= 918 and 278 <= bb[1] and bb[3] <= 1536, f"mini outside IG safe box {bb}"
        info = {"overlay_x": m["x"] - pad, "overlay_y": m["y"] - pad, "bbox": bb, "km": round(km_total, 1)}
        (out / "overlay.json").write_text(json.dumps(info))
        print(json.dumps(info))


def arrow_title(d, cx, y, a, b, f, col, acol, s):
    wa, wb, gap = d.textlength(a, font=f), d.textlength(b, font=f), 64 * s
    x0 = cx - (wa + gap + wb) / 2
    d.text((x0, y), a, font=f, fill=col, anchor="lm")
    d.text((x0 + wa + gap, y), b, font=f, fill=col, anchor="lm")
    ax0, ax1 = x0 + wa + 14 * s, x0 + wa + gap - 14 * s
    d.line([(ax0, y + 4 * s), (ax1, y + 4 * s)], fill=acol, width=int(3 * s))
    d.line([(ax1 - 10 * s, y - 5 * s), (ax1, y + 4 * s), (ax1 - 10 * s, y + 13 * s)], fill=acol, width=int(3 * s), joint="curve")


def hud(img, spec, km_total, km_left, frac, t, s):
    W, H = img.size
    d = ImageDraw.Draw(img)
    a = int(255 * smooth(t / spec.get("hud_fade", 0.5)))
    # top: route title + subtitle on a soft dark scrim
    scrim = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(scrim).rectangle([0, 250 * s, W, 520 * s], fill=(4, 10, 20, 150))
    img.alpha_composite(scrim.filter(ImageFilter.GaussianBlur(40 * s)))
    d = ImageDraw.Draw(img)
    a_, b_ = spec["title"]
    arrow_title(d, W / 2, 352 * s, a_, b_, font("InstrumentSerif-Regular.ttf", 66 * s), WHITE + (a,), AMBER + (a,), s)
    d.text((W / 2, 428 * s), " ".join(spec["subtitle"].upper()), font=font("Inter-SemiBold.ttf", 19 * s), fill=(150, 172, 196, a), anchor="mm")
    # bottom: readouts + progress bar
    scrim = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(scrim).rectangle([0, 1300 * s, W, 1560 * s], fill=(4, 10, 20, 160))
    img.alpha_composite(scrim.filter(ImageFilter.GaussianBlur(40 * s)))
    d = ImageDraw.Draw(img)
    lx, rx = 130 * s, 950 * s
    d.text((lx, 1345 * s), "DISTANCE TO DESTINATION", font=font("Inter-SemiBold.ttf", 17 * s), fill=(130, 152, 178, a), anchor="lm")
    d.text((lx, 1392 * s), f"{km_left:.0f} km", font=font("Inter-Bold.ttf", 46 * s), fill=WHITE + (a,), anchor="lm")
    d.text((rx, 1345 * s), "DISTANCE TRAVELLED", font=font("Inter-SemiBold.ttf", 17 * s), fill=(130, 152, 178, a), anchor="rm")
    d.text((rx, 1392 * s), f"{km_total - km_left:.0f} km", font=font("Inter-Bold.ttf", 46 * s), fill=WHITE + (a,), anchor="rm")
    by = 1468 * s
    d.rounded_rectangle([lx, by - 3 * s, rx, by + 3 * s], radius=3 * s, fill=(60, 82, 108, a))
    px = lx + (rx - lx) * frac
    d.rounded_rectangle([lx, by - 3 * s, px, by + 3 * s], radius=3 * s, fill=AMBER + (a,))
    car = car_sprite(44).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    car = car.resize((car.width * s, car.height * s), Image.Resampling.LANCZOS)
    img.alpha_composite(car, (int(px - car.width / 2), int(by - car.height - 2 * s)))
    d.text((lx, by + 30 * s), spec["start"]["label"].upper(), font=font("Inter-SemiBold.ttf", 16 * s), fill=(150, 172, 196, a), anchor="lm")
    d.text((rx, by + 30 * s), spec["end"].get("bar", spec["end"]["label"]).upper(), font=font("Inter-SemiBold.ttf", 16 * s), fill=(150, 172, 196, a), anchor="rm")


def mini_chrome(view, spec, km_left, frac):
    """Rounded-square widget with a thin rim, a soft shadow and a small readout strip under it."""
    size = view.width; pad = 30; strip = 56
    W, H = size + 2 * pad, size + strip + 2 * pad
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 8, pad + size, pad + size + strip + 8], radius=34, fill=(0, 0, 0, 120))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    body = Image.new("RGBA", (size, size + strip), (8, 16, 30, 235))
    body.paste(view, (0, 0))
    bd = ImageDraw.Draw(body)
    bd.text((18, size + strip / 2), "TO DESTINATION", font=font("Inter-SemiBold.ttf", 14), fill=(130, 152, 178, 255), anchor="lm")
    bd.text((size - 18, size + strip / 2), f"{km_left:.0f} km", font=font("Inter-Bold.ttf", 26), fill=WHITE + (255,), anchor="rm")
    bd.line([(18, size + 4), (18 + (size - 36) * frac, size + 4)], fill=AMBER, width=3)
    mask = Image.new("L", body.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, body.width - 1, body.height - 1], radius=34, fill=255)
    canvas.paste(body, (pad, pad), mask)
    ImageDraw.Draw(canvas).rounded_rectangle([pad, pad, pad + size - 1, pad + size + strip - 1], radius=34, outline=(120, 146, 176, 160), width=2)
    return canvas


# ---------------------------------------------------------------------------------------------------------------
# zoom mode: vector map drawn per frame (sharp at street level and at country level). Data from bin/osm-map-prep.py.
ROAD_STYLE = {  # class: (colour, width px at 1x, zoom k where it is fully visible, k where it is gone)
    "motorway": ((96, 128, 168), 3.2, 2600, 1100), "trunk": ((88, 118, 156), 2.8, 3200, 1300),
    "primary": ((66, 92, 124), 2.0, 4500, 1600), "secondary": ((52, 74, 100), 1.6, 8000, 3500),
    "tertiary": ((44, 63, 86), 1.1, 13000, 7000),
}


def relief_rgba(dem, win, K, cos):
    """Hillshade as an RGBA overlay (dark shadows, soft light) over the whole window at K px/deg."""
    import numpy as np
    z = np.load(dem["npy"]).astype(np.float32)
    dl0, dla0, dl1, dla1 = dem["bounds"]
    cy_ = 111320.0 * (dla1 - dla0) / z.shape[0]; cx_ = 111320.0 * cos * (dl1 - dl0) / z.shape[1]
    gy, gx = np.gradient(z * dem.get("exaggerate", 2.0), cy_, cx_)
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    az, alt = math.radians(315), math.radians(45)
    sh = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    f = 1.15 * (sh - math.sin(alt)) + 0.00012 * z
    dark = np.clip(-f, 0, 0.6) / 0.6; light = np.clip(f, 0, 0.6) / 0.6
    rgba = np.zeros(z.shape + (4,), np.uint8)
    rgba[..., :3] = np.where(light[..., None] > 0, np.array([170, 196, 226], np.uint8), np.array([0, 4, 12], np.uint8))
    rgba[..., 3] = np.clip((dark * 200 + light * 90), 0, 255).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    lon0, lat0, lon1, lat1 = win
    x0 = (dl0 - lon0) * K; y0 = (lat1 - dla1) * K / cos
    w = (dl1 - dl0) * K; h = (dla1 - dla0) * K / cos
    full = Image.new("RGBA", (int((lon1 - lon0) * K), int((lat1 - lat0) * K / cos)), (0, 0, 0, 0))
    full.paste(im.resize((int(w), int(h)), Image.Resampling.BILINEAR), (int(x0), int(y0)))
    return full


def render_zoom(spec, rp, route, coords, km_total, fps, dur, out, latc):
    import numpy as np
    vm = json.loads(rp(spec["vector"]).read_text())
    cos = math.cos(math.radians(latc))
    win = vm["window"]
    land = []
    for poly in vm["land"]:
        rings = [np.array(r, np.float64) for r in poly]
        e = rings[0]
        land.append((rings, (e[:, 0].min(), e[:, 1].min(), e[:, 0].max(), e[:, 1].max())))
    roads = []
    for r in vm["roads"]:
        if r["c"] not in ROAD_STYLE:
            continue
        a = np.array(r["p"], np.float64)
        roads.append((r["c"], r["link"], a, (a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max())))
    RK = 1500
    relief = relief_rgba(dict(spec["dem"], npy=str(rp(spec["dem"]["npy"]))), win, RK, cos) if spec.get("dem") else None
    W, H, SS = 1080, 1920, 2
    Wp, Hp = W * SS, H * SS
    sea = Image.composite(Image.new("RGB", (Wp, Hp), SEA2), Image.new("RGB", (Wp, Hp), SEA),
                          Image.linear_gradient("L").resize((Wp, Hp))).convert("RGBA")
    cum = [0.0]
    for p0, p1 in zip(coords, coords[1:]):
        cum.append(cum[-1] + math.hypot((p1[0] - p0[0]) * cos, p1[1] - p0[1]))
    Ltot = cum[-1]
    carr = np.array(coords)

    def at(frac):
        want = frac * Ltot
        hi = int(np.searchsorted(cum, want)); hi = min(max(hi, 1), len(cum) - 1); lo = hi - 1
        seg = cum[hi] - cum[lo] or 1
        u = (want - cum[lo]) / seg
        a_, b_ = coords[lo], coords[hi]
        return (a_[0] + u * (b_[0] - a_[0]), a_[1] + u * (b_[1] - a_[1])), hi

    z = spec["zoom_path"]   # {"k_city", "k_wide", "hold": t, "out": [t0, t1]}
    prog = spec["progress"]
    sx_, sy_ = spec["start"]["lonlat"]; ex_, ey_ = spec["end"]["lonlat"]
    ov_c = spec.get("overview_center", [(sx_ + ex_) / 2, (sy_ + ey_) / 2])
    t_arr = spec["t_arrive"]
    car0 = car_sprite(78)
    lk_c, lk_w = math.log(z["k_city"]), math.log(z["k_wide"])
    n = int(round(dur * fps))
    for i in range(n):
        t = i / fps
        frac = min(max(interp(prog, t), 0.0), 1.0)
        (clon, clat), idx = at(frac)
        u = smooth((t - z["out"][0]) / (z["out"][1] - z["out"][0]))
        lk = lk_c + (lk_w - lk_c) * u
        k = math.exp(lk)
        wgt = (lk - lk_w) / (lk_c - lk_w)          # 1 at city zoom -> 0 at the overview
        cam = [ov_c[0] + (clon - ov_c[0]) * wgt, ov_c[1] + (clat - ov_c[1]) * wgt]
        # keep the car inside the middle of the frame while the camera eases toward the overview
        hx, hy = 0.30 * W / k, 0.22 * H / k * cos
        cam[0] = min(max(cam[0], clon - hx), clon + hx)
        cam[1] = min(max(cam[1], clat - hy), clat + hy)
        kk = k * SS
        vx0, vx1 = cam[0] - Wp / 2 / kk, cam[0] + Wp / 2 / kk
        vy0, vy1 = cam[1] - Hp / 2 / kk * cos, cam[1] + Hp / 2 / kk * cos

        def proj(a):
            return np.column_stack(((a[:, 0] - cam[0]) * kk + Wp / 2, Hp / 2 - (a[:, 1] - cam[1]) * kk / cos))

        def P(lon, lat):
            return ((lon - cam[0]) * kk + Wp / 2, Hp / 2 - (lat - cam[1]) * kk / cos)

        img = sea.copy()
        d = ImageDraw.Draw(img)
        landmask = Image.new("L", (Wp, Hp), 0)
        lmd = ImageDraw.Draw(landmask)
        for rings, bb in land:
            if bb[2] < vx0 or bb[0] > vx1 or bb[3] < vy0 or bb[1] > vy1:
                continue
            lmd.polygon([tuple(q) for q in proj(rings[0]).tolist()], fill=255)
            for h in rings[1:]:
                lmd.polygon([tuple(q) for q in proj(h).tolist()], fill=0)
        glow = landmask.resize((Wp // 8, Hp // 8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(4)).resize((Wp, Hp))
        img.paste(Image.new("RGB", (Wp, Hp), (24, 52, 84)), (0, 0), glow.point(lambda v: int(v * 0.5)))
        img.paste(Image.new("RGB", (Wp, Hp), LAND), (0, 0), landmask)
        edge = ImageChops.subtract(landmask.filter(ImageFilter.MaxFilter(5)), landmask)
        img.paste(Image.new("RGB", (Wp, Hp), COAST), (0, 0), edge)
        if relief is not None:
            bx0 = (vx0 - win[0]) * RK; by0 = (win[3] - vy1) * RK / cos
            bx1 = (vx1 - win[0]) * RK; by1 = (win[3] - vy0) * RK / cos
            rl = relief.resize((Wp, Hp), Image.Resampling.BILINEAR, box=(bx0, by0, bx1, by1))
            ra = rl.getchannel("A").point(lambda v: int(v * min(1.0, 0.35 + 0.65 * (1 - wgt))))
            rl.putalpha(ImageChops.multiply(ra, landmask))
            img.alpha_composite(rl)
        # roads: each class fades in with zoom; width grows a little with zoom
        rl_ = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0)); rd = ImageDraw.Draw(rl_)
        for cls in ("tertiary", "secondary", "primary", "trunk", "motorway"):
            col, wd, k_full, k_gone = ROAD_STYLE[cls]
            al = smooth((math.log(k) - math.log(k_gone)) / (math.log(k_full) - math.log(k_gone)))
            if al <= 0.01:
                continue
            width = max(1, int(wd * SS * (0.8 + 0.5 * wgt)))
            for c_, link, a, bb in roads:
                if c_ != cls or bb[2] < vx0 or bb[0] > vx1 or bb[3] < vy0 or bb[1] > vy1:
                    continue
                rd.line([tuple(q) for q in proj(a).tolist()], fill=col + (int(255 * al),), width=max(1, width - (1 if link else 0)), joint="curve")
        img.alpha_composite(rl_)
        d = ImageDraw.Draw(img)
        # labels: districts at street zoom, cities at country zoom
        dz = smooth((wgt - 0.55) / 0.3)
        cz = 1 - smooth((wgt - 0.15) / 0.3)
        for pl in spec.get("districts", []):
            if dz <= 0.01:
                break
            x, y = P(*pl["lonlat"])
            big = pl.get("big")
            f = font("Inter-Bold.ttf" if big else "Inter-SemiBold.ttf", (26 if big else 18) * SS)
            d.text((x, y), " ".join(pl["name"].upper()), font=f, fill=(176, 196, 218, int((235 if big else 190) * dz)), anchor="mm")
        for pl in spec.get("waters", []):
            x, y = P(*pl["lonlat"])
            d.text((x, y), pl["name"], font=font("InstrumentSerif-Italic.ttf", pl.get("size", 40) * SS), fill=SEA_T + (int(255 * (dz if pl.get("street") else cz)),), anchor="mm")
        for c in spec.get("cities", []):
            if cz <= 0.01:
                break
            x, y = P(*c["lonlat"]); r = 4 * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=CITY + (int(255 * cz),))
            d.text((x + 10 * SS, y), c["name"].upper(), font=font("Inter-SemiBold.ttf", 19 * SS), fill=CITY + (int(210 * cz),), anchor="lm")
        for a_ in spec.get("areas", []):
            x, y = P(*a_["lonlat"])
            d.text((x, y), " ".join(a_["name"].upper()), font=font("Inter-SemiBold.ttf", 17 * SS), fill=(84, 108, 134, int(255 * cz)), anchor="mm")
        # route
        pts = proj(carr).tolist()
        lay = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        rw = 6 + 3 * wgt
        for j in range(max(idx - 1, 0), len(pts) - 1, 6):
            ld.line([tuple(pts[j]), tuple(pts[min(j + 3, len(pts) - 1)])], fill=DIM + (200,), width=int(3 * SS))
        done = [tuple(q) for q in pts[:idx]] + [P(clon, clat)]
        if frac > 0 and len(done) > 1:
            g = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
            ImageDraw.Draw(g).line(done, fill=AMBER + (150,), width=int(3 * rw * SS), joint="curve")
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(10 * SS)))
            ld.line(done, fill=AMBER + (255,), width=int(rw * SS), joint="curve")
        x, y = P(sx_, sy_); r = 9 * SS
        ld.ellipse([x - r, y - r, x + r, y + r], fill=WHITE + (255,), outline=AMBER + (255,), width=int(3 * SS))
        sl = 1 - smooth((t - 1.2) / 0.6) * (1 - cz)   # start label stays readable early, then only at overview
        ld.text((x - 16 * SS, y + 22 * SS), spec["start"]["label"].upper(), font=font("Inter-Bold.ttf", 24 * SS), fill=WHITE + (int(255 * sl),), anchor="rm")
        x, y = P(ex_, ey_)
        pulse = (t * 1.1) % 1.0
        rr = (10 + 26 * pulse) * SS
        ld.ellipse([x - rr, y - rr, x + rr, y + rr], outline=AMBER + (int(220 * (1 - pulse)),), width=int(3 * SS))
        r = 8 * SS
        ld.ellipse([x - r, y - r, x + r, y + r], fill=AMBER + (255,))
        arrived = smooth((t - t_arr) / 0.6)
        if arrived > 0:
            a = int(255 * arrived)
            lx_, rise = x - 150 * SS, (1 - arrived) * 14 * SS
            ld.text((lx_, y - 96 * SS + rise), spec["end"]["label"], font=font("InstrumentSerif-Regular.ttf", 58 * SS), fill=WHITE + (a,), anchor="ms")
            if spec["end"].get("sub"):
                ld.text((lx_, y - 52 * SS + rise), spec["end"]["sub"], font=font("InstrumentSerif-Italic.ttf", 32 * SS), fill=AMBER + (a,), anchor="ms")
            ld.line([(x, y - 14 * SS), (x - 34 * SS, y - 40 * SS)], fill=AMBER + (a,), width=int(2 * SS))
        img.alpha_composite(lay)
        # car
        a0, _ = at(max(min(frac, 0.996) - 0.002, 0.0)); a1, _ = at(min(max(frac, 0.004) + 0.002, 1.0))
        car = car0.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if a1[0] - a0[0] > 0 else car0
        if arrived > 0:
            car = car.copy(); car.putalpha(car.getchannel("A").point(lambda v: int(v * (1 - arrived))))
        cs = car.resize((car.width * SS, car.height * SS), Image.Resampling.LANCZOS)
        x, y = P(clon, clat)
        bob = math.sin(t * 18) * 1.2 * SS if 0 < frac < 1 else 0
        shd = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0))
        ImageDraw.Draw(shd).ellipse([x - cs.width * 0.42, y - 4 * SS, x + cs.width * 0.42, y + 10 * SS], fill=(0, 0, 0, int(150 * (1 - arrived))))
        img.alpha_composite(shd.filter(ImageFilter.GaussianBlur(5 * SS)))
        img.alpha_composite(cs, (int(x - cs.width / 2), int(y - cs.height + 6 * SS + bob)))
        hud(img, spec, km_total, km_total * (1 - frac), frac, t, SS)
        cd = ImageDraw.Draw(img)
        cd.text((Wp / 2, 1524 * SS), vm.get("credit", ""), font=font("Inter-SemiBold.ttf", 12 * SS), fill=(110, 130, 152, 200), anchor="mm")
        img.resize((W, H), Image.Resampling.LANCZOS).convert("RGB").save(out / f"f_{i:04d}.png")
        if i % 30 == 0:
            print(f"frame {i}/{n} k={k:.0f}", flush=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(fps), "-i", str(out / "f_%04d.png"),
                    "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                    "-color_primaries", "bt709", "-color_trc", "bt709", str(out / "full.mp4")], check=True)
    print(json.dumps({"video": str(out / "full.mp4"), "km": round(km_total, 1)}))


if __name__ == "__main__":
    main()
