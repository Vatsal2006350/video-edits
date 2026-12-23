#!/bin/bash
# plates2.sh : v2 takes. O = the lead says "1990", Q = the advice question, W = his answer
cd "$(dirname "$0")"
mk(){ [ -s clean/$1_key.mp4 ] && return
  ffmpeg -nostdin -v error -y -ss $3 -t $4 -i ${FOOTAGE:-footage}/IMG_$2.MOV -an -filter_complex "[0:v]fps=30,split[a][b];[a]zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p[x];[b]zscale=t=linear:npl=60,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.3:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p[y]" \
   -map "[x]" -c:v h264_videotoolbox -b:v 70M -color_primaries bt709 -color_trc bt709 -colorspace bt709 clean/$1_bg.mp4 -map "[y]" -c:v h264_videotoolbox -b:v 70M -color_primaries bt709 -color_trc bt709 -colorspace bt709 clean/$1_key.mp4; echo "$1 $(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets,width,height -of csv=p=0 clean/$1_key.mp4)"; }
case $1 in 1) mk O 7371 8.9 1.7; mk Q 7377 3.1 4.4;; 2) mk W 7377 9.9 7.4;; 3) mk X 7376 40.8 10.0;; esac
