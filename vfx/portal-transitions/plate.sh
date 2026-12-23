# plate.sh <src> <in> <dur> <name> <width>  : tonemapped 60 fps working plate
TM="zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=limited,format=yuv420p"
O=$(dirname $0)/plates/$4.mp4; [ -s $O ] || ffmpeg -nostdin -v error -y -ss $2 -t $3 -i "$1" -vf "scale=$5:-2:flags=lanczos,$TM,setsar=1" -an -r 60 -c:v libx264 -preset veryfast -crf 13 -color_primaries bt709 -color_trc bt709 -colorspace bt709 $O
