"""exp_084 (E-D1) regression: L0 s1 seed 6000 re-run before the evaluations vs the reused files
(non-synced: ea/eval, by scenario key; synced: e0/eval, by slot)."""
import json
import os

import numpy as np

O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
F = ("landed", "release_impact_err", "deliver_time_s", "release_alt", "release_speed_xy", "wind_speed", "payload_bc_scale", "release_delay")  # fields in both record formats
for new, old in ((f"{O}/ed/regr/L0n_s1_s6000.json", f"{O}/ea/eval/L0_s1_s6000.json"),
                 (f"{O}/ed/regr/L0y_s1_s6000.json", f"{O}/e0/eval/L0_s1_s6000.json")):
    a, b = (json.load(open(f))["episodes"] for f in (new, old))
    if "slot" in a and "slot" in b:
        oa, ob = np.argsort(a["slot"]), np.argsort(b["slot"])
    else:  # non-synced records carry no slot: order by the scenario key used in a3_agg.load
        key = lambda r: np.lexsort((np.round(r["release_delay"], 7), np.round(r["payload_bc_scale"], 7)))  # noqa: E731
        oa, ob = key(a), key(b)
    same = all(np.array_equal(np.array([np.nan if v is None else v for v in a[k]], float)[oa],
                              np.array([np.nan if v is None else v for v in b[k]], float)[ob], equal_nan=True) for k in F)
    print(os.path.basename(new), "episode-identical:", same)
