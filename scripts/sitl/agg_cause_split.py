#!/usr/bin/env python3
"""Cause split of the landing-point shift between the two SITL flight stacks (exp_077, rule E74-x in
35_advisor_decision_r4 13.3).

Three runs of the same 100 random scenarios (match plant, seed 7, base policy L0 alone):
  this = PX4 v1.15.4 + ROS 2 Jazzy, this machine (out/sitl_v1154/runs/gz_ft_data)
  prev = previous run, PX4 v1.15.4 + ROS 2 Humble (paper/data/sitl/prev_px4_1154/gz_ft_data)
  new  = exp_074, PX4 v1.16.2 + ROS 2 Jazzy, this machine (paper/data/sitl/runs/gz_ft_data)
Metric: mean over scenarios of the landing-point difference vector, in the scenario heading frame
(along, cross = left +):  D_prev = this - prev,  D_new = this - new.
Branch: P-ga  |D_prev| < 0.10 and |D_new| > 0.15;  P-na  |D_new| < 0.10 and |D_prev| > 0.15;  P-da otherwise.
Completeness (35 11.1): a scenario not 'landed' in any of the three runs is dropped from both means;
more than 5 dropped scenarios = out of branch. Scenario parameters must agree 100/100.
Bootstrap intervals and release-state differences are reported for interpretation only.

  python3 scripts/sitl/agg_cause_split.py [--this DIR] [--prev DIR] [--new DIR] [--md OUT.md] [--json OUT.json]
"""
import argparse, glob, gzip, json, math, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PARAMS = ("target_w", "spawn_w", "heading_deg", "cruise_speed", "cruise_alt", "marker_dist", "wind_enu")


