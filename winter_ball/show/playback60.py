"""playback60.py: play a prepared (smooth60.py) recording back frame-locked at <fps>, moving frames to <outdir>.
usage: playback60.py rec_play60.osrectxt outdir [fps=60]"""
import sys, time, glob, os, shutil
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
from osctl import OS
play, out = sys.argv[1], sys.argv[2]
fps = int(sys.argv[3]) if len(sys.argv) > 3 else 60
os.makedirs(out, exist_ok=True)
c = OS()
shotroot = os.path.dirname(c.lua("return openspace.absPath('${SCREENSHOTS}')")['1'])
for n in ['2dF']:
    c.lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)", ret=False)
# warm-up: play the prelude + first 0.3 s in real time (no screenshots), so the camera sits at the first
# pose with the right sim time while globe/planet textures load (otherwise the first frames show grey planets)
L = open(play).read().splitlines(); warm = play.replace(".osrectxt", "_warm.osrectxt")
open(warm, "w").write("\n".join([L[0]] + [l for l in L[1:] if float(l.split()[1]) <= 0.3]) + "\n")
c.lua(f"openspace.sessionRecording.startPlayback('{warm}', false, true)", ret=False)
time.sleep(2)
while c.lua("return openspace.sessionRecording.isPlayingBack()")['1']: time.sleep(1)
time.sleep(20)
before = set(glob.glob(shotroot + "/*/*.png"))
t0 = time.time()
c.lua(f"openspace.sessionRecording.startPlayback('{play}', false, true, {fps})", ret=False)
time.sleep(3)
while c.lua("return openspace.sessionRecording.isPlayingBack()")['1']:
    time.sleep(5)
    print(len(set(glob.glob(shotroot + "/*/*.png")) - before), "frames", f"{time.time() - t0:.0f} s", flush=True)
time.sleep(3)
new = sorted(set(glob.glob(shotroot + "/*/*.png")) - before)
for i, f in enumerate(new):
    shutil.move(f, os.path.join(out, f"f{i:05d}.png"))
print("frames", len(new), "->", out, f"{time.time() - t0:.0f} s")
