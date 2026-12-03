"""snap.py: set a navigation state and save one screenshot to a given path. Used to try out camera states."""
import sys, time, glob, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osctl import OS
def snap(c, nav_lua, out, settle=2.5):
    shot = c.lua("return openspace.absPath('${SCREENSHOTS}')")['1']
    if nav_lua: c.lua(f"openspace.navigation.setNavigationState({nav_lua})", ret=False)
    time.sleep(settle); k = len(glob.glob(shot + '/*.png'))
    c.lua("openspace.takeScreenshot()", ret=False)
    t0 = time.time()
    while len(glob.glob(shot + '/*.png')) <= k and time.time() - t0 < 10: time.sleep(0.1)
    time.sleep(0.3)
    f = max(glob.glob(shot + '/*.png'), key=os.path.getmtime); shutil.move(f, out)