def load_dir(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json")) + glob.glob(os.path.join(d, "*.json.gz"))):
        r = json.load(gzip.open(f, "rt") if f.endswith(".gz") else open(f))
        if "scenario" not in r:
            continue
        lg = re.sub(r"\.json(\.gz)?$", ".log", f)
        r["_wind_ok"] = (re.search(r"WIND_SET .*subscribers=2", open(lg, errors="ignore").read()) is not None
                         if os.path.exists(lg) else None)
        out[r["scenario"]] = r
    return out


def frame(r):
    h = math.radians(r["heading_deg"])
    return np.array([[math.cos(h), math.sin(h)], [-math.sin(h), math.cos(h)]])  # rows: along, cross(left)


def miss(r):
    return np.subtract(r["impact_w"][:2], r["target_w"][:2])


def boot_ci(x, rng, n=5000):
    x = np.asarray(x); idx = rng.integers(0, len(x), (n, len(x)))
    m = x[idx].mean(1)
    return np.percentile(m, [2.5, 97.5], axis=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--this", default=os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/sitl_v1154/runs/gz_ft_data"))
    ap.add_argument("--prev", default=os.path.join(REPO, "paper/data/sitl/prev_px4_1154/gz_ft_data"))
    ap.add_argument("--new", default=os.path.join(REPO, "paper/data/sitl/runs/gz_ft_data"))
    ap.add_argument("--md"); ap.add_argument("--json")
    a = ap.parse_args()
    runs = {k: load_dir(getattr(a, k)) for k in ("this", "prev", "new")}
    L = []
    P = L.append
    P("# exp_077 cause split (rule E74-x, 35_advisor_decision_r4 13.3)\n")
    for k, v in runs.items():
        oc = {}
        for r in v.values():
            oc[r["outcome"]] = oc.get(r["outcome"], 0) + 1
        w = [r["_wind_ok"] for r in v.values() if r["_wind_ok"] is not None]
        P(f"- {k}: {len(v)} results, outcomes {oc}, wind log check {sum(w)}/{len(w)} (logs present)")
    sc = sorted(set(runs["this"]) & set(runs["prev"]) & set(runs["new"]))
    # scenario parameters must agree
    mism = []
    for s in sc:
        for p in PARAMS:
            x = [np.atleast_1d(runs[k][s][p]).astype(float) for k in ("this", "prev", "new")]
            if not (np.allclose(x[0], x[1], atol=1e-6) and np.allclose(x[0], x[2], atol=1e-6)):
                mism.append((s, p))
    P(f"- scenarios in all three runs: {len(sc)} / 100; parameter mismatches: {len(mism)} {mism[:5]}")
    assert len(sc) == 100 and not mism, "scenario parameters do not agree 100/100"
    keep = [s for s in sc if all(runs[k][s]["outcome"] == "landed" for k in runs)]
    dropped = sorted(set(sc) - set(keep))
    P(f"- landed in all three: {len(keep)}; dropped {dropped}")
    rng = np.random.default_rng(20261208)
    res = {"n_pairs": len(keep), "dropped": dropped}
    P("\n| comparison | mean along [95%] (m) | mean cross [95%] (m) | norm (m) |\n|---|---|---|---|")
    for name, ref in (("D_prev = this - prev", "prev"), ("D_new = this - new", "new"), ("new - prev (exp_074 shift)", None)):
        if ref is None:
            d = np.array([frame(runs["prev"][s]) @ (miss(runs["new"][s]) - miss(runs["prev"][s])) for s in keep])
        else:
            d = np.array([frame(runs["this"][s]) @ (miss(runs["this"][s]) - miss(runs[ref][s])) for s in keep])
        m = d.mean(0); ci = boot_ci(d, rng); nrm = float(np.linalg.norm(m))
        P(f"| {name} | {m[0]:+.3f} [{ci[0,0]:+.3f}, {ci[1,0]:+.3f}] | {m[1]:+.3f} [{ci[0,1]:+.3f}, {ci[1,1]:+.3f}] | {nrm:.3f} |")
        res[ref or "new_minus_prev"] = {"along": float(m[0]), "cross": float(m[1]), "norm": nrm,
                                        "ci_along": ci[:, 0].tolist(), "ci_cross": ci[:, 1].tolist()}
    dp, dn = res["prev"]["norm"], res["new"]["norm"]
    if len(dropped) > 5:
        br = "out of branch (more than 5 scenarios dropped)"
    elif dp < 0.10 and dn > 0.15:
        br = "P-ga"
    elif dn < 0.10 and dp > 0.15:
        br = "P-na"
    else:
        br = "P-da"
    res["branch"] = br
    P(f"\n**Branch: {br}**  (|D_prev| = {dp:.4f} m, |D_new| = {dn:.4f} m; P-ga needs |D_prev| < 0.10 and |D_new| > 0.15, "
      f"P-na needs |D_new| < 0.10 and |D_prev| > 0.15)\n")
    # interpretation only: median landing error, release state in the heading frame
    P("Interpretation only (not part of the rule):\n")
    P("| run | median err (m) | release vel along | cross | vz (m/s) | release t (s) | handoff along (m) |\n|---|---|---|---|---|---|---|")
    rel = {}
    for k in ("prev", "this", "new"):
        v = np.array([np.r_[frame(runs[k][s]) @ np.array(runs[k][s]["release"]["detach_vel"][:2]),
                            runs[k][s]["release"]["detach_vel"][2], runs[k][s]["release"]["t"],
                            runs[k][s]["handoff"].get("along", np.nan)] for s in keep])
        rel[k] = v
        P(f"| {k} | {np.median([runs[k][s]['impact_err'] for s in keep]):.3f} | {v[:,0].mean():+.3f} | {v[:,1].mean():+.3f} | "
          f"{v[:,2].mean():+.3f} | {v[:,3].mean():.3f} | {np.nanmean(v[:,4]):.3f} |")
        res[f"median_err_{k}"] = float(np.median([runs[k][s]["impact_err"] for s in keep]))
        res[f"release_{k}"] = dict(zip(("vel_along", "vel_cross", "vz", "t", "handoff_along"), map(float, np.nanmean(v, 0))))
    txt = "\n".join(L)
    print(txt)
    if a.md:
        open(a.md, "w").write(txt + "\n")
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
