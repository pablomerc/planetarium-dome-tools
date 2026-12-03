"""Clean the OpenSpace scene for dome renders: no GUI/overlays/trails/labels/satellites; galaxy surveys on."""
import sys, re
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else ".")
from osctl import OS
c = OS()
n = c.lua("return openspace.sceneGraphNodes()")['1']
names = list(n.values()) if isinstance(n, dict) else n
off = [x for x in names if re.search(r'Trail$|Label$|Labels$|Satellites$|SpaceStations|LabelsImage', x)]
on = ['SloanDigitalSkySurvey', '2MASS', '6dF', '2dF', 'TullyGalaxies', 'TullyGalaxiesImages',
      'Abell', 'Quasars', 'MilkyWayVolume', 'MilkyWayGalaxyImage', 'LocalDwarfGalaxies']
for x in off:
    c.lua(f"openspace.setPropertyValueSingle('Scene.{x}.Renderable.Enabled', false)", ret=False)
for x in on:
    if x in names:
        c.lua(f"openspace.setPropertyValueSingle('Scene.{x}.Renderable.Enabled', true)", ret=False)
for p, v in [('Modules.CefWebGui.Visible', 'false'), ('Dashboard.IsEnabled', 'false'),
             ('RenderEngine.ShowLog', 'false'), ('RenderEngine.ShowVersion', 'false'),
             ('RenderEngine.ShowCamera', 'false')]:
    c.lua(f"openspace.setPropertyValueSingle('{p}', {v})", ret=False)
print("off:", len(off), "on:", [x for x in on if x in names])
print(c.lua("return openspace.time.UTC()"))
