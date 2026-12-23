#!/usr/bin/env python3
"""Find single-frame glitches in a render: a frame that differs from BOTH neighbours while the neighbours match
each other (a vidstab mis-estimate, a stray frame at a seek, a caption blinking off for one frame). Cuts do not
trigger it because the frames either side of a cut do not match each other.

    python3 bin/flicker-scan.py <video.mp4> [--t0 S --t1 S] [--ratio 2.5]

Prints each suspect frame time with its diffs; exit code 1 when any are found. Also lists exact duplicate
frames (frozen frames inside motion) as a warning.
"""
import argparse, subprocess, sys
import numpy as np

W, H = 108, 192


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=0.0)
    ap.add_argument("--ratio", type=float, default=2.5)
    a = ap.parse_args()
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(a.t0), "-i", a.video]
    if a.t1 > a.t0:
        cmd += ["-t", str(a.t1 - a.t0)]
    cmd += ["-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    fps = 30.0
    bad = 0
    for i in range(1, len(f) - 1):
        dp = np.abs(f[i] - f[i - 1]).mean()
        dn = np.abs(f[i + 1] - f[i]).mean()
        dpn = np.abs(f[i + 1] - f[i - 1]).mean()
        if dp > 6 and dn > 6 and min(dp, dn) > a.ratio * max(dpn, 1.0):
            bad += 1
            print(f"GLITCH {a.t0 + i / fps:.3f}s  prev {dp:.1f}  next {dn:.1f}  prev->next {dpn:.1f}")
    dups = [a.t0 + i / fps for i in range(1, len(f) - 1)
            if np.abs(f[i] - f[i - 1]).mean() < 0.05 and np.abs(f[i + 1] - f[i]).mean() > 3]
    if dups:
        print("frozen frames before motion:", " ".join(f"{t:.2f}" for t in dups[:20]))
    print(f"{len(f)} frames, {bad} glitch(es)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
