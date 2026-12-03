#!/bin/bash
# encode fps-test frame dirs -> outputs/winter_ball/show/fps_test/ (full-res + 720 phone + toned-down variant)
FF=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
O=~/projects/planetarium-dome-tools/outputs/winter_ball/show/fps_test; mkdir -p $O
TONE="eq=saturation=0.8,colorlevels=romax=0.85:gomax=0.85:bomax=0.85"
# enc <framedir> <fps> <name> [start_number] [nframes] [extra vf]
enc() {
  local d=$1 r=$2 n=$3 s=${4:-0} k=${5:-100000} vf=${6:-null} lvl=5.2
  $FF -v error -y -framerate $r -start_number $s -i $d/f%05d.png -frames:v $k -vf "$vf" -c:v libx264 -preset medium -crf 17 \
      -profile:v high -level $lvl -pix_fmt yuv420p -g $r -movflags +faststart $O/$n.mp4
  $FF -v error -y -i $O/$n.mp4 -vf scale=720:720:flags=lanczos -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart $O/${n}_720.mp4
}
"$@"
