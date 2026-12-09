"""exp_085 (G-1) regression: L0 s1 seed 6000 re-run now vs the reused synced files (F: e0/eval, NW: ee/eval), and
Cpa s1 seed 6000 re-run after play.py gained --const_residual_frame approach vs the first run, by slot."""
import json
import os

import numpy as np

O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
F = ("landed", "release_impact_err", "deliver_time_s", "miss_x", "miss_y", "pred_nom_x", "release_alt")
for new, old in ((f"{O}/g1/regr/F_L0_s1_s6000.json", f"{O}/e0/eval/L0_s1_s6000.json"),
                 (f"{O}/g1/regr/NW_L0_s1_s6000.json", f"{O}/ee/eval/NW_L0_s1_s6000.json"),
                 (f"{O}/g1/regr/Cpa_s1_s6000.json", f"{O}/g1/eval/Cpa_s1_s6000.json")):  # after the approach-frame code
    if not os.path.exists(new):
        continue
    a, b = (json.load(open(f))["episodes"] for f in (new, old))
    oa, ob = np.argsort(a["slot"]), np.argsort(b["slot"])
    same = all(np.array_equal(np.array(a[k], dtype=float)[oa], np.array(b[k], dtype=float)[ob], equal_nan=True)
               for k in F)
    print(os.path.basename(new), "episode-identical:", same)
