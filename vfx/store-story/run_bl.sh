#!/bin/zsh
# run_bl.sh <script> <from> <to> <chunk> [key=val ...] : one Blender at a time, restarted every <chunk> frames so memory never builds up.
# A chunk that draws nothing (Metal hiccup at start) is tried again up to 3 times and its full output is kept in work/bl_<script>.log
export CYCLES_METAL_WORKING_SET_PERCENT=40            # keeps Cycles to ~10 GB instead of 14 on this 24 GB Mac
s=$1; a=$2; b=$3; c=$4; shift 4
while [ $a -le $b ]; do
  e=$((a+c-1)); [ $e -gt $b ] && e=$b
  for try in 1 2 3; do
    blender -b --factory-startup -P bl/$s.py -- a=$a b=$e "$@" 2>&1 | tee work/bl_$s.log | grep -E "rror|FRAME" | cut -c1-160
    grep -q FRAME work/bl_$s.log && break
    echo "NOTHING DRAWN $s $a-$e try $try: $(tail -2 work/bl_$s.log | cut -c1-200 | tr '\n' ' ')"; sleep 4
  done
  a=$((e+1))
done
echo DONE $s $@
