#!/usr/bin/env python3
"""
solar_system.py — the planets circling the Sun, seen from above the north pole of the
solar system, as a fulldome loop.

* True heliocentric ecliptic longitudes from skyfield + JPL DE421, starting on the night
  of the Winter Ball (Dec 4 2026) and running 1 s = 20 days (60 s = ~3.3 years).
* Orbit radii are LOG-scaled (otherwise Mercury..Mars would sit inside a few pixels);
  planets are drawn on circles at their mean distance, at their true longitude.
* Planet sizes are NOT to scale.  Background stars are decorative (random), not a real
  star field.
* Motion is counter-clockwise as seen by the audience (= view from ecliptic north).
"""
import datetime as dt
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import domesky as ds  # noqa: E402

FPS = 30
DUR = 62.0
DAYS_PER_SEC = 20.0
PL = [  # name, key, a [AU], period [yr], display radius px@2048, BGR colour
    ("Mercury", "mercury", 0.387, 0.241, 7, (170, 180, 190)),
    ("Venus", "venus", 0.723, 0.615, 11, (170, 225, 245)),
    ("Earth", "earth", 1.000, 1.000, 12, (230, 160, 70)),
    ("Mars", "mars", 1.524, 1.881, 9, (70, 110, 230)),
    ("Jupiter", "jupiter barycenter", 5.203, 11.86, 26, (150, 195, 225)),
    ("Saturn", "saturn barycenter", 9.537, 29.45, 21, (140, 205, 235)),
    ("Uranus", "uranus barycenter", 19.19, 84.0, 15, (230, 225, 170)),
    ("Neptune", "neptune barycenter", 30.07, 164.8, 15, (230, 150, 90)),
]
G = {}


def rad_frac(a):
    lo, hi = np.log10(0.387), np.log10(30.07)
    return 0.16 + (np.log10(a) - lo) / (hi - lo) * 0.74


def setup(size=2048):
    from skyfield.api import Loader
    from skyfield.framelib import ecliptic_frame
    load = Loader(str(ds.SKY))
    ts = load.timescale()
    eph = load("de421.bsp")
    n = int(DUR * FPS)
    t0 = dt.datetime(2026, 12, 5, 0, 0, tzinfo=dt.timezone.utc)
    days = np.arange(n) / FPS * DAYS_PER_SEC
    T = ts.tt_jd(ts.from_datetime(t0).tt + days)
    lon = {}
    for name, key, *_ in PL:
        p = (eph[key] - eph["sun"]).at(T)
        lat_, lon_, dist = p.frame_latlon(ecliptic_frame)
        lon[name] = np.unwrap(lon_.radians)
    dome = ds.Dome(size, front_az=180.0)
    # rotate so Earth starts at the front (top of the master)
    rot = np.pi / 2 - lon["Earth"][0]
    rng = np.random.default_rng(7)
    S = size
    bg = np.zeros((S, S, 3), np.float32)
    bg[:] = np.array([0.035, 0.018, 0.012], np.float32)        # very dark blue (BGR)
    nst = 2600
    ang = rng.uniform(0, 2 * np.pi, nst)
    rr = np.sqrt(rng.uniform(0, 1, nst)) * dome.R
    mag = rng.exponential(1.0, nst)
    layer = np.zeros((S, S, 3), np.uint8)
    for a, r, m in zip(ang, rr, mag):
        v = int(np.clip(160 / (1 + m), 35, 200))
        cv2.circle(layer, (int((dome.c + r * np.cos(a)) * 16), int((dome.c + r * np.sin(a)) * 16)),
                   int(max(0.7, 1.6 - 0.4 * m) * 16 * S / 2048), (v, v, v), -1, cv2.LINE_AA, 4)
    bg += layer.astype(np.float32) / 255 * 0.8
    # sun glow
    yy, xx = np.mgrid[0:S, 0:S]
    d = np.hypot(xx - dome.c, yy - dome.c) / (S / 2048)
    glow = np.exp(-(d / 60) ** 2) * 1.0 + 0.25 * np.exp(-(d / 180) ** 2)
    sun = np.stack([0.55 * glow, 0.85 * glow, 1.0 * glow], -1).astype(np.float32)
    bg += sun
    # orbits
    olayer = np.zeros((S, S), np.uint8)
    for name, key, a, *_ in PL:
        cv2.circle(olayer, (int(dome.c * 16), int(dome.c * 16)), int(rad_frac(a) * dome.R * 16), 255,
                   max(1, int(2 * S / 2048)), cv2.LINE_AA, 4)
    oa = olayer.astype(np.float32)[..., None] / 255 * 0.45
    bg = bg * (1 - oa) + np.array([0.75, 0.6, 0.45], np.float32) * oa
    # captions (front = top of master)
    white, gold, blue = (245, 245, 250), (255, 214, 140), (170, 205, 255)

    def cap(lines, alt, hfov, sizes, colors, az_rel=0.0):
        return dome.billboard(ds.text_image(lines, sizes=sizes, colors=colors), alt, az_rel, hfov)
    C = [
        (cap(["Our Solar System", "seen from above"], 40, 56, [130, 100], [white, gold]), 1.0, 11.0),
        (cap(["1 second = 20 days"], 30, 40, [100], [blue]), 12.0, 21.0),
        (cap(["Distances squeezed (log scale)", "Planet sizes not to scale"], 30, 60, [92, 80],
             [white, (200, 200, 210)]), 22.5, 32.0),
        (cap(["Mercury: 88 days.", "Neptune: 165 years!"], 30, 50, [100, 100], [gold, gold]), 34.0, 44.0),
        (cap(["Real positions, starting", "tonight, Dec 4 2026"], 30, 54, [100, 100], [white, white]),
         46.0, 57.0),
    ]
    G.update(n=n, T=T, days=days, t0=t0, lon=lon, rot=rot, dome=dome, bg=bg, C=C, cache={})


