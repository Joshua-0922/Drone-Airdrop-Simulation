"""실패 종료 원인(표 IX, 13번 3.4절 C1)과 쌍 차이 분포(그림 7, C2). r2 1부, 2026-12-07, CPU.

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/fail/fail_paired.py

입력: paper/data/m4_fresh/eval/{L0,HAND,GRU}_s{1,2,4}_dr1.0_s{6000,7000,8000}.json
      (새 평가 seed 6000-8000, 로컬, s = 1; 주 비교 표의 쌍 묶음과 같은 평가. exp_065)
출력: fail_paired.json (같은 폴더)
정의
  - 배달하지 못한 에피소드 = landed False. 원인은 평가 JSON의 cause(cause_labels 순번)를 그대로 쓴다.
    eval_harness.py는 종료 플래그를 CAUSES 순서로 덮어쓰므로 여러 플래그가 함께 서면 뒤의 것이 남는다.
  - 시나리오 짝: (평가 seed, payload_bc_scale, release_delay) — m4_agg.py와 같은 식별값.
  - 쌍 차이: 두 팔이 모두 착지한 시나리오에서 Delta = e(잔차) - e(기반 정책) [m].
  - 시나리오 특성(기술 통계만): 바람 = 두 팔의 종료 시점 바람 크기 표본의 평균(평균풍의 근사, 02b C20),
    낙하 수직 속도·낙하 속도·착지 오차 = 기반 정책 쪽 값.
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, "..", "m4_fresh", "eval")
L0S, SEEDS = ("s1", "s2", "s4"), (6000, 7000, 8000)
ARMS = {"L0": "L0", "RMR": "HAND", "GRU": "GRU"}
F = ("landed", "release_impact_err", "release_vz", "release_speed_xy", "wind_speed", "cause", "deliver_time_s", "released")


def load(arm, l0):
    rows = {}
    for s in SEEDS:
        d = json.load(open(os.path.join(EV, f"{ARMS[arm]}_{l0}_dr1.0_s{s}.json")))
        e, labels = d["episodes"], d["cause_labels"]
        key = list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))
        assert len(key) == 200 and len(set(key)) == 200
        for i, k in enumerate(key):
            rows[(s,) + k] = {f: e[f][i] for f in F}
    return rows, labels


def q(x, p):
    return float(np.percentile(x, p)) if len(x) else None


def main():
    out = {"meta": {"source": "paper/data/m4_fresh/eval, eval seeds 6000-8000 (local), s=1", "script": "paper/data/fail/fail_paired.py"},
           "causes": {}, "common_undelivered": {}, "paired": {}}
    data, labels = {}, None
    for arm in ARMS:
        for l0 in L0S:
            data[(arm, l0)], labels = load(arm, l0)
    # C1: 원인 집계
    for arm in ARMS:
        cnt = {lab: 0 for lab in labels}
        n = nd = rel_not_landed = 0
        for l0 in L0S:
            for k, r in data[(arm, l0)].items():
                n += 1
                if not r["landed"]:
                    nd += 1
                    cnt[labels[int(r["cause"])]] += 1
                    rel_not_landed += int(bool(r["released"]))
        out["causes"][arm] = {"episodes": n, "undelivered": nd, "by_cause": {k: v for k, v in cnt.items() if v},
                              "released_but_not_landed": rel_not_landed}
    # 같은 시나리오에서 함께 실패
    for pair in (("L0", "RMR"), ("L0", "RMR", "GRU")):
        both = 0; per = {}
        for l0 in L0S:
            ks = [k for k in data[("L0", l0)] if all(not data[(a, l0)][k]["landed"] for a in pair)]
            per[l0] = len(ks); both += len(ks)
        out["common_undelivered"]["+".join(pair)] = {"total": both, "per_policy_seed": per}
    # 한쪽만 실패
    only = {"L0_only": 0, "RMR_only": 0}
    for l0 in L0S:
        for k in data[("L0", l0)]:
            a, b = data[("L0", l0)][k]["landed"], data[("RMR", l0)][k]["landed"]
            only["L0_only"] += int((not a) and b); only["RMR_only"] += int(a and (not b))
    out["common_undelivered"]["one_side"] = only
    # C2: 쌍 차이 분포
    allD, rows = [], []
    for l0 in L0S:
        for k, r0 in data[("L0", l0)].items():
            r1 = data[("RMR", l0)][k]
            if r0["landed"] and r1["landed"]:
                d = r1["release_impact_err"] - r0["release_impact_err"]
                rows.append((l0, d, 0.5 * (r0["wind_speed"] + r1["wind_speed"]), r0["release_vz"], r0["release_speed_xy"],
                             r0["release_impact_err"], r1["release_impact_err"]))
    D = np.array([r[1] for r in rows]); W = np.array([r[2] for r in rows]); VZ = np.array([r[3] for r in rows])
    V = np.array([r[4] for r in rows]); E0 = np.array([r[5] for r in rows]); E1 = np.array([r[6] for r in rows])
    S = np.array([r[0] for r in rows])
    up, dn = D > 0, D < 0
    P = out["paired"]
    P["n_pairs"] = int(len(D))
    P["frac_increased_pct"] = float(100 * up.mean()); P["frac_decreased_pct"] = float(100 * dn.mean())
    P["frac_increased_gt_0.1m_pct"] = float(100 * (D > 0.1).mean()); P["frac_increased_gt_0.3m_pct"] = float(100 * (D > 0.3).mean())
    P["frac_decreased_gt_0.1m_pct"] = float(100 * (D < -0.1).mean())
    P["delta_quantiles_m"] = {str(p): q(D, p) for p in (5, 10, 25, 50, 75, 90, 95)}
    P["per_policy_seed"] = {l0: {"n": int((S == l0).sum()), "frac_increased_pct": float(100 * up[S == l0].mean()),
                                 "median_delta_m": float(np.median(D[S == l0]))} for l0 in L0S}

    def desc(m):
        return {"n": int(m.sum()), "wind_median": q(W[m], 50), "wind_iqr": [q(W[m], 25), q(W[m], 75)],
                "vz_median": q(VZ[m], 50), "absvz_median": q(np.abs(VZ[m]), 50),
                "absvz_gt_0.45_pct": float(100 * (np.abs(VZ[m]) > 0.45).mean()),
                "speed_median": q(V[m], 50), "base_err_median": q(E0[m], 50),
                "policy_seed_share_pct": {l0: float(100 * (S[m] == l0).mean()) for l0 in L0S}}
    P["increased"] = desc(up); P["decreased"] = desc(dn); P["increased_gt_0.1m"] = desc(D > 0.1)
    bins = (("<2", 0, 2), ("2-4", 2, 4), (">=4", 4, 99))
    P["by_wind_bin"] = {b: {"n": int(((W >= lo) & (W < hi)).sum()),
                            "frac_increased_pct": float(100 * up[(W >= lo) & (W < hi)].mean()),
                            "median_delta_m": float(np.median(D[(W >= lo) & (W < hi)]))} for b, lo, hi in bins}
    np.savez_compressed(os.path.join(HERE, "paired_rows.npz"), policy_seed=S, delta=D, wind=W, vz=VZ, speed=V, e_base=E0, e_res=E1)
    json.dump(out, open(os.path.join(HERE, "fail_paired.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
