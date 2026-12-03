"""Fulldome (180 deg equidistant fisheye) fly-through of TNG300-1 FoF halo 0 at z=0.

Inputs (from fetch_data.py + prep_dm.py, in ~/data_scratch/tng):
  dm_sub.npz    8M-particle random subsample of the halo's DM, centred, Mpc, with 32-NN smoothing lengths
  subhalos.npz  catalogue of all subhalos with M* > 1e8 Msun/h within +-10 Mpc/h of the cluster

Usage:
  python render_cluster.py --test            # 3 stills at 512 px -> tests/
  python render_cluster.py --all [--size 2048 --procs 16]   # full sequence -> ~/opt/tng_frames/cluster/
  python render_cluster.py --frames 0 600 1199 --size 1024 --out DIR
"""
import argparse, os, sys, time
import numpy as np
import cv2

H = 0.6774
FPS = 30
DUR = 40.0
NFRAMES = int(FPS * DUR)
TILT = np.radians(55.0)       # view axis (zenith) is 55 deg above the direction of travel -> travel at 35 deg elevation, front
DATA = os.path.expanduser("~/data_scratch/tng")
HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------- tuning
HAZE_GAIN = 1.0
HAZE_I0 = 3.0e-4       # log knee of the haze
HAZE_IMAX = 1.5e-2       # value mapped to the top of the haze colormap
FIL_GAIN = 10.0          # weight of the filament haze (from subhalo masses outside the cluster FoF)
GAL_GAIN = 1.2e4         # galaxy exposure (for L = 1e10 Lsun)
GAL_GAMMA = 0.80        # compress galaxy luminosities L -> L**gamma
HMIN_HAZE = 0.02        # Mpc, floor on DM smoothing
D_SOFT = 0.03           # Mpc, softening for galaxy distance (no singularities)

G = {}


def load():
    dm = np.load(os.path.join(DATA, "dm_sub.npz"))
    cat = np.load(os.path.join(DATA, "subhalos.npz"))
    keys = list(cat["keys"]); d = cat["data"]; col = lambda k: d[:, keys.index(k)]
    c = cat["center"]
    pos = (np.stack([col("pos_x"), col("pos_y"), col("pos_z")], 1) - c) / H / 1000.0
    mstar = col("mass_stars") * 1e10 / H
    mtot = col("mass") * 1e10 / H
    rh = np.maximum(col("halfmassrad_stars") / H / 1000.0, 0.0008)  # Mpc
    Mg, Mr = col("stellarphotometrics_g"), col("stellarphotometrics_r")
    gr = np.clip(np.where(np.isfinite(Mg - Mr), Mg - Mr, 0.6), 0.0, 1.0)
    L = 10 ** (-0.4 * (Mr - 4.65))
    L = np.where(np.isfinite(L) & (Mr < 0), L, mstar / 2.0)
    grnr = col("grnr").astype(int)
    G.update(dmx=dm["x"], dmh=np.maximum(dm["h"], HMIN_HAZE), dmw=float(dm["w"]),
             gpos=pos.astype(np.float32), gL=L, grh=rh, ggr=gr, gmtot=mtot, grnr=grnr, gid=col("id").astype(int))
    G["gcol"] = galaxy_colours(gr)


def galaxy_colours(gr):
    # g-r: 0.2 blue-white -> 0.55 white -> 0.75 gold -> 0.9 amber   (RGB, roughly unit luminance)
    xs = np.array([0.15, 0.40, 0.58, 0.72, 0.85])
    cs = np.array([[0.62, 0.78, 1.00], [0.85, 0.90, 1.00], [1.00, 0.96, 0.88], [1.00, 0.84, 0.58], [1.00, 0.70, 0.42]])
    return np.stack([np.interp(gr, xs, cs[:, i]) for i in range(3)], 1)


