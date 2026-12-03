"""Act I (home) of the Winter Ball dome show: Stellarium passes, composited later by compose_act1.py.
Global frame index f at 30 fps. Passes:
  city  : f 0..3899   Bortle 8 (real Cambridge sky)
  dark  : f 2400..5399 Bortle 1 (city 'turned off')
  lines : f 3900..5399 Bortle 1 + Orion/Taurus/Gemini lines, labels, art
Time (UTC, Dec 4-5 2026; EST = UTC-5), piecewise linear in f:
  f    0 -> 1200 : 21:00 -> 21:45  (sunset over the Charles, 4:00-4:45 pm)
  f 1200 -> 2400 : 21:45 -> 22:30  (twilight, Saturn appears)
  f 2400 -> 3900 : 22:30 -> 00:30  (full dark; 'turn off Cambridge')
  f 3900 -> 5400 : 00:30 -> 03:00  (Orion, Taurus, Gemini; 7:30-10 pm EST)
  f 5400 -> 6600 : 03:00 -> 04:30  (Geminids; sky matches the meteor layer radiant to ~30 min)
"""
import os
KNOTS = [(0, "2026-12-04T21:00:00"), (1200, "2026-12-04T21:45:00"), (2400, "2026-12-04T22:30:00"),
         (3900, "2026-12-05T00:30:00"), (5400, "2026-12-05T03:00:00"),
         (6600, "2026-12-05T04:30:00")]
COMMON = r"""
core.setGuiVisible(false); core.setTimeRate(0); core.setSkyCulture("modern");
core.setProjectionMode("ProjectionFisheye"); core.setDiskViewport(true); StelMovementMgr.zoomTo(180, 0);
StarMgr.setFlagLabels(false); NebulaMgr.setFlagShow(false); NebulaMgr.setFlagHints(false);
SolarSystem.setFlagLabels(true); SolarSystem.setLabelsAmount(3); SolarSystem.setFlagOrbits(false);
GridLinesMgr.setFlagGridlines(false); MilkyWay.setFlagShow(true); MilkyWay.setIntensity(1.3);
StelSkyDrawer.setFlagLuminanceAdaptation(false);
StelSkyDrawer.setAbsoluteStarScale(1.6); StelSkyDrawer.setRelativeStarScale(1.25);
core.setObserverLocation(-71.09, 42.36, 10, 0, "Cambridge MA", "Earth");
LandscapeMgr.setCurrentLandscapeID("harvard_bridge", 0); LandscapeMgr.setFlagLandscape(true);
LandscapeMgr.setFlagAtmosphere(true); LandscapeMgr.setFlagFog(false); LandscapeMgr.setFlagCardinalPoints(false);
ConstellationMgr.setFlagLines(false); ConstellationMgr.setFlagLabels(false); ConstellationMgr.setFlagArt(false);
core.moveToAltAzi(89.99, 0, 0);
"""
PASSES = {
  "city":  (0, 3900, "core.setBortleScaleIndex(8);"),
  "dark":  (2400, 5400, "core.setBortleScaleIndex(1); SolarSystem.setLabelsAmount(0);"),
  "dark2": (5400, 6600, "core.setBortleScaleIndex(1); SolarSystem.setLabelsAmount(0);"),   # Geminids beat (meteor layer composited on top)
  "lines": (3900, 5400, """core.setBortleScaleIndex(1); SolarSystem.setLabelsAmount(0);
ConstellationMgr.setFlagIsolateSelected(true);
ConstellationMgr.selectConstellation("Orion"); ConstellationMgr.selectConstellation("Taurus"); ConstellationMgr.selectConstellation("Gemini");
ConstellationMgr.setFlagLines(true); ConstellationMgr.setFlagLabels(true); ConstellationMgr.setFlagArt(true);
ConstellationMgr.setArtIntensity(0.35); ConstellationMgr.setFontSize(34);"""),
}
X = int(os.environ.get("FPSX", "1"))          # 2 -> native 60 fps (rough cut 5): every frame index doubled
OUT = "show" if X == 1 else f"show{30 * X}"
def script(name, f0, f1, setup):
    knots = ",".join(f'[{f * X},"{t}"]' for f, t in KNOTS)
    f0, f1 = f0 * X, f1 * X
    return f"""// act1 pass {name}: frames {f0}..{f1-1}
try {{
{COMMON}
{setup}
var K = [{knots}]; var J = [];
for (var k = 0; k < K.length; k++) {{ core.setDate(K[k][1], "utc"); J.push(core.getJDay()); }}
function jd(f) {{ for (var k = 0; k < K.length - 1; k++) if (f <= K[k+1][0]) return J[k] + (J[k+1]-J[k]) * (f-K[k][0]) / (K[k+1][0]-K[k][0]); return J[J.length-1]; }}
core.setJDay(jd({f0})); core.wait(4);
var D = "/home/echickle/opt/stellarium/scratch/{OUT}/{name}/";
for (var f = {f0}; f < {f1}; f++) {{
  core.setJDay(jd(f)); core.wait(0.02);
  var s = "" + f; while (s.length < 5) s = "0" + s;
  core.screenshot("f" + s, false, D, true, "png");
  if (f % (300 * {X}) == 0) core.output("frame " + f + " " + core.getDate());
}}
core.output("DONE");
}} catch (e) {{ core.output("ERR " + e); }}
core.quitStellarium();
"""
for n, (f0, f1, setup) in PASSES.items():
    os.makedirs(f"/home/echickle/opt/stellarium/scratch/{OUT}/{n}", exist_ok=True)
    open(f"/home/echickle/opt/stellarium/scripts/act1_{n}" + ("" if X == 1 else f"_{30 * X}") + ".ssc", "w").write(script(n, f0, f1, setup))
    print(n, f0, f1)
