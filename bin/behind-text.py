#!/usr/bin/env python3
"""Put a title BEHIND the person in a clip span (depth-title look): the person is matted and stays in front.

    python3 bin/behind-text.py <src> <out.mp4> --in S --dur D --layer title.png --t0 A --t1 B
                               [--grade "<ffmpeg>"] [--fade 0.18] [--pop 0.08]

<layer> is a 1080x1920 RGBA PNG (build it with PIL; keep the 724 px centred limit). It shows from t0 to t1
(seconds within the span), fades in/out and scales from 1+pop to 1 as it appears. HLG sources are tonemapped
to Rec.709; the span's audio is kept, so the output drops into a spec-reel segment with grade "none".
Matte: local hyperframes remove-background (same as bin/bokeh-bg.py).
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HF = Path.home() / "Downloads/hyperframes/packages/cli/dist/cli.js"
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
           "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=limited,format=yuv420p")


def run(*a, quiet=False):
    subprocess.run([str(x) for x in a], check=True,
                   stdout=subprocess.DEVNULL if quiet else None, stderr=subprocess.DEVNULL if quiet else None)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--in", dest="t_in", type=float, required=True)
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--layer", required=True)
    ap.add_argument("--t0", type=float, required=True)
    ap.add_argument("--t1", type=float, required=True)
    ap.add_argument("--grade", default="")
    ap.add_argument("--fade", type=float, default=0.18)
    ap.add_argument("--pop", type=float, default=0.08)
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists; choose a new name")
    trc = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                          "-of", "csv=p=0", a.src], capture_output=True, text=True).stdout.strip()
    vf = ["scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos", "crop=1080:1920"]
    if trc == "arib-std-b67":
        vf.append(TONEMAP)
    if a.grade:
        vf.append(a.grade)
    vf += ["fps=30", "format=yuv420p"]
    layer = Image.open(a.layer).convert("RGBA").resize((1080, 1920))
    with tempfile.TemporaryDirectory(prefix="behind-") as tmp:
        T = Path(tmp)
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", a.t_in, "-t", a.dur, "-i", a.src, "-vf", ",".join(vf),
            "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-c:a", "pcm_s24le", "-ac", "2", "-ar", "48000",
            T / "plate.mov")
        run("node", HF, "remove-background", T / "plate.mov", "-o", T / "fg.webm", "--quality", "best", quiet=True)
        for d in "pmo":
            (T / d).mkdir()
        run("ffmpeg", "-nostdin", "-v", "error", "-i", T / "plate.mov", T / "p/%04d.png")
        run("ffmpeg", "-nostdin", "-v", "error", "-c:v", "libvpx-vp9", "-i", T / "fg.webm", "-pix_fmt", "rgba", T / "m/%04d.png")
        plates, mattes = sorted((T / "p").glob("*.png")), sorted((T / "m").glob("*.png"))
        for k, p in enumerate(plates):
            t = k / 30.0
            im = Image.open(p).convert("RGBA")
            if a.t0 <= t <= a.t1 and k < len(mattes):
                vis = min(ease((t - a.t0) / a.fade), ease((a.t1 - t) / a.fade))
                sc = 1 + a.pop * (1 - ease((t - a.t0) / 0.35))
                lay = layer
                if sc > 1.001:
                    big = layer.resize((round(1080 * sc), round(1920 * sc)), Image.Resampling.LANCZOS)
                    ox, oy = (big.width - 1080) // 2, (big.height - 1920) // 2
                    lay = big.crop((ox, oy, ox + 1080, oy + 1920))
                if vis < 1:
                    al = lay.getchannel("A").point(lambda v, f=vis: int(v * f))
                    lay = lay.copy(); lay.putalpha(al)
                comp = Image.alpha_composite(im, lay)
                fg = Image.open(mattes[k]).convert("RGBA").resize(im.size)
                fa = fg.getchannel("A").filter(ImageFilter.GaussianBlur(0.8))
                person = im.copy(); person.putalpha(fa)
                im = Image.alpha_composite(comp, person)
            im.convert("RGB").save(T / "o" / p.name)
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", "30", "-i", T / "o/%04d.png", "-i", T / "plate.mov",
            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k",
            "-shortest", out)
    print(f"behind-text -> {out}")


if __name__ == "__main__":
    main()
