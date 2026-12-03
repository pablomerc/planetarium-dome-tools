#!/bin/bash
# usage: encode.sh framedir outname   (frames f00000.png ... at 30 fps, 2048x2048)
set -e
FF=$HOME/miniforge3-fresh/envs/tts-local/bin/ffmpeg
FP=$HOME/miniforge3-fresh/envs/tts-local/bin/ffprobe
OUT=$HOME/projects/planetarium-dome-tools/outputs/winter_ball/stellarium
mkdir -p $OUT/preview $OUT/stills
D=$1; NAME=$2
N=$(ls $D/f*.png | wc -l)
DUR=$(python3 -c "print($N/30)")
FO=$(python3 -c "print($N/30-1.5)")
VF="fade=t=in:st=0:d=1.5,fade=t=out:st=$FO:d=1.5"
$FF -y -loglevel error -framerate 30 -i $D/f%05d.png -vf "$VF,format=yuv420p" \
  -c:v libx264 -preset medium -crf 16 -profile:v high -level 5.1 -g 30 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart $OUT/$NAME.mp4
$FF -y -loglevel error -i $OUT/$NAME.mp4 -vf scale=1080:1080:flags=lanczos -c:v libx264 -preset medium \
  -crf 22 -pix_fmt yuv420p -profile:v high -movflags +faststart $OUT/preview/${NAME}_preview_1080.mp4
MID=$(printf "%05d" $((N/2)))
cp $D/f$MID.png $OUT/stills/${NAME}_f$MID.png
$FP -v error -show_entries stream=width,height,r_frame_rate,nb_frames:format=duration -of compact $OUT/$NAME.mp4
