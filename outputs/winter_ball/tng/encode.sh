#!/bin/bash
# Encode the TNG cluster frames to the check MP4, a 720p preview, and an 8-frame contact sheet.
set -e
FF=~/miniforge3-fresh/envs/tts-local/bin/ffmpeg
FR=~/opt/tng_frames/cluster
OUT=$(dirname "$(readlink -f "$0")")
$FF -y -loglevel error -framerate 30 -i $FR/f%05d.png -c:v libx264 -crf 17 -pix_fmt yuv420p $OUT/tng_cluster.mp4
$FF -y -loglevel error -framerate 30 -i $FR/f%05d.png -vf scale=720:720:flags=area -c:v libx264 -crf 20 -pix_fmt yuv420p $OUT/tng_cluster_720.mp4
~/projects/planetarium-dome-tools/.venv/bin/python - "$FR" "$OUT/tng_cluster_contact.jpg" <<'PY'
import sys, cv2, numpy as np
fr, out = sys.argv[1], sys.argv[2]
idx = np.linspace(60, 1140, 8).astype(int)
tiles = []
for i in idx:
    im = cv2.resize(cv2.imread(f"{fr}/f{i:05d}.png"), (512, 512), interpolation=cv2.INTER_AREA)
    cv2.putText(im, f"t={i/30:.1f}s", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1, cv2.LINE_AA)
    tiles.append(im)
sheet = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])
cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
PY
ls -la $OUT/*.mp4 $OUT/*.jpg
