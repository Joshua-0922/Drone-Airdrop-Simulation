"""exp_058 tables: pooled (3 L0 x 3 eval seeds) and per-L0 CEP50 for every arm under /tmp/abl10/eval.

Same definitions as _agg_table1.py: error statistics over DELIVERED episodes, success and delivery
rates over all episodes; the eval seed set {3000,4000,5000} is asserted per L0.
"""
import glob, json, re, sys
import numpy as np

E = "/tmp/abl10/eval"
ARMS = [("L0", "/tmp/grus8/pool/L0_{t}_dr1.0_s*.json"), ("RMR", "/tmp/hand9/eval/HAND_{t}_dr1.0_s*.json")] + [
    (a, E + "/" + a + "_{t}_s*.json") for a in sys.argv[1:] or
    "GATE OBSPATH DRIFT_g1 DRIFT_g0.5 OBS NOGI H64 H256 SEED1 SEED2 N30_k0 N30_k1 N30_k2 N100_k0 N100_k1 N100_k2 "
    "N100u N300 N1000".split()]


def load(pat):
    files = sorted(glob.glob(pat))
    seeds = {int(re.search(r"_s(\d+)\.json$", f)[1]) for f in files}
    assert seeds == {3000, 4000, 5000}, f"{pat}: seeds {sorted(seeds)}"
    e, land = [], []
    for f in files:
        r = json.load(open(f))["episodes"]
        m = np.asarray(r["landed"], bool)
        land.append(m); e.append(np.asarray(r["release_impact_err"], float)[m])
    return np.concatenate(e), np.concatenate(land)


print("| arm | n | CEP50 | CEP90 | succ@0.5 | delivery | s1 | s2 | s4 | vs L0 | vs RMR |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
ref = {}
for name, pat in ARMS:
    try:
        per = [load(pat.format(t=t)) for t in ("s1", "s2", "s4")]
    except AssertionError as x:
        print(f"| {name} | INCOMPLETE {x} |"); continue
    e = np.concatenate([p[0] for p in per]); land = np.concatenate([p[1] for p in per])
    c50 = float(np.median(e)); ref.setdefault(name, c50)
    d = lambda k: f"{100 * (c50 / ref[k] - 1):+.1f}%" if k in ref and k != name else "-"  # noqa: E731
    print(f"| {name} | {len(land)} | {c50:.3f} | {np.percentile(e, 90):.3f} | {100 * (e <= 0.5).sum() / len(land):.1f}% | "
          f"{100 * land.mean():.1f}% | " + " | ".join(f"{np.median(p[0]):.3f}" for p in per) + f" | {d('L0')} | {d('RMR')} |")
