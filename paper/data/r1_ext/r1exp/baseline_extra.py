"""V-A·V-B 기준선 문장의 보조 수치(새 평가 seed 6000-8000, 로컬, s=1, exp_066). r2 2부, 2026-12-07, CPU 수 초.

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/r1_ext/r1exp/baseline_extra.py

정의는 notes/research/paper_revision/handback/audit_r1_recompute.py (1)(3)과 같다(그 스크립트는 구 seed base9).
(1) 근접 저속 낙하 두 문턱의 낙하 순간 수평 속도·운반 거리 중앙값(낙하하고 착지한 에피소드).
    운반 거리 = v_xy * (낙하 지연 + 자유낙하 시간), 자유낙하 시간 = (v_z + sqrt(v_z^2 + 2 g h)) / g.
(3) 등속 통과 2.5 m/s의 aim_err_min(예측 착지점이 목표 지점에 가장 가까이 간 거리) 중앙값(착지 에피소드).
출력: baseline_extra.json (같은 폴더)
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, "eval")
SEEDS = (6000, 7000, 8000)
G = 9.81


def cat(arm, field):
    return np.concatenate([np.asarray(json.load(open(os.path.join(EV, f"{arm}_dr1.0_s{s}.json")))["episodes"][field], float)
                           for s in SEEDS])


out = {"meta": {"source": "paper/data/r1_ext/r1exp/eval, eval seeds 6000-8000 (local), s=1",
                "script": "paper/data/r1_ext/r1exp/baseline_extra.py"}}
for arm in ("T0", "T0fix_r0.3_v0.3", "T0fix_r0.5_v0.1"):
    v, vz, h, dl, land = (cat(arm, k) for k in ("release_speed_xy", "release_vz", "release_alt", "release_delay", "landed"))
    m = land > 0.5
    tf = (vz + np.sqrt(np.maximum(vz ** 2 + 2 * G * h, 0))) / G
    carry = v * (dl + tf)
    out[arm] = {"n_landed": int(m.sum()), "v_release_median": float(np.median(v[m])), "carry_median": float(np.median(carry[m]))}
am, land = cat("T2v2.5", "aim_err_min"), cat("T2v2.5", "landed") > 0.5
out["T2v2.5"] = {"aim_err_min_median_landed": float(np.nanmedian(am[land])),
                 "aim_err_min_median_finite": float(np.nanmedian(am[np.isfinite(am)]))}
json.dump(out, open(os.path.join(HERE, "baseline_extra.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
