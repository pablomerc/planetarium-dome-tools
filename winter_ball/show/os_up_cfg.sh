#!/bin/bash
# (re)start OpenSpace, wait for the API, clean the scene. Kill only by exact name.
kill $(pgrep -x OpenSpace) 2>/dev/null; sleep 4
mkdir -p ~/opt/openspace/logs
nohup /home/echickle/opt/openspace/run.sh --config '${CONFIG}/'"${WBCFG:-winterball_fisheye.json}" --profile default --bypassLauncher true > ~/opt/openspace/logs/os_r4.log 2>&1 &
cd ~/projects/planetarium-dome-tools/outputs/winter_ball/universe
for i in $(seq 1 120); do
  python3 -I -c "
import sys; sys.path.insert(0,'.')
from osctl import OS; c=OS(); print(c.lua('return 1'))" >/dev/null 2>&1 && break; sleep 5; done
echo "api up after ~$((i*5)) s"; sleep 20
python3 -I scene_setup.py && echo setup-ok
