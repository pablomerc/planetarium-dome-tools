#!/bin/bash
# rough cut 4: record + play back act2b4 and act2c4 (new frame dirs; rough 3 frames untouched)
set -e
cd ~/projects/planetarium-dome-tools/winter_ball/show
for p in ${R4PARTS:-b4 c4}; do
  ~/opt/openspace/os_up.sh
  VER=rough4 ACT=2 PARTS=$p ./run_act.sh
  echo "act2$p $(ls ~/opt/openspace/frames/act2$p | wc -l) frames"
done
kill $(pgrep -x OpenSpace) || true
echo CHAINDONE
