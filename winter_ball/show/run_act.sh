#!/bin/bash
# record + play back the three Act II parts; frames -> ~/opt/openspace/frames/act2{a,b,c}
set -e
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec
for p in ${PARTS:-a b c}; do
  timeout 600 python3 -I perform.py act${ACT:-2}$p $R/act${ACT:-2}${p}_${VER:-v2}.osrectxt
  sleep 2
done
for p in ${PARTS:-a b c}; do
  F=~/opt/openspace/frames/act${ACT:-2}$p; [ -d $F ] && rm -rf ${F}_prev && mv $F ${F}_prev
  timeout 3600 python3 -I playback.py $R/act${ACT:-2}${p}_${VER:-v2}.osrectxt ~/opt/openspace/frames/act${ACT:-2}$p
done
echo ACTDONE
