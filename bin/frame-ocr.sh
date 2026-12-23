#!/usr/bin/env bash
# frame-ocr.sh <video> [regex] [fps=2] — read on-screen text in a render (Apple Vision, on device) and flag words
# you must not show, e.g. a venue he asked to keep hidden:  bin/frame-ocr.sh reel_IG.mp4 'vox|mall|emirates'
# Prints every matching frame (time, text) and exits 1 if anything matched. Uses the .fast recogniser: the
# .accurate one fails inside the sandbox (e5rt error 13). Fuzzy matches (V0X, VOXCII) still show up in the text.
set -euo pipefail
V="${1:?video}"; RE="${2:-}"; FPS="${3:-2}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; BIN="$ROOT/.work/frame-ocr/ocr"
mkdir -p "$ROOT/.work/frame-ocr"
[ -x "$BIN" ] && [ "$BIN" -nt "$ROOT/bin/frame-ocr.swift" ] || swiftc -O "$ROOT/bin/frame-ocr.swift" -o "$BIN"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
ffmpeg -nostdin -v error -i "$V" -vf "fps=$FPS" "$T/f_%04d.png"
"$BIN" "$T"/f_*.png | awk -F'\t' -v fps="$FPS" '{n=substr($1,3,4)+0; printf "%.1fs\t%s\n", (n-1)/fps, $2}' > "$T/ocr.txt"
if [ -z "$RE" ]; then cat "$T/ocr.txt"; exit 0; fi
if grep -i -E "$RE" "$T/ocr.txt"; then echo "MATCH: words above are on screen" >&2; exit 1; fi
echo "clean: no /$RE/ in $(wc -l < "$T/ocr.txt" | tr -d ' ') frames"
