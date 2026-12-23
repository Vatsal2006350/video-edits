#!/usr/bin/env python3
"""Find the steady stretches inside handheld clips (camera shake, not subject motion).

    python3 bin/steady-spans.py <clip-or-dir> [...] [--min 1.5] [--max-shake 60] [--json out.json]

For each clip: decodes 10 fps greyscale 120x213 frames, measures the camera's frame-to-frame shift with phase
correlation (so a person walking through a locked-off frame does not count as shake), converts it to px/s at
1080 wide, and lists the spans of at least --min seconds whose shake stays under --max-shake (median of 0.5 s
windows). 0-25 px/s reads as locked off, 25-60 as a slow smooth move, above ~120 as a whip or a shaky walk.
A slow pan reads as steady movement: the "jerk" column (change in shift between frames) separates a smooth
pan (low jerk) from a wobbly one. Prints a table; --json writes every span for spec building.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

FW, FH, FPS = 120, 213, 10
EXT = {".mov", ".mp4", ".m4v"}


def frames(path):
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf",
                        f"fps={FPS},scale={FW}:{FH}:force_original_aspect_ratio=increase,crop={FW}:{FH}",
                        "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8)
    n = len(a) // (FW * FH)
    return a[: n * FW * FH].reshape(n, FH, FW).astype(np.float32)


def shift(a, b, win):
    A = np.fft.fft2((a - a.mean()) * win)
    B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B)
    R /= np.abs(R) + 1e-6
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)

    def sub(c, l, rr):  # parabolic sub-pixel peak (1 px here is 90 px/s at 1080, too coarse alone)
        d = l - 2 * c + rr
        return 0.0 if abs(d) < 1e-9 else 0.5 * (l - rr) / d
    dx = sub(r[y, x], r[y, (x - 1) % FW], r[y, (x + 1) % FW])
    dy = sub(r[y, x], r[(y - 1) % FH, x], r[(y + 1) % FH, x])
    if y > FH // 2: y -= FH
    if x > FW // 2: x -= FW
    return float(x + dx), float(y + dy)


def analyse(path, min_len, max_shake):
    f = frames(path)
    if len(f) < 3:
        return None
    win = np.outer(np.hanning(FH), np.hanning(FW)).astype(np.float32)
    sh = np.array([shift(f[k], f[k + 1], win) for k in range(len(f) - 1)])
    scale = 1080 / FW * FPS                      # px per frame at 120 -> px/s at 1080
    speed = np.hypot(sh[:, 0], sh[:, 1]) * scale
    jerk = np.r_[0, np.hypot(*np.diff(sh, axis=0).T)] * scale
    half = FPS // 2
    nw = len(speed) // half
    ws = np.array([np.median(speed[k * half:(k + 1) * half]) for k in range(nw)])
    wj = np.array([np.median(jerk[k * half:(k + 1) * half]) for k in range(nw)])
    spans, k = [], 0
    while k < nw:
        if ws[k] <= max_shake:
            j = k
            while j + 1 < nw and ws[j + 1] <= max_shake:
                j += 1
            t0, t1 = k * 0.5, (j + 1) * 0.5
            if t1 - t0 >= min_len:
                spans.append(dict(start=t0, end=t1, shake=round(float(ws[k:j + 1].mean()), 1),
                                  jerk=round(float(wj[k:j + 1].mean()), 1)))
            k = j + 1
        else:
            k += 1
    return dict(clip=Path(path).name, dur=round(len(f) / FPS, 1), spans=spans,
                profile=[round(float(v)) for v in ws])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min", type=float, default=1.5)
    ap.add_argument("--max-shake", type=float, default=60)
    ap.add_argument("--json")
    a = ap.parse_args()
    files = []
    for p in map(Path, a.paths):
        files += sorted(x for x in p.iterdir() if x.suffix.lower() in EXT) if p.is_dir() else [p]
    out = []
    for p in files:
        r = analyse(p, a.min, a.max_shake)
        if not r:
            continue
        out.append(r)
        best = " ".join(f"{s['start']:.1f}-{s['end']:.1f}({s['shake']:.0f}/{s['jerk']:.0f})" for s in r["spans"]) or "-"
        print(f"{r['clip']:<16} {r['dur']:>6.1f}s  steady: {best}", flush=True)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
