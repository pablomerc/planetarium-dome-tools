#!/bin/bash
# Re-render the three long Stellarium loops with v2 star settings (more stars), then encode as *_v2.
S=$HOME/projects/planetarium-dome-tools/winter_ball/stellarium
F=$HOME/opt/stellarium/scratch/frames
declare -A NAME=([a]=A_sunset_to_night_cambridge_long_v2 [b]=B_jupiter_from_io_long_v2 [c]=C_constellation_art_winter_long_v2)
for k in ${KEYS:-a b c}; do
  ( rm -rf $F/${k}_long; mkdir -p $F/${k}_long
    TMO=14400 $S/render.sh $HOME/opt/stellarium/scripts/${k}_long.ssc ${k}
    n=$(ls $F/${k}_long/f*.png 2>/dev/null | wc -l)
    echo "$k rendered $n frames $(date +%H:%M)"
    [ "$n" -ge 7200 ] && $S/encode.sh $F/${k}_long ${NAME[$k]} && echo "$k encoded $(date +%H:%M)" ) &
done
wait; echo ALLDONE
