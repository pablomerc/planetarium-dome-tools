#!/bin/bash
# rough cut 4b soundtrack (Dec 3, Emma: planet sounds "way too loud and piercing"):
# NASA sonifications ~11-12 dB quieter than rough 4, presence band (~2.2 kHz) cut 7 dB, low-passed at 3.2 kHz,
# 3.5-4 s fades, music ducked only to 0.85 (was 0.6). Same cue times as rough 4.
cd ~/projects/planetarium-dome-tools/outputs/winter_ball/show/audio && F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
EQ="highpass=f=150,equalizer=f=2200:t=o:w=1.5:g=-7,lowpass=f=3200,lowpass=f=3200"
$F -loglevel error -y -i ambient_full_rough4.wav \
 -i nasa_raw/jno-bshock-16-176-0700-0900-blk.mp3 -i nasa_raw/jno-bkom-16-240.wav -i nasa_raw/SKR-03-324.wav -filter_complex "\
[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,$EQ,afade=t=in:d=3.5,afade=t=out:st=12.9:d=3.5,volume=0.2,adelay=321000|321000[bs];\
[2:a]aresample=44100,pan=stereo|c0=c0|c1=c0,$EQ,afade=t=in:d=4,afade=t=out:st=20.7:d=4,volume=0.3,adelay=353000|353000[ja];\
[3:a]aresample=44100,pan=stereo|c0=c0|c1=c0,atrim=0:30,$EQ,afade=t=in:d=4,afade=t=out:st=26:d=4,volume=0.3,adelay=455000|455000[sa];\
[0:a]volume='if(between(t,319,380)+between(t,453,489),0.85,1)':eval=frame[m];\
[m][bs][ja][sa]amix=inputs=4:normalize=0:duration=first,alimiter=limit=0.89[out]" -map "[out]" -ar 44100 show_soundtrack_rough4b.wav