# ----------------------------------------------------------------------------- camera path
def path_setup():
    """Approach along the densest filament direction, slight curve, pass ~0.3 Mpc from the BCG with
    the cluster passing overhead, exit on the far side."""
    gpos, gm = G["gpos"], G["gmtot"]
    r = np.linalg.norm(gpos, axis=1)
    sel = (r > 3.0) & (r < 12.0) & (G["grnr"] != 0)
    ug = gpos[sel] / r[sel, None]
    wt = np.sqrt(gm[sel])
    rng = np.random.default_rng(3)
    cand = rng.normal(size=(3000, 3)); cand /= np.linalg.norm(cand, axis=1)[:, None]
    score = (np.clip(ug @ cand.T, -1, 1) > np.cos(np.radians(22))).astype(float).T @ wt
    u = cand[np.argmax(score)]
    # perpendicular offset direction w: away from the filament axis (pick one where few galaxies are)
    a = np.cross(u, [0.0, 0.0, 1.0]); a /= np.linalg.norm(a); b = np.cross(u, a)
    best = None
    for ang in np.linspace(0, 2 * np.pi, 36, endpoint=False):
        w = np.cos(ang) * a + np.sin(ang) * b
        P = path_points(u, w, np.linspace(0, 1, 400))
        dmin = np.min(np.linalg.norm(gpos[None, :, :] - P[:, None, :], axis=2), axis=1)
        # avoid flying through galaxies, prefer an unobstructed line of sight
        s = np.sum(dmin < 0.06) + 0.0
        if best is None or s < best[0]:
            best = (s, w)
    w = best[1]
    G["u"], G["w"] = u, w
    G["score"] = score.max() / score.mean()


A0, A1 = 10.0, -4.5   # axial coordinate (Mpc along u from the cluster centre) at start / end


def path_points(u, w, s):
    a = A0 + (A1 - A0) * np.asarray(s)
    off = 0.30 + 0.018 * a ** 2           # Mpc offset from the axis, minimum 0.30 at the core, curves in
    return a[:, None] * u[None, :] + off[:, None] * w[None, :]


def time_to_s():
    """Arc parameter s(t) with speed slowing near the core and easing at both ends."""
    u, w = G["u"], G["w"]
    s = np.linspace(0, 1, 20001)
    P = path_points(u, w, s)
    ds = np.linalg.norm(np.diff(P, axis=0), axis=1)
    mid = 0.5 * (P[1:] + P[:-1])
    rc = np.linalg.norm(mid, axis=1)
    sm = 0.5 * (s[1:] + s[:-1])
    ease = np.minimum(1.0, 0.25 + 0.75 * np.minimum(sm / 0.10, (1 - sm) / 0.08).clip(0, 1) ** 0.7)
    v = (rc + 0.5) ** 0.85 * ease
    T = np.concatenate([[0], np.cumsum(ds / v)])
    T *= DUR / T[-1]
    return s, T


def camera(t):
    s, T = G["s_of_t"]
    si = np.interp(t, T, s)
    u, w = G["u"], G["w"]
    P = path_points(u, w, [si])[0]
    e = 1e-4
    f = path_points(u, w, [min(si + e, 1)])[0] - path_points(u, w, [max(si - e, 0)])[0]
    f /= np.linalg.norm(f)
    up = -w - np.dot(-w, f) * f; up /= np.linalg.norm(up)     # cluster lies in -w: passes overhead
    z = np.cos(TILT) * f + np.sin(TILT) * up                  # zenith / image centre
    front = np.sin(TILT) * f - np.cos(TILT) * up              # top edge of the image
    right = np.cross(f, up)
    return P, z, front, right


# ----------------------------------------------------------------------------- projection + splatting
def project(x, P, z, front, right, N):
    d = x - P
    D = np.sqrt(np.einsum("ij,ij->i", d, d)) + 1e-9
    cz = (d @ z) / D
    theta = np.arccos(np.clip(cz, -1, 1))
    phi = np.arctan2(d @ right, d @ front)
    R = N / 2.0
    r = theta / (np.pi / 2) * R
    px = R + r * np.sin(phi) - 0.5
    py = R - r * np.cos(phi) - 0.5
    return px, py, D, theta


