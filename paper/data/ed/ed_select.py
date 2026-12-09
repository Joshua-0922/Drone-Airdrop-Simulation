"""exp_084 (E-D1) selection on validation seed 1000 x 200. CPU:
  ~/yoonho_ws/env_isaaclab/bin/python ed_select.py std    -> std_selected.json (+ std_table.md)
  ~/yoonho_ws/env_isaaclab/bin/python ed_select.py ckpt   -> ckpt_selected.json (+ ckpt_table.md)
Median = median landing error of delivered episodes; delivery = landed / 200. Delivery rule (failure): more than 5
points below the same policy seed's base policy, or < 50%. Base validation = out/ec/main/val/L0_<p>_s1000.json."""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
STEP = 2048 * 96


def summ(f):
    j = json.load(open(f))
    r = j["episodes"]
    assert j["meta"]["seed"] == 1000 and len(r["landed"]) == 200, f
    land = np.array(r["landed"], bool)
    e = np.array([np.nan if v is None else v for v in r["release_impact_err"]], float)[land]
    t = np.array([np.nan if v is None else v for v in r["deliver_time_s"]], float)[land]
    return dict(median=float(np.median(e)), p90=float(np.percentile(e, 90)), deliver=100 * land.mean(),
                time=float(np.nanmean(t)), n=int(land.sum()))


def fail(x, base):
    return bool(x["deliver"] < base["deliver"] - 5 or x["deliver"] < 50)


def base(p):
    return summ(f"{O}/ec/main/val/L0_{p}_s1000.json")


def std():
    b = base("s1")
    rows = {sd: summ(f"{O}/ed/std/val/RL_std{sd}_i100_s1000.json") for sd in ("0.05", "0.1")}
    for sd in rows:
        rows[sd]["fail"] = fail(rows[sd], b)
    ok = [sd for sd in rows if not rows[sd]["fail"]]
    pick = min(ok, key=lambda sd: rows[sd]["median"]) if ok else "0.05"
    json.dump(dict(base_s1=b, rows=rows, selected=pick, rule="model_100 median on seed 1000 x 200; failing "
                   "(delivery) excluded; both failing -> 0.05"), open(f"{HERE}/std_selected.json", "w"), indent=1)
    L = ["| 표준편차 | 100회 중앙값 (m) | 90 백분위 (m) | 배달률 (%) | 배달 시간 (s) | 배달 규칙 실패 |", "|---|---|---|---|---|---|",
         f"| 기반 정책 s1 | {b['median']:.3f} | {b['p90']:.3f} | {b['deliver']:.1f} | {b['time']:.2f} | — |"]
    for sd, r in rows.items():
        L.append(f"| {sd} | {r['median']:.3f} | {r['p90']:.3f} | {r['deliver']:.1f} | {r['time']:.2f} | {r['fail']} |")
    L.append(f"\n선택: **{pick}**")
    open(f"{HERE}/std_table.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def ckpt():
    out = {}
    L = ["| 정책 | 기반 정책 중앙값 / 배달률 | " + " | ".join(f"{c} 회" for c in range(100, 501, 100)) + " | 선택 | 실패 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for p in ("s1", "s2", "s4"):
        b = base(p)
        rows = {c: summ(f"{O}/ed/main/val/RL_{p}_i{c}_s1000.json") for c in range(100, 501, 100)}
        pick = min(rows, key=lambda c: rows[c]["median"])
        out[p] = dict(base=b, rows=rows, selected=pick, fail=fail(rows[pick], b), steps=pick * STEP,
                      ckpt=glob.glob(f"{O}/ed/main/logs/drone_airdrop_ppo/*_ed_main_{p}/model_{pick}.pt")[0])
        L.append(f"| {p} | {b['median']:.3f} / {b['deliver']:.1f} | " +
                 " | ".join(f"{rows[c]['median']:.3f} / {rows[c]['deliver']:.1f}" for c in rows) +
                 f" | {pick} 회 | {out[p]['fail']} |")
    out["any_fail"] = any(out[p]["fail"] for p in ("s1", "s2", "s4"))
    json.dump(out, open(f"{HERE}/ckpt_selected.json", "w"), indent=1)
    open(f"{HERE}/ckpt_table.md", "w").write("\n".join(L) + "\n(셀 = seed 1000 × 200 중앙값 m / 배달률 %)\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"std": std, "ckpt": ckpt}[sys.argv[1]]()
