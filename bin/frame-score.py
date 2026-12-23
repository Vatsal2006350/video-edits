#!/usr/bin/env python3
"""Frame-by-frame quality score for raw clips: find the sharpest, steadiest, well-exposed moments.

One ffmpeg at a time (compute guard): each clip is decoded once with VideoToolbox, scaled to 360x640 grey,
at --fps samples per second, piped as raw bytes. Per frame:
  sharp  = variance of a 3x3 Laplacian (focus / motion blur; higher is crisper)
  motion = mean |frame - previous frame| (camera shake / whip; lower is steadier)
  expo   = mean luma and clipped-highlight / crushed-shadow fractions
Score per frame = z(sharp) - 0.6*z(motion) - exposure penalty, z over the whole batch so clips compare.
Writes <out>.json (every frame) and prints the best 1.5 s windows per clip.

usage: frame-score.py out.json clip1 clip2 ... [--fps 6] [--win 1.5]
"""
import json, os, subprocess, sys
import numpy as np

args = sys.argv[1:]
fps = 6.0; win = 1.5
if "--fps" in args:
    i = args.index("--fps"); fps = float(args[i + 1]); del args[i:i + 2]
if "--win" in args:
    i = args.index("--win"); win = float(args[i + 1]); del args[i:i + 2]
out, clips = args[0], args[1:]
W, H = 360, 640


def lap_var(g):
    l = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    return float(l.var())


rows = {}
for c in clips:
    # portrait or landscape: pad into 360x640 keeps aspect (letterbox rows are constant and do not add sharpness)
    vf = f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,format=gray"
    cmd = ["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-i", c, "-an", "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"]
    p = subprocess.run(cmd, capture_output=True)
    buf = p.stdout
    n = len(buf) // (W * H)
    fr = []
    prev = None
    for k in range(n):
        g = np.frombuffer(buf, np.uint8, W * H, k * W * H).reshape(H, W).astype(np.float32)
        m = float(np.abs(g - prev).mean()) if prev is not None else 0.0
        prev = g
        fr.append(dict(t=round(k / fps, 3), sharp=lap_var(g), motion=m, luma=float(g.mean()),
                       clip_hi=float((g > 250).mean()), clip_lo=float((g < 6).mean())))
    if fr:
        fr[0]["motion"] = fr[1]["motion"] if len(fr) > 1 else 0.0
    rows[c] = fr
    print(f"{os.path.basename(c):<18} {n:4d} frames", flush=True)

allf = [f for fr in rows.values() for f in fr]
ls = np.log1p([f["sharp"] for f in allf]); mo = np.log1p([f["motion"] for f in allf])
ms, ss, mm, sm = ls.mean(), ls.std() + 1e-6, mo.mean(), mo.std() + 1e-6
for f in allf:
    z = (np.log1p(f["sharp"]) - ms) / ss - 0.6 * (np.log1p(f["motion"]) - mm) / sm
    pen = 0.0
    if f["luma"] < 25: pen += (25 - f["luma"]) / 10          # too dark
    if f["clip_hi"] > 0.15: pen += (f["clip_hi"] - 0.15) * 8  # blown sky
    f["score"] = round(float(z - pen), 3)

best = {}
nwin = max(1, int(round(win * fps)))
for c, fr in rows.items():
    if len(fr) < nwin:
        continue
    sc = np.array([f["score"] for f in fr])
    mov = np.convolve(sc, np.ones(nwin) / nwin, mode="valid")
    picks = []
    for i in np.argsort(-mov):
        if all(abs(i - j) >= nwin * 2 for j in picks):
            picks.append(int(i))
        if len(picks) == 3:
            break
    best[c] = [dict(t0=fr[i]["t"], t1=round(fr[i]["t"] + win, 2), score=round(float(mov[i]), 2),
                    sharpest_t=max(fr[i:i + nwin], key=lambda f: f["score"])["t"]) for i in picks]

json.dump(dict(fps=fps, win=win, frames=rows, best=best), open(out, "w"))
rank = sorted(best.items(), key=lambda kv: -kv[1][0]["score"])
for c, b in rank:
    print(f"{os.path.basename(c):<18} " + "  ".join(f"{x['t0']:6.1f}-{x['t1']:<6.1f}({x['score']:+.2f}) peak@{x['sharpest_t']}" for x in b))
print(out)
