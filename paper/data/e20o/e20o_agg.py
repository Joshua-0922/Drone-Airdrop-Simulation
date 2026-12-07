"""E20o aggregation (exp_073): wind-aware lateral-steering rule arm under the policy's observation, (k, tau) re-selected
at seed 1000 (kt_selected.json), on the synchronised sample.

  ~/yoonho_ws/env_isaaclab/bin/python e20o_agg.py > agg_e20o.md      (writes e20o_stats.json next to this file)

Inputs: learned arms (SY_L0_*, SY_HAND_*) from paper/data/pair/eval; true-state E20 arms (E20_WCv*_k*_alt*) from
paper/data/e20/eval; observed E20o arms from E20O_EVAL (default ./eval). Scenario id = (eval seed, env slot); every
scenario field of every arm is asserted identical before any comparison.
Intervals (percentile 95 %), B = 10,000, rng 20261207 drawn exactly as e20_agg.py / pair_agg.py (same paired index IDX,
so the true-state E20 rows reproduce paper/data/e20/agg_e20.md):
  paired     shared scenario resample (policy seeds fixed)
  two-level  policy seed (K = 3, with replacement, learned arm) -> shared scenario resample (rng 20261208 per call)
Comparison = rule arm - RMR (relative CEP50 / CEP90 change %, delivery-rate and <= 0.5 m points, delivery time s),
D-5 common-delivered median, and observed - true-state (same arm, rule vs rule, paired).
Pre-registered branches: exp_073 sec. 0.4 (O-1 / O-2 / O-3 on the 2.5 m/s arm at 5.3 and 6.1 m; 1.0 m/s auxiliary).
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
E20 = os.environ.get("E20_EVAL", f"{REPO}/paper/data/e20/eval")
EV = os.environ.get("E20O_EVAL", f"{HERE}/eval")
B, RNG = 10000, 20261207
SEEDS, L0S = (6000, 7000, 8000), ("s1", "s2", "s4")
FIELDS = SB.FIELDS
SCN = ("scn_target_x", "scn_target_y", "scn_spawn_x", "scn_spawn_y", "scn_spawn_z", "scn_vel0_x", "scn_vel0_y",
       "scn_cruise_yaw", "scn_wind_x", "scn_wind_y", "scn_bc", "scn_delay")
SGN = ("miss_along", "miss_left")
rng = np.random.default_rng(RNG)
IDX = rng.integers(0, 600, (B, 600))           # = pair_agg.py / e20_agg.py IDX
_ = rng.integers(0, 600, (B, 600))             # pair_agg.py IDX_U (not used; keeps the stream aligned)
KT = json.load(open(f"{HERE}/kt_selected.json"))["sel"]
K_TRUE = {"1.0": "1", "2.5": "0.5"}            # E20 (exp_071) selected k, true state, tau 1.0
SPEEDS, ALTS = ("1.0", "2.5"), ("5.3", "6.1")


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
        self.name, self.label, self.pats = name, label, pats
        self.ids = cells[0][1]
        assert all(c[1] == self.ids for c in cells), f"{name}: cells not aligned"
        self.cells = [c[0] for c in cells]
        self.meta = cells[0][2]
        self.d = {k: np.stack([c[k] for c in self.cells]) for k in FIELDS}
        self.d["landed"] = self.d["landed"].astype(bool)
        self.K = len(cells)
        self.pt = SB.stats(self.d)
        self.bs = SB.stats(self.d, IDX)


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


def _two(a, b, va=None, vb=None, chunk=2000):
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
        sa, sb = SB.stats(da, ixa, valid=va), SB.stats(db, ixb, valid=vb)
        out.append(100 * (sa["cep50"] / sb["cep50"] - 1))
    return np.concatenate(out)


def comp(a, b, two=True):
    d = SB.diff(a.pt, a.bs, b.pt, b.bs)
    if two:
        d["r50_two_level"] = SB.ci(d["r50"][0], _two(a, b))
    ea, eb, la, lb = a.d["release_impact_err"], b.d["release_impact_err"], a.d["landed"], b.d["landed"]
    with np.errstate(invalid="ignore"):
        ind = np.stack([np.where(la[0] & lb[k], (ea[0] > eb[k]).astype(float), np.nan) for k in range(b.K)])
        sc = np.nanmean(ind, 0)
        d["share_rule_worse"] = SB.ci(100 * np.nanmean(sc), 100 * np.nanmean(sc[IDX], 1))
    return d


def d5(a, b):
    """D-5 as e20_agg.d5: rule a - learned b on the scenarios a delivered and b delivered under every policy seed."""
    common = a.d["landed"][0] & b.d["landed"].all(0)
    va, vb = common[None, :], np.broadcast_to(common, b.d["landed"].shape)
    pa, pb = SB.stats(a.d, valid=va), SB.stats(b.d, valid=vb)
    ba, bb = SB.stats(a.d, IDX, valid=va), SB.stats(b.d, IDX, valid=vb)
    d = SB.diff(pa, ba, pb, bb)
    two = _two(a, b, common.reshape(1, -1), np.tile(common, b.K).reshape(1, -1))
    return {"r50": d["r50"], "r90": d["r90"], "r50_two_level": SB.ci(d["r50"][0], two),
            "cep50_rule": float(pa["cep50"][0]), "cep50_learned": float(pb["cep50"][0]), "n_common": int(common.sum())}


def sign(v):
    return "+" if v[1] > 0 else ("−" if v[2] < 0 else "0")


def branch(s53, s61):
    """exp_073 sec. 0.4 on the paired-interval signs of the 2.5 m/s arm at 5.3 and 6.1 m."""
    s = (s53, s61)
    if "+" in s and "−" in s:
        return "갈래 밖(고도별 반대) — 지도교수"
    if s == ("+", "+"):
        return "O-1"
    if "−" in s:
        return "O-3"
    return "O-2"


def windest(pats):
    out = []
    for p in pats:
        for sd in SEEDS:
            f = os.path.splitext(p % sd)[0] + ".windest.json"
            if os.path.exists(f):
                out.append(json.load(open(f)))
    if not out:
        return None
    n = sum(w["n"] for w in out)
    rm = np.sqrt(sum(w["n"] * w["rmse_vec_mps"] ** 2 for w in out) / n)
    sb = sum(w["n"] * w["speed_bias_mps"] for w in out) / n
    return {"n": n, "rmse_vec_mps": float(rm), "speed_bias_mps": float(sb)}


def f1(v): return f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
def f2(v): return f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"


def main():
    res = {"meta": {"B": B, "rng": RNG, "seeds": SEEDS, "kt_selected": KT, "k_true": K_TRUE, "pair_eval": PAIR,
                    "e20_eval": E20, "e20o_eval": EV,
                    "orientation": "rule - RMR; CEP relative change %, dl / s05 points, t s"}}
    L0 = Arm("L0", [f"{PAIR}/SY_L0_{l}_s%d.json" for l in L0S], "기반 정책")
    RMR = Arm("RMR", [f"{PAIR}/SY_HAND_{l}_s%d.json" for l in L0S], "잔차 (제안)")
    TR, OB = {}, {}
    for v in SPEEDS:
        k, t = KT[f"WCv{v}"]["k"], KT[f"WCv{v}"]["tau"]
        for a in ALTS:
            TR[(v, a)] = Arm(f"E20_WCv{v}@{a}", [f"{E20}/E20_WCv{v}_k{K_TRUE[v]}_alt{a}_s%d.json"],
                             f"참 상태 바람 인지 {v} + 횡 k={K_TRUE[v]}, τ=1.0")
            OB[(v, a)] = Arm(f"E20o_WCv{v}@{a}", [f"{EV}/E20o_WCv{v}_k{k}_t{t}_alt{a}_s%d.json"],
                             f"관측 바람 인지 {v} + 횡 k={k}, τ={t}")
            assert OB[(v, a)].meta.get("state_source") == "observed" and OB[(v, a)].meta.get("wind_est_state") == "observed"
            assert abs(OB[(v, a)].meta["wind_lpf_tau"] - float(t)) < 1e-9 and abs(OB[(v, a)].meta["lat_steer_gain"] - float(k)) < 1e-9
            assert abs(OB[(v, a)].meta["release_alt"] - float(a)) < 1e-9
    allarms = [L0, RMR] + list(TR.values()) + list(OB.values())
    res["scenario_check"] = scenario_check(allarms)
    print("# E20o — 관측 조건에서 재조정한 횡 조향 바람 인지 팔 (exp_073)\n")
    print(f"선택된 (k, τ) (seed 1000, 관측): {json.dumps({v: (KT[f'WCv{v}']['k'], KT[f'WCv{v}']['tau'], KT[f'WCv{v}']['note']) for v in SPEEDS}, ensure_ascii=False)}; "
          f"참 상태판 k: {K_TRUE} (τ 1.0)\n")
    print(f"시나리오 점검(팔 {res['scenario_check']['arms']}, 셀 {res['scenario_check']['cells']}, "
          f"시나리오 {res['scenario_check']['scenarios']}): 불일치 {res['scenario_check']['mismatch'] or '0'}\n")
    if res["scenario_check"]["mismatch"]:
        print("**시나리오 불일치 → 쌍 비교 중단**")
        json.dump(res, open(f"{HERE}/e20o_stats.json", "w"), indent=1)
        return
    res["arm"] = {a.name: SB.summarise(a.pt, a.bs) | {"label": a.label, "windest": windest(a.pats)} for a in allarms}
    res["diff"], res["d5"], res["obs_vs_true"], res["sign"] = {}, {}, {}, {}
    for alt in ALTS:
        print(f"## 고도 {alt} m — 팔별 값과 규칙 팔 − 잔차 (쌍, 시나리오 600; 학습 팔 정책 seed 3 × 600)\n")
        print("| 팔 | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | Δ중앙값 % 쌍 | Δ중앙값 2단계 | Δ중앙값 공통 배달 쌍 | 공통 2단계 | "
              "ΔCEP90 % | Δ배달률 %p | Δ시간 s | Δ≤0.5 m %p | 규칙 오차가 더 큰 시나리오 % |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for a in (L0, RMR):
            s = res["arm"][a.name]
            print(f"| {a.label} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | {s['cep90'][0]:.3f} | "
                  f"{s['s05'][0]:.1f} | | | | | | | | | |")
        for v in SPEEDS:
            for a, bold in ((TR[(v, alt)], False), (OB[(v, alt)], True)):
                dd, x = comp(a, RMR), d5(a, RMR)
                res["diff"][f"{a.name}-RMR"], res["d5"][a.name] = dd, x
                s = res["arm"][a.name]
                lab = f"**{a.label}**" if bold else a.label
                print(f"| {lab} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} | {s['cep90'][0]:.3f} | "
                      f"{s['s05'][0]:.1f} | {f1(dd['r50'])} | {f1(dd['r50_two_level'])} | {f1(x['r50'])} | "
                      f"{f1(x['r50_two_level'])} | {f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} | {f1(dd['ds05'])} | "
                      f"{dd['share_rule_worse'][0]:.1f} [{dd['share_rule_worse'][1]:.1f}, {dd['share_rule_worse'][2]:.1f}] |")
                if bold:
                    p, tl = dd["r50"], dd["r50_two_level"]
                    res["sign"][f"{v}@{alt}"] = {"paired": sign(p), "two_level": sign(tl)}
        print()
    print("## 관측판 − 참 상태판 (같은 팔·속도·고도, 쌍, 규칙 팔끼리)\n")
    print("| 속도 | 고도 | Δ중앙값 % | ΔCEP90 % | Δ배달률 %p | Δ시간 s | 횡(왼쪽) |중앙| 참 → 관측 | 진행 |중앙| 참 → 관측 | "
          "바람 추정 RMSE m/s 참 → 관측 | 속력 편향 m/s 참 → 관측 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for v in SPEEDS:
        for alt in ALTS:
            o, t = OB[(v, alt)], TR[(v, alt)]
            dd = comp(o, t, two=False)

            def am(x, k):
                v_ = np.concatenate([c[k] for c in x.cells]) if k in x.cells[0] else np.array([np.nan])
                v_ = v_[np.isfinite(v_)]
                return float(np.median(np.abs(v_))) if v_.size else float("nan")
            dd["signed_abs_median"] = {f"{k}_{w}": am(x, k) for k in SGN for w, x in (("true", t), ("obs", o))}
            res["obs_vs_true"][f"{v}@{alt}"] = dd
            wt, wo = res["arm"][t.name]["windest"], res["arm"][o.name]["windest"]
            sg = dd["signed_abs_median"]
            print(f"| {v} | {alt} | {f1(dd['r50'])} | {f1(dd['r90'])} | {f1(dd['ddl'])} | {f2(dd['dt'])} | "
                  f"{sg['miss_left_true']:.3f} → {sg['miss_left_obs']:.3f} | {sg['miss_along_true']:.3f} → {sg['miss_along_obs']:.3f} | "
                  f"{wt['rmse_vec_mps']:.3f} → {wo['rmse_vec_mps']:.3f} | {wt['speed_bias_mps']:+.3f} → {wo['speed_bias_mps']:+.3f} |")
    print("\n## 갈래 판정 (exp_073 0.4절)\n")
    sg = res["sign"]
    main_b = branch(sg["2.5@5.3"]["paired"], sg["2.5@6.1"]["paired"])
    two_b = branch(sg["2.5@5.3"]["two_level"], sg["2.5@6.1"]["two_level"])
    aux_b = branch(sg["1.0@5.3"]["paired"], sg["1.0@6.1"]["paired"])
    res["branch"] = {"main_2.5_paired": main_b, "main_2.5_two_level": two_b, "aux_1.0_paired": aux_b, "signs": sg}
    for v in SPEEDS:
        for alt in ALTS:
            d = res["diff"][f"E20o_WCv{v}@{alt}-RMR"]
            print(f"- {v} m/s, {alt} m: Δ중앙값 쌍 {f1(d['r50'])} → {sg[f'{v}@{alt}']['paired']}, "
                  f"2단계 {f1(d['r50_two_level'])} → {sg[f'{v}@{alt}']['two_level']}")
    print(f"\n**판정(2.5 m/s, 쌍 구간): {main_b}** (2단계 구간으로 같은 규칙을 적용하면 {two_b}; "
          f"보조 1.0 m/s에 같은 규칙을 적용하면 {aux_b} — 갈래를 바꾸지 않음)")
    json.dump(res, open(f"{HERE}/e20o_stats.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
