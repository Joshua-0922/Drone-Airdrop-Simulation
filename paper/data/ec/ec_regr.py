"""exp_083 (E-C) regression check: L0 s1 seed 6000 re-run now vs the stored E-A (non-synced, key-aligned) and E-0 (synced,
slot order) files. Prints per-field max |difference| over the 200 episodes. CPU: env_isaaclab python ec_regr.py"""
import json
import os

import numpy as np

O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
F = ("landed", "release_impact_err", "deliver_time_s", "release_speed_xy", "release_alt")


def rows(f, how):
    r = json.load(open(f))["episodes"]
    if how == "key":
        k = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        o = sorted(range(200), key=k.__getitem__)
    else:
        o = list(np.argsort(r["slot"]))
    return {x: np.array([np.nan if v is None else float(v) for v in r[x]])[o] for x in F}


for new, old, how in ((f"{O}/ec/regr/L0n_s1_s6000.json", f"{O}/ea/eval/L0_s1_s6000.json", "key"),
                      (f"{O}/ec/regr/L0y_s1_s6000.json", f"{O}/e0/eval/L0_s1_s6000.json", "slot")):
    a, b = rows(new, how), rows(old, how)
    d = {x: float(np.nanmax(np.abs(a[x] - b[x]))) if np.any(np.isfinite(a[x] - b[x])) else 0.0 for x in F}
    nan_same = all(np.array_equal(np.isnan(a[x]), np.isnan(b[x])) for x in F)
    print(os.path.basename(new), how, "max|diff|", d, "nan pattern same:", nan_same,
          "median new/old %.4f/%.4f" % (np.nanmedian(np.where(a["landed"] > 0.5, a["release_impact_err"], np.nan)),
                                         np.nanmedian(np.where(b["landed"] > 0.5, b["release_impact_err"], np.nan))))
