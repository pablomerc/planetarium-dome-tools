"""
domesky.py — shared renderer for the Winter Ball fulldome loops.

Dome-master convention (same as the rest of this repo, plus an explicit
handedness rule):

  * square image, 180-degree azimuthal-equidistant fisheye
  * disc centre = zenith, disc edge = horizon
  * TOP of the image = FRONT of the dome (azimuth `front_az`)
  * the image is the dome AS SEEN FROM INSIDE (the standard "domemaster"
    handedness).  For a viewer facing the front, their RIGHT is the image LEFT
    near the top of the frame.  Equivalently: rotate the master 180 degrees and
    you get an ordinary star chart (front at bottom, east on the left when the
    front is south).

    pixel(alt, az):  r = (90 - alt)/90 * R,  d = az - front_az
                     x = cx - r sin d,       y = cy - r cos d

  This is the mirror of what the repo's flat_to_dome.py writes *without*
  --mirror (that script treats image-right as viewer-right); it matches
  flat_to_dome.py --mirror.

Horizon frame vectors are (E, N, Up).
"""
from __future__ import annotations

import os
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
cv2.setNumThreads(1)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
SKY = REPO / "resources" / "sky"
OUT = REPO / "outputs" / "winter_ball"
FONT_REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
FFMPEG = os.environ.get("FFMPEG", str(Path.home() / "miniforge3-fresh/envs/tts-local/bin/ffmpeg"))

LAT, LON = 42.36, -71.09           # Cambridge, MA (MIT)
D2R = np.pi / 180


# ----------------------------------------------------------------------------- geometry
class Dome:
    def __init__(self, size=2048, front_az=180.0):
        self.S = size
        self.R = size / 2.0
        self.c = (size - 1) / 2.0
        self.front_az = front_az
        j, i = np.meshgrid(np.arange(size), np.arange(size), indexing="xy")
        xn = (j - self.c) / self.R
        yn = (self.c - i) / self.R
        self.rr = np.hypot(xn, yn)
        self.disc = self.rr <= 1.0

    def project(self, alt, az):
        """alt, az in degrees -> pixel x, y (float arrays)."""
        r = (90.0 - np.asarray(alt)) / 90.0 * self.R
        d = (np.asarray(az) - self.front_az) * D2R
        return self.c - r * np.sin(d), self.c - r * np.cos(d)

    def project_enu(self, v):
        """v (..., 3) unit vectors (E, N, U) -> x, y, alt."""
        alt = np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))
        az = np.degrees(np.arctan2(v[..., 0], v[..., 1]))
        x, y = self.project(alt, az)
        return x, y, alt

    @lru_cache(maxsize=None)
    def pixel_dirs(self):
        """(S, S, 3) ENU unit vectors for every pixel."""
        S = self.S
        j, i = np.meshgrid(np.arange(S), np.arange(S), indexing="xy")
        dx = j - self.c
        dy = i - self.c
        r = np.hypot(dx, dy) / self.R
        d = np.arctan2(-dx, -dy)                 # inverse of x=c - r sin d, y=c - r cos d
        az = self.front_az * D2R + d
        alt = (1 - r) * np.pi / 2
        ca = np.cos(alt)
        return np.stack([ca * np.sin(az), ca * np.cos(az), np.sin(alt)], -1).astype(np.float32)

    def billboard(self, img_rgba, alt_c, az_rel, hfov):
        """Map a flat RGBA image (PIL or array) onto the dome as a flat panel centred
        at elevation alt_c and azimuth front_az+az_rel, horizontal FOV hfov (deg).
        Returns premultiplied float32 (S,S,3) colour and (S,S) alpha."""
        a = np.asarray(img_rgba).astype(np.float32) / 255.0
        h, w = a.shape[:2]
        el, az = alt_c * D2R, (self.front_az + az_rel) * D2R
        f = np.array([np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)])
        up0 = np.array([0, 0, 1.0])
        right = np.cross(f, up0); right /= np.linalg.norm(right)
        up = np.cross(right, f)
        D = self.pixel_dirs()
        fc = D @ f.astype(np.float32)
        xc = D @ right.astype(np.float32)
        yc = D @ up.astype(np.float32)
        th = np.tan(hfov * D2R / 2)
        tv = th * h / w
        with np.errstate(divide="ignore", invalid="ignore"):
            px = xc / fc / th
            py = yc / fc / tv
        ok = (fc > 1e-3) & (np.abs(px) <= 1) & (np.abs(py) <= 1) & self.disc
        mx = ((px + 1) * 0.5 * (w - 1)).astype(np.float32)
        my = ((1 - py) * 0.5 * (h - 1)).astype(np.float32)
        mx[~ok] = -10; my[~ok] = -10
        out = cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        alpha = out[..., 3]
        ys, xs = np.nonzero(alpha > 1e-3)
        if len(ys) == 0:
            return None
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        a = alpha[y0:y1, x0:x1]
        rgb = out[y0:y1, x0:x1, 2::-1] * a[..., None]          # -> BGR premultiplied
        return rgb.copy(), a.copy(), (y0, y1, x0, x1)


