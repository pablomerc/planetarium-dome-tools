#!/usr/bin/env python3
"""
star_trails.py — "The Turning Earth": star trails around Polaris over the long December
night in Cambridge, MA (Dec 4 2026, 6:00 pm -> Dec 5, 6:00 am EST, astronomical dark is
5:52 pm - 5:17 am), as a fulldome loop.

The FRONT of the dome (top of the master) faces NORTH for this movie, so Polaris
(altitude ~42 deg) sits in front of the audience.  Stars to mag 4.8, real positions
(HYG v4.1 + skyfield).  Trails are accumulated sequentially (each frame redraws all trails so far; parallel).
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import domesky as ds  # noqa: E402

FPS = 30
TZ = ZoneInfo("America/New_York")
T_INTRO, T_TRAIL, T_HOLD = 6.0, 40.0, 14.0          # seconds
MAGLIM = 4.8


def main(size=2048):
    from skyfield.api import Loader
    load = Loader(str(ds.SKY))
    ts = load.timescale()
    eph = load("de421.bsp")
    t0 = dt.datetime(2026, 12, 4, 18, 0, tzinfo=TZ)
    hours = 12.0
    dome = ds.Dome(size, front_az=0.0)
    dome.pixel_dirs()
    sf = ds.StarField(ts, eph, ts.from_datetime(t0 + dt.timedelta(hours=6)))
    sel = sf.mag <= MAGLIM
    ra, dec, mag, col = sf.ra[sel], sf.dec[sel], sf.mag[sel], sf.col[sel]
    n_in, n_tr, n_ho = int(T_INTRO * FPS), int(T_TRAIL * FPS), int(T_HOLD * FPS)
    n = n_in + n_tr + n_ho
    # sky time per frame
    u = np.concatenate([np.zeros(n_in), np.linspace(0, 1, n_tr), np.ones(n_ho)])
    times = [t0 + dt.timedelta(hours=hours * float(x)) for x in u]
    T = ts.from_datetimes(times)
    lst = (T.gast * 15 + ds.LON) % 360
    bg = ds.sky_background(dome)
    S = size
    sc = S / 2048
    white, gold, blue = (245, 245, 250), (255, 214, 140), (170, 205, 255)

    def cap(lines, alt, hfov, sizes, colors):
        return dome.billboard(ds.text_image(lines, sizes=sizes, colors=colors), alt, 0.0, hfov)
    C = [
        (cap(["The Turning Earth"], 28, 50, [120], [white]), 0.8, 7.5),
        (cap(["One long December night, sped up"], 28, 52, [90], [gold]), 8.5, 18.0),
        (cap(["Earth spins once a day..."], 28, 46, [100], [white]), 20.0, 30.0),
        (cap(["...so the sky wheels around", "Polaris, the North Star"], 28, 52, [100, 100], [blue, blue]),
         31.0, 42.0),
        (cap(["12 hours, 6 pm to 6 am"], 28, 44, [100], [gold]), 46.0, 56.0),
    ]
    clock_cache = {}

    def clock(text):
        if text not in clock_cache:
            im = ds.text_image([text], sizes=[80], colors=[(200, 215, 240)], bold=False)
            clock_cache[text] = dome.billboard(im, 20.0, 0.0, 22.0)   # just under the captions
        return clock_cache[text]

    inten = np.clip(0.30 + 0.70 * (MAGLIM - mag) / 4.0, 0.25, 1.0)
    thick = np.clip(1 + (3.0 - mag) * 0.9, 1, 4).astype(int)
    # positions at every frame (for trails), and colour/thickness bins
    XY = np.zeros((n, len(ra), 2), np.float32)
    ALT = np.zeros((n, len(ra)), np.float32)
    for k in range(n):
        x, y, alt = dome.project_enu(ds.refract(ds.eq_to_enu(ra, dec, lst[k])))
        XY[k, :, 0], XY[k, :, 1], ALT[k] = x, y, alt
    cq = np.clip(col * inten[:, None] * 0.65 * 255, 0, 255)
    cq = (np.round(cq / 24) * 24).clip(0, 255).astype(int)          # quantise colours -> bins
    keys = [tuple(c) + (int(t),) for c, t in zip(cq, thick)]
    bins = {}
    for i, kk in enumerate(keys):
        bins.setdefault(kk, []).append(i)
    pol = int(np.flatnonzero(sf.df.proper.values == "Polaris")[0])
    G.update(dome=dome, S=S, sc=sc, bg=bg, XY=XY, ALT=ALT, bins=bins, mag=mag, col=col, C=C, clock=clock,
             times=times, n=n, n_in=n_in, n_tr=n_tr, pol=pol)
    name = "04_star_trails_polaris"
    stills = [int(4 * FPS), n_in + n_tr - 1, n - int(4 * FPS)]
    ds.render_movie(name, n, render, fps=FPS, size=S, workers=20, stills=stills)


G = {}


def render(k):
    g = G
    dome, S, sc = g["dome"], g["S"], g["sc"]
    t = k / FPS
    n_in, n_tr = g["n_in"], g["n_tr"]
    canvas = g["bg"].copy()
    j1 = min(k, n_in + n_tr - 1)                      # last trail step included
    if j1 > n_in:
        trail = np.zeros((S, S, 3), np.uint8)
        seg = g["XY"][n_in:j1 + 1]
        up = g["ALT"][n_in:j1 + 1] > 0.5
        for (b, gg, r, th), idx in g["bins"].items():
            lay = np.zeros((S, S, 3), np.uint8)
            pts = []
            for i in idx:
                ok = up[:, i]
                if ok.sum() < 2:
                    continue
                q = np.flatnonzero(ok)
                for run in np.split(q, np.flatnonzero(np.diff(q) > 1) + 1):
                    if len(run) >= 2:
                        pts.append((seg[run, i] * 16).astype(np.int32))
            if pts:
                cv2.polylines(lay, pts, False, (int(b), int(gg), int(r)), max(1, int(th * sc)), cv2.LINE_AA, 4)
                np.maximum(trail, lay, out=trail)
        canvas += trail.astype(np.float32) / 255
    x, y = g["XY"][k, :, 0], g["XY"][k, :, 1]
    alt = g["ALT"][k]
    ds.draw_stars(canvas, dome, x, y, alt, g["mag"], g["col"])
    pol = g["pol"]
    la = ds.smooth(t, 2, 4) * (1 - ds.smooth(t, n_in / FPS + 4, n_in / FPS + 6)) + \
        ds.smooth(t, (n_in + n_tr) / FPS + 2, (n_in + n_tr) / FPS + 4)
    if la > 0.01:
        ds.paste_label(canvas, dome, "Polaris", float(x[pol]), float(y[pol]) - 34 * sc,
                       size_px=int(30 * sc), color=(255, 225, 160), bold=True, alpha=min(la, 1.0))
    ds.horizon_ring(canvas, dome)
    ds.cardinal_labels(canvas, dome, alpha=ds.smooth(t, 1, 3))
    for b, a0, a1 in g["C"]:
        ds.composite(canvas, b, ds.smooth(t, a0, a0 + 1) * (1 - ds.smooth(t, a1 - 1, a1)))
    tm = g["times"][k]
    ds.composite(canvas, g["clock"](tm.strftime("%-I:%M ") + tm.strftime("%p").lower()),
                 0.85 * ds.smooth(t, 1, 3))
    canvas *= ds.fade_env(k, g["n"], FPS, 1.5, 2.0)
    return ds.finish(canvas, dome)


if __name__ == "__main__":
    main()
