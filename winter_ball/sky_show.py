#!/usr/bin/env python3
"""
sky_show.py — the real sky over Cambridge, MA as a fulldome loop.

  tonight   "Tonight's Sky over Cambridge": Fri Dec 4 2026, 7 pm -> midnight EST, sped up.
  geminids  "Under the Geminids": peak night Dec 13-14 2026, 11:00 pm -> 12:15 am EST at
            60x (1 s on the dome = 1 min of sky), with Geminid meteors at dark-sky rates.

Stars: HYG v4.1 (Hipparcos-based), apparent place of date via skyfield.
Planets/Moon/Sun: skyfield + JPL DE421, apparent alt/az with standard refraction, every frame.
Constellation lines: Stellarium 'modern' sky culture (CC BY-SA 4.0).

Usage:  python sky_show.py tonight|geminids [--still-only] [--size 2048]
"""
import argparse
import datetime as dt
import json
import sys
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import domesky as ds  # noqa: E402

TZ = ZoneInfo("America/New_York")
FPS = 30

PLANETS = [  # name, ephem key, BGR colour, true-size-ignored display radius scale
    ("Mercury", "mercury", (190, 200, 210)),
    ("Venus", "venus", (215, 245, 255)),
    ("Mars", "mars", (90, 140, 255)),
    ("Jupiter", "jupiter barycenter", (200, 235, 255)),
    ("Saturn", "saturn barycenter", (150, 215, 245)),
]
CON_LABELS = {"Ori": "ORION", "Tau": "TAURUS", "Gem": "GEMINI", "Cas": "CASSIOPEIA",
              "UMa": "URSA MAJOR", "Per": "PERSEUS"}
STAR_LABELS = ["Betelgeuse", "Rigel", "Aldebaran", "Capella", "Sirius", "Castor", "Pollux",
               "Polaris", "Vega", "Procyon", "Deneb"]
PLEIADES = (56.75, 24.12)   # M45 J2000 (deg); precession over 26 yr ~0.4 deg, applied below

G = {}   # globals shared with forked workers