def text_image(lines, size_px=120, color=(255, 255, 255), bold=True, pad=None, spacing=0.25,
               sizes=None, colors=None):
    """Render centred multi-line text to an RGBA PIL image. `sizes`/`colors` per line."""
    sizes = sizes or [size_px] * len(lines)
    colors = colors or [color] * len(lines)
    fonts = [ImageFont.truetype(FONT_BOLD if bold else FONT_REG, s) for s in sizes]
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    boxes = [tmp.textbbox((0, 0), t, font=f) for t, f in zip(lines, fonts)]
    widths = [b[2] - b[0] for b in boxes]
    heights = [int(s * 1.2) for s in sizes]
    pad = pad if pad is not None else int(max(sizes) * 0.4)
    W = max(widths) + 2 * pad
    H = sum(heights) + int(spacing * max(sizes)) * (len(lines) - 1) + 2 * pad
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    y = pad
    for t, f, b, w, h, c in zip(lines, fonts, boxes, widths, heights, colors):
        dr.text(((W - w) / 2 - b[0], y), t, font=f, fill=tuple(c) + (255,))
        y += h + int(spacing * max(sizes))
    # soft dark halo for legibility over stars
    arr = np.asarray(im).copy()
    halo = cv2.GaussianBlur(arr[..., 3], (0, 0), max(sizes) * 0.12)
    halo = np.clip(halo.astype(np.float32) * 1.5, 0, 255) * 0.6
    base = np.zeros_like(arr); base[..., 3] = halo.astype(np.uint8)
    out = Image.alpha_composite(Image.fromarray(base), im)
    return out


@lru_cache(maxsize=4096)
def label_sprite(text, size_px, color, bold=False):
    f = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size_px)
    b = ImageDraw.Draw(Image.new("L", (4, 4))).textbbox((0, 0), text, font=f)
    w, h = b[2] - b[0] + 8, b[3] - b[1] + 8
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), text, font=f, fill=255)
    return np.asarray(im), color


def paste_label(canvas, dome, text, x, y, size_px=30, color=(200, 200, 200), bold=False,
                alpha=1.0, upright_for="radial"):
    """Paste a small text label centred on pixel (x, y), rotated so that it reads upright
    for a viewer facing that part of the dome (text 'up' points to the zenith).
    canvas: float32 (S,S,3) 0..1, modified in place."""
    if alpha <= 0.01:
        return
    m, col = label_sprite(text, size_px, tuple(color), bold)
    dx, dy = x - dome.c, y - dome.c
    if upright_for == "front" or np.hypot(dx, dy) < 5:
        ang = 180.0
    else:
        # d such that x = c - r sin d, y = c - r cos d
        ang = 180.0 + np.degrees(np.arctan2(-dx, -dy))
    im = Image.fromarray(m).rotate(ang, resample=Image.BICUBIC, expand=True)
    a = np.asarray(im).astype(np.float32) / 255.0 * alpha
    h, w = a.shape
    x0, y0 = int(round(x - w / 2)), int(round(y - h / 2))
    S = canvas.shape[0]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(S, x0 + w), min(S, y0 + h)
    if xa >= xb or ya >= yb:
        return
    sub = a[ya - y0:yb - y0, xa - x0:xb - x0, None]
    c = np.array(col, np.float32)[None, None, ::-1] / 255.0      # canvas is BGR
    canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - sub) + c * sub


def composite(canvas, bb, fade=1.0):
    """Alpha-composite a cropped premultiplied BGR billboard (from Dome.billboard)."""
    if bb is None or fade <= 0.01:
        return
    rgb, a, (y0, y1, x0, x1) = bb
    sub = canvas[y0:y1, x0:x1]
    sub[:] = sub * (1 - a[..., None] * fade) + rgb * fade


