#!/bin/bash
set -e
S=~/projects/planetarium-dome-tools/outputs/winter_ball/show; F=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
$F -loglevel error -y -i $S/audio/show_soundtrack_rough4.wav -b:a 192k $S/audio/show_soundtrack_rough4.m4a
for v in captioned clean; do $F -loglevel error -y -i $S/show_${v}_rough4.mp4 -i $S/audio/show_soundtrack_rough4.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest $S/show_${v}_rough4_audio.mp4; done
$F -loglevel error -y -i $S/show_captioned_rough4_audio.mp4 -vf scale=720:720 -c:v libx264 -crf 28 -preset veryfast -c:a aac -b:a 128k $S/preview/show_captioned_rough4_audio_720.mp4
$F -loglevel error -y -i $S/show_captioned_rough4.mp4 -vf "fps=1/30,scale=400:400,tile=6x4" -frames:v 1 $S/show_rough4_contact.jpg
echo FINISHED
