#!/usr/bin/env python3
"""compose_show.py: assemble the Winter Ball dome show from rendered layers -> two 2048^2 H.264 files:
   show_clean.mp4 (no text) and show_captioned.mp4 (narration captions at the front of the dome).
   usage: compose_show.py [--acts 1,2,3] [--start S --dur D (preview a slice)] [--workers N]"""
import argparse, os, subprocess, sys, glob
from multiprocessing import Pool
import numpy as np, cv2
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/winter_ball")
import domesky as ds
X = 2 if "--fps60" in sys.argv else 1   # rough cut 5: native 60 fps layers (Stellarium show60/, OpenSpace frames60/)
FPS = 30 * X; S = 2048
ST = "/home/echickle/opt/stellarium/scratch/show" + ("60" if X == 2 else "")
OSF = "/home/echickle/opt/openspace/frames" + ("60" if X == 2 else "")
MET = "/home/echickle/opt/stellarium/scratch/show/meteors"             # PNGs extracted from the meteor layer
OUT = "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/show"
FF = "/home/echickle/miniforge3-fresh/envs/tts-local/bin/ffmpeg"
XF = 60 * X                                                             # crossfade length between parts (frames)

def rd(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None: raise FileNotFoundError(path)
    if im.shape[0] != S: im = cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA)
    return im.astype(np.float32) / 255.0
def st(p, f): return rd(f"{ST}/{p}/f{f:05d}.png")
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------- Act I (Stellarium, global frames 0..6599) ----------------
A1 = 6600 * X
def act1(f):
    if f < 2400 * X: return st("city", f)
    if f < 3900 * X:
        w = sm(f, 2700 * X, 3600 * X)
        return st("city", f) * (1 - w) + st("dark", f) * w if 0 < w < 1 else st("dark" if w >= 1 else "city", f)
    if f < 5400 * X:
        v = sm(f, 3900 * X, 4200 * X) * (1 - sm(f, 5100 * X, 5399 * X))
        return st("dark", f) * (1 - v) + st("lines", f) * v
    m = f - 5400 * X
    base = st("dark2", f)
    mp = f"{MET}/f{m // X + 300:05d}.png"                # skip the meteor layer's first 10 s (30 fps layer: each frame held X times)
    if os.path.exists(mp):
        base = np.clip(base + rd(mp) * sm(m, 0, 60 * X), 0, 1)
    return base

# ---------------- OpenSpace parts ----------------
def osparts(names):
    parts = []
    for n in names:
        fs = sorted(glob.glob(f"{OSF}/{n}/f*.png"))
        if fs: parts.append((n, len(fs)))
    return parts

R4 = "--r4" in sys.argv      # rough cut 4: solar-system overview, spinning Jupiter, continuous GRS -> Io (act2b4/act2c4)

def build_timeline(acts):
    """list of (name, nframes, getter); consecutive parts overlap by XF frames (crossfade)"""
    T = []
    if 1 in acts: T.append(("act1", A1, act1))
    names = []
    if 2 in acts: names += ["act2a", "act2b4", "act2c4"] if R4 else ["act2a", "act2b", "act2c"]
    if 3 in acts: names += ["act3a", "act3b"]
    for n, k in osparts(names):
        T.append((n, k, (lambda n: lambda f: rd(f"{OSF}/{n}/f{f:05d}.png"))(n)))
    starts, t = [], 0
    for i, (n, k, g) in enumerate(T):
        starts.append(t); t += k - (XF if i < len(T) - 1 else 0)
    return T, starts, t

