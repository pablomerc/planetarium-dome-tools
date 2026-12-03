"""playback.py: strip createPath lines from a recording and play it back frame-locked at 30 fps,
moving the frames into <outdir> as f00000.png...  usage: playback.py rec.osrectxt outdir"""
import sys, time, glob, os, shutil
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
from osctl import OS
rec, out = sys.argv[1], sys.argv[2]
play = rec.replace(".osrectxt", "_play.osrectxt")
open(play, "w").writelines(l for l in open(rec) if "pathnavigation.createPath" not in l)
os.makedirs(out, exist_ok=True)
c = OS()
shotroot = os.path.dirname(c.lua("return openspace.absPath('${SCREENSHOTS}')")['1'])
before = set(glob.glob(shotroot + "/*/*.png"))
c.lua(f"openspace.sessionRecording.startPlayback('{play}', false, true, 30)", ret=False)
time.sleep(3)
while c.lua("return openspace.sessionRecording.isPlayingBack()")['1']:
    time.sleep(2)
time.sleep(2)
new = sorted(set(glob.glob(shotroot + "/*/*.png")) - before)
for i, f in enumerate(new):
    shutil.move(f, os.path.join(out, f"f{i:05d}.png"))
print("frames", len(new), "->", out)