# ----------------------------------------------------------------------------- sky
def eq_to_enu(ra_deg, dec_deg, lst_deg, lat=LAT):
    """Equatorial-of-date (deg) -> ENU unit vectors, given local apparent sidereal time."""
    H = (lst_deg - np.asarray(ra_deg)) * D2R
    dec = np.asarray(dec_deg) * D2R
    phi = lat * D2R
    cd = np.cos(dec)
    E = -cd * np.sin(H)
    N = np.cos(phi) * np.sin(dec) - np.sin(phi) * cd * np.cos(H)
    U = np.sin(phi) * np.sin(dec) + np.cos(phi) * cd * np.cos(H)
    return np.stack([E, N, U], -1)


def refract(v):
    """Apply standard atmospheric refraction (Bennett) to ENU vectors (raises altitudes)."""
    alt = np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))
    with np.errstate(invalid="ignore"):
        R = 1.02 / np.tan((alt + 10.3 / (alt + 5.11)) * D2R) / 60.0
    R = np.where(alt > -1.5, R, 0.0)
    alt2 = (alt + R) * D2R
    az = np.arctan2(v[..., 0], v[..., 1])
    ca = np.cos(alt2)
    return np.stack([ca * np.sin(az), ca * np.cos(az), np.sin(alt2)], -1)


def bv_to_bgr(bv):
    """Approximate star colour from B-V (gentle, planetarium-style saturation)."""
    bv = np.clip(np.nan_to_num(bv, nan=0.6), -0.4, 2.0)
    t = (bv + 0.4) / 2.4                              # 0 blue ... 1 red
    r = np.interp(t, [0, 0.25, 0.45, 0.7, 1], [0.70, 0.86, 1.00, 1.00, 1.00])
    g = np.interp(t, [0, 0.25, 0.45, 0.7, 1], [0.80, 0.90, 0.98, 0.85, 0.70])
    b = np.interp(t, [0, 0.25, 0.45, 0.7, 1], [1.00, 1.00, 0.95, 0.72, 0.52])
    return np.stack([b, g, r], -1)


class StarField:
    """Stars (HYG v4.1, Hipparcos-based) + Stellarium 'modern' constellation lines,
    with apparent RA/Dec of date computed once by skyfield at `t_ref`."""

    def __init__(self, ts, eph, t_ref, maglim=5.5):
        import json
        import pandas as pd
        from skyfield.api import Star, wgs84
        df = pd.read_csv(SKY / "hygdata_v41.csv", usecols=["hip", "proper", "ra", "dec", "pmra", "pmdec",
                                                             "mag", "ci", "con", "bayer"],
                         low_memory=False)
        df = df[(df.mag <= 6.5) & (df.proper != "Sol")].copy()
        df["hip"] = df.hip.fillna(-1).astype(int)
        self.df = df.reset_index(drop=True)
        stars = Star(ra_hours=self.df.ra.values, dec_degrees=self.df.dec.values,
                     ra_mas_per_year=self.df.pmra.values, dec_mas_per_year=self.df.pmdec.values,
                     epoch=ts.J2000)
        topos = eph["earth"] + wgs84.latlon(LAT, LON)
        ra, dec, _ = topos.at(t_ref).observe(stars).apparent().radec(epoch="date")
        self.ra = ra._degrees
        self.dec = dec.degrees
        self.mag = self.df.mag.values
        self.col = bv_to_bgr(self.df.ci.values)
        self.sel = self.mag <= maglim
        hip_idx = {h: i for i, h in enumerate(self.df.hip.values) if h > 0}
        # constellation lines
        idx = json.load(open(SKY / "stellarium_modern_index.json"))
        self.lines = {}                     # abbrev -> list of polylines (arrays of (ra,dec) of date)
        self.names = {}
        for con in idx["constellations"]:
            ab = con["id"].split()[-1]
            self.names[ab] = con["common_name"]["native"]
            polys = []
            for chain in con["lines"]:
                ids = [hip_idx.get(h) for h in chain if isinstance(h, int)]
                if any(i is None for i in ids) or len(ids) < 2:
                    ids = [i for i in ids if i is not None]
                    if len(ids) < 2:
                        continue
                polys.append(np.array(ids))
            self.lines[ab] = polys
        # dense great-circle samples of every line segment (equatorial unit vectors)
        self.seg_pts = {}
        for ab, polys in self.lines.items():
            segs = []
            for ids in polys:
                for a, b in zip(ids[:-1], ids[1:]):
                    segs.append(self._slerp(a, b))
            self.seg_pts[ab] = segs

    def unit_eq(self, i):
        ra, dec = self.ra[i] * D2R, self.dec[i] * D2R
        return np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])

    def _slerp(self, a, b):
        va, vb = self.unit_eq(a), self.unit_eq(b)
        ang = np.arccos(np.clip(va @ vb, -1, 1))
        n = max(2, int(np.degrees(ang) / 0.7) + 2)
        t = np.linspace(0, 1, n)[:, None]
        if ang < 1e-6:
            return np.vstack([va, vb])
        v = (np.sin((1 - t) * ang) * va + np.sin(t * ang) * vb) / np.sin(ang)
        ra = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360
        dec = np.degrees(np.arcsin(v[:, 2]))
        return np.stack([ra, dec], -1)

    def centroid(self, ab):
        ids = np.unique(np.concatenate(self.lines[ab]))
        v = np.array([self.unit_eq(i) for i in ids]).mean(0)
        v /= np.linalg.norm(v)
        return np.degrees(np.arctan2(v[1], v[0])) % 360, np.degrees(np.arcsin(v[2]))


