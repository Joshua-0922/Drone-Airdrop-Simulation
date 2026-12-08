"""exp_076 aggregation: reviewer r4 M1 (E20o-x1) and M2 (E20o-x2), pre-registered in
notes/research/paper_revision/35_advisor_decision_r4.md sec. 11.2-11.3 (commit 3cc090b).

  ~/yoonho_ws/env_isaaclab/bin/python m1r4_agg.py > agg_m1r4.md      (writes m1r4_stats.json next to this file)

Reuses paper/data/e20o/e20o_agg.py as a module (same rng 20261207, same paired index IDX, same Arm / comp / d5 /
two-level functions), so every interval is drawn exactly as in agg_e20o.md; the old E20o 1.0 m/s and 2.5 m/s rows are
recomputed and asserted equal to e20o_stats.json before anything new is reported. Scenario fields (12) of every arm
are asserted identical.
x1 (M1): final 1.0 m/s selection (kt_selected_x1.json) observed arm - RMR, paired and two-level, per altitude;
         branch M1-ga / M1-na / M1-da on the paired interval.
x2 (M2): 2.5 m/s, k 0.5, tau 1.0. intermediate A = --state_source observed with the true-state wind estimator
         (E20oA_*); (i) A - true-state E20, (ii) observed E20o - A; branch D1 / D2 / D3 on (i), out of branch if (ii)
         is significantly negative.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation"
sys.path.insert(0, f"{REPO}/paper/data/e20o")
import e20o_agg as E  # noqa: E402  (module import: rng / IDX / helpers only; main() not run)

EV = os.environ.get("M1R4_EVAL", f"{HERE}/eval")
OLD = f"{REPO}/paper/data/e20o/eval"
SEL = json.load(open(f"{HERE}/kt_selected_x1.json"))
OLDSTATS = json.load(open(f"{REPO}/paper/data/e20o/e20o_stats.json"))
ALTS = E.ALTS
f1, f2 = E.f1, E.f2


def m1_branch(signs):
    s = tuple(signs[a] for a in ALTS)
    if "−" in s:
        return "M1-다" + (" (고도에 따라 갈렸다)" if "+" in s else "")
    if s == ("+", "+"):
        return "M1-가"
    return "M1-나"


def d_branch(sg):
    return {"+": "D1", "0": "D2", "−": "D3"}[sg]


def row(a, s, dd=None, x=None):
    base = f"| {a.label} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | {s['cep90'][0]:.3f} | {s['s05'][0]:.1f} |"
    if dd is None:
        return base + " | | | | | | | |"
    two = f1(dd["r50_two_level"]) if "r50_two_level" in dd else ""
    xx = f1(x["r50"]) if x else ""
    return base + (f" {f1(dd['r50'])} | {two} | {xx} | {f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} | "
                   f"{f1(dd['ds05'])} |")


def main():
    k1, t1 = SEL["sel"]["WCv1.0"]["k"], SEL["sel"]["WCv1.0"]["tau"]
    res = {"meta": {"B": E.B, "rng": E.RNG, "seeds": E.SEEDS, "selection_x1": SEL["sel"], "changed": SEL["changed"],
                    "rule_source": "35_advisor_decision_r4.md sec. 11.2-11.3, commit 3cc090b", "m1r4_eval": EV,
                    "orientation": "a - b; CEP relative change %, dl / s05 points, t s"}}
    L0 = E.Arm("L0", [f"{E.PAIR}/SY_L0_{l}_s%d.json" for l in E.L0S], "기반 정책")
    RMR = E.Arm("RMR", [f"{E.PAIR}/SY_HAND_{l}_s%d.json" for l in E.L0S], "잔차 (제안)")
    OB1_old, OB1, TR25, A25, OB25 = {}, {}, {}, {}, {}
    for a in ALTS:
        OB1_old[a] = E.Arm(f"E20o_WCv1.0@{a}", [f"{OLD}/E20o_WCv1.0_k1_t2.0_alt{a}_s%d.json"], "관측 1.0 + 횡 k=1, τ=2.0 (exp_073)")
        if SEL["changed"]:
            OB1[a] = E.Arm(f"E20ox_WCv1.0@{a}", [f"{EV}/E20o_WCv1.0_k{k1}_t{t1}_alt{a}_s%d.json"],
                           f"관측 1.0 + 횡 k={k1}, τ={t1} (확장 격자 선택)")
            m = OB1[a].meta
            assert m.get("state_source") == "observed" and m.get("wind_est_state") == "observed"
            assert abs(m["wind_lpf_tau"] - float(t1)) < 1e-9 and abs(m["lat_steer_gain"] - float(k1)) < 1e-9
            assert abs(m["release_alt"] - float(a)) < 1e-9 and m["pass_speed"] == 1.0
        else:
            OB1[a] = OB1_old[a]
        TR25[a] = E.Arm(f"E20_WCv2.5@{a}", [f"{E.E20}/E20_WCv2.5_k0.5_alt{a}_s%d.json"], "참 상태 2.5 + 횡 k=0.5, τ=1.0")
        A25[a] = E.Arm(f"E20oA_WCv2.5@{a}", [f"{EV}/E20oA_WCv2.5_k0.5_t1.0_alt{a}_s%d.json"],
                       "중간: 접근·낙하 관측, 바람 추정 참 (2.5, k=0.5, τ=1.0)")
        OB25[a] = E.Arm(f"E20o_WCv2.5@{a}", [f"{OLD}/E20o_WCv2.5_k0.5_t1.0_alt{a}_s%d.json"], "관측 2.5 + 횡 k=0.5, τ=1.0 (exp_073)")
        m = A25[a].meta
        assert m.get("state_source") == "observed" and "wind_est_state" not in m
        assert m["wind_lpf_tau"] == 1.0 and m["lat_steer_gain"] == 0.5 and m["pass_speed"] == 2.5
        assert abs(m["release_alt"] - float(a)) < 1e-9
    arms = [L0, RMR] + [d[a] for d in (OB1_old, TR25, A25, OB25) for a in ALTS]
    if SEL["changed"]:
        arms += [OB1[a] for a in ALTS]
    res["scenario_check"] = E.scenario_check(arms)
    print("# exp_076 — M1(1.0 m/s 격자 확장)·M2(2.5 m/s 입력 분해), 사전 규칙 35번 11.2–11.3 (커밋 3cc090b)\n")
    print(f"시나리오 점검(팔 {res['scenario_check']['arms']}, 셀 {res['scenario_check']['cells']}, "
          f"시나리오 {res['scenario_check']['scenarios']}): 불일치 {res['scenario_check']['mismatch'] or '0'}\n")
    if res["scenario_check"]["mismatch"]:
        print("**시나리오 불일치 → 쌍 비교 중단**")
        json.dump(res, open(f"{HERE}/m1r4_stats.json", "w"), indent=1)
        return
    # reproduction of exp_073 rows (same IDX) before anything new
    rep = {}
    for v, d in (("1.0", OB1_old), ("2.5", OB25)):
        for a in ALTS:
            new = E.comp(d[a], RMR)
            old = OLDSTATS["diff"][f"E20o_WCv{v}@{a}-RMR"]
            for key in ("r50", "r50_two_level", "r90", "ddl", "dt"):
                assert np.allclose(new[key], old[key], rtol=0, atol=1e-9), (v, a, key, new[key], old[key])
            rep[f"{v}@{a}"] = "identical"
    res["reproduce_e20o"] = rep
    print(f"exp_073 행 재현(같은 IDX, r50·2단계·r90·배달률·시간): {rep}\n")
    res["arm"] = {x.name: E.SB.summarise(x.pt, x.bs) | {"label": x.label, "windest": E.windest(x.pats)} for x in arms}

    # ---------------- x1 / M1 ----------------
    print("## M1 (E20o-x1) — 1.0 m/s 확장 격자 선택 (seed 1000, 5.3 m)\n")
    print("| 조합 | 배달률 % | CEP50 m | CEP90 m | 시간 s |")
    print("|---|---|---|---|---|")
    for n, r in SEL["rows"].items():
        mark = " **(선택)**" if n == f"WCv1.0_k{k1}_t{t1}" else ""
        print(f"| {n}{mark} | {r[0]:.1f} | {r[1]:.3f} | {r[2]:.3f} | {r[3]:.2f} |")
    print(f"\n선택: k={k1}, τ={t1} s ({SEL['sel']['WCv1.0']['note']}); 기존 선택(k=1, τ=2.0)에서 바뀜: {SEL['changed']}; "
          f"τ 위치: {SEL['tau_position']}; 갈래 밖 조건: {SEL['out_of_branch'] or '없음'}\n")
    res["m1"], m1s = {}, {}
    print("### 최종 선택 관측판 − 잔차 (쌍, 시나리오 600)\n")
    print("| 고도 | 팔 | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | Δ중앙값 % 쌍 | Δ중앙값 2단계 | Δ중앙값 공통 배달 쌍 | "
          "ΔCEP90 % | Δ배달률 %p | Δ시간 s | Δ≤0.5 m %p |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for a in ALTS:
        print(f"| {a} " + row(RMR, res["arm"]["RMR"]))
        dd, x = E.comp(OB1[a], RMR), E.d5(OB1[a], RMR)
        res["m1"][a] = {"diff": dd, "d5": x}
        m1s[a] = E.sign(dd["r50"])
        print(f"| {a} " + row(OB1[a], res["arm"][OB1[a].name], dd, x))
        if SEL["changed"]:
            do = E.comp(OB1_old[a], RMR)
            print(f"| {a} " + row(OB1_old[a], res["arm"][OB1_old[a].name], do, E.d5(OB1_old[a], RMR)))
    res["m1_branch"] = {"signs": m1s, "branch": m1_branch(m1s)}
    print(f"\n**M1 갈래: {res['m1_branch']['branch']}** (고도별 쌍 구간 부호 {m1s})\n")
    if SEL["changed"]:
        print("새 선택 − 기존 선택(k=1, τ=2.0), 규칙 팔끼리 쌍:\n")
        res["m1_new_vs_old"] = {}
        for a in ALTS:
            dd = E.comp(OB1[a], OB1_old[a], two=False)
            res["m1_new_vs_old"][a] = dd
            print(f"- {a} m: Δ중앙값 {f1(dd['r50'])}, Δ배달률 {f1(dd['ddl'])} %p, Δ시간 {f2(dd['dt'])} s")
        print()
    for a in ALTS:
        w = res["arm"][OB1[a].name]["windest"]
        if w:
            print(f"- 바람 추정(1.0 m/s 최종 선택, {a} m): RMSE {w['rmse_vec_mps']:.3f} m/s, 속력 편향 {w['speed_bias_mps']:+.3f} m/s")
    print()

    # ---------------- x2 / M2 ----------------
    print("## M2 (E20o-x2) — 2.5 m/s, k=0.5, τ=1.0 s 입력 분해 (쌍, 규칙 팔끼리)\n")
    print("| 고도 | 팔 | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 바람 추정 RMSE m/s | 속력 편향 m/s |")
    print("|---|---|---|---|---|---|---|---|---|")
    for a in ALTS:
        for x in (TR25[a], A25[a], OB25[a]):
            s, w = res["arm"][x.name], res["arm"][x.name]["windest"] or {"rmse_vec_mps": float("nan"), "speed_bias_mps": float("nan")}
            print(f"| {a} | {x.label} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | {s['cep90'][0]:.3f} | "
                  f"{s['s05'][0]:.1f} | {w['rmse_vec_mps']:.3f} | {w['speed_bias_mps']:+.3f} |")
    print("\n| 고도 | 비교 | Δ중앙값 % | ΔCEP90 % | Δ배달률 %p | Δ시간 s | Δ≤0.5 m %p | 부호 |")
    print("|---|---|---|---|---|---|---|---|")
    res["m2"], dsg, out = {}, {}, []
    for a in ALTS:
        i_, ii = E.comp(A25[a], TR25[a], two=False), E.comp(OB25[a], A25[a], two=False)
        tot = E.comp(OB25[a], TR25[a], two=False)
        res["m2"][a] = {"i_A_minus_true": i_, "ii_obs_minus_A": ii, "total_obs_minus_true": tot}
        dsg[a] = E.sign(i_["r50"])
        if E.sign(ii["r50"]) == "−":
            out.append(f"(ii) significantly negative at {a} m")
        for lab, d in (("(i) 중간 − 참 상태", i_), ("(ii) 관측 − 중간", ii), ("(계) 관측 − 참 상태", tot)):
            print(f"| {a} | {lab} | {f1(d['r50'])} | {f1(d['r90'])} | {f1(d['ddl'])} | {f2(d['dt'])} | {f1(d['ds05'])} | "
                  f"{E.sign(d['r50'])} |")
    br = {a: d_branch(dsg[a]) for a in ALTS}
    res["m2_branch"] = {"signs_i": dsg, "per_alt": br, "same": br["5.3"] == br["6.1"], "out_of_branch": out}
    print(f"\n**M2 갈래: 5.3 m {br['5.3']}, 6.1 m {br['6.1']}** "
          f"({'두 고도 같음 → 5.3 m 수치만' if br['5.3'] == br['6.1'] else '고도에 따라 다름 → 6.1 m 수치도'}); "
          f"갈래 밖 조건((ii) 유의하게 음수): {out or '없음'}")
    json.dump(res, open(f"{HERE}/m1r4_stats.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