def splat(N, px, py, sig, wts, s_lo=0.7, kmax=None):
    """Gaussian splat via an image pyramid: particles are binned by sigma (half-octaves); each bin is
    deposited bilinearly on a grid downsampled so its sigma is ~1 px, blurred, then everything is
    upsampled and summed.  wts: (n, C).  Returns (N, N, C) float32 intensity (flux per pixel)."""
    C = wts.shape[1]
    if kmax is None:
        kmax = int(np.log2(N / 16))
    sig = np.clip(sig, s_lo, s_lo * 2 ** (kmax + 1) * 0.999)
    # continuous half-octave coordinate; bin j is blurred with sigma s_lo*2**((j+0.5)/2).  Each splat is
    # shared linearly between the two nearest bins so sizes change smoothly (no popping at bin edges).
    nb = 2 * (kmax + 1)
    cf = np.clip(2 * np.log2(sig / s_lo) - 0.5, 0, nb - 1)
    j0 = np.minimum(np.floor(cf).astype(int), nb - 2)
    fr = (cf - j0).astype(np.float32)
    px = np.concatenate([px, px]); py = np.concatenate([py, py])
    lvl = np.concatenate([j0, j0 + 1])
    wts = np.concatenate([wts * (1 - fr)[:, None], wts * fr[:, None]])
    acc = None
    for k in range(kmax, -1, -1):
        n = N >> k
        img = np.zeros((n, n, C), np.float32)
        for j in (2 * k, 2 * k + 1):
            m = lvl == j
            if not m.any():
                continue
            x = (px[m] + 0.5) / 2 ** k - 0.5; y = (py[m] + 0.5) / 2 ** k - 0.5
            ok = (x > -3) & (x < n + 2) & (y > -3) & (y < n + 2)
            x, y, ww = x[ok], y[ok], wts[m][ok]
            x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
            fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
            pad = 6
            g = np.zeros(((n + 2 * pad), (n + 2 * pad), C), np.float32)
            gi = g.reshape(-1, C)
            nn = n + 2 * pad
            for dx, dy, wb in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
                xi = np.clip(x0 + dx + pad, 0, nn - 1); yi = np.clip(y0 + dy + pad, 0, nn - 1)
                lin = yi * nn + xi
                for c in range(C):
                    gi[:, c] += np.bincount(lin, weights=ww[:, c] * wb, minlength=nn * nn).astype(np.float32)
            sb = s_lo * 2 ** ((j - 2 * k) / 2 + 0.25)                 # residual sigma at this level
            sb = np.sqrt(max(sb ** 2 - 0.17, 0.05))
            g = cv2.GaussianBlur(g, (0, 0), sb, borderType=cv2.BORDER_CONSTANT)
            if C == 1:
                g = g[..., None]
            img += g[pad:pad + n, pad:pad + n] / (4 ** k)
        if acc is None:
            acc = img
        else:
            up = cv2.resize(acc, (n, n), interpolation=cv2.INTER_LINEAR)
            if up.ndim == 2:
                up = up[..., None]
            acc = up + img
    return acc


def haze_layer(N, P, z, front, right, frac=1.0):
    x, h = G["dmx"], G["dmh"]
    if frac < 1:
        n = int(len(x) * frac); x, h = x[:n], h[:n]
    pix = (np.pi / 2) / (N / 2)
    px, py, D, th = project(x, P, z, front, right, N)
    keep = th < np.radians(97)
    px, py, D, h = px[keep], py[keep], D[keep], h[keep]
    De = np.sqrt(D ** 2 + h ** 2)
    sig = (h / De) / pix * 0.6
    flux = (G["dmw"] / frac) * 1e-4 / De ** 2
    # fade particles that would sit right on the lens
    flux *= np.clip(D / 0.05, 0, 1) ** 2
    I = splat(N, px, py, sig, flux[:, None].astype(np.float32))[..., 0]
    # filament haze: subhalos outside the main FoF, mass-weighted, broad kernels
    gp, gm = G["gpos"], G["gmtot"]
    sel = G["grnr"] != 0
    px, py, D, th = project(gp[sel], P, z, front, right, N)
    keep = th < np.radians(100)
    hf = 0.45 + 0.0 * D
    De = np.sqrt(D ** 2 + hf ** 2)
    sig = (hf / De) / pix * 0.8
    flux = FIL_GAIN * (gm[sel] / 5.9e7) * 1e-4 / De ** 2
    I += splat(N, px[keep], py[keep], sig[keep], flux[keep, None].astype(np.float32))[..., 0]
    return I * (N / 2048.0) ** 2 * HAZE_GAIN       # per-pixel flux scales with pixel area


def haze_colour(I):
    v = np.log1p(I / HAZE_I0) / np.log1p(HAZE_IMAX / HAZE_I0)
    v = np.clip(v, 0, 1.2)
    xs = np.array([0.00, 0.20, 0.45, 0.70, 0.88, 1.00, 1.20])
    cs = np.array([[0, 0, 0], [0.01, 0.01, 0.06], [0.08, 0.06, 0.32], [0.36, 0.18, 0.62],
                   [0.70, 0.45, 0.85], [0.95, 0.85, 1.0], [1.0, 1.0, 1.0]])
    out = np.stack([np.interp(v, xs, cs[:, i]) for i in range(3)], -1)
    return out.astype(np.float32)


