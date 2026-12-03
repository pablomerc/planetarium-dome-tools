#!/bin/bash
# usage: render.sh script.ssc userdir_suffix
cd /tmp
exec timeout ${TMO:-5400} xvfb-run -a -s "-screen 0 2100x2100x24 +extension GLX" $HOME/opt/stellarium/run.sh --user-dir $HOME/opt/stellarium/user_$2 --startup-script "$1" > $HOME/opt/stellarium/scratch/run_$2.log 2>&1
