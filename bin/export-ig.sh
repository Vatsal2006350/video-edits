#!/usr/bin/env bash
# export-ig.sh <master.mp4> <name_IG.mp4>
# Encode a display-ready master to the Instagram upload contract. Raw HLG/PQ
# footage must be tonemapped by the builder first; this command also writes
# explicit Rec.709 VUI/container metadata so source HDR tags cannot leak through.
set -euo pipefail

IN="${1:?usage: export-ig.sh <master.mp4> <name_IG.mp4>}"
OUT="${2:?usage: export-ig.sh <master.mp4> <name_IG.mp4>}"
[ -f "$IN" ] || { echo "missing input: $IN" >&2; exit 1; }
[ "$IN" != "$OUT" ] || { echo "input and output must differ" >&2; exit 1; }
[ "${FORCE:-0}" = 1 ] || [ ! -e "$OUT" ] || { echo "refusing to overwrite: $OUT (set FORCE=1)" >&2; exit 1; }
mkdir -p "$(dirname "$OUT")"
ig_limit=${IG_LIMIT:-0.77}
ig_post_gain_db=${IG_POST_GAIN_DB:-0}
[[ "$ig_post_gain_db" =~ ^-?[0-9]+([.][0-9]+)?$ ]] || { echo "IG_POST_GAIN_DB must be numeric" >&2; exit 2; }
ig_post_gain=",volume=${ig_post_gain_db}dB"
[[ "$ig_post_gain_db" != 0 ]] || ig_post_gain=""

video=(-map 0:v:0 -c:v libx264 -preset slow -profile:v high -level 4.0
  -pix_fmt yuv420p -r 30 -fps_mode cfr -g 60 -keyint_min 60 -sc_threshold 0
  -b:v 8000k -maxrate 9000k -bufsize 18000k
  -color_primaries bt709 -color_trc bt709 -colorspace bt709
  -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1)
mov=(-movflags +faststart+negative_cts_offsets -use_editlist 0)

if ffprobe -v error -select_streams a:0 -show_entries stream=index -of csv=p=0 "$IN" | grep -q .; then
  # Feed measured values back to loudnorm. A one-pass `linear=true` export can
  # undershoot by several LU on sparse speech/music mixes.
  analysis=$(ffmpeg -nostdin -hide_banner -i "$IN" -map 0:a:0 \
    -af "loudnorm=I=-14:TP=-2.2:LRA=11:print_format=json" -f null - 2>&1)
  measured=$(printf '%s' "$analysis" | python3 -c '
import json, re, sys
s = sys.stdin.read()
m = re.findall(r"\{[^{}]*\}", s, re.S)
if not m: raise SystemExit("loudnorm analysis did not return JSON")
d = json.loads(m[-1])
print(":measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}".format(**d))
')
  # AAC encoding can push the true peak back up past IG's -1.9 dBFS ceiling. Measure the encoded file and retry with a lower limiter until it fits.
  for attempt in 1 2 3 4; do
    ffmpeg -nostdin -y -v error -i "$IN" "${video[@]}" -map 0:a:0 \
      -af "aresample=44100:async=1,loudnorm=I=-14:TP=-2.2:LRA=11${measured}:linear=true,alimiter=limit=${ig_limit}:level=false${ig_post_gain}" \
      -c:a aac -b:a 160k -ar 44100 -ac 2 "${mov[@]}" -shortest "$OUT"
    tp=$(ffmpeg -nostdin -hide_banner -nostats -i "$OUT" -map 0:a:0 -af ebur128=peak=true -f null - 2>&1 \
      | awk '/True peak:/{f=1} f&&/Peak:/{print $2; exit}')
    if python3 -c "import sys; sys.exit(0 if float('${tp:-0}') <= -1.95 else 1)"; then
      echo "[export-ig] true peak ${tp} dBFS (limit ${ig_limit})"; break
    fi
    echo "[export-ig] true peak ${tp} dBFS over -1.95 with limit ${ig_limit}; retrying lower" >&2
    ig_limit=$(python3 -c "print(round(${ig_limit} - 0.05, 2))")
  done
else
  ffmpeg -nostdin -y -v error -i "$IN" "${video[@]}" -an "${mov[@]}" "$OUT"
fi

echo "[export-ig] -> $OUT"
ffprobe -v error -select_streams v:0 \
  -show_entries stream=profile,level,width,height,avg_frame_rate,color_space,color_transfer,color_primaries \
  -of default=nw=1 "$OUT"
