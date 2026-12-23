#!/usr/bin/env python3
"""Flag captions that sit on a face in a finished spec-reel render.

    python3 bin/caption-face-check.py <spec.json> <render.mp4> [--step 0.5]

Samples a frame every --step seconds, finds faces with Apple Vision (bin/face-boxes.swift, compiled to
.work/frame-ocr/faces), and compares them with the caption rectangles active at that time (from the spec: y, size,
line count; full centred width). Prints every overlap; exit code 1 if any. Faces smaller than 0.15% of the frame
(background crowds, faces on a cinema screen far away) are ignored.
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / ".work/frame-ocr/faces"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("video")
    ap.add_argument("--step", type=float, default=0.5)
    a = ap.parse_args()
    if not BIN.exists():
        subprocess.run(["swiftc", "-O", str(ROOT / "bin/face-boxes.swift"), "-o", str(BIN)], check=True)
    spec = json.loads(Path(a.spec).read_text())
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video],
                               capture_output=True, text=True).stdout)
    caps = []
    for c in spec.get("captions", []):
        h = c["size"] * c.get("leading", 1.12) * len(c["lines"]) + c["size"] * 0.3
        caps.append((c.get("start", 0), c.get("end", dur), c["y"] / 1920, (c["y"] + h) / 1920, c["lines"][0]))
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", a.video, "-vf", f"fps={1 / a.step},scale=540:960",
                        f"{tmp}/f_%04d.png"], check=True)
        frames = sorted(Path(tmp).glob("f_*.png"))
        out = subprocess.run([str(BIN)] + [str(f) for f in frames], capture_output=True, text=True).stdout
        for line in out.splitlines():
            name, _, boxes = line.partition("\t")
            t = (int(name[2:6]) - 1) * a.step
            for b in boxes.split():
                x, y, w, h = map(float, b.split(","))
                if w * h < 0.0015:
                    continue
                for s, e, y0, y1, txt in caps:
                    if s <= t < e and y < y1 and y + h > y0 and x < 0.88 and x + w > 0.12:
                        bad += 1
                        print(f"{t:5.1f}s caption '{txt}' overlaps face at y {y:.2f}-{y + h:.2f}")
    print(f"{bad} overlap(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
