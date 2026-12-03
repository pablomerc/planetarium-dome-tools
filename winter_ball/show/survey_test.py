"""survey_test.py: stills of the cosmic-web view with different survey layers, to find the bright stripe."""
import sys, math, time
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/winter_ball/show")
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
import perform as P
from snap import snap
P.lua("openspace.time.setPause(true)"); P.lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
dirn = [-4 * P.KPC, 0.0, 22 * P.KPC]; r0 = math.sqrt(sum(x * x for x in dirn)); u = [x / r0 for x in dirn]
combos = {"all": P.SURVEYS, "no2dF": [s for s in P.SURVEYS if s != '2dF'],
          "no2dF6dF": [s for s in P.SURVEYS if s not in ('2dF', '6dF')], "only2dF": ['2dF'], "only6dF": ['6dF']}
for rM in (20, 100, 300):
    nv = P.nav('MilkyWayVolume', [x * rM * P.MPC for x in u], [1, 0, 0])
    for name, on in combos.items():
        for n in P.SURVEYS:
            a = 1.0 if n in on else 0.0
            P.lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if a else 'false'})")
            P.lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {a})")
        snap(P.c, nv, f"/home/echickle/opt/openspace/frames/surveytest/r{rM}_{name}.png", settle=3)
        print("shot", rM, name, flush=True)
