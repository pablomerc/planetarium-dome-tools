"""Subsample the halo-0 DM cutout, centre it, convert to physical Mpc, compute adaptive smoothing lengths."""
import numpy as np, h5py, sys, os
from scipy.spatial import cKDTree
H = 0.6774
NSUB = int(sys.argv[1]) if len(sys.argv) > 1 else 8_000_000
D = os.path.expanduser("~/data_scratch/tng")
cat = np.load(os.path.join(D, "subhalos.npz")) if os.path.exists(os.path.join(D, "subhalos.npz")) else None
with h5py.File(os.path.join(D, "halo0_dm.hdf5"), "r") as f:
    X = f["PartType1/Coordinates"][:]
N = len(X)
rng = np.random.default_rng(1)
idx = rng.choice(N, NSUB, replace=False)
centre = np.array([43718.8125, 48813.640625, 147594.953125])  # GroupPos of TNG300-1 halo 0 (kpc/h)
x = ((X[idx] - centre) / H / 1000.0).astype(np.float32)  # Mpc
tree = cKDTree(x)
d, _ = tree.query(x, k=33, workers=16)
h = d[:, -1].astype(np.float32)  # 32nd-neighbour distance
w = np.float32(N / NSUB)  # each sample represents w particles
np.savez(os.path.join(D, "dm_sub.npz"), x=x, h=h, w=w)
print("N", N, "sub", NSUB, "h pct", np.percentile(h, [1, 50, 99]), "extent", np.abs(x).max(0))
