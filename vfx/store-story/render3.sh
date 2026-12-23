#!/bin/bash
# render3.sh <chunk names..>: final pictures, one chunk at a time, straight over the old chunk of the same name. stops when the disk is low
cd "$(dirname "$0")" || exit 1
for n in "$@"; do
  case $n in p*_*) r="$(echo "${n#p}" | tr '_' ' ')"; n="p${n#p}"; n="${n%_*}";; open) r="0 204";; s1a) r="204 354";; s1b) r="354 491";; s1c) r="491 850";; s1d) r="850 1173";; shat) r="1173 1231";; zoomreal) r="1231 1347";; found) r="1347 1554";; s4) r="1554 1803";; house) r="1803 1935";; adv) r="1935 2223";; s6) r="2223 2584";; end) r="2584 2688";; *) echo "unknown $n"; exit 4;; esac
  f=$(df -k /System/Volumes/Data | tail -1 | awk '{print int($4/1024)}'); echo "$(date +%T) $n $r, ${f} MB free"; [ "$f" -ge 1800 ] || { echo "STOP: disk low"; exit 2; }
  STRICT=1 ./py.sh film2.py render $r "work/c2/$n.mp4" 2>&1 | tail -2 || { echo "STOP: $n failed"; exit 3; }
done; echo "$(date +%T) CHUNKS DONE $*"
