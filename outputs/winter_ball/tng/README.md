# TNG cluster fly-through (Winter Ball dome show)

A 40 s fulldome fly-through: we dive along a filament into the most massive galaxy cluster in
IllustrisTNG300-1, pass 0.3 Mpc from the central galaxy, and exit out the far side.

**Simulation credit:** IllustrisTNG Collaboration, Nelson et al. 2019 (TNG300-1, z = 0, snapshot 99).

## Halo
- TNG300-1 FoF group 0, snapshot 99 (z = 0). M200c = 1.54e15 Msun, R200c = 2.43 Mpc (Coma-like).
- 11,748 subhalos in the FoF group; 1,464 with M* > 1.5e8 Msun, 326 with M* > 1e10 Msun.
  BCG M* = 7.8e12 Msun.
- Chosen over TNG100-1 halo 0 (3.8e14 Msun) because it is a true rich cluster.

## Output
- Frames: `~/opt/tng_frames/cluster/f%05d.png`, 1200 frames, 2048x2048, 30 fps, 180-degree
  equidistant fisheye (top = dome front). The direction of travel is 35 degrees above the front horizon.
- `tng_cluster.mp4` (libx264 crf 17), `tng_cluster_720.mp4` (preview), `tng_cluster_contact.jpg`.
- 2 s smoothstep fades from and to black at the start and end.

## What is drawn
- **Haze:** an 8M-particle random subsample of the cluster's 41.9M DM particles, each splatted as a
  Gaussian with its 32-nearest-neighbour smoothing length. Haze plus the filaments, which come from
  the masses of the subhalos outside the cluster FoF, each a 0.45 Mpc blob. Log-scaled through a
  black-blue-purple-white map.
- **Galaxies:** 4,355 subhalos with M* > 1e8 Msun/h within +-10 Mpc/h (comoving) of the cluster.
  Each is a core plus a glow sprite sized by the stellar half-mass radius (capped at 25 kpc).
  Flux goes as L_r^0.8 / D^2. Colour comes from g-r and runs from blue-white to gold.
  Each frame is a 3-sample motion blur (180-degree shutter). The splatter interpolates between
  half-octave kernel sizes so big sprites do not pop in size (max frame-to-frame mean change 1.5/255).
- **Path:** the camera enters along the densest filament direction found in the galaxy distribution.
  The path has a gentle parabolic curve, and speed slows near the core (v ~ (r+0.5 Mpc)^0.85) and eases at both ends.

## Re-render
```
cd ~/projects/planetarium-dome-tools/outputs/winter_ball/tng
PY=~/projects/planetarium-dome-tools/.venv/bin/python   # needs numpy, scipy, cv2, h5py
$PY fetch_data.py            # ~1.1 GB into ~/data_scratch/tng (API key read from ~/.config/tng/api_key)
$PY -I prep_dm.py 8000000    # subsample + smoothing lengths -> dm_sub.npz
$PY render_cluster.py --test --size 512 --frames 90 450 600 760 1100   # stills -> tests/
$PY render_cluster.py --all --size 2048 --procs 20   # ~38 min on oreo with 22 procs (CPU only); skips existing frames
./encode.sh                  # mp4s + contact sheet
```
The look is controlled by the constants at the top of `render_cluster.py` (HAZE_*, FIL_GAIN, GAL_*).
Delete the existing frames before re-rendering, because frames already on disk are skipped.

Files: `tngapi.py` (API helper), `fetch_data.py`, `prep_dm.py`, `render_cluster.py`, `encode.sh`.
