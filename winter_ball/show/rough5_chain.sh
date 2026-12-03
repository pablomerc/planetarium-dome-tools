#!/bin/bash
# rough cut 5 (Dec 3): native 60 fps of all OpenSpace parts of rough cut 4, via smooth60.py + playback60.py.
# frames -> ~/opt/openspace/frames60/<part>; retries a part (fresh OpenSpace) if the frame count is short.
cd ~/projects/planetarium-dome-tools/winter_ball/show
R=~/projects/planetarium-dome-tools/outputs/winter_ball/show/rec; F=~/opt/openspace/frames60
for pr in ${R5PARTS:-act2a:act2a_v2 act2b4:act2b4_rough4 act2c4:act2c4_rough4 act3a:act3a_v2 act3b:act3b_v4}; do
  p=${pr%%:*}; r=${pr##*:}; want=$(( $(ls ~/opt/openspace/frames/$p | wc -l) * 2 - 4 ))
  for a in 1 2 3 4; do
    rm -rf $F/$p; ~/opt/openspace/os_up.sh > /dev/null 2>&1
    timeout 5400 python3 -I playback60.py $R/${r}_play60.osrectxt $F/$p 60 | tail -1
    n=$(ls $F/$p 2>/dev/null | wc -l); echo "$p try $a: $n frames (want >= $want) $(date +%H:%M)"
    [ $n -ge $want ] && break
  done
done
kill $(pgrep -x OpenSpace) 2>/dev/null
echo CHAINDONE