def setup(kind, size):
    from skyfield.api import Loader, Star, wgs84
    from skyfield import almanac
    load = Loader(str(ds.SKY))
    ts = load.timescale()
    eph = load("de421.bsp")
    if kind == "tonight":
        t0 = dt.datetime(2026, 12, 4, 19, 0, tzinfo=TZ)
        t1 = dt.datetime(2026, 12, 5, 0, 0, tzinfo=TZ)
        dur = 75.0
    else:
        t0 = dt.datetime(2026, 12, 13, 23, 0, tzinfo=TZ)
        dur = 75.0
        t1 = t0 + dt.timedelta(minutes=dur)          # 60x: 1 s = 1 min
    n = int(dur * FPS)
    # sky time per frame; 'tonight' eases in/out so the start/end frames linger
    u = np.arange(n) / (n - 1)
    if kind == "tonight":
        lead, tail = 2.0 / dur, 3.0 / dur               # hold 2 s at 7 pm, 3 s at midnight
        u = np.clip((u - lead) / (1 - lead - tail), 0, 1)
        u = u * u * (3 - 2 * u) * 0.25 + u * 0.75         # gentle ease
    secs = u * (t1 - t0).total_seconds()
    times = [t0 + dt.timedelta(seconds=float(s)) for s in secs]
    T = ts.from_datetimes(times)
    tmid = T[n // 2]
    loc = wgs84.latlon(ds.LAT, ds.LON)
    topos = eph["earth"] + loc
    lst = (T.gast * 15 + ds.LON) % 360                    # local apparent sidereal time (deg)

    sf = ds.StarField(ts, eph, tmid)
    dome = ds.Dome(size, front_az=180.0)
    dome.pixel_dirs()

    # planets / moon / sun, every frame (vectorised over time)
    pl = []
    for name, key, col in PLANETS:
        app = topos.at(T).observe(eph[key]).apparent()
        alt, az, _ = app.altaz("standard")
        try:
            from skyfield.magnitudelib import planetary_magnitude
            mag = planetary_magnitude(eph["earth"].at(T).observe(eph[key]).apparent())
        except Exception:
            mag = np.full(n, 0.0)
        pl.append(dict(name=name, alt=alt.degrees, az=az.degrees, col=col, mag=np.asarray(mag)))
    malt, maz, _ = topos.at(T).observe(eph["moon"]).apparent().altaz("standard")
    salt, saz, _ = topos.at(T).observe(eph["sun"]).apparent().altaz("standard")
    illum = almanac.fraction_illuminated(eph, "moon", T)

    # labelled stars (proper names in HYG)
    lab_idx = [int(np.flatnonzero(sf.df.proper.values == nm)[0]) for nm in STAR_LABELS
               if (sf.df.proper.values == nm).any()]
    con_cent = {ab: sf.centroid(ab) for ab in CON_LABELS}
    # Pleiades: precess J2000 -> date with skyfield for accuracy
    ple = Star(ra_hours=PLEIADES[0] / 15, dec_degrees=PLEIADES[1])
    pra, pdec, _ = topos.at(tmid).observe(ple).apparent().radec(epoch="date")

    # moon rise time for the caption
    f = almanac.risings_and_settings(eph, eph["moon"], loc)
    tt, yy = almanac.find_discrete(ts.from_datetime(t0), ts.from_datetime(t0 + dt.timedelta(hours=14)), f)
    moonrise = [x.astimezone(TZ) for x, y in zip(tt, yy) if y == 1]
    fill = float(almanac.fraction_illuminated(eph, "moon", ts.from_datetime(t0)))

    G.update(kind=kind, n=n, dur=dur, times=times, lst=np.asarray(lst), sf=sf, dome=dome, pl=pl,
             moon=(malt.degrees, maz.degrees, illum, salt.degrees, saz.degrees),
             lab_idx=lab_idx, con_cent=con_cent, ple=(pra._degrees, pdec.degrees),
             moonrise=moonrise, fill=fill, bg=ds.sky_background(dome))
    make_captions(kind, dome, size)
    if kind == "geminids":
        make_meteors(n, size)
    return G


# ----------------------------------------------------------------------------- captions
def cap(lines, alt=32.0, hfov=60.0, sizes=None, colors=None, az_rel=0.0):
    im = ds.text_image(lines, sizes=sizes or [110] * len(lines), colors=colors)
    return G["dome"].billboard(im, alt, az_rel, hfov)


def make_captions(kind, dome, size):
    gold, white, blue = (255, 214, 140), (245, 245, 250), (170, 205, 255)
    C = {}
    if kind == "tonight":
        C["title"] = (cap(["Tonight's Sky", "over Cambridge"], alt=39, hfov=62, sizes=[130, 130],
                          colors=[white, white]), 1.0, 10.0)
        C["date"] = (cap(["Friday, December 4, 2026"], alt=26, hfov=46, sizes=[90], colors=[gold]), 2.0, 10.0)
        C["saturn"] = (cap(["Saturn, high in the south"], alt=30, hfov=58, sizes=[100], colors=[gold],
                           az_rel=0), 13.0, 22.0)
        C["orion"] = (cap(["Orion rises in the east"], alt=30, hfov=52, sizes=[100], colors=[blue]),
                      25.0, 34.0)
        C["jup"] = (cap(["Jupiter rises at 9:53 pm,", "Mars at 10:23 pm, in the east"], alt=30, hfov=50, sizes=[100, 100],
                        colors=[gold, gold]), 40.0, 50.0)
        mr = G["moonrise"][0].strftime("%-I:%M am") if G["moonrise"] else "?"
        C["moon"] = (cap([f"The Moon rises at {mr}", f"a thin crescent, {G['fill'] * 100:.0f}% lit"],
                         alt=30, hfov=58, sizes=[100, 80], colors=[white, gold]), 56.0, 67.0)
    else:
        C["title"] = (cap(["Under the Geminids"], alt=37, hfov=66, sizes=[140], colors=[white]), 1.0, 11.0)
        C["date"] = (cap(["Peak night: December 13-14, 2026"], alt=27, hfov=52, sizes=[90],
                         colors=[gold]), 2.0, 11.0)
        C["rad"] = (cap(["Meteors fly out of Gemini,", "near the star Castor"], alt=31, hfov=56,
                        sizes=[100, 100], colors=[blue, blue]), 16.0, 27.0)
        C["phaethon"] = (cap(["Dust from asteroid 3200 Phaethon", "hits our air at 35 km/s"], alt=31,
                             hfov=64, sizes=[100, 100], colors=[white, gold]), 32.0, 44.0)
        C["rate"] = (cap(["Dark sky: up to ~120 meteors per hour", "Moonless this year!"], alt=31, hfov=66,
                         sizes=[92, 92], colors=[white, gold]), 49.0, 60.0)
        C["speed"] = (cap(["Shown sped up: 1 second = 1 minute"], alt=27, hfov=50, sizes=[80],
                          colors=[(200, 200, 210)]), 62.0, 72.0)
    G["captions"] = C
    # clock digits (small, near the front, low)
    G["clock_cache"] = {}


def clock_bb(text):
    cc = G["clock_cache"]
    if text not in cc:
        im = ds.text_image([text], sizes=[80], colors=[(200, 215, 240)], bold=False)
        cc[text] = G["dome"].billboard(im, 20.5, 0.0, 24.0)
    return cc[text]


# ----------------------------------------------------------------------------- meteors
GEM_RA, GEM_DEC = 112.0, 32.5      # IMO Geminid radiant at peak (deg)
ZHR = 150.0
POP_R = 2.6


def make_meteors(n, size):
    rng = np.random.default_rng(1214)
    dur = G["dur"]
    lst = G["lst"]
    # radiant altitude per frame -> hourly rate; sample a Poisson process in sky-time
    rad = ds.eq_to_enu(GEM_RA, GEM_DEC, lst)
    ralt = np.degrees(np.arcsin(rad[:, 2]))
    rate_per_min = ZHR * np.clip(np.sin(np.radians(ralt)), 0, 1) / 60.0     # lm = 6.5 assumed
    met = []
    for k in range(n):
        t = k / FPS
        ramp = ds.smooth(t, 5.0, 12.0) * (1 - ds.smooth(t, dur - 4, dur - 1.5))
        lam = rate_per_min[k] / FPS * ramp                   # 1 s video = 1 sky minute
        for _ in range(rng.poisson(lam)):
            # magnitude from population index r: N(<m) ~ r^m, between -3 and 6.5
            u = rng.random()
            m = -3.0 + np.log(1 + u * (POP_R ** 9.5 - 1)) / np.log(POP_R)
            D0 = np.degrees(np.arccos(rng.uniform(np.cos(np.radians(85)), np.cos(np.radians(8)))))
            pa = rng.uniform(0, 360)
            L = rng.uniform(10, 25) * (0.5 + np.sin(np.radians(D0)))
            met.append(dict(k0=k, dur=rng.uniform(0.35, 0.8), D0=D0, pa=pa, L=L, m=m))
    G["meteors"] = met
    print(f"  meteors: {len(met)} drawn (all mags to 6.5; {sum(x['m'] < 3 for x in met)} brighter than mag 3) over {dur:.0f} s", flush=True)


def meteor_path(m, lst):
    """ENU points along the great circle from the radiant, from D0 to D0+L (deg)."""
    ra0, dec0 = np.radians(GEM_RA), np.radians(GEM_DEC)
    r = np.array([np.cos(dec0) * np.cos(ra0), np.cos(dec0) * np.sin(ra0), np.sin(dec0)])
    e = np.cross([0, 0, 1.0], r); e /= np.linalg.norm(e)
    nn = np.cross(r, e)
    pa = np.radians(m["pa"])
    tdir = np.cos(pa) * nn + np.sin(pa) * e
    D = np.radians(np.linspace(m["D0"], m["D0"] + m["L"], 24))
    v = np.cos(D)[:, None] * r + np.sin(D)[:, None] * tdir
    ra = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
    dec = np.degrees(np.arcsin(v[:, 2]))
    return ds.eq_to_enu(ra, dec, lst)


def draw_meteors(canvas, k):
    import cv2
    dome = G["dome"]
    S = dome.S
    layer = np.zeros((S, S), np.uint8)
    any_ = False
    for m in G["meteors"]:
        nf = int(m["dur"] * FPS)
        j = k - m["k0"]
        if j < 0 or j > nf + 6:
            continue
        v = meteor_path(m, G["lst"][m["k0"]])
        x, y, alt = dome.project_enu(v)
        head = min(j / nf, 1.0) * (len(x) - 1)
        tail_len = 0.7 * (len(x) - 1)
        fade = 1.0 if j <= nf else max(0, 1 - (j - nf) / 6)
        lum = np.clip(0.38 + 0.15 * (6.5 - m["m"]), 0.38, 1.0) * fade
        h = int(head)
        lo = max(0, int(head - tail_len))
        for s in range(lo, h):
            if alt[s] < 1 or alt[s + 1] < 1:
                continue
            w = (s - (head - tail_len)) / tail_len         # 0 at tail end .. 1 at head
            val = int(255 * lum * np.clip(w, 0, 1) ** 1.5)
            th = max(1, int((1.5 + 4 * np.clip(w, 0, 1) * lum) * S / 2048))
            cv2.line(layer, (int(x[s] * 16), int(y[s] * 16)), (int(x[s + 1] * 16), int(y[s + 1] * 16)),
                     val, th, cv2.LINE_AA, 4)
            any_ = True
    if not any_:
        return
    f = layer.astype(np.float32) / 255
    g = cv2.GaussianBlur(f, (0, 0), 3 * S / 2048)
    col = np.array([0.92, 1.0, 1.0], np.float32)       # BGR: white with a faint warm tint
    canvas += (1.2 * f + 2.0 * g)[..., None] * col


# ----------------------------------------------------------------------------- moon
def draw_moon(canvas, k):
    import cv2
    malt, maz, illum, salt, saz = G["moon"]
    if malt[k] < -0.3:
        return
    dome = G["dome"]
    x, y = dome.project(malt[k], maz[k])
    sx, sy = dome.project(max(salt[k], -89), saz[k])     # direction toward the Sun on the image
    rpx = 0.26 * 3 / 90 * dome.R                       # drawn 3x true size for visibility
    S = int(rpx * 2 + 6)
    yy, xx = np.mgrid[0:S, 0:S] - S / 2
    rr = np.hypot(xx, yy) / rpx
    disc = rr <= 1
    ang = np.arctan2(sy - y, sx - x)
    # rotate so the sun is along +u
    u = (xx * np.cos(ang) + yy * np.sin(ang)) / rpx
    w = np.sqrt(np.clip(1 - ((-xx * np.sin(ang) + yy * np.cos(ang)) / rpx) ** 2, 0, 1))
    kf = float(illum[k])
    lit = disc & (u >= w * (1 - 2 * kf))               # terminator ellipse
    img = np.zeros((S, S), np.float32)
    img[lit] = 1.0
    img[disc & ~lit] = 0.06                            # earthshine
    img = cv2.GaussianBlur(img, (0, 0), 0.8)
    x0, y0 = int(x - S / 2), int(y - S / 2)
    sub = canvas[y0:y0 + S, x0:x0 + S]
    if sub.shape[:2] == (S, S):
        sub += img[..., None] * np.array([0.85, 0.93, 1.0], np.float32)


# ----------------------------------------------------------------------------- frame
def render(k):
    import cv2
    g = G
    dome, sf = g["dome"], g["sf"]
    t = k / FPS
    if g.get("meteors_only"):
        canvas = np.zeros_like(g["bg"])
        draw_meteors(canvas, k)
        return ds.finish(canvas, dome)
    canvas = g["bg"].copy()
    lst = g["lst"][k]

    # constellation lines
    la = 0.55 * ds.smooth(t, 3.0, 7.0)
    groups = {True: [], False: []}
    for ab, segs in sf.seg_pts.items():
        hl = ab in CON_LABELS
        for seg in segs:
            groups[hl].append(ds.refract(ds.eq_to_enu(seg[:, 0], seg[:, 1], lst)))
    ds.draw_polylines_batch(canvas, dome, groups[False], (70, 100, 150), thick=1, alpha=la * 0.7)
    ds.draw_polylines_batch(canvas, dome, groups[True], (110, 160, 230), thick=2, alpha=la)

    # stars
    v = ds.refract(ds.eq_to_enu(sf.ra[sf.sel], sf.dec[sf.sel], lst))
    x, y, alt = dome.project_enu(v)
    ds.draw_stars(canvas, dome, x, y, alt, sf.mag[sf.sel], sf.col[sf.sel])

    # Pleiades: a soft little haze in addition to the catalogue stars
    pv = ds.eq_to_enu(g["ple"][0], g["ple"][1], lst)
    px, py, palt = dome.project_enu(pv)

    # planets
    for p in g["pl"]:
        a_, z_ = p["alt"][k], p["az"][k]
        if a_ < 0:
            continue
        xx, yy = dome.project(a_, z_)
        m = float(p["mag"][k]) if np.isfinite(p["mag"][k]) else 0.5
        r = np.clip(4.6 + 1.1 * (1.0 - m), 4.0, 9.0) * dome.S / 2048
        colr = tuple(float(c) / 255 for c in p["col"])
        h = int(r * 6) + 4
        xi, yi = int(xx), int(yy)
        y0, y1, x0, x1 = max(0, yi - h), min(dome.S, yi + h), max(0, xi - h), min(dome.S, xi + h)
        sub = canvas[y0:y1, x0:x1]
        lay = np.zeros_like(sub)
        cv2.circle(lay, (int((xx - x0) * 16), int((yy - y0) * 16)), int(r * 16), colr, -1, cv2.LINE_AA, 4)
        sub[:] = np.maximum(sub, lay) + cv2.GaussianBlur(lay, (0, 0), r * 1.4) * 0.6
    draw_moon(canvas, k)

    if g["kind"] == "geminids":
        draw_meteors(canvas, k)

    # labels
    L = ds.smooth(t, 5.0, 9.0)
    S = dome.S
    for ab, name in CON_LABELS.items():
        ra, dec = g["con_cent"][ab]
        cx, cy, ca = dome.project_enu(ds.eq_to_enu(ra, dec, lst))
        if ca > 6:
            ds.paste_label(canvas, dome, name, float(cx), float(cy), size_px=int(S * 0.020),
                           color=(150, 190, 255), bold=True, alpha=0.85 * L)
    if palt > 4:
        ds.paste_label(canvas, dome, "Pleiades", float(px), float(py) , size_px=int(S * 0.014),
                       color=(170, 200, 255), alpha=0.8 * L)
    for i in g["lab_idx"]:
        sv = ds.refract(ds.eq_to_enu(sf.ra[i], sf.dec[i], lst))
        sx, sy, sa = dome.project_enu(sv)
        if sa > 5:
            # offset outward (toward horizon) by ~2 deg
            dx, dy = sx - dome.c, sy - dome.c
            rr = max(np.hypot(dx, dy), 1)
            off = 2.4 / 90 * dome.R
            ds.paste_label(canvas, dome, sf.df.proper.values[i], float(sx + dx / rr * off),
                           float(sy + dy / rr * off), size_px=int(S * 0.0125), color=(185, 185, 195),
                           alpha=0.75 * L)
    for p in g["pl"]:
        a_, z_ = p["alt"][k], p["az"][k]
        if a_ > 3:
            xx, yy = dome.project(a_, z_)
            dx, dy = xx - dome.c, yy - dome.c
            rr = max(np.hypot(dx, dy), 1)
            off = 2.8 / 90 * dome.R
            ds.paste_label(canvas, dome, p["name"], float(xx + dx / rr * off), float(yy + dy / rr * off),
                           size_px=int(S * 0.016), color=(255, 215, 140), bold=True, alpha=L)

    ds.horizon_ring(canvas, dome)
    ds.cardinal_labels(canvas, dome, alpha=ds.smooth(t, 1.0, 4.0))

    # captions
    for bb, a, b in g["captions"].values():
        f = ds.smooth(t, a, a + 1.0) * (1 - ds.smooth(t, b - 1.0, b))
        ds.composite(canvas, bb, f)
    tm = g["times"][k]
    clock = tm.strftime("%a %b %-d  \u00b7  %-I:%M ") + tm.strftime("%p").lower()
    ds.composite(canvas, clock_bb(clock), 0.9 * ds.smooth(t, 1.0, 3.0))

    canvas *= ds.fade_env(k, g["n"], FPS, 1.5, 2.0)
    return ds.finish(canvas, dome)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["tonight", "geminids"])
    ap.add_argument("--size", type=int, default=2048)
    ap.add_argument("--still-only", action="store_true")
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--meteors-only", action="store_true", help="geminids: meteors on black, for compositing over Stellarium")
    args = ap.parse_args()
    setup(args.kind, args.size)
    G["meteors_only"] = args.meteors_only
    name = {"tonight": "01_tonights_sky_cambridge", "geminids": "02_under_the_geminids"}[args.kind]
    if args.meteors_only:
        name = "show_geminid_meteors_layer"
    n = G["n"]
    stills = [int(s * FPS) for s in ((5, 18, 45, 62) if args.kind == "tonight" else (8, 38, 55))]
    if args.still_only:
        import cv2
        (ds.OUT / "stills").mkdir(parents=True, exist_ok=True)
        for k in stills:
            cv2.imwrite(str(ds.OUT / "stills" / f"{name}_f{k:04d}.png"), render(k))
            print("still", k, G["times"][k])
        return
    # record per-frame times for verification
    with open(ds.OUT / f"{name}_frametimes.json", "w") as fh:
        json.dump({"fps": FPS, "times_local": [t.isoformat() for t in G["times"]]}, fh)
    ds.render_movie(name, n, render, fps=FPS, size=args.size, workers=args.workers, stills=stills)


if __name__ == "__main__":
    main()
