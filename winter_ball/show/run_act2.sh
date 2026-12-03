#!/bin/bash
# record + play back the three Act II parts; frames -> ~/opt/openspace/frames/act2{a,b,c}
set -e
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec
for p in a b c; do
  timeout 600 python3 -I perform.py act2$p $R/act2${p}_v2.osrectxt
  sleep 2
done
for p in a b c; do
  rm -rf ~/opt/openspace/frames/act2$p
  timeout 3600 python3 -I playback.py $R/act2${p}_v2.osrectxt ~/opt/openspace/frames/act2$p
done
echo ACT2DONE
