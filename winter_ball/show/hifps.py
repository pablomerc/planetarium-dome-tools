"""hifps.py: re-render a window of a session recording at any frame rate, natively (no interpolation).

The rough-cut recordings drive sim time (setTime) and the camera (setNavigationState) with ~60 Hz scripts,
so plain frame-locked playback above 30 fps shows repeated steps. Here those two script streams are
interpolated to exact frame times and OpenSpace is stepped one frame at a time with takeScreenshot.

usage: hifps.py rec.osrectxt t0 t1 fps outdir
  (scene-state scripts before t0, e.g. trail/survey toggles, are replayed first; the window must use one anchor)
"""
import sys, re, time, glob, os, shutil
import numpy as np
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
from osctl import OS

rec, t0, t1, fps, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
num = r"(-?[\d.eE+-]+)"
navre = re.compile(r"Anchor='(\w+)', ReferenceFrame='Root', Position=\{%s,%s,%s\}, Up=\{%s,%s,%s\}" % ((num,) * 6))
TT, TV, NT, NP, NU, state, anchors = [], [], [], [], [], [], set()
for l in open(rec):
    if not l.startswith("script"): continue
    p = l.split(" ", 4); t = float(p[1]); s = p[4].strip()
    if "time.setTime(" in s:
        TT.append(t); TV.append(float(s[s.index("(") + 1:s.rindex(")")]))
    elif "setNavigationState" in s:
        m = navre.search(s)
        if m and t0 - 1 <= t <= t1 + 1:
            anchors.add(m.group(1)); NT.append(t)
            NP.append([float(x) for x in m.groups()[1:4]]); NU.append([float(x) for x in m.groups()[4:7]])
    elif "createPath" not in s and t < t0:
        state.append(s)
assert len(anchors) == 1, anchors
anchor = anchors.pop()
TT, TV = np.array(TT), np.maximum.accumulate(np.array(TV))
NT, NP, NU = np.array(NT), np.array(NP), np.array(NU)
# the recorded timestamps alternate ~13/21 ms (quantized to render frames) while the values step evenly:
# smooth the timestamps (8-sample box, even width cancels the alternation) so motion is even at high fps
def smooth_t(t, w=8):
    if len(t) < 3 * w: return t
    s = np.convolve(t, np.ones(w) / w, mode='valid'); out = t.copy()
    out[w // 2: w // 2 + len(s)] = s + (t[w // 2: w // 2 + len(s)] - s).mean()
    return np.maximum.accumulate(out)
TT, NT = smooth_t(TT), smooth_t(NT)
def simtime(t): return float(np.interp(t, TT, TV))
def nav(t):
    p = [np.interp(t, NT, NP[:, i]) for i in range(3)]
    u = np.array([np.interp(t, NT, NU[:, i]) for i in range(3)]); u /= np.linalg.norm(u)
    return "{Anchor='%s', ReferenceFrame='Root', Position={%r,%r,%r}, Up={%r,%r,%r}}" % (anchor, *map(float, p), *map(float, u))

c = OS()
os.makedirs(out, exist_ok=True)
shotroot = os.path.dirname(c.lua("return openspace.absPath('${SCREENSHOTS}')")['1'])
c.lua("openspace.time.setPause(true)")
for n in ['2dF', 'SloanDigitalSkySurvey', '2MASS', '6dF', 'TullyGalaxies', 'TullyGalaxiesImages', 'Abell', 'Quasars']:
    c.lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)", ret=False)   # perform.surveys(0)
for s in state: c.lua(s, ret=False)
c.lua("return 1")
c.lua(f"openspace.time.setTime({simtime(t0)!r})"); c.lua(f"openspace.navigation.setNavigationState({nav(t0)})")
time.sleep(15)                                   # let globe tiles load at the first position
n = int(round((t1 - t0) * fps)); tstart = time.time()
done = sorted(glob.glob(out + '/f*.png'))      # resume after an OpenSpace crash
if done and not open(done[-1], 'rb').read()[-12:].endswith(b'IEND\xaeB`\x82'):
    os.remove(done[-1]); done = done[:-1]        # frame cut off by the crash
k0 = len(done)
if k0: print('resuming at frame', k0)
c.lua(f"openspace.time.setTime({simtime(t0 + k0 / fps)!r})"); c.lua(f"openspace.navigation.setNavigationState({nav(t0 + k0 / fps)})"); time.sleep(5 if k0 else 0)
for k in range(k0, n):
    t = t0 + k / fps
    c.lua(f"openspace.time.setTime({simtime(t)!r})")
    c.lua(f"openspace.navigation.setNavigationState({nav(t)})")
    before = set(glob.glob(shotroot + "/*/*.png"))
    time.sleep(0.05)
    c.lua("openspace.takeScreenshot()")
    for _ in range(400):
        new = set(glob.glob(shotroot + "/*/*.png")) - before
        if new:
            f = new.pop(); sz = -1
            while os.path.getsize(f) != sz: sz = os.path.getsize(f); time.sleep(0.03)
            shutil.move(f, os.path.join(out, f"f{k:05d}.png")); break
        time.sleep(0.02)
    else:
        raise RuntimeError(f"no screenshot for frame {k}")
    if k % 100 == 0: print(k, n, f"{(time.time() - tstart) / (k - k0 + 1):.2f} s/frame", flush=True)
print("frames", n, "->", out, f"{(time.time() - tstart) / max(1, n - k0):.2f} s/frame")
