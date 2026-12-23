#!/bin/bash
# plates.sh : per talking piece, two exposures of the same 4K30 range: bg (highlights held, moody store) and key (people opened up)
cd "$(dirname "$0")"; mkdir -p clean
mk(){ # name clip in dur
  [ -s clean/$1_key.mp4 ] && return
  ffmpeg -nostdin -v error -y -ss $3 -t $4 -i ${FOOTAGE:-footage}/IMG_$2.MOV -an -filter_complex "[0:v]fps=30,split[a][b];[a]zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p[x];[b]zscale=t=linear:npl=60,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.3:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p[y]" \
   -map "[x]" -c:v h264_videotoolbox -b:v 70M -color_primaries bt709 -color_trc bt709 -colorspace bt709 clean/$1_bg.mp4 -map "[y]" -c:v h264_videotoolbox -b:v 70M -color_primaries bt709 -color_trc bt709 -colorspace bt709 clean/$1_key.mp4; echo "$1 $(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets,width,height -of csv=p=0 clean/$1_key.mp4)"; }
case $1 in
 1) mk A 7371 0 8.4; mk B 7382 1.4 4.4; mk C 7373 0.3 6.7; mk D 7376 0.6 7.7; mk E 7376 14.8 3.4;;
 3) mk Z 7370 0.4 2.2;;
 2) mk F 7376 18.5 3.9; mk G 7376 22.8 6.6; mk H 7376 33.3 7.4; mk I 7376 52.6 9.8; mk J 7379 3.7 5.2; mk K 7381 0.2 16.4;;
esac
