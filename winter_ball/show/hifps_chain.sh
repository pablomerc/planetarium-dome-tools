#!/bin/bash
# fps test (Dec 3): native 60 fps (2048), 60 fps (2160, 4k cubemap), 120 fps (2048) of the spinning-Jupiter approach (act2b4 66-84 s)
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec/act2b4_rough4_play.osrectxt
F=~/opt/openspace/frames
T0=${T0:-66}; T1=${T1:-84}
run() {   # resumes after OpenSpace crashes (up to 6 restarts); delete $F/$3 by hand to start over
  for a in 1 2 3 4 5 6; do
    WBCFG=$1 ~/opt/openspace/os_up_cfg.sh
    timeout 7200 python3 -I hifps.py $R $T0 $T1 $2 $F/$3 && break
  done; echo "$3 $(ls $F/$3 | wc -l) frames"; }
run winterball_fisheye.json 60 jup60_2048
run winterball_fisheye2160.json 60 jup60_2160
run winterball_fisheye.json 120 jup120_2048
kill $(pgrep -x OpenSpace) || true
echo CHAINDONE