def draw_stars(canvas, dome, x, y, alt, mag, col, gain=1.0):
    """Draw stars as anti-aliased discs + glow.  canvas float32 BGR (S,S,3)."""
    S = dome.S
    sc = S / 2048.0
    vis = (alt > -0.5) & np.isfinite(x)
    layer = np.zeros((S, S, 3), np.uint8)
    glow = np.zeros((S, S, 3), np.uint8)
    order = np.argsort(-mag[vis])                  # faint first, bright on top
    xs, ys, ms, cs, als = x[vis][order], y[vis][order], mag[vis][order], col[vis][order], alt[vis][order]
    # simple atmospheric extinction-ish dimming near the horizon
    ext = np.clip(0.35 + 0.65 * np.sin(np.clip(als, 0, 90) * D2R) ** 0.35, 0, 1)
    rad = np.clip(0.9 + 1.05 * (4.8 - ms), 0.9, 9.0) * sc
    inten = np.clip(0.42 + 0.58 * (5.5 - ms) / 3.5, 0.30, 1.0) * ext * gain
    for xi, yi, r, it, c, m in zip(xs, ys, rad, inten, cs, ms):
        colr = tuple(int(v) for v in np.clip(c * it * 255, 0, 255))
        cv2.circle(layer, (int(xi * 16), int(yi * 16)), int(r * 16), colr, -1, cv2.LINE_AA, 4)
        if m < 2.2:
            cv2.circle(glow, (int(xi * 16), int(yi * 16)), int(r * 2.6 * 16), colr, -1, cv2.LINE_AA, 4)
    g = cv2.GaussianBlur(glow, (0, 0), 6 * sc).astype(np.float32) / 255.0 * 0.45
    canvas += layer.astype(np.float32) / 255.0 + g


def draw_polyline_enu(canvas, dome, v, color, thick=2, alpha=1.0, min_alt=0.0):
    """Draw a polyline given ENU vectors (N,3), clipped to alt >= min_alt."""
    if alpha <= 0.01:
        return
    x, y, alt = dome.project_enu(v)
    ok = alt >= min_alt
    if ok.sum() < 2:
        return
    # split into contiguous runs above horizon
    idx = np.flatnonzero(ok)
    breaks = np.flatnonzero(np.diff(idx) > 1)
    runs = np.split(idx, breaks + 1)
    pts = [np.stack([x[r] * 16, y[r] * 16], -1).astype(np.int32) for r in runs if len(r) >= 2]
    if not pts:
        return
    layer = np.zeros(canvas.shape[:2], np.uint8)
    cv2.polylines(layer, pts, False, 255, thick, cv2.LINE_AA, 4)
    a = layer.astype(np.float32)[..., None] / 255.0 * alpha
    c = np.array(color, np.float32)[::-1] / 255.0
    canvas[:] = canvas * (1 - a) + c * a


def sky_background(dome, glow=0.07, color_top=(4, 6, 14), color_hor=(18, 24, 40)):
    """Dark-sky gradient with a faint horizon glow (BGR float)."""
    r = dome.rr
    t = np.clip(r, 0, 1) ** 4
    top = np.array(color_top[::-1], np.float32) / 255
    hor = np.array(color_hor[::-1], np.float32) / 255
    bg = top * (1 - t[..., None]) + hor * t[..., None]
    return bg.astype(np.float32)


