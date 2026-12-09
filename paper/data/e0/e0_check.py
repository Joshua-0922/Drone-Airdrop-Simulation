"""exp_080 (E-0) record checks. CPU: ~/yoonho_ws/env_isaaclab/bin/python e0_check.py <mode> ...

  regr OLD.json NEW.json          every episode field of OLD identical in NEW; NEW-only fields listed
  ident JSON [...]                released episodes: max |resid_rel - (pred_gate - pred_nom)| (along/left),
                                  max |resid_rel|, share of resid == 0; a two-path arm should give ~0 / >0,
                                  an obs-only arm pred_gate == pred_nom and resid != 0, L0 resid == 0
  pair NEW.json OLD_SY.json       episode-level equality on the common fields (re-run vs exp_070 SY_* file)
"""
import json
import sys

import numpy as np


def ep(f):
    return json.load(open(f))["episodes"]


def arr(x):
    return np.array([np.nan if v is None else v for v in x], float)


def regr(a, b):
    A, B = ep(a), ep(b)
    same = {k: A[k] == B.get(k) for k in A}
    print(json.dumps({"old_fields_identical": all(same.values()), "differing": [k for k, v in same.items() if not v],
                      "new_only": sorted(set(B) - set(A))}))


def ident(f):
    r = ep(f)
    rel = np.array(r["released"], bool)
    out = {"file": f.split("/")[-1], "released": int(rel.sum())}
    for c in ("along", "left"):
        d = arr(r[f"resid_rel_{c}"]) - (arr(r[f"pred_gate_{c}"]) - arr(r[f"pred_nom_{c}"]))
        out[f"max_abs_resid_minus_gate_nom_{c}"] = float(np.nanmax(np.abs(d[rel])))
        out[f"max_abs_gate_minus_nom_{c}"] = float(np.nanmax(np.abs((arr(r[f"pred_gate_{c}"]) - arr(r[f"pred_nom_{c}"]))[rel])))
        out[f"max_abs_resid_{c}"] = float(np.nanmax(np.abs(arr(r[f"resid_rel_{c}"])[rel])))
    nr = np.hypot(arr(r["resid_rel_x"]), arr(r["resid_rel_y"]))[rel]
    out["share_resid_zero"] = float((nr == 0).mean())
    out["norm_xy_vs_track_max_diff"] = float(np.nanmax(np.abs(nr - np.hypot(arr(r["resid_rel_along"]), arr(r["resid_rel_left"]))[rel])))
    print(json.dumps(out))
    return out


def pair(new, old):
    A, B = ep(new), ep(old)
    common = sorted(set(A) & set(B))
    diff = [k for k in common if A[k] != B[k]]
    print(json.dumps({"file": new.split("/")[-1], "common_fields": len(common), "differing": diff, "identical": not diff}))
    return not diff


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "regr":
        regr(*args)
    elif mode == "ident":
        for f in args:
            ident(f)
    elif mode == "pair":
        pair(*args)
    else:
        raise SystemExit(__doc__)
