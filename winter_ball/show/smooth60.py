"""smooth60.py: prepare a *_play.osrectxt for native high-fps frame-locked playback (rough cut 5, Dec 3).

The recordings were rendered at ~150 fps while the camera (setNavigationState) and sim time (setTime)
were driven by ~60 Hz scripts, so the camera keyframes form a staircase (runs of identical poses).
Played back at 30 fps that is invisible; at 60 fps it shows as repeated/uneven steps. Here:
  * camera keyframes: drop repeats (keep the first appearance of each pose), lightly smooth the
    timestamps inside continuous chains (gaps > 50 ms = holds are left alone);
  * setTime scripts: replaced by a resampled stream on the output frame grid;
  * setNavigationState scripts: dropped (the camera keyframes carry the same poses);
  * everything else (trail/survey toggles, pauses...) unchanged.
OpenSpace then interpolates between keyframes itself (incl. path segments, anchor changes).

usage: smooth60.py in_play.osrectxt out.osrectxt [fps=60]
"""
import sys
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
fps = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
lines = open(src).read().splitlines()
header, cams, scripts, times = [], [], [], []
for l in lines:
    if l.startswith("camera"):
        cams.append(l)
    elif l.startswith("script"):
        p = l.split(" ", 4); s = p[4].strip()
        if "time.setTime(" in s and s.count("openspace.") == 1:
            try:
                times.append((float(p[1]), float(s[s.index("(") + 1:s.rindex(")")]))); continue
            except ValueError:
                pass                          # string time ('2026 DEC ...'): keep as a normal script
        if "setNavigationState" in s and s.count("openspace.") == 1:
            continue
        scripts.append((float(p[1]), l))
    else:
        header.append(l)

def smooth_chain(t, w=4):
    if len(t) < 3 * w: return t
    s = np.convolve(t, np.ones(w) / w, mode="valid"); o = t.copy()
    o[w // 2: w // 2 + len(s)] = s + (t[w // 2: w // 2 + len(s)] - s).mean()
    return o

# --- camera keyframes
ct = np.array([float(c.split()[1]) for c in cams])
key = [" ".join(c.split()[2:]) for c in cams]          # pose + flags + anchor (sim time field included)
pose = [" ".join(c.split()[3:]) for c in cams]          # pose only (ignore sim-time field for repeats)
keep = [0] + [i for i in range(1, len(cams)) if pose[i] != pose[i - 1]]
if keep[-1] != len(cams) - 1: keep.append(len(cams) - 1)    # keep the final hold
kt = ct[keep].copy()
# continuous chains: consecutive kept samples < 50 ms apart and same anchor
anch = [cams[i].split()[-1] for i in keep]
start = 0
for i in range(1, len(kt) + 1):
    if i == len(kt) or kt[i] - kt[i - 1] > 0.05 or anch[i] != anch[i - 1]:
        kt[start:i] = smooth_chain(kt[start:i]); start = i
kt = np.maximum.accumulate(kt)
newcams = []
for j, i in enumerate(keep):
    p = cams[i].split(); p[1] = repr(float(kt[j])); newcams.append((float(kt[j]), " ".join(p)))

# --- sim time: dedupe, then resample on the frame grid
out_times = []
if times:
    tt = np.array([a for a, _ in times]); tv = np.maximum.accumulate(np.array([b for _, b in times]))
    k = [0] + [i for i in range(1, len(tv)) if tv[i] != tv[i - 1]]
    tt, tv = tt[k], tv[k]
    t0, t1 = tt[0], max(tt[-1], ct[-1])
    grid = np.arange(np.ceil(t0 * fps) / fps, t1 + 1e-9, 1 / fps) - 0.25 / fps   # just before each frame
    grid = grid[grid >= t0]
    for g, v in zip(grid, np.interp(grid, tt, tv)):
        out_times.append((float(g), f"script {g!r} {float(v)!r} 1 openspace.time.setTime({float(v)!r})"))

# --- prelude: the state perform.py set up before startRecording (it was never recorded; the 30 fps
#     playback inherited it because perform and playback ran in the same OpenSpace session)
sim0 = float(cams[0].split()[2])
pre = ["openspace.time.setPause(true)", f"openspace.time.setTime({sim0!r})"]
for n in ['2dF', 'SloanDigitalSkySurvey', '2MASS', '6dF', 'TullyGalaxies', 'TullyGalaxiesImages', 'Abell', 'Quasars']:
    pre.append(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")   # perform.surveys(0)
if any("Trail.Renderable" in l for _, l in scripts):                                        # act2b4: trails(0)
    for n in ['Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune']:
        pre.append(f"openspace.setPropertyValueSingle('Scene.{n}Trail.Renderable.Enabled', false)")
        pre.append(f"openspace.setPropertyValueSingle('Scene.{n}Trail.Renderable.Opacity', 0)")
pre = [(-1.0, f"script 0 {sim0!r} 1 {x}") for x in pre]
body = sorted(pre + newcams + scripts + out_times, key=lambda x: x[0])
fixed = [l for _, l in body]
open(dst, "w").write("\n".join(header + fixed) + "\n")
print(f"{src}: cams {len(cams)} -> {len(newcams)}, setTime {len(times)} -> {len(out_times)}, "
      f"other scripts {len(scripts)}; dur {ct[-1]:.2f} s")
