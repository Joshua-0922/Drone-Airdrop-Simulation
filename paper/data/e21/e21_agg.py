"""E21 aggregation (exp_078): every rule-based comparison method of the manuscript's rule table under the policy's
observation, re-tuned at seed 1000 (sel.json), on the synchronised sample.

  ~/yoonho_ws/env_isaaclab/bin/python e21_agg.py > agg_e21.md      (writes e21_stats.json next to this file)

Inputs: learned arms (SY_L0_*, SY_HAND_*) and true-state rule arms at 5.3 m from paper/data/pair/eval; true-state rule
arms at 6.1 m from paper/data/e20/eval (NMPC 2.5 m/s at 6.1 m from this experiment, T_SY_NMPCv2.5_alt6.1); observed
E21 arms from E21_EVAL (default ./eval). Statistics are paper/data/e20o/e20o_agg.py imported as a module (same rng
20261207, same paired index IDX, B = 10,000, same comp / d5 / two-level / windest functions), so the true-state rows
reproduce paper/data/pair/agg_pair.md. Scenario id = (eval seed, env slot); all 12 scenario fields of every arm are
asserted identical before any comparison.
Pre-registered branches: exp_078 sec. 0.6 (E21-A / B / C over the 22 (method, altitude) units, paired interval).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation"
sys.path.insert(0, f"{REPO}/paper/data/e20o")
import e20o_agg as EA  # noqa: E402

SB = EA.SB
PAIR = os.environ.get("PAIR_EVAL", f"{REPO}/paper/data/pair/eval")
E20 = os.environ.get("E20_EVAL", f"{REPO}/paper/data/e20/eval")
EV = os.environ.get("E21_EVAL", f"{HERE}/eval")
SEL = json.load(open(f"{HERE}/sel.json"))["sel"]
ALTS = ("5.3", "6.1")
L0S = EA.L0S


def methods():
    """(key, label, true pattern by alt, observed pattern by alt, expected observed meta)."""
    out = []
    for v in ("1.0", "1.5", "2.5"):
        out.append((f"CCv{v}", f"CCIP {v}", {"5.3": f"{PAIR}/SY_T2v{v}_s%d.json", "6.1": f"{E20}/SY_T2v{v}_alt6.1_s%d.json"},
                    {a: f"{EV}/E21_CCv{v}_alt{a}_s%d.json" for a in ALTS},
                    {"pass_speed": float(v), "est": False}))
    for v in ("1.0", "1.5", "2.5"):
        t = SEL[f"WCv{v}"]["tau"]
        out.append((f"WCv{v}", f"바람 보정 CCIP {v} (τ {t})",
                    {"5.3": f"{PAIR}/SY_WCv{v}_s%d.json", "6.1": f"{E20}/SY_WCv{v}_alt6.1_s%d.json"},
                    {a: f"{EV}/E21_WCv{v}_t{t}_alt{a}_s%d.json" for a in ALTS},
                    {"pass_speed": float(v), "est": True, "wind_lpf_tau": float(t)}))
    t = SEL["BDv1.0"]["tau"]
    out.append(("BDv1.0", f"PX4 bottle_drop 1.0 (τ {t})",
                {"5.3": f"{PAIR}/SY_BDv1.0_s%d.json", "6.1": f"{E20}/SY_BDv1.0_alt6.1_s%d.json"},
                {a: f"{EV}/E21_BDv1.0_t{t}_alt{a}_s%d.json" for a in ALTS},
                {"pass_speed": 1.0, "est": True, "wind_lpf_tau": float(t)}))
    h = SEL["HW"]
    out.append(("HW", f"정지 후 낙하 ({h['r']} m, {h['v']} m/s, τ {h['tau']})",
                {"5.3": f"{PAIR}/SY_HWfix_r0.5_v0.1_s%d.json", "6.1": f"{E20}/SY_HWfix_r0.5_v0.1_alt6.1_s%d.json"},
                {a: f"{EV}/E21_HW_r{h['r']}_v{h['v']}_t{h['tau']}_alt{a}_s%d.json" for a in ALTS},
                {"est": True, "wind_lpf_tau": float(h["tau"]), "hover_radius": float(h["r"]), "hover_speed": float(h["v"])}))
    for v in ("1.0", "2.5"):
        n = SEL[f"NMv{v}"]
        t61 = f"{E20}/SY_NMPCv1.0_alt6.1_s%d.json" if v == "1.0" else f"{EV}/T_SY_NMPCv2.5_alt6.1_s%d.json"
        out.append((f"NMv{v}", f"NMPC 낙하 {v} (q_p {n['qp']}, q_u {n['qu']}, c {n['c']})",
                    {"5.3": f"{PAIR}/SY_NMPCv{v}_s%d.json", "6.1": t61},
                    {a: f"{EV}/E21_NMv{v}_qp{n['qp']}_qu{n['qu']}_c{n['c']}_alt{a}_s%d.json" for a in ALTS},
                    {"pass_speed": float(v), "est": True, "nmpc": (float(n["qp"]), float(n["qu"]), float(n["c"]))}))
    return out


def check_meta(arm, exp, alt):
    m = arm.meta
    assert m.get("state_source") == "observed", arm.name
    assert (m.get("wind_est_state") == "observed") == exp["est"], arm.name
    assert abs(m["release_alt"] - float(alt)) < 1e-9, arm.name
    if "pass_speed" in exp:
        assert abs(m["pass_speed"] - exp["pass_speed"]) < 1e-9, arm.name
    for k in ("wind_lpf_tau", "hover_radius", "hover_speed"):
        if k in exp:
            assert abs(m[k] - exp[k]) < 1e-9, (arm.name, k)
    if "nmpc" in exp:
        nk = m["nmpc"]
        assert (nk["q_p_xy"], nk["q_p_z"], nk["q_u"], nk["dob_c"]) == (exp["nmpc"][0], exp["nmpc"][0]) + exp["nmpc"][1:], arm.name
    assert "lat_steer_gain" not in m, arm.name


def cls(v):
    return "+" if v[1] > 0 else ("−" if v[2] < 0 else "0")


def branch(signs):
    if "−" in signs:
        return "E21-C"
    if all(s == "+" for s in signs):
        return "E21-A"
    return "E21-B"


def f1(v): return f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
def f2(v): return f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"


def main():
    res = {"meta": {"B": EA.B, "rng": EA.RNG, "seeds": EA.SEEDS, "sel": SEL, "pair_eval": PAIR, "e20_eval": E20,
                    "e21_eval": EV, "orientation": "a - b; CEP relative change %, dl / s05 points, t s"}}
    L0 = EA.Arm("L0", [f"{PAIR}/SY_L0_{l}_s%d.json" for l in L0S], "기반 정책")
    RMR = EA.Arm("RMR", [f"{PAIR}/SY_HAND_{l}_s%d.json" for l in L0S], "잔차 (제안)")
    M = methods()
    TR, OB = {}, {}
    for key, lab, tp, op, exp in M:
        for a in ALTS:
            TR[(key, a)] = EA.Arm(f"T_{key}@{a}", [tp[a]], f"{lab.split(' (')[0]} 참 상태")
            OB[(key, a)] = EA.Arm(f"O_{key}@{a}", [op[a]], f"{lab} 관측")
            check_meta(OB[(key, a)], exp, a)
            assert TR[(key, a)].meta.get("state_source") is None and abs(TR[(key, a)].meta["release_alt"] - float(a)) < 1e-9
    allarms = [L0, RMR] + list(TR.values()) + list(OB.values())
    res["scenario_check"] = EA.scenario_check(allarms)
    sc = res["scenario_check"]
    print("# E21 — 원고의 모든 규칙 기반 비교 방법, 정책과 같은 관측에서 다시 조정 (exp_078)\n")
    print("선택(seed 1000, 5.3 m, 관측 조건; sel.json): " + "; ".join(
        f"{k} " + ", ".join(f"{a}={b}" for a, b in v.items() if a in ("tau", "r", "v", "qp", "qu", "c", "note")) for k, v in SEL.items()) + "\n")
    print(f"시나리오 점검(팔 {sc['arms']}, 셀 {sc['cells']}, 시나리오 {sc['scenarios']}): 불일치 {sc['mismatch'] or '0'}\n")
    if sc["mismatch"]:
        print("**시나리오 불일치 → 쌍 비교 중단**")
        json.dump(res, open(f"{HERE}/e21_stats.json", "w"), indent=1, default=float)
        return
    res["arm"] = {a.name: SB.summarise(a.pt, a.bs) | {"label": a.label, "windest": EA.windest(a.pats)} for a in allarms}
    res["diff"], res["d5"], res["vs_l0"], res["obs_vs_true"], res["sign"] = {}, {}, {}, {}, {}
    for alt in ALTS:
        print(f"## 고도 {alt} m — 참 상태판과 관측판, 잔차 대비 (쌍, 시나리오 600; 학습 정책 seed 3 × 600)\n")
        print("| 방법 | 상태 | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | Δ중앙값 % 쌍 | 2단계 | 공통 배달 쌍 | "
              "ΔCEP90 % | Δ배달률 %p | Δ시간 s | Δ≤0.5 m %p | 기반 정책 대비 Δ중앙값 % |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for a in (L0, RMR):
            s = res["arm"][a.name]
            print(f"| {a.label} | | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | {s['cep90'][0]:.3f} | "
                  f"{s['s05'][0]:.1f} | | | | | | | | |")
        for key, lab, *_ in M:
            for a, st in ((TR[(key, alt)], "참"), (OB[(key, alt)], "**관측**")):
                dd, x, dl0 = EA.comp(a, RMR), EA.d5(a, RMR), EA.comp(a, L0, two=False)
                res["diff"][f"{a.name}-RMR"], res["d5"][a.name], res["vs_l0"][a.name] = dd, x, dl0["r50"]
                s = res["arm"][a.name]
                print(f"| {lab.split(' (')[0] if st == '참' else '(' + lab.split(' (', 1)[1] if ' (' in lab else ''} | {st} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | "
                      f"{s['cep90'][0]:.3f} | {s['s05'][0]:.1f} | {f1(dd['r50'])} | {f1(dd['r50_two_level'])} | {f1(x['r50'])} | "
                      f"{f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} | {f1(dd['ds05'])} | {f1(dl0['r50'])} |")
                if st != "참":
                    res["sign"][f"{key}@{alt}"] = {"paired": cls(dd["r50"]), "two_level": cls(dd["r50_two_level"]),
                                                    "common": cls(x["r50"])}
        print()
    print("## 관측판 − 참 상태판 (같은 방법·고도, 쌍, 규칙끼리)\n")
    print("| 방법 | 고도 | CEP50 참 → 관측 m | Δ중앙값 % | ΔCEP90 % | Δ배달률 %p | Δ시간 s | 바람 추정 RMSE m/s 참 → 관측 | "
          "속력 편향 m/s 참 → 관측 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for key, lab, *_ in M:
        for alt in ALTS:
            o, t = OB[(key, alt)], TR[(key, alt)]
            dd = EA.comp(o, t, two=False)
            dd.pop("share_rule_worse", None)
            res["obs_vs_true"][f"{key}@{alt}"] = dd
            wt, wo = res["arm"][t.name]["windest"], res["arm"][o.name]["windest"]
            w = (f"{wt['rmse_vec_mps']:.3f} → {wo['rmse_vec_mps']:.3f} | {wt['speed_bias_mps']:+.3f} → {wo['speed_bias_mps']:+.3f}"
                 if wt and wo else "해당 없음 | 해당 없음")
            print(f"| {lab.split(' (')[0]} | {alt} | {res['arm'][t.name]['cep50'][0]:.3f} → {res['arm'][o.name]['cep50'][0]:.3f} | "
                  f"{f1(dd['r50'])} | {f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} | {w} |")
    print("\n## 갈래 판정 (exp_078 0.6절)\n")
    sg = res["sign"]
    main_b = branch([v["paired"] for v in sg.values()])
    two_b = branch([v["two_level"] for v in sg.values()])
    com_b = branch([v["common"] for v in sg.values()])
    res["branch"] = {"paired": main_b, "two_level": two_b, "common_delivered": com_b, "signs": sg,
                     "obs_vs_true_sign": {k: cls(v["r50"]) for k, v in res["obs_vs_true"].items()}}
    print("| 방법 | 고도 | 쌍 | 2단계 | 공통 배달 | 관측 − 참 |")
    print("|---|---|---|---|---|---|")
    for k, v in sg.items():
        key, alt = k.split("@")
        print(f"| {key} | {alt} | {v['paired']} | {v['two_level']} | {v['common']} | {res['branch']['obs_vs_true_sign'][k]} |")
    print(f"\n**판정(쌍 구간, {len(sg)}단위): {main_b}** — 2단계 구간: {two_b}; 공통 배달 부분집합: {com_b}. "
          f"(+ 유의하게 큼, 0 구별 안 됨, − 유의하게 작음; 관측판 − 잔차 중앙값 변화)")
    json.dump(res, open(f"{HERE}/e21_stats.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
