"""evenness.py dir [step] [n]: mean abs frame-to-frame difference on downscaled frames; flags repeats/jumps."""
import sys, glob, cv2, numpy as np
fs = sorted(glob.glob(sys.argv[1] + "/f*.png")); step = int(sys.argv[2]) if len(sys.argv) > 2 else 1
a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; b = int(sys.argv[4]) if len(sys.argv) > 4 else len(fs)
prev, d = None, []
for f in fs[a:b:step]:
    im = cv2.resize(cv2.imread(f, cv2.IMREAD_GRAYSCALE), (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32)
    if prev is not None: d.append(np.abs(im - prev).mean())
    prev = im
d = np.array(d); med = np.median(d[d > 0.02]) if (d > 0.02).any() else 0
rep = (d < 0.15 * med).sum() if med else 0
print(f"{sys.argv[1]} [{a}:{b}:{step}] n={len(d)} median diff={med:.3f} repeats(<15% med)={rep} max/med={d.max()/max(med,1e-9):.1f}")
