"""exp_083 (E-C) selection on validation seed 1000 x 200 (0.2). CPU:
  ~/yoonho_ws/env_isaaclab/bin/python ec_select.py reward   -> reward_selected.json (+ table)
  ~/yoonho_ws/env_isaaclab/bin/python ec_select.py ckpt     -> ckpt_selected.json (+ table)
Median = median landing error of delivered episodes; delivery = landed / 200. Failure rule: delivery more than 5 points
below the same policy seed's base policy, or delivery < 50% (collapse)."""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/ec")


def summ(f):
    r = json.load(open(f))["episodes"]
    assert json.load(open(f))["meta"]["seed"] == 1000 and len(r["landed"]) == 200, f
    land = np.array(r["landed"], bool)
    e = np.array([np.nan if v is None else v for v in r["release_impact_err"]], float)[land]
    t = np.array([np.nan if v is None else v for v in r["deliver_time_s"]], float)[land]
    return dict(median=float(np.median(e)), p90=float(np.percentile(e, 90)), deliver=100 * land.mean(),
                time=float(np.nanmean(t)), n=int(land.sum()))


def fail(x, base):
    return bool(x["deliver"] < base["deliver"] - 5 or x["deliver"] < 50)


def reward():
    base = summ(f"{O}/rsel/val/L0_s1_s1000.json")
    rows = {v: {c: summ(f"{O}/rsel/val/FT_{v}_i{c}_s1000.json") for c in (1100, 1200)} for v in ("orig", "wccip0")}
    for v in rows:
        rows[v]["fail"] = fail(rows[v][1200], base)
    ok = [v for v in ("orig", "wccip0") if not rows[v]["fail"]]
    pick = min(ok, key=lambda v: rows[v][1200]["median"]) if ok else "orig"
    out = dict(base_s1=base, rows=rows, selected=pick, rule="model_1200 (200 updates) median on seed 1000 x 200; "
               "failing arm excluded; both failing -> orig")
    json.dump(out, open(f"{HERE}/reward_selected.json", "w"), indent=1)
    L = ["| 보상 | 100회 중앙값 (m, 참고) | 200회 중앙값 (m) | 200회 90 백분위 (m) | 200회 배달률 (%) | 실패 |", "|---|---|---|---|---|---|",
         f"| 기반 정책 s1 | — | {base['median']:.3f} | {base['p90']:.3f} | {base['deliver']:.1f} | — |"]
    for v in ("orig", "wccip0"):
        r = rows[v]
        L.append(f"| {v} | {r[1100]['median']:.3f} | {r[1200]['median']:.3f} | {r[1200]['p90']:.3f} | {r[1200]['deliver']:.1f} | {r['fail']} |")
    L.append(f"\n선택: **{pick}**")
    open(f"{HERE}/reward_table.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def ckpt():
    out, L = {}, ["| 정책 | 기반 정책 중앙값 / 배달률 | " + " | ".join(f"{c} 회" for c in range(100, 501, 100)) + " | 선택 | 실패 |",
                  "|---|---|---|---|---|---|---|---|---|"]
    for p in ("s1", "s2", "s4"):
        base = summ(f"{O}/main/val/L0_{p}_s1000.json")
        rows = {c: summ(f"{O}/main/val/FT_{p}_i{c}_s1000.json") for c in range(1100, 1501, 100)}
        pick = min(rows, key=lambda c: rows[c]["median"])
        out[p] = dict(base=base, rows=rows, selected=pick, fail=fail(rows[pick], base),
                      ckpt=glob.glob(f"{O}/main/logs/drone_airdrop_ppo/*_ec_main_{p}/model_{pick}.pt")[0])
        L.append(f"| {p} | {base['median']:.3f} / {base['deliver']:.1f} | " +
                 " | ".join(f"{rows[c]['median']:.3f} / {rows[c]['deliver']:.1f}" for c in rows) +
                 f" | {pick - 1000} 회 | {out[p]['fail']} |")
    json.dump(out, open(f"{HERE}/ckpt_selected.json", "w"), indent=1)
    open(f"{HERE}/ckpt_table.md", "w").write("\n".join(L) + "\n(셀 = seed 1000 × 200 중앙값 m / 배달률 %)\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"reward": reward, "ckpt": ckpt}[sys.argv[1]]()