def galaxy_layer(N, t, nsub=3):
    pix = (np.pi / 2) / (N / 2)
    gp, L, rh, col = G["gpos"], G["gL"], G["grh"], G["gcol"]
    acc = np.zeros((N, N, 3), np.float32)
    for k in range(nsub):
        tt = t + (k / nsub - 0.5 + 0.5 / nsub) * (0.5 / FPS)       # 180-degree shutter
        P, z, front, right = camera(tt)
        px, py, D, th = project(gp, P, z, front, right, N)
        keep = th < np.radians(96)
        De = np.sqrt(D ** 2 + D_SOFT ** 2)
        Lg = (L / 1e10) ** GAL_GAMMA
        f0 = GAL_GAIN * Lg / De ** 2 * np.clip(D / 0.02, 0, 1)
        core = np.minimum(rh, 0.025) * 0.6
        sig_c = np.maximum(core / De / pix, 0.7)
        sig_h = np.maximum(4.0 * core / De / pix, 2.5)
        pxs = np.concatenate([px[keep], px[keep]]); pys = np.concatenate([py[keep], py[keep]])
        sig = np.concatenate([sig_c[keep], sig_h[keep]])
        fl = np.concatenate([0.75 * f0[keep], 0.25 * f0[keep]])
        cc = np.concatenate([col[keep], col[keep]])
        acc += splat(N, pxs, pys, sig, (fl[:, None] * cc).astype(np.float32))
    return acc / nsub


def render_frame(i, N, frac=1.0):
    t = i / FPS
    P, z, front, right = camera(t)
    I = haze_layer(N, P, z, front, right, frac)
    rgb = haze_colour(I)
    gal = galaxy_layer(N, t)
    # galaxy flux is per sprite; per-pixel brightness scales with pixel area (matches a downsampled 2048 frame)
    lin = rgb + gal * (N / 2048.0) ** 2
    out = 1.0 - np.exp(-1.6 * lin)                     # soft shoulder
    # fades
    fade = min(1.0, t / 2.0, (DUR - 1.0 / FPS - t) / 2.0)
    fade = max(fade, 0.0); fade = fade * fade * (3 - 2 * fade)
    out *= fade
    yy, xx = np.mgrid[0:N, 0:N]
    rr = np.hypot(xx - N / 2 + 0.5, yy - N / 2 + 0.5) / (N / 2)
    out *= np.clip((1.0 - rr) * N / 2, 0, 1)[..., None]   # 1-px antialiased disk edge
    img = np.clip(out * 255 + np.random.default_rng(i).uniform(-0.5, 0.5, out.shape), 0, 255).astype(np.uint8)
    return img[..., ::-1], I   # BGR for cv2


def _init():
    cv2.setNumThreads(1)
    os.environ["OMP_NUM_THREADS"] = "1"


def _work(args):
    i, N, outdir = args
    fn = os.path.join(outdir, f"f{i:05d}.png")
    if os.path.exists(fn):
        return i
    img, _ = render_frame(i, N)
    cv2.imwrite(fn + ".tmp.png", img)
    os.replace(fn + ".tmp.png", fn)
    return i


def setup():
    load()
    path_setup()
    G["s_of_t"] = time_to_s()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--frames", type=int, nargs="*")
    ap.add_argument("--size", type=int, default=2048)
    ap.add_argument("--procs", type=int, default=16)
    ap.add_argument("--out", default=os.path.expanduser("~/opt/tng_frames/cluster"))
    a = ap.parse_args()
    setup()
    u, w = G["u"], G["w"]
    s, T = G["s_of_t"]
    P = path_points(u, w, s)
    print("filament dir", np.round(u, 3), "contrast", round(G["score"], 2), "offset dir", np.round(w, 3))
    d = np.linalg.norm(G["gpos"][None, :, :] - P[::50, None, :], axis=2)
    print("closest approach to any galaxy (Mpc): %.3f;  to BCG: %.3f" % (d.min(), d[:, 0].min()))
    if a.test:
        out = os.path.join(HERE, "tests"); os.makedirs(out, exist_ok=True)
        for i in (a.frames or [90, 600, 760]):
            t0 = time.time()
            img, I = render_frame(i, a.size)
            cv2.imwrite(os.path.join(out, f"test_{i:05d}.png"), img)
            print(i, "t=%.1fs" % (i / FPS), "haze pct 50/90/99/99.9:", np.percentile(I, [50, 90, 99, 99.9]).round(3),
                  "dist to centre %.2f" % np.linalg.norm(camera(i / FPS)[0]), "%.1fs" % (time.time() - t0))
    else:
        from multiprocessing import Pool
        os.makedirs(a.out, exist_ok=True)
        idx = a.frames if a.frames else range(NFRAMES)
        t0 = time.time()
        with Pool(a.procs, initializer=_init) as pool:
            for n, i in enumerate(pool.imap_unordered(_work, [(i, a.size, a.out) for i in idx], chunksize=2)):
                if n % 50 == 0:
                    print(n, "frames", "%.0fs" % (time.time() - t0), flush=True)
        print("done", time.time() - t0)
