"""exp_084 (E-D1) dry-run check: the 0-update RL residual checkpoint vs the base policy, episode by episode
(seed 1000 x 50; non-synced aligned by (payload_bc_scale, release_delay), synced by slot). CPU."""
import json
import os
import sys

import numpy as np

O = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/yoonho_ws/isaac_verify_restore/out/ed/dry")
F = ("landed", "release_impact_err", "deliver_time_s", "release_speed_xy", "release_alt")


def rows(f, how):
    r = json.load(open(f))["episodes"]
    n = len(r["landed"])
    if how == "n":
        k = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        o = sorted(range(n), key=k.__getitem__)
    else:
        o = list(np.argsort(r["slot"]))
    return {x: np.array([np.nan if v is None else float(v) for v in r[x]])[o] for x in F}, n


ok = True
for s in ("n", "y"):
    (a, na), (b, nb) = rows(f"{O}/L0{s}_s1000.json", s), rows(f"{O}/RL0{s}_s1000.json", s)
    same = na == nb and all(np.array_equal(a[x], b[x], equal_nan=True) for x in F)
    ok &= same
    med = lambda d: np.nanmedian(np.where(d["landed"] > 0.5, d["release_impact_err"], np.nan))  # noqa: E731
    print(f"{'synced' if s == 'y' else 'non-synced'}: n {na}/{nb}, episode-identical {same}, "
          f"median L0 {med(a):.4f} RL0 {med(b):.4f}, delivered {int(a['landed'].sum())}/{int(b['landed'].sum())}")
print("ALL IDENTICAL" if ok else "DIFFERENT")
