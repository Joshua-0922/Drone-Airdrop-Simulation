"""exp_090 aggregation. ~/yoonho_ws/env_isaaclab/bin/python e90_agg.py > agg_e90.md   (writes e90_stats.json, fig7_stats.json)
Functions, rng and paired resample index of paper/data/e20o/e20o_agg.py (B = 10,000, rng 20261207). Differences are
method - proposed (landing-point residual); % = relative change of the method against the proposed method."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PD = os.path.dirname(HERE)
sys.path.insert(0, f"{PD}/e20o")
import e20o_agg as EA  # noqa: E402

SB, IDX = EA.SB, EA.IDX
EV = os.environ.get("E90_EVAL", f"{HERE}/eval")
PAIR, E20, E21 = f"{PD}/pair/eval", f"{PD}/e20/eval", f"{PD}/e21/eval"
SEL = json.load(open(f"{HERE}/sel.json"))["sel"]
L0S = EA.L0S
M = ["CCv1.0", "CCv1.5", "CCv2.5", "WCv1.0", "WCv1.5", "WCv2.5", "HW", "NMv1.0", "NMv1.5", "NMv2.5"]
NAME = {**{f"CCv{v}": f"CCIP {v}" for v in ("1.0", "1.5", "2.5")}, **{f"WCv{v}": f"바람 보정 CCIP {v}" for v in ("1.0", "1.5", "2.5")},
        "HW": "정지 후 낙하", **{f"NMv{v}": f"NMPC {v}" for v in ("1.0", "1.5", "2.5")}}
T0 = {**{f"CCv{v}": f"{E20}/SY_T2v{v}_alt6.1_s%d.json" for v in ("1.0", "1.5", "2.5")},
      **{f"WCv{v}": f"{E20}/SY_WCv{v}_alt6.1_s%d.json" for v in ("1.0", "1.5", "2.5")},
      "HW": f"{E20}/SY_HWfix_r0.5_v0.1_alt6.1_s%d.json", "NMv1.0": f"{E20}/SY_NMPCv1.0_alt6.1_s%d.json",
      "NMv1.5": f"{EV}/T0_NMv1.5_s%d.json", "NMv2.5": f"{E21}/T_SY_NMPCv2.5_alt6.1_s%d.json"}
WIND = ["steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
WN = dict(zip(WIND, ["평균풍만", "약한 돌풍", "강한 돌풍", "돌풍만 10 s", "돌풍만 3 s", "돌풍만 1 s", "돌풍만 0.3 s"]))
DRS = ["0", "0.5", "1.0", "1.5", "2.0", "2.5"]


def f1(v): return f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
def f2(v): return f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"
def verdict(v): return "제안이 이김" if v[1] > 0 else ("제안이 짐" if v[2] < 0 else "구별 안 됨")


def comp(a, b, two=False):
    d = EA.comp(a, b, two=two)
    d.pop("share_rule_worse", None)
    d["dt_pct"] = SB.ci(100 * (a.pt["t"][0] / b.pt["t"][0] - 1), 100 * (a.bs["t"] / b.bs["t"] - 1))
    d["prop_smaller"] = SB.ci(100 * (1 - b.pt["cep50"][0] / a.pt["cep50"][0]), 100 * (1 - b.bs["cep50"] / a.bs["cep50"]))
    return d


def check_meta(a, m):
    k, s = a.meta, SEL[m]
    assert k.get("state_source") == "observed" and abs(k["release_alt"] - 6.1) < 1e-9 and k.get("blind_heading") == "yaw", a.name
    assert k.get("request_lead", 0) == int(s["lead"]) and k.get("obs_decode", "direct") == s["decode"], a.name
    if m[:2] in ("CC", "WC", "NM"):
        assert abs(k["pass_speed"] - float(m[3:])) < 1e-9
    if m[:2] != "CC":
        assert k.get("wind_est_state") == "observed", a.name
    if m[:2] in ("WC", "HW"):
        assert abs(k["wind_lpf_tau"] - float(s["tau"])) < 1e-9
    if m == "HW":
        assert (k["hover_radius"], k["hover_speed"]) == (float(s["r"]), float(s["v"]))
    if m[:2] == "NM":
        n = k["nmpc"]
        assert (n["q_p_xy"], n["q_p_z"], n["q_u"], n["dob_c"]) == (float(s["qp"]), float(s["qp"]), float(s["qu"]), float(s["c"]))


def table(rows, ref, res, key):
    print("| 방법 | 시간 s | 배달률 % | 중앙값 m | P90 m | ≤0.5 m % | 중앙값 차이 % | P90 차이 % | 시간 차이 s | 시간 차이 % | 배달률 차이 %p | 공통 착지 중앙값 m (방법 / 제안) | 공통 착지 차이 % | 판정 |")
    print("|" + "---|" * 14)
    for a in rows:
        s = res["arm"][a.name] = SB.summarise(a.pt, a.bs)
        h = f"| {a.label} | {s['t'][0]:.2f} | {s['dl'][0]:.1f} | {s['cep50'][0]:.3f} [{s['cep50'][1]:.3f}, {s['cep50'][2]:.3f}] | {s['cep90'][0]:.3f} | {s['s05'][0]:.1f} |"
        if a is ref:
            print(h + " 기준 |" + " |" * 7)
            continue
        d, x = comp(a, ref, two=True), (EA.d5(a, ref) if a.K == 1 else None)
        res[key][a.name] = d | {"common": x, "verdict": verdict(d["r50"])}
        print(h + f" {f1(d['r50'])} | {f1(d['r90'])} | {f2(d['dt'])} | {f1(d['dt_pct'])} | {f1(d['ddl'])} | "
              + (f"{x['cep50_rule']:.3f} / {x['cep50_learned']:.3f} (n {x['n_common']}) | {f1(x['r50'])}" if x else " | ") + f" | {verdict(d['r50'])} |")
    print()


def causes(pat):
    """(600,) failure mask and cause names, rows in slot order."""
    bad, why = [], []
    for s in EA.SEEDS:
        r = json.load(open(pat % s))
        e, o = r["episodes"], np.argsort(r["episodes"]["slot"], kind="stable")
        bad.append(~np.asarray(e["landed"], bool)[o])
        why.append(np.array(r["cause_labels"])[np.asarray(e["cause"], int)[o]])
    return np.concatenate(bad), np.concatenate(why)


def sub(a, mask):
    """Arm restricted to the scenarios of ``mask`` (undefined outside), as SB.stats(valid=)."""
    v = np.broadcast_to(mask, a.d["landed"].shape)
    return SB.stats(a.d, valid=v), SB.stats(a.d, IDX, valid=v)


def main():
    res = {"meta": {"B": EA.B, "rng": EA.RNG, "seeds": EA.SEEDS, "sel": SEL, "orientation": "method - proposed"},
           "arm": {}, "main": {}, "true": {}, "oldblind": {}, "lat": {}, "fail": {}}
    L0 = EA.Arm("L0", [f"{PAIR}/SY_L0_{l}_s%d.json" for l in L0S], "기반 정책")
    P = EA.Arm("RMR", [f"{PAIR}/SY_HAND_{l}_s%d.json" for l in L0S], "**착지점 잔차(제안)**")
    A = {m: EA.Arm(f"E90_{m}", [f"{EV}/E90_{m}_s%d.json"], NAME[m]) for m in M}
    for m in M:
        check_meta(A[m], m)
    if sys.argv[1:] == ["main"]:          # table V right after the main evaluation
        sc = EA.scenario_check([L0, P, *A.values()])
        assert not sc["mismatch"], sc
        table([L0, P] + [A[m] for m in M], P, res, "main")
        for m in M:
            print(NAME[m], "; 제안이 더 작은 정도 %:", f1(res["main"][f"E90_{m}"]["prop_smaller"]))
        json.dump(res, open(f"{HERE}/e90_stats_main.json", "w"), indent=1, default=float)
        return
    T1 = {m: EA.Arm(f"T1_{m}", [f"{EV}/T1_{m}_s%d.json"], f"{NAME[m]} (참, 새 설정)") for m in M}
    T = {m: EA.Arm(f"T0_{m}", [T0[m]], f"{NAME[m]} (참, 기존 설정)") for m in M}
    O = {m: EA.Arm(f"B_{m}", [f"{EV}/B_{m}_s%d.json"], f"{NAME[m]} (이전 순항)") for m in M}
    LT = [EA.Arm("L_WCv1.0", [f"{EV}/L_WCv1.0_s%d.json"], "옆 조향 바람 보정 CCIP 1.0 (이 조건)"),
          EA.Arm("L_WCv2.5", [f"{EV}/L_WCv2.5_s%d.json"], "옆 조향 바람 보정 CCIP 2.5 (이 조건)"),
          EA.Arm("E20o_WCv1.0", [f"{PD}/e20o/eval/E20o_WCv1.0_k1_t2.0_alt6.1_s%d.json"], "옆 조향 1.0 (exp_073, 관측)"),
          EA.Arm("E20o_WCv2.5", [f"{PD}/e20o/eval/E20o_WCv2.5_k0.5_t1.0_alt6.1_s%d.json"], "옆 조향 2.5 (exp_073, 관측)"),
          EA.Arm("E20_WCv1.0", [f"{E20}/E20_WCv1.0_k1_alt6.1_s%d.json"], "옆 조향 1.0 (exp_071, 참 상태)"),
          EA.Arm("E20_WCv1.5", [f"{E20}/E20_WCv1.5_k1_alt6.1_s%d.json"], "옆 조향 1.5 (exp_071, 참 상태)"),
          EA.Arm("E20_WCv2.5", [f"{E20}/E20_WCv2.5_k0.5_alt6.1_s%d.json"], "옆 조향 2.5 (exp_071, 참 상태)")]
    sc = res["scenario_check"] = EA.scenario_check([L0, P, *A.values(), *T1.values(), *T.values(), *O.values(), *LT])
    print("# exp_090 — 같은 조건(잡음 관측, 같은 100 Hz 판정, 6.1 m)에서의 비교\n")
    print(f"시나리오 점검: 팔 {sc['arms']}, 셀 {sc['cells']}, 시나리오 {sc['scenarios']}, 불일치 {sc['mismatch'] or 0}\n")
    assert not sc["mismatch"]
    print("선택한 설정(시드 1000, 6.1 m): " + "; ".join(f"{NAME[m]} " + ", ".join(f"{k}={SEL[m][k]}" for k in ("tau", "r", "v", "qp", "qu", "c", "lead", "decode") if k in SEL[m]) for m in M) + "\n")
    print("## 1. 새 표 V (주 평가)\n")
    table([L0, P] + [A[m] for m in M], P, res, "main")
    print("## 2. 참고: 참 상태, 6.1 m\n")
    table([P] + [T[m] for m in M] + [T1[m] for m in M], P, res, "true")
    print("## 3. 참고: 이전 순항 방식(현재 속도 방향)\n")
    table([P] + [O[m] for m in M], P, res, "oldblind")
    print("## 4. 참고: 옆으로 조향하는 변형\n")
    table([P] + LT, P, res, "lat")

    print("## 5. 실패한 비행\n")
    print("| 묶음 | 방법별 실패 수 | 모든 방법 공통 실패 | 공통 실패의 원인(CCIP 1.0 기준) | 그 시나리오에서 제안의 실패(정책 A/B/C) |\n|---|---|---|---|---|")
    pf = [causes(f"{PAIR}/SY_HAND_{l}_s%d.json")[0] for l in L0S]
    for tag, lab, pre in (("main", "새 조건", f"{EV}/E90_"), ("oldblind", "이전 순항", f"{EV}/B_")):
        f = {m: causes(f"{pre}{m}_s%d.json") for m in M}
        c = np.all([f[m][0] for m in M], 0)
        w, n = np.unique(f["CCv1.0"][1][c], return_counts=True)
        allw = {m: dict(zip(*[x.tolist() for x in np.unique(f[m][1][f[m][0]], return_counts=True)])) for m in M}
        res["fail"][tag] = {"n": {m: int(f[m][0].sum()) for m in M}, "common": int(c.sum()), "common_causes": dict(zip(w.tolist(), n.tolist())),
                            "causes": allw, "proposed_fail_in_common": [int(x[c].sum()) for x in pf]}
        r = res["fail"][tag]
        print(f"| {lab} | {', '.join(f'{NAME[m]} {v}' for m, v in r['n'].items())} | {r['common']} | {r['common_causes']} | {r['proposed_fail_in_common']} |")
    print(f"\n제안의 전체 실패(정책 A/B/C): {[int(x.sum()) for x in pf]} / 600\n")

    # ---------------------------------------------------------------- figure 7
    F = {"meta": {"note": "synchronised scenarios, seeds 6000/7000/8000 x 200; value [point, lo, hi]; diff = method - proposed, paired, %; "
                          "RMR = proposed on the SAME scenarios (pair/eval and S_RMR_*); figure 7 of r7 drew the non-synchronised r2exp values for L0 / RMR",
                  "keys": "base|wind[cond]|dr[s]|bins[bin] -> arm {CCv1.0, WCv1.0, RMR[, L0]} -> cep50, dl, t; diff -> r50, verdict"},
         "base": {}, "wind": {}, "dr": {}, "bins": {}}
    w = np.hypot(P.cells[0]["scn_wind_x"], P.cells[0]["scn_wind_y"])
    print("## 6. 바람 조건별 (그림 7)\n")
    print("| 조건 | 시나리오 | CCIP 1.0 m | 바람 보정 CCIP 1.0 m | 제안 m (같은 시나리오) | CCIP − 제안 % | 판정 | 바람 보정 CCIP − 제안 % | 판정 | 배달률 % CCIP / 바람 보정 / 제안 |")
    print("|" + "---|" * 10)

    def line(lab, n, st, where):
        o = {"arm": {}, "diff": {}, "scenarios": n}
        for k, (pt, bs) in st.items():
            o["arm"][k] = {x: SB.ci(pt[x][0], bs[x]) for x in ("cep50", "cep90", "dl", "t")}
        for k in ("CCv1.0", "WCv1.0"):
            d = SB.diff(*st[k], *st["RMR"])
            o["diff"][k] = {"r50": d["r50"], "dt": d["dt"], "ddl": d["ddl"], "verdict": verdict(d["r50"])}
        where[lab[0]] = o
        c = lambda k: "{:.3f} [{:.3f}, {:.3f}]".format(*o["arm"][k]["cep50"])  # noqa: E731
        print(f"| {lab[1]} | {n} | {c('CCv1.0')} | {c('WCv1.0')} | {c('RMR')} | {f1(o['diff']['CCv1.0']['r50'])} | {o['diff']['CCv1.0']['verdict']} | "
              f"{f1(o['diff']['WCv1.0']['r50'])} | {o['diff']['WCv1.0']['verdict']} | " + " / ".join(f"{o['arm'][k]['dl'][0]:.1f}" for k in ("CCv1.0", "WCv1.0", "RMR")) + " |")

    full = {"CCv1.0": A["CCv1.0"], "WCv1.0": A["WCv1.0"], "RMR": P, "L0": L0}
    for b, lo, hi in SB.BINS:
        mk = (w >= lo) & (w < hi)
        line((b, f"평균풍 {b} m/s (s = 1)"), int(mk.sum()), {k: sub(a, mk) for k, a in full.items()}, F["bins"])
    line(("base", "기본 (s = 1)"), 600, {k: (a.pt, a.bs) for k, a in full.items()}, F)

    def cond(tag, lab, where, key, rmr):
        a = {k: EA.Arm(f"S_{k}_{tag}", [f"{EV}/S_{k}_{tag}_s%d.json"], k) for k in ("CCv1.0", "WCv1.0")}
        a["RMR"] = EA.Arm(f"S_RMR_{tag}", rmr, "RMR")
        mm = EA.scenario_check(list(a.values()))["mismatch"]
        assert not mm, (tag, mm)
        line((key, lab), 600, {k: (x.pt, x.bs) for k, x in a.items()}, where)
    for c in WIND:
        cond(c, WN[c], F["wind"], c, [f"{EV}/S_RMR_{l}_{c}_s%d.json" for l in L0S])
    for s in DRS:
        if s == "1.0":
            F["dr"]["1.0"] = F["base"]
            continue
        cond(f"dr{s}", f"외란 세기 {s}", F["dr"], s, [f"{PAIR}/SY0_HAND_{l}_s%d.json" if s == "0" else f"{EV}/S_RMR_{l}_dr{s}_s%d.json" for l in L0S])
    print()
    json.dump(F, open(f"{HERE}/fig7_stats.json", "w"), indent=1, default=float)
    json.dump(res, open(f"{HERE}/e90_stats.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
