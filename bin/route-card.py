#!/usr/bin/env python3
"""Maps-style route card: a soft cream card with the real coastline, a road route that draws itself, a
travelling dot and a pin that drops on arrival. Calm, editorial, no third-party logos or map tiles.

    python3 bin/route-card.py <spec.json>

Spec keys:
  route      OSRM response JSON (routes[0].geometry.coordinates, distance) -- fetch it with
             curl "https://router.project-osrm.org/route/v1/driving/LON1,LAT1;LON2,LAT2?overview=full&geometries=geojson"
  land       Natural Earth admin-0 GeoJSON (public domain); every polygon in view is drawn as land
  bbox       [lon_min, lat_min, lon_max, lat_max] of the map window (the card keeps the aspect, lat is cos-scaled)
  title      "Dubai  →  Khor Fakkan"   subtitle  "≈130 km by road · coast to coast" (only checkable facts)
  start/end  {"label", "lonlat"}       labels  [{"text","lonlat","style":"sea|area","angle"}]
  card       {"x","y","w","h"} on the 1080x1920 frame (keep it inside the IG safe box x59-918 y278-1536)
  t          {"in": card rise start, "draw": [start, end] of the route, "pin": pin drop time, "dur": total}
  out        folder for the RGBA frames (card-sized, f_0000.png...), plus layer.mov (ProRes 4444 with alpha)
The overlay position is printed (and written to out/overlay.json) for a single ffmpeg overlay.
"""
import json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
SS = 2  # supersampling
PAPER, SEA, LAND, COAST = (246, 241, 232), (214, 226, 228), (239, 231, 216), (200, 186, 160)
INK, MUTED, ROUTE = (38, 33, 28), (130, 118, 100), (180, 83, 42)
FPS = 30


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    base = Path(sys.argv[1]).parent
    rel = lambda p: (base / p) if not Path(p).is_absolute() else Path(p)
    route = json.loads(rel(spec["route"]).read_text())["routes"][0]
    coords = route["geometry"]["coordinates"]
    land = json.loads(rel(spec["land"]).read_text())
    card = spec["card"]; W, H = card["w"], card["h"]
    head = spec.get("header_h", 132)
    lon0, lat0, lon1, lat1 = spec["bbox"]
    mw, mh = W * SS, (H - head) * SS
    kx = mw / (lon1 - lon0)
    ky = kx / math.cos(math.radians((lat0 + lat1) / 2))
    latc = (lat0 + lat1) / 2
    def P(lon, lat):  # map-area pixels (supersampled), lat centred in the map area
        return ((lon - lon0) * kx, mh / 2 - (lat - latc) * ky)

    # base map: land mask from every polygon in view (Natural Earth "land" has no country borders, so
    # no fake islands), coast = the mask's edge, so internal borders never draw.
    landmask = Image.new("L", (mw, mh), 0)
    lm = ImageDraw.Draw(landmask)
    for f in land["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            ring = poly[0]
            xs = [c[0] for c in ring]; ys = [c[1] for c in ring]
            if max(xs) < lon0 - 1 or min(xs) > lon1 + 1 or max(ys) < lat0 - 1 or min(ys) > lat1 + 1:
                continue
            lm.polygon([P(*c) for c in ring], fill=255)
            for hole in poly[1:]:
                lm.polygon([P(*c) for c in hole], fill=0)
    m = Image.new("RGB", (mw, mh), SEA)
    # soft depth: sea a touch lighter near the shore
    shore = landmask.filter(ImageFilter.MaxFilter(1 + 2 * 14 * SS // 2 * 2 // 2 * 2 + 1 if False else 29)).filter(ImageFilter.GaussianBlur(14 * SS))
    m.paste(Image.new("RGB", (mw, mh), (226, 234, 235)), (0, 0), shore.point(lambda v: int(v * 0.8)))
    m.paste(Image.new("RGB", (mw, mh), LAND), (0, 0), landmask)
    edge = landmask.filter(ImageFilter.MaxFilter(5)).point(lambda v: v)
    edge = Image.eval(Image.merge("L", [edge]), lambda v: v)
    coast = Image.new("L", (mw, mh), 0)
    coast.paste(edge, (0, 0))
    coast = Image.composite(coast, Image.new("L", (mw, mh), 0), Image.eval(landmask, lambda v: 255 - v))
    m.paste(Image.new("RGB", (mw, mh), COAST), (0, 0), coast)
    d = ImageDraw.Draw(m)
    m = m.filter(ImageFilter.GaussianBlur(0.6))
    d = ImageDraw.Draw(m)
    serif_i = lambda s: ImageFont.truetype(str(FONTS / "InstrumentSerif-Italic.ttf"), s * SS)
    serif = lambda s: ImageFont.truetype(str(FONTS / "InstrumentSerif-Regular.ttf"), s * SS)
    sans = lambda s: ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), s * SS)
    for lab in spec.get("labels", []):
        x, y = P(*lab["lonlat"])
        if lab.get("style") == "sea":
            d.text((x, y), lab["text"], font=serif_i(30), fill=(120, 146, 152), anchor="mm")
        else:
            t = " ".join(lab["text"].upper())
            d.text((x, y), t, font=sans(15), fill=(176, 162, 138), anchor="mm")

    pts = [P(*c) for c in coords]
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg)

    def partial(frac):
        want, acc, out = frac * total, 0.0, [pts[0]]
        for i, s in enumerate(seg):
            if acc + s >= want:
                r = (want - acc) / s if s else 0
                out.append((pts[i][0] + r * (pts[i + 1][0] - pts[i][0]), pts[i][1] + r * (pts[i + 1][1] - pts[i][1])))
                return out
            acc += s; out.append(pts[i + 1])
        return out

    # card chrome (static): shadow + paper + header text
    pad = 60
    t = spec["t"]
    n = int(round(t["dur"] * FPS))
    out = rel(spec["out"]); out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("f_*.png"):
        old.unlink()
    shadow = Image.new("RGBA", ((W + 2 * pad) * SS, (H + 2 * pad) * SS), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([pad * SS, (pad + 14) * SS, (pad + W) * SS, (pad + H + 14) * SS],
                                             radius=40 * SS, fill=(30, 22, 12, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26 * SS))
    mask = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W * SS - 1, H * SS - 1], radius=40 * SS, fill=255)
    headimg = Image.new("RGB", (W * SS, head * SS), PAPER)
    hd = ImageDraw.Draw(headimg)
    # title "A -> B": the serif has no arrow glyph, so the arrow is drawn (thin, with a small open head)
    a, b = spec["title"]
    fa, gap = serif(56), 70 * SS
    wa, wb = hd.textlength(a, font=fa), hd.textlength(b, font=fa)
    x0 = (W * SS - (wa + gap + wb)) / 2
    hd.text((x0, 58 * SS), a, font=fa, fill=INK, anchor="lm")
    hd.text((x0 + wa + gap, 58 * SS), b, font=fa, fill=INK, anchor="lm")
    ax0, ax1, ay = x0 + wa + 16 * SS, x0 + wa + gap - 16 * SS, 62 * SS
    hd.line([(ax0, ay), (ax1, ay)], fill=ROUTE, width=3 * SS)
    hd.line([(ax1 - 11 * SS, ay - 9 * SS), (ax1, ay), (ax1 - 11 * SS, ay + 9 * SS)], fill=ROUTE, width=3 * SS, joint="curve")
    hd.text((W * SS / 2, 104 * SS), spec["subtitle"].upper(), font=sans(19), fill=MUTED, anchor="mm")
    sx, sy = P(*spec["start"]["lonlat"]); ex, ey = P(*spec["end"]["lonlat"])

    for k in range(n):
        tt = k / FPS
        f = ease_io((tt - t["draw"][0]) / (t["draw"][1] - t["draw"][0]))
        mm = m.copy().convert("RGBA")
        lay = Image.new("RGBA", mm.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        if f > 0:
            path = partial(f)
            glow = Image.new("RGBA", mm.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).line(path, fill=ROUTE + (110,), width=16 * SS, joint="curve")
            mm.alpha_composite(glow.filter(ImageFilter.GaussianBlur(9 * SS)))
            ld.line(path, fill=(255, 255, 255, 255), width=10 * SS, joint="curve")
            ld.line(path, fill=ROUTE + (255,), width=6 * SS, joint="curve")
            hx, hy = path[-1]
            if f < 1:
                ld.ellipse([hx - 11 * SS, hy - 11 * SS, hx + 11 * SS, hy + 11 * SS], fill=(255, 255, 255, 255))
                ld.ellipse([hx - 7 * SS, hy - 7 * SS, hx + 7 * SS, hy + 7 * SS], fill=ROUTE + (255,))
        # start dot + label
        ld.ellipse([sx - 9 * SS, sy - 9 * SS, sx + 9 * SS, sy + 9 * SS], fill=(255, 255, 255, 255), outline=INK + (255,), width=3 * SS)
        ld.text((sx - 16 * SS, sy + 4 * SS), spec["start"]["label"], font=serif(34), fill=INK + (255,), anchor="rt")
        # pin drop at the end
        pf = ease_out((tt - t["pin"]) / 0.45)
        if pf > 0:
            drop = (1 - pf) * 40 * SS
            a = int(255 * min(1, pf * 1.6))
            r = 15 * SS
            cy = ey - 30 * SS - drop
            ld.polygon([(ex - r * 0.75, cy + r * 0.55), (ex + r * 0.75, cy + r * 0.55), (ex, ey - drop)], fill=ROUTE + (a,))
            ld.ellipse([ex - r, cy - r, ex + r, cy + r], fill=ROUTE + (a,))
            ld.ellipse([ex - r * 0.4, cy - r * 0.4, ex + r * 0.4, cy + r * 0.4], fill=(255, 255, 255, a))
            # labels sit above-left of the pin so the arriving route never runs through them
            ld.text((ex - 24 * SS, cy - 40 * SS), spec["end"]["label"], font=serif(34), fill=INK + (a,), anchor="rm")
            if spec["end"].get("sub"):
                ld.text((ex - 24 * SS, cy - 8 * SS), spec["end"]["sub"], font=serif_i(26), fill=ROUTE + (a,), anchor="rm")
        mm.alpha_composite(lay)
        cardimg = Image.new("RGB", (W * SS, H * SS), PAPER)
        cardimg.paste(headimg, (0, 0))
        cardimg.paste(mm.convert("RGB"), (0, head * SS))
        ImageDraw.Draw(cardimg).line([(28 * SS, head * SS), (W * SS - 28 * SS, head * SS)], fill=(225, 215, 198), width=SS)
        frame = shadow.copy()
        frame.paste(cardimg, (pad * SS, pad * SS), mask)
        frame = frame.resize((W + 2 * pad, H + 2 * pad), Image.Resampling.LANCZOS)
        # rise + fade in
        r = ease_out((tt - t["in"]) / 0.5)
        if r <= 0:
            frame = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        else:
            lift = int((1 - r) * 46)
            alpha = frame.getchannel("A").point(lambda v: int(v * r))
            frame.putalpha(alpha)
            moved = Image.new("RGBA", frame.size, (0, 0, 0, 0))
            moved.paste(frame, (0, lift))
            frame = moved
        frame.save(out / f"f_{k:04d}.png")
    ox, oy = card["x"] - pad, card["y"] - pad
    bbox = (card["x"], card["y"], card["x"] + W, card["y"] + H)
    assert 59 <= bbox[0] and bbox[2] <= 918 and 278 <= bbox[1] and bbox[3] <= 1536, f"card outside IG safe box {bbox}"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(out / "f_%04d.png"),
                    "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", str(out / "layer.mov")], check=True)
    info = {"overlay_x": ox, "overlay_y": oy, "card_bbox": bbox, "frames": n,
            "route_km": round(route["distance"] / 1000, 1)}
    (out / "overlay.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info))


if __name__ == "__main__":
    main()
