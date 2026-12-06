#!/usr/bin/env python3
"""Aggregate run_gazebo_eval.py results (one JSON per episode) into per-arm and per-scenario tables.

  python3 agg_gazebo_eval.py /tmp/gz_eval [--json summary.json]
"""
import argparse, glob, json, os
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("--json", default=None)
a = ap.parse_args()
rows = [r for r in (json.load(open(f)) for f in sorted(glob.glob(os.path.join(a.dir, "*.json")))) if "scenario" in r]


def stats(rs):
    e = np.array([r["impact_err"] for r in rs if r.get("impact_err") is not None])
    m = lambda k: float(np.mean([r[k] for r in rs if r.get(k) is not None])) if any(r.get(k) is not None for r in rs) else None  # noqa: E731
    return dict(n=len(rs), landed=len(e), err_median=float(np.median(e)) if len(e) else None,
                err_max=float(e.max()) if len(e) else None, within_0p5=float((e <= 0.5).sum()) / len(rs),
                release_speed=m("release_speed"), release_alt=m("release_alt"), deliver_time_s=m("deliver_time_s"))


f = lambda x: "-" if x is None else f"{x:.3f}"  # noqa: E731
out = {}
for title, key in (("arm", lambda r: r["arm"]), ("scenario / arm", lambda r: f"{r['scenario']} / {r['arm']}")):
    print(f"\n| {title} | n | landed | err median [m] | err max [m] | <=0.5 m | release speed [m/s] | release alt [m] | delivery [s] |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in sorted({key(r) for r in rows}):
        s = out[k] = stats([r for r in rows if key(r) == k])
        print(f"| {k} | {s['n']} | {s['landed']} | {f(s['err_median'])} | {f(s['err_max'])} | {s['within_0p5']:.2f} | "
              f"{f(s['release_speed'])} | {f(s['release_alt'])} | {f(s['deliver_time_s'])} |")
if a.json:
    json.dump(out, open(a.json, "w"), indent=1)