# ---------------- captions (global seconds; adjusted to part starts at runtime) ----------------
GOLD, WHITE, BLUE = (255, 214, 140), (245, 245, 250), (170, 205, 255)
def caption_list(T, starts):
    s0 = {n: starts[i] / FPS for i, (n, k, g) in enumerate(T)}
    C = []
    def add(part, a, b, lines, cols=None, sizes=None):
        if part in s0: C.append((s0[part] + a, s0[part] + b, lines, cols or [WHITE] * len(lines), sizes or [104] * len(lines)))
    add("act1", 2, 12, ["Under the Geminids", "MIT Astrophysics Winter Ball"], [WHITE, GOLD], [128, 88])
    add("act1", 14, 36, ["Sunset over the Charles River", "MIT to the north, Boston to the south"], [WHITE, GOLD], [104, 84])
    add("act1", 46, 74, ["The first 'star' tonight", "is a planet: Saturn"], [WHITE, GOLD])
    add("act1", 84, 100, ["This is Cambridge's real night sky"])
    add("act1", 102, 128, ["Now let's turn off the city..."], [GOLD])
    add("act1", 134, 176, ["Orion the Hunter", "Taurus the Bull  ·  Gemini the Twins"], [BLUE, BLUE], [110, 92])
    add("act1", 184, 216, ["Geminid meteors: dust from asteroid Phaethon", "Peak night: December 13-14"], [WHITE, GOLD], [92, 84])
    add("act2a", 4, 22, ["Let's leave Earth"], [GOLD], [120])
    add("act2a", 26, 44, ["The East Coast at night"])
    add("act2a", 50, 76, ["Everyone you know", "lives on that blue dot"])
    if R4:
        add("act2b4", 16, 25, ["Our solar system from above", "Earth's orbit is the third ring"], [WHITE, GOLD], [100, 84])
        add("act2b4", 28, 44, ["Next stop: Jupiter", "more than 600 million km away"], [WHITE, GOLD], [110, 84])
        add("act2b4", 50, 76, ["Jupiter: 11 Earths across", "and a day there lasts just 10 hours"], [WHITE, GOLD], [104, 84])
        add("act2b4", 96, 118, ["The Great Red Spot", "a storm wider than Earth"], [WHITE, GOLD])
        add("act2b4", 126, 152, ["Io, Jupiter's volcano moon", "passing in front of the giant planet"], [WHITE, GOLD], [100, 84])
        add("act2c4", 6, 28, ["Remember that first 'star'?", "It's Saturn"], [WHITE, GOLD])
    else:
        add("act2b", 4, 22, ["Next stop: Jupiter", "more than 600 million km away"], [WHITE, GOLD], [110, 84])
        add("act2b", 26, 52, ["Jupiter: 11 Earths across"])
        add("act2b", 56, 80, ["The Great Red Spot", "a storm wider than Earth"], [WHITE, GOLD])
        add("act2c", 3, 33, ["Io, Jupiter's volcano moon", "passing in front of the giant planet"], [WHITE, GOLD], [100, 84])
        add("act2c", 37, 60, ["Remember that first 'star'?", "It's Saturn"], [WHITE, GOLD])
    add("act3a", 5, 30, ["Look back: our Sun shrinks", "to just another star"], [WHITE, GOLD])
    add("act3a", 38, 56, ["Back to Orion's sword..."], [BLUE])
    add("act3a", 61, 79, ["The Orion Nebula: a nursery of new stars", "1,300 light-years from home"], [WHITE, GOLD], [96, 84])
    add("act3b", 8, 38, ["Our galaxy, the Milky Way", "about 200 billion suns"], [WHITE, GOLD])
    add("act3b", 57, 68, ["Every dot here is a galaxy"], [WHITE], [112])
    add("act3b", 69, 80, ["Galaxies line up into", "walls and filaments: the cosmic web"], [WHITE, GOLD], [100, 86])
    add("act3b", 83, 103, ["Billions of light-years:", "the edge of the map"], [WHITE, GOLD])
    add("act3b", 139, 150, ["...and home."], [GOLD], [120])
    return C

_cache = {}
def cap_bb(lines, cols, sizes):
    key = (tuple(lines),)
    if key not in _cache:
        im = ds.text_image(lines, sizes=sizes, colors=cols)
        _cache[key] = DOME.billboard(im, 30.0, 0.0, 62.0)
    return _cache[key]

def init():
    global DOME, TL, STARTS, TOT, CAPS
    DOME = ds.Dome(S, front_az=180.0)

def frame(gk):
    """global frame gk -> (clean uint8, captioned uint8)"""
    img = None
    for i, (n, k, g) in enumerate(TL):
        a = STARTS[i]
        if a <= gk < a + k:
            x = g(gk - a)
            if img is None: img = x; w0 = a + k - XF
            else:
                w = sm(gk, a, a + XF)
                img = img * (1 - w) + x * w
    if img is None: img = np.zeros((S, S, 3), np.float32)
    g = gk / FPS
    img = img * (sm(gk, 0, 45 * X) * (1 - sm(gk, TOT - 60 * X, TOT - 1)))          # fade in at start, out at loop end
    clean = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    cap = img.copy()
    for a, b, lines, cols, sizes in CAPS:
        if a <= g <= b:
            f = sm(g, a, a + 1.0) * (1 - sm(g, b - 1.0, b))
            ds.composite(cap, cap_bb(lines, cols, sizes), f)
    capd = (np.clip(cap, 0, 1) * 255).astype(np.uint8)
    return clean, capd

def enc(path):
    return subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{S}x{S}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                             "-profile:v", "high", "-level", "5.1" if X == 1 else "5.2", "-pix_fmt", "yuv420p", "-g", str(FPS),
                             "-movflags", "+faststart", path], stdin=subprocess.PIPE)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--acts", default="1,2,3"); ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float, default=0); ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--tag", default=""); ap.add_argument("--r4", action="store_true"); ap.add_argument("--fps60", action="store_true")
    a = ap.parse_args()
    acts = [int(x) for x in a.acts.split(",")]
    TL, STARTS, TOT = build_timeline(acts)
    CAPS = caption_list(TL, STARTS)
    for (n, k, g), s in zip(TL, STARTS): print(f"{n:6s} start {s/FPS:7.1f}s  len {k/FPS:6.1f}s")
    print(f"total {TOT/FPS:.1f}s")
    f0 = int(a.start * FPS); f1 = TOT if a.dur <= 0 else min(TOT, f0 + int(a.dur * FPS))
    os.makedirs(OUT, exist_ok=True)
    pc, pk = enc(f"{OUT}/show_clean{a.tag}.mp4"), enc(f"{OUT}/show_captioned{a.tag}.mp4")
    with Pool(a.workers, initializer=init) as pool:
        for i, (cl, cp) in enumerate(pool.imap(frame, range(f0, f1), chunksize=4)):
            pc.stdin.write(cl.tobytes()); pk.stdin.write(cp.tobytes())
            if i % 300 == 0: print("frame", f0 + i, flush=True)
    for p in (pc, pk): p.stdin.close(); p.wait()
    print("wrote", f"{OUT}/show_clean{a.tag}.mp4", f"{OUT}/show_captioned{a.tag}.mp4")
