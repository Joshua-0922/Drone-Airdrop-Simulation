"""Wind-regression arm tables: per-L0 and pooled metrics with paired differences.

usage: _windreg_agg.py DIR --seeds 1000 [--arms L0 RMR WIND_g1.0 ...] [--ref L0 RMR]

Reads DIR/{ARM}_{s1,s2,s4}_s{SEED}.json (eval_harness schema). Same definitions as
_agg_table1.py: error statistics over DELIVERED episodes, success and delivery rates over
all episodes. Paired differences use the episodes both arms delivered (the scenarios are
identical by construction, --paired_eval), with a paired percentile bootstrap.
"""
import argparse
import glob
import json
import os
import re

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("dir")
p.add_argument("--seeds", type=int, nargs="+", required=True)
p.add_argument("--arms", nargs="*", default=None)
p.add_argument("--ref", nargs="*", default=["L0", "RMR"])
p.add_argument("--l0s", nargs="+", default=["s1", "s2", "s4"])
p.add_argument("--boot", type=int, default=5000)
a = p.parse_args()

arms = a.arms or sorted({re.match(r"(.+)_s\d+_s\d+\.json$", os.path.basename(f))[1]
                         for f in glob.glob(os.path.join(a.dir, "*_s*_s*.json"))})
arms = [r for r in a.ref if r in arms] + [x for x in arms if x not in a.ref]


def load(arm, t):
    e, land, tm, wind = [], [], [], []
    for s in a.seeds:
        f = os.path.join(a.dir, f"{arm}_{t}_s{s}.json")
        if not os.path.isfile(f):
            return None
        r = json.load(open(f))["episodes"]
        # eval_harness writes episodes in COMPLETION order. Each env slot draws its
        # (payload_bc_scale, release_delay) before any action, so that pair is the
        # scenario id (as in _stat10_boot.py): sort by it to align arms.
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(set(key)) == len(key), f"scenario id not unique: {f}"
        o = sorted(range(len(key)), key=key.__getitem__)
        num = lambda k: np.array([np.nan if x is None else x for x in r[k]], float)[o]  # noqa: E731
        e.append(num("release_impact_err"))
        land.append(np.asarray(r["landed"], bool)[o])
        tm.append(num("deliver_time_s"))
        wind.append(np.array([key[i] for i in o], float))
    return dict(e=np.concatenate(e), land=np.concatenate(land), t=np.concatenate(tm),
                w=np.concatenate(wind))


def cat(ds):
    return {k: np.concatenate([d[k] for d in ds]) for k in ds[0]}


def stats(d):
    e = d["e"][d["land"]]
    return dict(n=len(d["land"]), c50=np.median(e), c90=np.percentile(e, 90),
                s05=100 * (e <= 0.5).sum() / len(d["land"]), dl=100 * d["land"].mean(),
                t=np.nanmedian(d["t"][d["land"]]))


def paired(d, r, rng):
    """arm - ref on episodes both delivered: dCEP50, dCEP90 with 95% paired bootstrap CI,
    and the median per-episode difference."""
    assert np.array_equal(d["w"], r["w"]), "arms did not see the same scenarios"
    m = d["land"] & r["land"]
    x, y = d["e"][m], r["e"][m]
    idx = rng.integers(0, len(x), (a.boot, len(x)))
    out = {}
    for q, k in ((50, "c50"), (90, "c90")):
        b = np.percentile(x[idx], q, axis=1) - np.percentile(y[idx], q, axis=1)
        out[k] = (np.percentile(x, q) - np.percentile(y, q), *np.percentile(b, [2.5, 97.5]))
    out["med"] = float(np.median(x - y))
    out["win"] = 100 * float((x < y).mean())
    out["n"] = int(m.sum())
    return out


data = {}
for arm in arms:
    per = {t: load(arm, t) for t in a.l0s}
    if any(v is None for v in per.values()):
        print(f"[skip] {arm}: incomplete")
        continue
    per["pooled"] = cat([per[t] for t in a.l0s])
    data[arm] = per

for grp in a.l0s + ["pooled"]:
    print(f"\n### {grp}  (seeds {a.seeds})")
    hdr = "| arm | n | CEP50 | CEP90 | succ@0.5 | delivery | t_deliver med s |"
    for r in a.ref:
        hdr += f" dCEP50 vs {r} [95% CI] | dCEP90 vs {r} [95% CI] | paired med diff / win% vs {r} |"
    print(hdr)
    print("|" + "---|" * (hdr.count("|") - 1))
    for arm, per in data.items():
        s = stats(per[grp])
        row = (f"| {arm} | {s['n']} | {s['c50']:.3f} | {s['c90']:.3f} | {s['s05']:.1f}% | "
               f"{s['dl']:.1f}% | {s['t']:.2f} |")
        for r in a.ref:
            if r == arm or r not in data:
                row += " - | - | - |"
                continue
            q = paired(per[grp], data[r][grp], np.random.default_rng(0))
            row += (f" {q['c50'][0]:+.3f} [{q['c50'][1]:+.3f}, {q['c50'][2]:+.3f}] |"
                    f" {q['c90'][0]:+.3f} [{q['c90'][1]:+.3f}, {q['c90'][2]:+.3f}] |"
                    f" {q['med']:+.3f} / {q['win']:.0f}% |")
        print(row)