def date_bb(text):
    c = G["cache"]
    if text not in c:
        im = ds.text_image([text], sizes=[80], colors=[(200, 215, 240)], bold=False)
        c[text] = G["dome"].billboard(im, 21.0, 0.0, 22.0)
    return c[text]


def render(k):
    dome = G["dome"]
    S = dome.S
    sc = S / 2048
    t = k / FPS
    canvas = G["bg"].copy()
    for name, key, a, per, rpx, col in PL:
        th = G["lon"][name][k] + G["rot"]
        r = rad_frac(a) * dome.R
        # counter-clockwise on the image as seen by the audience: x = c + r cos, y = c - r sin
        x, y = dome.c + r * np.cos(th), dome.c - r * np.sin(th)
        R = rpx * sc
        h = int(R * 4) + 6
        x0, y0 = int(x) - h, int(y) - h
        sub = canvas[y0:y0 + 2 * h, x0:x0 + 2 * h]
        lay = np.zeros_like(sub)
        cx, cy = (x - x0), (y - y0)
        c = np.array(col, np.float32) / 255
        if name == "Saturn":
            cv2.ellipse(lay, (int(cx * 16), int(cy * 16)), (int(R * 2.2 * 16), int(R * 0.8 * 16)),
                        np.degrees(-th) + 90, 0, 360, tuple(float(v) * 0.8 for v in c), int(3 * sc) + 1,
                        cv2.LINE_AA, 4)
        cv2.circle(lay, (int(cx * 16), int(cy * 16)), int(R * 16), tuple(float(v) for v in c), -1,
                   cv2.LINE_AA, 4)
        # day/night shading: lit side faces the Sun (centre)
        yy, xx = np.mgrid[0:2 * h, 0:2 * h]
        ux, uy = dome.c - x, dome.c - y
        nrm = np.hypot(ux, uy) + 1e-6
        shade = 0.35 + 0.65 * np.clip(((xx - cx) * ux + (yy - cy) * uy) / (nrm * R) + 0.6, 0, 1)
        lay *= shade[..., None].astype(np.float32)
        m = lay.max(-1, keepdims=True) > 0.01
        sub[:] = np.where(m, lay, sub) + cv2.GaussianBlur(lay, (0, 0), R * 0.6) * 0.25
        # label, outward from the planet, upright for viewers on that side
        off = R + 26 * sc
        lx, ly = x + (x - dome.c) / r * off, y + (y - dome.c) / r * off
        ds.paste_label(canvas, dome, name, lx, ly, size_px=int(34 * sc), color=(255, 225, 160) if name != "Earth"
                       else (140, 220, 255), bold=True, alpha=ds.smooth(t, 2.0, 4.0))
    # Earth marker
    th = G["lon"]["Earth"][k] + G["rot"]
    for b, a0, a1 in G["C"]:
        ds.composite(canvas, b, ds.smooth(t, a0, a0 + 1) * (1 - ds.smooth(t, a1 - 1, a1)))
    date = (G["t0"] + dt.timedelta(days=float(G["days"][k]))).strftime("%b %Y")
    ds.composite(canvas, date_bb(date), 0.9 * ds.smooth(t, 1, 3))
    canvas *= ds.fade_env(k, G["n"], FPS, 1.5, 2.0)
    return ds.finish(canvas, dome)


def main():
    setup()
    name = "03_solar_system"
    ds.render_movie(name, G["n"], render, fps=FPS, workers=16, stills=[int(6 * FPS), int(40 * FPS)])


if __name__ == "__main__":
    main()
