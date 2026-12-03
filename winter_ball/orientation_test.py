#!/usr/bin/env python3
"""
orientation_test.py — a 20 s test card to check, on the real dome, that the masters are
the right way round (not mirrored) and where "front" is.

Play it first.  Stand at the centre facing the word FRONT:
  * FRONT/LEFT/RIGHT/BACK should all read normally (not mirror-writing)
  * LEFT must be on your left.
If the words are mirror-written, every movie needs a horizontal flip
(ffmpeg -vf hflip); see outputs/winter_ball/README.md.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import domesky as ds  # noqa: E402

FPS = 30


def main(size=2048):
    dome = ds.Dome(size, front_az=180.0)
    S = size
    canvas0 = np.zeros((S, S, 3), np.float32)
    canvas0[:] = np.array([0.10, 0.06, 0.04], np.float32)
    # elevation rings every 10 deg, text zone 20-55 deg highlighted
    lay = np.zeros((S, S), np.uint8)
    for el in range(10, 90, 10):
        r = (90 - el) / 90 * dome.R
        cv2.circle(lay, (int(dome.c * 16), int(dome.c * 16)), int(r * 16), 120 if el not in (20, 55) else 255,
                   2, cv2.LINE_AA, 4)
    for az in range(0, 360, 30):
        x, y = dome.project(0, az)
        cv2.line(lay, (int(dome.c * 16), int(dome.c * 16)), (int(x * 16), int(y * 16)), 70, 1, cv2.LINE_AA, 4)
    canvas0 += (lay.astype(np.float32) / 255)[..., None] * np.array([0.6, 0.6, 0.5], np.float32)
    W, Y, B = (255, 255, 255), (255, 214, 120), (150, 200, 255)

    def bb(lines, alt, azr, hfov, sizes, colors):
        return dome.billboard(ds.text_image(lines, sizes=sizes, colors=colors), alt, azr, hfov)
    items = [
        bb(["FRONT"], 33, 0, 40, [160], [Y]),
        bb(["sky movies: front = SOUTH"], 22, 0, 46, [80], [W]),
        bb(["LEFT"], 33, -90, 30, [150], [B]),
        bb(["(east in the sky movies)"], 22, -90, 40, [70], [W]),
        bb(["RIGHT"], 33, 90, 30, [150], [B]),
        bb(["(west in the sky movies)"], 22, 90, 40, [70], [W]),
        bb(["BACK"], 33, 180, 30, [150], [W]),
        bb(["If these words read normally,", "the masters are the right way round"], 50, 0, 60, [80, 80],
           [W, W]),
    ]
    for it in items:
        ds.composite(canvas0, it, 1.0)
    # arrow at the zenith pointing to the front (top of the master)
    c = int(dome.c)
    cv2.arrowedLine(canvas0, (c, c + 120 * S // 2048), (c, c - 160 * S // 2048), (0.47, 0.84, 1.0),
                    10 * S // 2048, cv2.LINE_AA, 0, 0.3)
    for k_lab, (txt, alt) in enumerate((("20 deg", 20), ("55 deg", 55))):
        x, y = dome.project(alt + 2, 180 + 45)
        ds.paste_label(canvas0, dome, txt, x, y, size_px=26, color=(220, 220, 180))
    still = ds.finish(canvas0.copy(), dome)
    (ds.OUT / "stills").mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ds.OUT / "stills" / "00_orientation_test.png"), still)
    n = 20 * FPS
    enc = ds.Encoder(ds.OUT / "00_orientation_test.mp4", S, FPS,
                     preview=ds.OUT / "preview" / "00_orientation_test_preview_1080.mp4")
    for k in range(n):
        f = canvas0 * (0.75 + 0.25 * np.cos(2 * np.pi * k / (4 * FPS)))   # gentle pulse = 'it's playing'
        enc.write(ds.finish(f, dome))
    enc.close()
    print("wrote 00_orientation_test.mp4")


if __name__ == "__main__":
    main()
