#!/usr/bin/env python3
"""
verify.py — independent checks of the sky movies.

1. Geometry/handedness of the projection (front=S at top; E must be image RIGHT in the
   file, i.e. on the viewer's LEFT when facing south; rotating the master 180 deg gives a
   standard N-up / E-left star chart).
2. Positions: for each saved still, recompute planets and bright stars with a fully
   independent skyfield call (observe -> apparent -> altaz('standard')) at that frame's
   time, and compare with (a) the renderer's fast path and (b) the brightest pixel near the
   predicted position in the rendered PNG.
"""
import datetime as dt
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import domesky as ds  # noqa: E402


def geometry():
    d = ds.Dome(2048, front_az=180.0)
    out = []
    for name, az in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
        x, y = d.project(0.0, az)
        out.append(f"{name}: x={x:7.1f} y={y:7.1f}")
    xe, _ = d.project(0, 90)
    xw, _ = d.project(0, 270)
    _, ys = d.project(0, 180)
    _, yn = d.project(0, 0)
    assert ys < d.c < yn, "south must be at top"
    assert xe > d.c > xw, "east must be at image right when front = south (viewer's left)"
    # rotate 180: E goes to image left with N at top -> standard star chart
    # round-trip pixel_dirs vs project
    D = d.pixel_dirs()
    alt = np.degrees(np.arcsin(D[..., 2])); az = np.degrees(np.arctan2(D[..., 0], D[..., 1]))
    jj, ii = 1500, 400
    x, y = d.project(alt[ii, jj], az[ii, jj])
    assert abs(x - jj) < 1e-2 and abs(y - ii) < 1e-2, (x, y)
    return out


def positions(name, front_az=180.0):
    from skyfield.api import Loader, Star, wgs84
    load = Loader(str(ds.SKY)); ts = load.timescale(); eph = load("de421.bsp")
    topos = eph["earth"] + wgs84.latlon(ds.LAT, ds.LON)
    times = json.load(open(ds.OUT / f"{name}_frametimes.json"))["times_local"]
    dome = ds.Dome(2048, front_az=front_az)
    import pandas as pd
    hyg = pd.read_csv(ds.SKY / "hygdata_v41.csv", usecols=["proper", "ra", "dec", "pmra", "pmdec", "mag"],
                      low_memory=False)
    bright = hyg[hyg.proper.isin(["Sirius", "Betelgeuse", "Rigel", "Capella", "Aldebaran", "Castor",
                                  "Pollux", "Polaris", "Vega", "Deneb"])]
    sf = ds.StarField(ts, eph, ts.from_datetime(dt.datetime.fromisoformat(times[len(times) // 2])))
    rows = []
    for png in sorted((ds.OUT / "stills").glob(f"{name}_f*.png")):
        k = int(png.stem.split("_f")[-1])
        tl = dt.datetime.fromisoformat(times[k]); t = ts.from_datetime(tl)
        im = cv2.imread(str(png)).astype(np.float32).sum(-1)
        lst = (t.gast * 15 + ds.LON) % 360
        bodies = [(p, eph[k2]) for p, k2 in (("Saturn", "saturn barycenter"), ("Jupiter", "jupiter barycenter"),
                                             ("Mars", "mars"), ("Moon", "moon"), ("Venus", "venus"))]
        for _, r in bright.iterrows():
            bodies.append((r.proper, Star(ra_hours=r.ra, dec_degrees=r.dec, ra_mas_per_year=r.pmra,
                                          dec_mas_per_year=r.pmdec)))
        for nm, b in bodies:
            alt, az, _ = topos.at(t).observe(b).apparent().altaz("standard")
            a, z = alt.degrees, az.degrees
            if a < 2:
                rows.append((png.name, tl.strftime("%H:%M"), nm, a, z, None, None, "below horizon"))
                continue
            fast = ""
            if nm in sf.df.proper.values:
                i = int(np.flatnonzero(sf.df.proper.values == nm)[0])
                v = ds.refract(ds.eq_to_enu(sf.ra[i], sf.dec[i], lst))
                fa = np.degrees(np.arcsin(v[2])); fz = np.degrees(np.arctan2(v[0], v[1])) % 360
                sep = np.degrees(np.arccos(np.clip(np.sin(np.radians(a)) * np.sin(np.radians(fa)) +
                                                   np.cos(np.radians(a)) * np.cos(np.radians(fa)) *
                                                   np.cos(np.radians(z - fz)), -1, 1))) * 60
                fast = f"{sep:.2f}'"
            x, y = dome.project(a, z)
            xi, yi = int(round(x)), int(round(y))
            w = im[yi - 7:yi + 8, xi - 7:xi + 8]
            m = w >= 0.6 * w.max()                       # centroid of the bright core
            gy, gx = np.mgrid[-7:8, -7:8]
            off = np.hypot(((gx + xi - x) * m * w).sum() / (m * w).sum(),
                           ((gy + yi - y) * m * w).sum() / (m * w).sum())
            rows.append((png.name, tl.strftime("%H:%M"), nm, a, z, fast, off, f"peak {w.max():.0f}/765"))
    return rows


if __name__ == "__main__":
    print("\n".join(geometry()))
    for nm in sys.argv[1:] or ["01_tonights_sky_cambridge", "02_under_the_geminids"]:
        print(f"\n== {nm}")
        print(f"{'still':40s} {'time':5s} {'body':10s} {'alt':>6s} {'az':>6s}  fast-vs-skyfield  pix-off  note")
        for r in positions(nm):
            fast = r[5] if r[5] else "-"
            off = f"{r[6]:.1f}px" if r[6] is not None else "-"
            print(f"{r[0]:40s} {r[1]:5s} {r[2]:10s} {r[3]:6.1f} {r[4]:6.1f}  {fast:>16s}  {off:>7s}  {r[7]}")
