"""Download data for the TNG cluster fly-through.
1) DM particle coordinates of TNG300-1 FoF halo 0 (snap 99) -> halo0_dm.hdf5
2) Catalogue of subhalos with M*>1e8 Msun/h within +-10 Mpc/h of the cluster -> subhalos.npz
"""
import sys, json, numpy as np, os
from concurrent.futures import ThreadPoolExecutor
import tngapi as t
SIM = "TNG300-1"; HALO = 0; R = 10000.0; MSTAR = 0.01
what = sys.argv[1] if len(sys.argv) > 1 else "all"
if what in ("dm", "all"):
    out = os.path.join(t.DL, "halo0_dm.hdf5")
    if not os.path.exists(out):
        t.get(f"{SIM}/snapshots/99/halos/{HALO}/cutout.hdf5?dm=Coordinates", "halo0_dm.hdf5")
    print("dm done", os.path.getsize(out)/1e6, "MB")
if what in ("cat", "all"):
    info = t.get(f"{SIM}/snapshots/99/halos/{HALO}/info.json")
    c = info["GroupPos"]
    q = "&".join(f"pos_{a}__gt={c[i]-R}&pos_{a}__lt={c[i]+R}" for i, a in enumerate("xyz"))
    lst = t.get(f"{SIM}/snapshots/99/subhalos/?{q}&mass_stars__gt={MSTAR}&limit=10000")
    ids = [r["id"] for r in lst["results"]]
    print("n subhalos", len(ids), "count", lst["count"])
    keys = ["id","grnr","pos_x","pos_y","pos_z","mass","mass_stars","mass_gas","sfr","halfmassrad_stars",
            "stellarphotometrics_g","stellarphotometrics_r","stellarphotometrics_i","stellarphotometrics_u","primary_flag"]
    def one(i):
        for k in range(4):
            try:
                d = t.get(f"{SIM}/snapshots/99/subhalos/{i}/")
                return [d[k] for k in keys]
            except Exception as e:
                err = e
        raise err
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(one, ids))
    arr = np.array(rows, dtype=float)
    np.savez(os.path.join(t.DL, "subhalos.npz"), keys=np.array(keys), data=arr,
             center=np.array(c), r200=info["Group_R_Crit200"], m200=info["Group_M_Crit200"])
    print("cat saved", arr.shape)
