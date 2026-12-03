import sys, time, math, json
sys.path.insert(0, sys.argv[1])
from osctl import OS
c = OS()
d0 = [11709014.56, 3399962.60, 19928601.99]
r = math.sqrt(sum(x*x for x in d0)); u = [x/r for x in d0]
up = [-0.835, -0.177, 0.521]
for d in [3e7, 1e12, 1e17, 3e20, 3e22, 3e24, 3e25]:
    p = [x*d for x in u]
    st = "{Anchor='Earth', Position={%r,%r,%r}, Up={%r,%r,%r}}" % (*p, *up)
    c.lua(f"openspace.navigation.setNavigationState({st})", ret=False)
    time.sleep(2.5)
    c.lua("openspace.takeScreenshot()", ret=False)
    time.sleep(1.5)
    print("shot", d, flush=True)
