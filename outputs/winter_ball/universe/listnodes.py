import sys, re
sys.path.insert(0, sys.argv[1])
from osctl import OS
c = OS()
n = c.lua("return openspace.sceneGraphNodes()")['1']
names = list(n.values()) if isinstance(n, dict) else n
print(len(names))
for pat in ['Sloan|SDSS|Tully|2MASS|6dF|2dF|Cluster|Abell|Quasar|Background|CMB|Desi|DESI|MilkyWay|Galax|Void|Super|Local',
            'Satell|Starlink|GPS|Station|Debris|Trail$', 'Label$']:
    m = [x for x in names if re.search(pat, x)]
    print(pat, len(m), m[:60])
