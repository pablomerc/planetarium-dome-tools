"""Compose a 360-degree equirectangular Stellarium landscape from two skyline panoramas (Harvard Bridge view).
Cambridge/MIT to the north, Boston/Back Bay to the SSE, open river W (sunset) and E."""
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
SRC = "/home/echickle/opt/stellarium/landscape_src"
W = 16384; PPD = W / 360.0                       # pixels per degree
TOP, BOT = 30.0, -6.0                            # altitude range of the texture (deg)
H = int(round((TOP - BOT) * PPD))
def row(alt): return int(round((TOP - alt) * PPD))
canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
# water + distant low shore everywhere below the horizon (so gaps look like open river)
a = np.zeros((H, W, 4), np.uint8)
y0 = row(0.25)
for y in range(y0, H):
    t = (y - y0) / max(1, H - y0)
    a[y, :, :3] = (np.array([118, 110, 140]) * (1 - 0.35 * t)).astype(np.uint8)   # lavender dusk water
    a[y, :, 3] = 255
a[row(0.6):y0, :, :3] = (40, 38, 50); a[row(0.6):y0, :, 3] = 255                 # far shoreline strip
canvas = Image.fromarray(a, "RGBA")
def place(fn, shore_frac, target_deg_height_of_tallest, tallest_px_above_shore, az_center, width_deg):
    im = Image.open(f"{SRC}/{fn}")
    sy = PPD / (tallest_px_above_shore / target_deg_height_of_tallest)   # vertical: tallest building -> target deg
    sx = width_deg * PPD / im.size[0]                                    # horizontal: fixed azimuth span
    im = im.resize((int(im.size[0] * sx), int(im.size[1] * sy)), Image.LANCZOS)
    w, h = im.size
    shore = int(shore_frac * h)
    x0 = int((((az_center - 90) % 360) * PPD) - w / 2)   # Stellarium: texture x=0 is azimuth 90 (E), measured by marker test
    y_top = row(0.25) - shore
    for dx in (0, -W, W):                         # wrap around 0/360
        canvas.alpha_composite(im, (x0 + dx, y_top)) if -w < x0 + dx < W else None
    print(fn, "width deg %.0f, az %.0f..%.0f" % (w / PPD, az_center - w / PPD / 2, az_center + w / PPD / 2))
# heights exaggerated ~2x (widths ~1.5x stretched vertically) over true (Green Bldg ~9 deg, Pru ~9 deg from the bridge) so they read on the dome
place("cambridge_masked.png", 0.81, 18.0, 1770, 0.0, 134)
place("boston_masked.png", 0.85, 18.0, 2175, 150.0, 83)
out = "/home/echickle/opt/stellarium/landscape_src/harvard_bridge_360.png"
canvas.save(out); print(out, canvas.size, "alt", TOP, BOT)
