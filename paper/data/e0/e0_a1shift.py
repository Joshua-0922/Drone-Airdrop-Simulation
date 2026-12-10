"""r6.2 (2026-12-10, 49번 "r6.2용 문장 확정" 3절 조건): 기존 E-0 맞춤 표본 평가(eval/)의 집계. 새 실험 아님.
전체 조건(s=1), 접근 축 진행 성분, 정책별:
  기반 정책 L0의 평균 e_bar, a_bar(낙하 순간의 어긋남), m_bar = e_bar - a_bar(예측기 오차의 평균), 평균 상쇄 비율 -a_bar/m_bar
  예측기의 오차로 학습한 잔차 A1의 착지점 평균 이동 (e_bar_A1 - e_bar_L0) / m_bar_L0  (ee/posthoc_ee.md "A1 이동"과 같은 정의)
착지·낙하한 비행만, 팔마다 따로 평균. 시나리오 재표집 B = 2,000, rng 20261210(ec_agg.py sync_extra와 같은 rng), 95% 백분위.
  python3 e0_a1shift.py   ->  a1shift.json, a1shift.md
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], f"{HERE}/eval"]
sys.path.insert(0, HERE)
import e0_agg as E0  # noqa: E402

E0.ARMS = ("L0", "A1")
D = E0.load()
B, RNG = 2000, 20261210


def one(idx):
    r = {}
    for k, p in enumerate(E0.POL):
        def mean(arm, key):
            ok = D[arm]["ok"][k, idx]
            return D[arm][key][k, idx][ok].mean()
        e0, a0, e1 = mean("L0", "e_par"), mean("L0", "a_par"), mean("A1", "e_par")
        m0 = e0 - a0
        r[f"ebar_L0_{p}"], r[f"abar_L0_{p}"], r[f"mbar_L0_{p}"] = e0, a0, m0
        r[f"cancel_L0_{p}"] = -a0 / m0
        r[f"ebar_A1_{p}"], r[f"shift_A1_{p}"] = e1, (e1 - e0) / m0
    return r


pt = one(np.arange(600))
IDX = np.random.default_rng(RNG).integers(0, 600, (B, 600))
bs = {k: [] for k in pt}
for ix in IDX:
    for k, v in one(ix).items():
        bs[k].append(v)
res = {k: [float(pt[k]), *map(float, np.percentile(bs[k], [2.5, 97.5]))] for k in pt}
json.dump({"meta": dict(B=B, rng=RNG, eval_dir="paper/data/e0/eval", comp="par"), "stats": res},
          open(f"{HERE}/a1shift.json", "w"), indent=1)
L = ["# E-0 맞춤 표본 전체 조건: 예측기 오차의 평균과 A1 착지점 평균 이동 (r6.2 집계, 새 실험 아님)", "",
     f"접근 축 진행 성분, B = {B}, rng {RNG}, 95% 백분위. 이동 = (e_bar_A1 - e_bar_L0) / m_bar_L0.", "",
     "| 정책 | e_bar L0 (m) | a_bar L0 (m) | m_bar L0 (m) | 평균 상쇄 비율 | e_bar A1 (m) | A1 이동 |", "|---|---|---|---|---|---|---|"]
f = lambda v: f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]"  # noqa: E731
for p, n in zip(E0.POL, "ABC"):
    L.append(f"| {n} ({p}) | " + " | ".join(f(res[f"{k}_{p}"]) for k in ("ebar_L0", "abar_L0", "mbar_L0", "cancel_L0", "ebar_A1", "shift_A1")) + " |")
open(f"{HERE}/a1shift.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