def cardinal_labels(canvas, dome, alpha=1.0, size=None):
    size = size or int(dome.S * 0.026)
    for name, az in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
        x, y = dome.project(4.0, az)
        paste_label(canvas, dome, name, x, y, size_px=size, color=(255, 210, 120), bold=True, alpha=alpha)
    for az in range(0, 360, 45):
        if az % 90:
            x, y = dome.project(3.0, az)
            paste_label(canvas, dome, ["NE", "SE", "SW", "NW"][(az // 90)], x, y, size_px=int(size * 0.6),
                        color=(200, 170, 110), bold=True, alpha=alpha * 0.8)


def horizon_ring(canvas, dome, alpha=0.8):
    """Thin dark band + line at the horizon, to read as 'ground'."""
    ring = (dome.rr > 0.985)
    canvas[ring] *= 0.15
    layer = np.zeros(canvas.shape[:2], np.uint8)
    cv2.circle(layer, (int(dome.c * 16), int(dome.c * 16)), int(dome.R * 0.985 * 16), 255, 2, cv2.LINE_AA, 4)
    a = layer.astype(np.float32)[..., None] / 255 * alpha
    canvas[:] = canvas * (1 - a) + np.array([0.35, 0.40, 0.45], np.float32) * a


def finish(canvas, dome):
    out = np.clip(canvas, 0, 1)
    out[~dome.disc] = 0
    return (out * 255 + 0.5).astype(np.uint8)


# ----------------------------------------------------------------------------- video
class Encoder:
    """Pipe BGR uint8 frames into ffmpeg/libx264 (yuv420p, High profile, level 5.1)."""

    def __init__(self, path, size, fps=30, crf=16, preview=None):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
               "-s", f"{size}x{size}", "-r", str(fps), "-i", "-",
               "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
               "-profile:v", "high", "-level", "5.1", "-g", str(fps), "-movflags", "+faststart",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
               str(path)]
        if preview:
            cmd += ["-vf", "scale=1080:1080:flags=lanczos", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "22", "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart",
                    str(preview)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame):
        self.p.stdin.write(frame.tobytes())

    def close(self):
        self.p.stdin.close()
        rc = self.p.wait()
        if rc:
            raise SystemExit(f"ffmpeg failed ({rc})")


def render_movie(name, n_frames, render_frame, fps=30, size=2048, workers=24, stills=()):
    """Render frames in parallel (fork; render_frame must be a module-level fn of index) and
    write OUT/name.mp4 (master), OUT/preview/name_1080.mp4, and stills PNGs."""
    import multiprocessing as mp
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "preview").mkdir(exist_ok=True)
    (OUT / "stills").mkdir(exist_ok=True)
    enc = Encoder(OUT / f"{name}.mp4", size, fps, preview=OUT / "preview" / f"{name}_preview_1080.mp4")
    stills = set(stills)
    ctx = mp.get_context("fork")
    with ctx.Pool(workers) as pool:
        for k, fr in enumerate(pool.imap(render_frame, range(n_frames), chunksize=2)):
            enc.write(fr)
            if k in stills:
                cv2.imwrite(str(OUT / "stills" / f"{name}_f{k:04d}.png"), fr)
            if k % 150 == 0:
                print(f"  {name}: {k}/{n_frames}", flush=True)
    enc.close()
    print(f"wrote {OUT / (name + '.mp4')}  ({n_frames} frames, {n_frames / fps:.1f}s @ {fps}fps, {size}x{size})")


def fade_env(k, n, fps, fin=1.5, fout=1.5):
    t = k / fps
    T = n / fps
    return float(np.clip(min(t / fin, (T - t) / fout, 1.0), 0, 1))


def smooth(t, a, b):
    """0 before a, 1 after b, smoothstep between."""
    x = np.clip((t - a) / max(b - a, 1e-9), 0, 1)
    return float(x * x * (3 - 2 * x))


def draw_polylines_batch(canvas, dome, vs, color, thick=2, alpha=1.0, min_alt=0.0):
    """Like draw_polyline_enu for many polylines at once (one layer, one blend)."""
    if alpha <= 0.01 or not vs:
        return
    lens = [len(v) for v in vs]
    V = np.concatenate(vs, 0)
    x, y, alt = dome.project_enu(V)
    pts = []
    o = 0
    for n in lens:
        xs, ys, al = x[o:o + n], y[o:o + n], alt[o:o + n]
        o += n
        ok = al >= min_alt
        if ok.sum() < 2:
            continue
        idx = np.flatnonzero(ok)
        for r in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
            if len(r) >= 2:
                pts.append(np.stack([xs[r] * 16, ys[r] * 16], -1).astype(np.int32))
    if not pts:
        return
    layer = np.zeros(canvas.shape[:2], np.uint8)
    cv2.polylines(layer, pts, False, 255, thick, cv2.LINE_AA, 4)
    ys_, xs_ = np.nonzero(layer)
    y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    a = layer[y0:y1, x0:x1].astype(np.float32)[..., None] / 255.0 * alpha
    c = np.array(color, np.float32)[::-1] / 255.0
    sub = canvas[y0:y1, x0:x1]
    sub[:] = sub * (1 - a) + c * a
