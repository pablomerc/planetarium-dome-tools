"""Frame-by-frame fly-out: set camera + survey opacity, take screenshot, wait until saved.
usage: render_frames.py <here> <outdir> <nframes> <d_start_m> <d_end_m>"""
import sys, time, math, glob, os, shutil
sys.path.insert(0, sys.argv[1])
from osctl import OS
out, N, d0, d1 = sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
os.makedirs(out, exist_ok=True)
c = OS()
shotdir = c.lua("return openspace.absPath('${SCREENSHOTS}')")['1']
v = [11709014.56, 3399962.60, 19928601.99]; r = math.sqrt(sum(x*x for x in v)); u = [x/r for x in v]
up = [-0.835, -0.177, 0.521]
SURVEYS = ['SloanDigitalSkySurvey', '2MASS', '6dF', '2dF', 'TullyGalaxies', 'TullyGalaxiesImages', 'Abell', 'Quasars']
def ramp(d, lo, hi):  # 0 at d<=lo, 1 at d>=hi, log-smooth
    t = (math.log10(d) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    t = min(1, max(0, t)); return t*t*(3-2*t)
def nshots(): return len(glob.glob(os.path.join(shotdir, '*.png')))
for i in range(N):
    if os.path.exists(os.path.join(out, f"f{i:05d}.png")): continue   # resume after a crash
    s = i / (N - 1); s = s*s*(3-2*s)                       # ease in/out
    d = d0 * (d1/d0) ** s
    a = ramp(d, 3e21, 3e22)
    for n in SURVEYS:
        c.lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if a > 0 else 'false'})", ret=False)
        c.lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {a:.4f})", ret=False)
    p = [x*d for x in u]
    c.lua("openspace.navigation.setNavigationState({Anchor='Earth', Position={%r,%r,%r}, Up={%r,%r,%r}})" % (*p, *up), ret=False)
    c.lua("return 1")                                       # sync: wait for commands to apply
    k = nshots()
    c.lua("openspace.takeScreenshot()", ret=False)
    t0 = time.time()
    while nshots() <= k and time.time() - t0 < 20: time.sleep(0.02)
    time.sleep(0.05)
    f = max(glob.glob(os.path.join(shotdir, '*.png')), key=os.path.getmtime)
    shutil.move(f, os.path.join(out, f"f{i:05d}.png"))
    if i % 30 == 0: print(f"frame {i}/{N} d={d:.2e} m surveys={a:.2f}", flush=True)
print("done")
