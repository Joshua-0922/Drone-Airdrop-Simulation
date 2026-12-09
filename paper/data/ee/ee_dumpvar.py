"""exp_082 addendum check (before fitting / evaluating the refit arms): variance of e (miss), a (nominal predicted landing
point at release - target) and m = e - a in the training dumps of each condition (F = exp_079 dumps, NW / W = exp_082).
Only the dumps are read (no evaluation outcome). CPU: ~/yoonho_ws/env_isaaclab/bin/python ee_dumpvar.py [COND ...]"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, f"{HERE}/../ea")
import ea_check  # noqa: E402

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
DIRS = {"F": f"{OUT}/ea/dump", "NW": f"{OUT}/ee/dump/NW", "W": f"{OUT}/ee/dump/W"}
res = {}
for c in (sys.argv[1:] or DIRS):
    for p in ("s1", "s2", "s4"):
        R = []
        for h in ("a", "b"):
            fn = f"{DIRS[c]}/{p}/v3_s1{h}.npz"
            if not os.path.exists(fn):
                break
            d = dict(np.load(fn))
            for n, s, E in ea_check.episodes(d)[0]:
                R.append(np.r_[d["miss"][E, n], d["pred_nom_rel"][E - 1, n]])
        if len(R) == 0:
            continue
        X = np.array(R)
        e, a = X[:, :2], X[:, 2:]
        m = e - a
        res[f"{c}/{p}"] = dict(n=len(X), med_e=float(np.median(np.linalg.norm(e, axis=1))),
                               var_e=float(e.var(0).sum()), var_a=float(a.var(0).sum()), var_m=float(m.var(0).sum()),
                               mean_e=[round(float(v), 4) for v in e.mean(0)], mean_a=[round(float(v), 4) for v in a.mean(0)],
                               cov_am=float(sum(np.cov(a[:, i], m[:, i])[0, 1] for i in (0, 1))))
        print(c, p, json.dumps(res[f"{c}/{p}"]))
json.dump(res, open(f"{HERE}/dump_var.json", "w"), indent=1)
