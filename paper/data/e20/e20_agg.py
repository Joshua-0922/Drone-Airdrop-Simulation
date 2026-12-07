"""E20 / E4p aggregation (exp_071): lateral-steering rule arms and 6.1 m rule arms on the synchronised sample.

  ~/yoonho_ws/env_isaaclab/bin/python e20_agg.py > agg_e20.md      (writes e20_stats.json next to this file)

Inputs: learned arms (SY_L0_*, SY_HAND_*) and exp_070 rule arms (SY_<tag>_s*, 5.3 m) from paper/data/pair/eval;
new runs from E20_EVAL (default: ./eval). Scenario id = (eval seed, env slot); every scenario field of every arm is
asserted identical before any comparison.
Intervals (percentile 95%), B = 10,000, rng 20261207 drawn in the same order as pair_agg.py (so the paired index IDX
is the one exp_070 used):
  paired     shared scenario resample (policy seeds fixed)
  two-level  policy seed (K = 3, with replacement, learned arm) -> shared scenario resample (vectorised)
Comparison = rule arm - RMR (relative CEP50 / CEP90 change %, delivery-rate and <= 0.5 m points, delivery time s).
Pre-registered judgement: exp_071 sec. 0.2 (U-1..U-4 per altitude).
D-5 (appended section, 2026-12-08; branches pre-registered in 24_student_revision_log_r1 r3.1-0): definition of how the
existing delta-median treats undelivered episodes, and rule - RMR on the scenarios both delivered (paired IDX + two-level).
Then (r3.1, table A5) each rule arm at 6.1 m minus the same arm at 5.3 m (paired, no extra rng draws).
The sections above D-5 are byte-identical to the pre-D-5 output.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation"
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

PAIR = os.environ.get("PAIR_EVAL", f"{REPO}/paper/data/pair/eval")
EV = os.environ.get("E20_EVAL", f"{HERE}/eval")
B, RNG = 10000, 20261207
SEEDS, L0S = (6000, 7000, 8000), ("s1", "s2", "s4")
FIELDS = SB.FIELDS
SCN = ("scn_target_x", "scn_target_y", "scn_spawn_x", "scn_spawn_y", "scn_spawn_z", "scn_vel0_x", "scn_vel0_y",
       "scn_cruise_yaw", "scn_wind_x", "scn_wind_y", "scn_bc", "scn_delay")
SGN = ("miss_along", "miss_left")
rng = np.random.default_rng(RNG)
IDX = rng.integers(0, 600, (B, 600))           # = pair_agg.py IDX
_ = rng.integers(0, 600, (B, 600))             # pair_agg.py IDX_U (not used; keeps the stream aligned)
KSEL = json.load(open(f"{HERE}/k_selected.json"))["k"]

NAMES = {"T0": "근접 저속 낙하 (0.8 m, 0.6 m/s)", "T0fix_r0.3_v0.3": "근접 저속 낙하 (0.3 m, 0.3 m/s)",
         "T2v1.0": "등속 통과 1.0", "T2v1.5": "등속 통과 1.5", "T2v2.5": "등속 통과 2.5",
         "WCv1.0": "바람 인지 등속 1.0", "WCv1.5": "바람 인지 등속 1.5", "WCv2.5": "바람 인지 등속 2.5",
         "BDv1.0": "PX4 낙하 재현 1.0", "HW": "바람 보정 근접 저속 낙하 (0.8, 0.6)",
         "HWfix_r0.5_v0.1": "바람 보정 정지 후 낙하 (0.5, 0.1)", "NMPCv1.0": "NMPC 1.0", "NMPCv2.5": "NMPC 2.5"}
RULES53 = list(NAMES)


def load1(f):
    r = json.load(open(f))
    e = r["episodes"]
    if "slot" not in e:
        raise SystemExit(f"{f}: not a --scenario_sync run")
    o = np.argsort(e["slot"], kind="stable")
    d = {k: np.asarray(e[k], float)[o] for k in FIELDS + SCN + SGN if k in e}
    return d, [(r["meta"]["seed"], int(e["slot"][i])) for i in o], r["meta"]


def cell(pat):
    parts = [load1(pat % s) for s in SEEDS]
    ids = sum((p[1] for p in parts), [])
    d = {k: np.concatenate([p[0][k] for p in parts]) for k in parts[0][0]}
    return d, ids, parts[0][2]


class Arm:
    def __init__(self, name, pats, label):
        cells = [cell(p) for p in pats]
        self.name, self.label = name, label
        self.ids = cells[0][1]
        assert all(c[1] == self.ids for c in cells), f"{name}: cells not aligned"
        self.cells = [c[0] for c in cells]
        self.meta = cells[0][2]
        self.d = {k: np.stack([c[k] for c in self.cells]) for k in FIELDS}
        self.d["landed"] = self.d["landed"].astype(bool)
        self.K = len(cells)
        self.pt = SB.stats(self.d)
        self.bs = SB.stats(self.d, IDX)


def have(pat):
    return all(os.path.exists(pat % s) for s in SEEDS)


def rule(name, pat, label):
    return Arm(name, [pat], label) if have(pat) else None


def scenario_check(arms):
    ref = arms[0].cells[0]
    out = {"arms": len(arms), "cells": sum(a.K for a in arms), "scenarios": len(arms[0].ids), "mismatch": {}}
    for a in arms:
        assert a.ids == arms[0].ids, f"{a.name}: scenario ids differ"
        for c in a.cells:
            for k in SCN:
                n = int((c[k] != ref[k]).sum())
                if n:
                    out["mismatch"][f"{a.name}.{k}"] = n
    return out


def two_level(a, b, chunk=2000):
    """a rule (K = 1), b learned (K = 3): policy-seed resample of b, shared scenario resample; r50 of a vs b"""
    r2 = np.random.default_rng(RNG + 1)
    out = []
    da = {k: v.reshape(1, -1) for k, v in a.d.items()}
    db = {k: v.reshape(1, -1) for k, v in b.d.items()}
    for s in range(0, B, chunk):
        n = min(chunk, B - s)
        ix = r2.integers(0, 600, (n, 600))
        kb = r2.integers(0, b.K, (n, b.K))
        ixb = (kb[:, :, None] * 600 + ix[:, None, :]).reshape(n, -1)
        ka = r2.integers(0, a.K, (n, a.K))
        ixa = (ka[:, :, None] * 600 + ix[:, None, :]).reshape(n, -1)
        sa, sb = SB.stats(da, ixa), SB.stats(db, ixb)
        out.append(100 * (sa["cep50"] / sb["cep50"] - 1))
    return np.concatenate(out)


def comp(a, b, two=True):
    d = SB.diff(a.pt, a.bs, b.pt, b.bs)
    if two:
        d["r50_two_level"] = SB.ci(d["r50"][0], two_level(a, b))
    ea, eb, la, lb = a.d["release_impact_err"], b.d["release_impact_err"], a.d["landed"], b.d["landed"]
    with np.errstate(invalid="ignore"):
        ind = np.stack([np.where(la[0] & lb[k], (ea[0] > eb[k]).astype(float), np.nan) for k in range(b.K)])
        sc = np.nanmean(ind, 0)
        d["share_rule_worse"] = SB.ci(100 * np.nanmean(sc), 100 * np.nanmean(sc[IDX], 1))
    return d


def common_delivered(a, b):
    """D-5 scenario mask: rule arm a (K = 1) delivered AND learned arm b delivered under every policy seed."""
    return a.d["landed"][0] & b.d["landed"].all(0)


def two_level_valid(a, b, common, chunk=2000):
    """two_level() restricted to the common-delivered scenarios (mask resampled with its scenario)"""
    r2 = np.random.default_rng(RNG + 1)
    out = []
    da = {k: v.reshape(1, -1) for k, v in a.d.items()}
    db = {k: v.reshape(1, -1) for k, v in b.d.items()}
    va, vb = common.reshape(1, -1), np.tile(common, b.K).reshape(1, -1)
    for s in range(0, B, chunk):
        n = min(chunk, B - s)
        ix = r2.integers(0, 600, (n, 600))
        kb = r2.integers(0, b.K, (n, b.K))
        ixb = (kb[:, :, None] * 600 + ix[:, None, :]).reshape(n, -1)
        ka = r2.integers(0, a.K, (n, a.K))
        ixa = (ka[:, :, None] * 600 + ix[:, None, :]).reshape(n, -1)
        sa, sb = SB.stats(da, ixa, valid=va), SB.stats(db, ixb, valid=vb)
        out.append(100 * (sa["cep50"] / sb["cep50"] - 1))
    return np.concatenate(out)


def d5(a, b):
    """D-5 (16_advisor_cut_plan_r3 sec. 8.4): rule a - learned b on the scenarios both delivered.
    Same paired index IDX as the main table; two-level as two_level()."""
    common = common_delivered(a, b)
    va, vb = common[None, :], np.broadcast_to(common, b.d["landed"].shape)
    pa, pb = SB.stats(a.d, valid=va), SB.stats(b.d, valid=vb)
    ba, bb = SB.stats(a.d, IDX, valid=va), SB.stats(b.d, IDX, valid=vb)
    d = SB.diff(pa, ba, pb, bb)
    out = {"r50": d["r50"], "r90": d["r90"], "r50_two_level": SB.ci(d["r50"][0], two_level_valid(a, b, common)),
           "cep50_rule": float(pa["cep50"][0]), "cep50_learned": float(pb["cep50"][0]),
           "n_common": int(common.sum()), "n_rule_delivered": int(a.d["landed"][0].sum()),
           "n_learned_delivered_all_seeds": int(b.d["landed"].all(0).sum()),
           "n_learned_delivered_episodes": int(b.d["landed"].sum()),
           "n_rule_only": int((a.d["landed"][0] & ~b.d["landed"].all(0)).sum()),
           "n_learned_only": int((~a.d["landed"][0] & b.d["landed"].all(0)).sum())}
    return out


D5_DEF = ("Δ중앙값(기존 표의 정의): 각 팔의 착지 오차 중앙값을 **그 팔이 배달한 에피소드만으로** 계산한 뒤 "
          "(규칙 팔 중앙값 / 잔차 중앙값 − 1) × 100. 규칙 팔은 600 시나리오 가운데 배달한 것, 잔차는 정책 seed 3 × 600 = 1800 "
          "에피소드 가운데 배달한 것이 분모이므로 두 중앙값의 시나리오 집합이 다르다. 미배달 에피소드는 중앙값·90 백분위에서 빠지고, "
          "배달률과 ≤0.5 m 비율(분모 = 전 에피소드)에만 들어간다. 쌍 재표집은 시나리오(600)를 같은 인덱스로 뽑으며, 뽑힌 시나리오 "
          "가운데 각 팔이 배달한 것으로 중앙값을 다시 계산한다.")
D5_DEF_COMMON = ("D-5(가) 공통 배달 시나리오: 규칙 팔이 배달했고 잔차가 정책 seed 셋 모두에서 배달한 시나리오. 두 팔의 중앙값을 "
                 "이 같은 시나리오 집합에서 계산한다(잔차는 그 시나리오의 3 × 에피소드). 쌍 구간은 위와 같은 IDX(10,000회)로 시나리오와 "
                 "공통 배달 표시를 함께 재표집하고, 2단계는 two_level()과 같은 rng(20261208)로 정책 seed → 시나리오를 재표집한다.")


def judge(rows):
    """rows: {name: diff vs RMR}. Pre-registered exp_071 sec. 0.2."""
    small = {n: d for n, d in rows.items() if d["r50"][2] < 0}
    u4 = [n for n, d in small.items() if not d["dt"][1] > 0]
    u3 = [n for n, d in small.items() if d["dt"][1] > 0]
    best = min(rows, key=lambda n: rows[n]["r50"][0])
    bd = rows[best]
    if u4:
        v = "U-4"
    elif u3:
        v = "U-3"
    elif all(d["r50"][1] > 0 for d in rows.values()):
        v = "U-2"
    elif bd["r50"][1] <= 0 <= bd["r50"][2] and bd["dt"][1] > 0:
        v = "U-1"
    else:
        v = "판정 불가"
    return {"verdict": v, "U4_arms": u4, "U3_arms": u3, "most_accurate": best,
            "most_accurate_r50": bd["r50"], "most_accurate_dt": bd["dt"]}


def f1(v): return f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
def f2(v): return f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"


def main():
    res = {"meta": {"B": B, "rng": RNG, "seeds": SEEDS, "k_selected": KSEL, "pair_eval": PAIR, "e20_eval": EV,
                    "orientation": "rule - RMR; CEP relative change %, dl / s05 points, t s"}}
    L0 = Arm("L0", [f"{PAIR}/SY_L0_{l}_s%d.json" for l in L0S], "기반 정책")
    RMR = Arm("RMR", [f"{PAIR}/SY_HAND_{l}_s%d.json" for l in L0S], "잔차 (제안)")
    A53, A61, E20 = {}, {}, {}
    for t in RULES53:
        a = rule(f"{t}@5.3", f"{PAIR}/SY_{t}_s%d.json", NAMES[t])
        if a:
            A53[a.name] = a
    for arm, an in (("T2", "등속 통과"), ("WC", "바람 인지 등속")):
        for v in ("1.0", "1.5", "2.5"):
            k = KSEL[f"{arm}v{v}"]
            for alt, D in (("5.3", A53), ("6.1", A61)):
                a = rule(f"E20_{arm}v{v}@{alt}", f"{EV}/E20_{arm}v{v}_k{k}_alt{alt}_s%d.json",
                         f"{an} {v} + 횡 조향 k={k}")
                if a:
                    D[a.name] = a
                    E20[a.name] = (arm, v, alt)
            a = rule(f"{arm}v{v}@6.1", f"{EV}/SY_{arm}v{v}_alt6.1_s%d.json", NAMES[f"{arm}v{v}"])
            if a:
                A61[a.name] = a
    for t in ("BDv1.0", "HWfix_r0.5_v0.1", "NMPCv1.0"):
        a = rule(f"{t}@6.1", f"{EV}/SY_{t}_alt6.1_s%d.json", NAMES[t])
        if a:
            A61[a.name] = a
    allarms = [L0, RMR] + list(A53.values()) + list(A61.values())
    res["scenario_check"] = scenario_check(allarms)
    print("# E20 · E4p — 동기 표본의 규칙 팔 (exp_071)\n")
    print(f"선택된 k: {KSEL}\n\n시나리오 점검(팔 {res['scenario_check']['arms']}, 셀 {res['scenario_check']['cells']}, "
          f"시나리오 {res['scenario_check']['scenarios']}): 불일치 {res['scenario_check']['mismatch'] or '0'}\n")
    if res["scenario_check"]["mismatch"]:
        print("**시나리오 불일치 → 쌍 비교 중단**")
        json.dump(res, open(f"{HERE}/e20_stats.json", "w"), indent=1)
        return
    res["arm"] = {a.name: SB.summarise(a.pt, a.bs) | {"label": a.label, "release_alt_cmd": a.meta.get("release_alt"),
                                                    "lat_steer_gain": a.meta.get("lat_steer_gain", 0.0)}
                  for a in allarms}
    d = comp(RMR, L0)
    res["RMR-L0"] = d
    print(f"참고 잔차 − 기반 정책(쌍): 중앙값 {f1(d['r50'])}, 2단계 {f1(d['r50_two_level'])} (exp_070: −38.8 [−42.3, −35.6])\n")
    res["diff"], res["vs_k0"], res["judge"] = {}, {}, {}
    for tag, D in (("5.3", A53), ("6.1", A61)):
        print(f"## 고도 {tag} m — 팔별 값과 규칙 팔 − 잔차 (쌍, 시나리오 600; 학습 팔 정책 seed 3 × 600)\n")
        print("| 팔 | 낙하 고도 m | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | Δ중앙값 % 쌍 | Δ중앙값 2단계 | ΔCEP90 % | Δ배달률 %p | Δ시간 s | Δ≤0.5 m %p | 규칙 오차가 더 큰 시나리오 % |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for a in (L0, RMR):
            s = res["arm"][a.name]
            print(f"| {a.label} | {s['alt'][0]:.2f} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | "
                  f"{s['cep90'][0]:.3f} | {s['s05'][0]:.1f} | | | | | | | |")
        rows = {}
        for n, a in D.items():
            dd = comp(a, RMR)
            rows[n] = dd
            res["diff"][f"{n}-RMR"] = dd
            s = res["arm"][n]
            lab = ("**" + a.label + "**") if n in E20 else a.label
            print(f"| {lab} | {s['alt'][0]:.2f} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | "
                  f"{s['cep90'][0]:.3f} | {s['s05'][0]:.1f} | {f1(dd['r50'])} | {f1(dd['r50_two_level'])} | "
                  f"{f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} | {f1(dd['ds05'])} | "
                  f"{dd['share_rule_worse'][0]:.1f} [{dd['share_rule_worse'][1]:.1f}, {dd['share_rule_worse'][2]:.1f}] |")
        j = judge(rows)
        res["judge"][tag] = j
        j0 = judge({n: d for n, d in rows.items() if n not in E20})
        res["judge"][f"{tag}_without_E20"] = j0
        print(f"\n판정(고도 {tag} m, E20 팔 제외 — 기존 팔만): {j0['verdict']} — 가장 정확한 팔 {j0['most_accurate']} "
              f"(Δ중앙값 {f1(j0['most_accurate_r50'])}, Δ시간 {f2(j0['most_accurate_dt'])})")
        print(f"\n**판정(고도 {tag} m): {j['verdict']}** — U-4 후보 {j['U4_arms'] or '없음'}, U-3 후보 {j['U3_arms'] or '없음'}, "
              f"가장 정확한 팔 {j['most_accurate']} (Δ중앙값 {f1(j['most_accurate_r50'])}, Δ시간 {f2(j['most_accurate_dt'])})\n")
    order = {"U-4": 4, "U-3": 3, "판정 불가": 2, "U-1": 1, "U-2": 0}
    res["judge"]["overall"] = max((res["judge"][t]["verdict"] for t in ("5.3", "6.1")), key=lambda v: order[v])
    print(f"**전체 판정: {res['judge']['overall']}**\n")
    print("## E20 팔 − 같은 팔·속도·고도의 k = 0 (쌍, 규칙 팔끼리)\n")
    print("| 팔 | 고도 | k | Δ중앙값 % | ΔCEP90 % | Δ배달률 %p | Δ시간 s | 횡(왼쪽) |중앙| k=0 → k | 진행 |중앙| k=0 → k |")
    print("|---|---|---|---|---|---|---|---|---|")
    for n, (arm, v, alt) in E20.items():
        base = A53.get(f"{arm}v{v}@5.3") if alt == "5.3" else A61.get(f"{arm}v{v}@6.1")
        if base is None:
            continue
        a = (A53 if alt == "5.3" else A61)[n]
        dd = comp(a, base, two=False)
        def am(x, k):
            v_ = np.concatenate([c[k] for c in x.cells]) if k in x.cells[0] else np.array([np.nan])
            v_ = v_[np.isfinite(v_)]
            return float(np.median(np.abs(v_))) if v_.size else float("nan")
        sg = {f"{k}_{w}": am(x, k) for k in SGN for w, x in (("k0", base), ("k", a))}
        dd["signed_abs_median"] = sg
        res["vs_k0"][n] = dd
        print(f"| {a.label} | {alt} | {KSEL[f'{arm}v{v}']} | {f1(dd['r50'])} | {f1(dd['r90'])} | {f1(dd['ddl'])} | "
              f"{f2(dd['dt'])} | {sg['miss_left_k0']:.3f} → {sg['miss_left_k']:.3f} | {sg['miss_along_k0']:.3f} → {sg['miss_along_k']:.3f} |")
    # D-5 (16_advisor_cut_plan_r3 sec. 8.4; branches pre-registered in 24_student_revision_log_r1 r3.1-0)
    print("\n## D-5 — 미배달 처리와 공통 배달 시나리오의 중앙값 변화 (규칙 팔 − 잔차)\n")
    print(f"(나) {D5_DEF}\n\n(가) {D5_DEF_COMMON}\n")
    print("| 팔 | 고도 | 규칙 배달 /600 | 잔차 배달(정책 seed 셋 모두) /600 | 공통 배달 /600 | 규칙만 배달 | 잔차만 배달 | "
          "Δ중앙값 % (기존, 각 팔 배달분) | Δ중앙값 % 공통 쌍 | Δ중앙값 % 공통 2단계 | ΔCEP90 % 공통 | 중앙값 m 공통 (규칙 / 잔차) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    res["d5"] = {"definition_existing": D5_DEF, "definition_common": D5_DEF_COMMON, "rows": {}}
    targets = [n for n in ("E20_WCv1.0@5.3", "E20_WCv1.5@5.3", "E20_WCv2.5@5.3", "WCv1.0@5.3", "BDv1.0@5.3",
                           "E20_WCv1.0@6.1", "E20_WCv1.5@6.1", "E20_WCv2.5@6.1", "WCv1.0@6.1", "BDv1.0@6.1")]
    for n in targets:
        a = A53.get(n) or A61.get(n)
        if a is None:
            continue
        x = d5(a, RMR)
        x["r50_existing"] = res["diff"][f"{n}-RMR"]["r50"]
        res["d5"]["rows"][n] = x
        print(f"| {a.label} | {n.split('@')[1]} | {x['n_rule_delivered']} | {x['n_learned_delivered_all_seeds']} | "
              f"{x['n_common']} | {x['n_rule_only']} | {x['n_learned_only']} | {f1(x['r50_existing'])} | {f1(x['r50'])} | "
              f"{f1(x['r50_two_level'])} | {f1(x['r90'])} | {x['cep50_rule']:.3f} / {x['cep50_learned']:.3f} |")
    # r3.1 (16_advisor_cut_plan_r3 C1, table A5): each rule arm at 6.1 m minus the same arm at 5.3 m (paired, same IDX)
    print("\n## 고도 6.1 m − 5.3 m (같은 규칙 팔, 동기 표본 쌍; 부록 표 A5의 '6.1 대 5.3' 열)\n")
    print("| 팔 | Δ중앙값 % | ΔCEP90 % | Δ배달률 %p | Δ시간 s |")
    print("|---|---|---|---|---|")
    res["alt61_vs_53"] = {}
    for n61, a61 in A61.items():
        n53 = n61.replace("@6.1", "@5.3")
        a53 = A53.get(n53)
        if a53 is None:
            continue
        dd = comp(a61, a53, two=False)
        res["alt61_vs_53"][n61] = dd
        print(f"| {a61.label} | {f1(dd['r50'])} | {f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} |")
    json.dump(res, open(f"{HERE}/e20_stats.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
