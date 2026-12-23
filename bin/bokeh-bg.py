#!/usr/bin/env python3
"""Portrait-mode background blur for a talking-head span: the person stays sharp, everything behind them is
defocused (hides logos, screen text, venue names; gives title type contrast).

    python3 bin/bokeh-bg.py <src> <out.mp4> --in 1.25 --dur 5.15 [--blur 28] [--dim 0.82] [--grade "<ffmpeg eq/curves>"]

Renders the span as 1080x1920 SDR (HLG sources are tonemapped to Rec.709 first), mattes the person with the
local hyperframes remove-background model, blurs + dims the plate and composites the person back on top. Audio
from the source span is kept, so the output can go straight into a spec-reel segment (grade "none").
Check the result with the OCR in the reel's QC when the point is hiding names.
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HF = Path.home() / "Downloads/hyperframes/packages/cli/dist/cli.js"
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
           "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=limited,format=yuv420p")


def run(*a):
    subprocess.run([str(x) for x in a], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--in", dest="t0", type=float, required=True)
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--blur", type=float, default=28)
    ap.add_argument("--dim", type=float, default=0.82)
    ap.add_argument("--grade", default="")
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
    with tempfile.TemporaryDirectory(prefix="bokeh-") as tmp:
        T = Path(tmp)
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", a.t0, "-t", a.dur, "-i", a.src, "-vf", ",".join(vf),
            "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-c:a", "pcm_s24le", "-ac", "2", "-ar", "48000",
            T / "plate.mov")
        subprocess.run(["node", str(HF), "remove-background", str(T / "plate.mov"), "-o", str(T / "fg.webm"), "--quality", "best"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (T / "p").mkdir(); (T / "m").mkdir(); (T / "o").mkdir()
        run("ffmpeg", "-nostdin", "-v", "error", "-i", T / "plate.mov", T / "p/%04d.png")
        run("ffmpeg", "-nostdin", "-v", "error", "-c:v", "libvpx-vp9", "-i", T / "fg.webm", "-pix_fmt", "rgba",
            T / "m/%04d.png")
        plates, mattes = sorted((T / "p").glob("*.png")), sorted((T / "m").glob("*.png"))
        for k, p in enumerate(plates):
            im = Image.open(p).convert("RGB")
            if k < len(mattes):
                am = Image.open(mattes[k]).getchannel("A").resize(im.size)
            else:
                am = Image.new("L", im.size, 0)
            al = np.asarray(am.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
            # masked (normalised) blur: the plate is blurred from the background only, so the person's colour
            # does not bleed into a halo around them
            hole = np.asarray(am.filter(ImageFilter.MaxFilter(9))).astype(np.float32)[..., None] / 255
            keep = 1 - hole
            src = np.asarray(im).astype(np.float32) * keep
            def blur(x):  # x: HxWxC in 0-255; PIL blurs 8-bit planes only
                ch = [np.asarray(Image.fromarray(np.clip(x[..., c], 0, 255).astype(np.uint8))
                                 .filter(ImageFilter.GaussianBlur(a.blur))).astype(np.float32) for c in range(x.shape[2])]
                return np.stack(ch, -1)
            num = blur(src)
            den = blur(keep * 255) / 255
            bg = num / np.maximum(den, 1e-3) * a.dim
            comp = bg * (1 - al) + np.asarray(im).astype(np.float32) * al
            Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8)).save(T / "o" / p.name)
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", "30", "-i", T / "o/%04d.png", "-i", T / "plate.mov",
            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k",
            "-shortest", out)
    print(f"bokeh -> {out}")


if __name__ == "__main__":
    main()
