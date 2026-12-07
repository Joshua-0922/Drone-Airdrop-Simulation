"""E5 / E6 / E11 aggregation (exp_070): rule arms and learned arms on the SAME scenarios (--scenario_sync).

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/pair/pair_agg.py > paper/data/pair/agg_pair.md
  (writes pair_stats.json next to this file; numpy only)

Scenario id = (eval seed, env slot). Every --scenario_sync JSON carries per-slot scenario fields; the script asserts that
they are identical across ALL arms before anything is compared (else it stops). Rows are ordered by (seed, slot).

Intervals (percentile 95%):
  paired     one scenario-resample index (B = 10,000 over the 600 scenarios) shared by both arms; policy seeds fixed.
  unpaired   the same data, but the rule arm gets its own independent index (what the old tables could do).
  two-level  policy seed (K = 3, with replacement, learned arm only) -> shared scenario resample, 10,000 reps.
Comparison = rule arm - RMR (relative CEP50 change %, same orientation as r1_ext_stats.json `X-RMR_local`).
Old unpaired reference: r1_ext_stats.json A.base_new.diff (fresh seeds) and B.rule.old.diff (old seeds 3000-5000).
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(f"{HERE}/../../..") if os.path.isdir(f"{HERE}/../../../isaac_lab") else \
    "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation"
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

EV = os.environ.get("PAIR_EVAL", f"{HERE}/eval")
OLD = json.load(open(f"{REPO}/paper/data/r1_ext/r1_ext_stats.json"))
B, RNG = 10000, 20261207
SEEDS, L0S = (6000, 7000, 8000), ("s1", "s2", "s4")
FIELDS = SB.FIELDS + ("cause",)
SCN = ("scn_target_x", "scn_target_y", "scn_spawn_x", "scn_spawn_y", "scn_spawn_z", "scn_vel0_x", "scn_vel0_y",
       "scn_cruise_yaw", "scn_wind_x", "scn_wind_y", "scn_bc", "scn_delay")
SGN = ("miss_along", "miss_left", "miss_along_app", "miss_left_app", "wind_along", "wind_left",
       "pred_nom_along", "pred_nom_left", "pred_gate_along", "pred_gate_left", "chk_wind_x", "chk_wind_y")
RULES = ["T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5", "WCv1.0", "WCv1.5", "WCv2.5", "BDv1.0", "HW",
         "HWfix_r0.5_v0.1", "NMPCv1.0", "NMPCv2.5"]
NAMES = {"T0": "근접 저속 낙하 (0.8 m, 0.6 m/s)", "T0fix_r0.3_v0.3": "근접 저속 낙하 (0.3 m, 0.3 m/s)",
         "T2v1.0": "등속 통과 1.0", "T2v1.5": "등속 통과 1.5", "T2v2.5": "등속 통과 2.5", "WCv1.0": "바람 인지 등속 1.0",
         "WCv1.5": "바람 인지 등속 1.5", "WCv2.5": "바람 인지 등속 2.5", "BDv1.0": "PX4 낙하 재현 1.0",
         "HW": "바람 보정 정지 낙하 (0.8, 0.6)", "HWfix_r0.5_v0.1": "바람 보정 정지 낙하 (0.5, 0.1)",
         "NMPCv1.0": "NMPC 1.0", "NMPCv2.5": "NMPC 2.5"}
rng = np.random.default_rng(RNG)
IDX = rng.integers(0, 600, (B, 600))           # shared (paired)
IDX_U = rng.integers(0, 600, (B, 600))         # independent index for the rule arm (unpaired on the same data)


def load1(f):
    r = json.load(open(f))
    e = r["episodes"]
    if "slot" not in e:
        raise SystemExit(f"{f}: not a --scenario_sync run")
    o = np.argsort(e["slot"], kind="stable")
    s = r["meta"]["seed"]
    d = {k: np.asarray(e[k], float)[o] for k in FIELDS + SCN + SGN if k in e}
    # first observation: full in the run directory, stripped from the paper/data copy (size); its check result is
    # kept in obs0_check.json there
    d["obs0"] = np.asarray(e["scn_obs0"], float)[o] if "scn_obs0" in e else None
    return d, [(s, int(e["slot"][i])) for i in o]


def cell(pat):
    """pattern with %d (eval seed) -> concatenated over the three seeds"""
    parts = [load1(pat % s) for s in SEEDS]
    ids = sum((p[1] for p in parts), [])
    d = {k: (np.concatenate([p[0][k] for p in parts]) if parts[0][0][k] is not None else None) for k in parts[0][0]}
    return d, ids


class Arm:
    def __init__(self, name, cells):
        self.name = name
        self.ids = cells[0][1]
        assert all(c[1] == self.ids for c in cells), f"{name}: cells not aligned"
        self.cells = [c[0] for c in cells]
        self.d = {k: np.stack([c[k] for c in self.cells]) for k in FIELDS}
        self.d["landed"] = self.d["landed"].astype(bool)
        self.K = len(cells)
        self.pt = SB.stats(self.d)


def have(pat):
    return all(os.path.exists(pat % s) for s in SEEDS)


def learned(tag):
    pats = [f"{EV}/{tag}_{l}_s%d.json" for l in L0S]
    return Arm(tag, [cell(p) for p in pats]) if all(have(p) for p in pats) else None


def rule(tag):
    p = f"{EV}/{tag}_s%d.json"
    return Arm(tag, [cell(p)]) if have(p) else None


def scenario_check(arms):
    """every scenario field identical across every arm/cell; returns a summary"""
    ref = arms[0].cells[0]
    out = {"arms": len(arms), "cells": sum(a.K for a in arms), "scenarios": len(arms[0].ids), "mismatch": {}}
    for a in arms:
        assert a.ids == arms[0].ids, f"{a.name}: scenario ids differ"
        for c in a.cells:
            for k in SCN:
                n = int((~np.isclose(c[k], ref[k], rtol=0, atol=0)).sum())
                if n:
                    out["mismatch"][f"{a.name}.{k}"] = n
            if c["obs0"] is not None and ref["obs0"] is not None:
                dd = np.abs(c["obs0"] - ref["obs0"])
                n = int((dd > 0).any(1).sum())
                if n:   # reported, not a mismatch below 1e-6 (float rounding of the attitude, see the note)
                    key = "obs0_rounding" if dd.max() < 1e-6 else "mismatch"
                    out.setdefault(key, {})[f"{a.name}.obs0"] = [n, float(dd.max())]
    return out


def wind_check(arms):
    """step-30 wind vector, slot by slot, against the first cell (NaN where the slot had already ended)"""
    ref = arms[0].cells[0]
    eq = tot = 0
    for a in arms:
        for c in a.cells:
            m = np.isfinite(c["chk_wind_x"]) & np.isfinite(ref["chk_wind_x"])
            tot += int(m.sum())
            eq += int(((c["chk_wind_x"] == ref["chk_wind_x"]) & (c["chk_wind_y"] == ref["chk_wind_y"]) & m).sum())
    return {"compared": tot, "identical": eq}


def r50(x, y):
    return 100 * (x["cep50"] / y["cep50"] - 1)


def comp(a, b, two=True):
    """a minus b (a = rule, b = learned): paired / unpaired / two-level intervals of the relative CEP50 change"""
    pa, pb = a.pt, b.pt
    pt = float(r50(pa, pb)[0])
    bp = r50(SB.stats(a.d, IDX), SB.stats(b.d, IDX))
    bu = r50(SB.stats(a.d, IDX_U), SB.stats(b.d, IDX))
    out = {"pt": pt, "paired": SB.ci(pt, bp), "unpaired_same_data": SB.ci(pt, bu)}
    full = SB.diff(pa, SB.stats(a.d, IDX), pb, SB.stats(b.d, IDX))
    out["paired_all"] = full
    if two:
        r2 = np.random.default_rng(RNG + 1)
        v = []
        for _ in range(B):
            ka = r2.integers(0, a.K, a.K)
            kb = r2.integers(0, b.K, b.K)
            ix = r2.integers(0, 600, (1, 600))
            v.append(r50(SB.stats({f: x[ka] for f, x in a.d.items()}, ix),
                         SB.stats({f: x[kb] for f, x in b.d.items()}, ix))[0])
        out["two_level"] = SB.ci(pt, np.array(v))
    # per-scenario correlation of the landing error (both delivered), rule vs each policy seed of the learned arm
    ea, eb = a.d["release_impact_err"], b.d["release_impact_err"]
    la, lb = a.d["landed"], b.d["landed"]
    cs = []
    for k in range(b.K):
        m = la[0] & lb[k]
        cs.append(float(np.corrcoef(ea[0][m], eb[k][m])[0, 1]))
    out["corr_err"] = cs
    # sign statistic (paired by construction): share of scenarios where the rule arm's landing error is LARGER than
    # the learned arm's, both delivered, averaged over the learned arm's policy seeds; scenario bootstrap (IDX)
    with np.errstate(invalid="ignore"):
        ind = np.stack([np.where(la[0] & lb[k], (ea[0] > eb[k]).astype(float), np.nan) for k in range(b.K)])
        sc = np.nanmean(ind, 0)
        bs = np.nanmean(sc[IDX], 1)
    out["share_rule_worse"] = SB.ci(100 * np.nanmean(sc), 100 * bs)
    return out


def old_ref(tag):
    """existing unpaired interval rule - RMR (fresh seeds if present, else old seeds)"""
    a = OLD["A"]["base_new"]["diff"].get(f"{tag}-RMR")
    if a:
        return {"set": "6000-8000 (exp_066/068, unpaired)", "r50": a["r50"]}
    b = OLD["B"]["rule"]["old"]["diff"].get(f"{tag}-RMR_local")
    if b:
        return {"set": "3000-5000 (other session, unpaired)", "r50": b["r50"]}
    return None


def f3(v): return f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
def w(v): return v[2] - v[1]


def signed_table(arms):
    """E11: medians / means of the signed components, per arm (delivered episodes), and the slope of the along/left
    miss on the mean wind's along/left component (least squares, all policy seeds pooled)"""
    rows = {}
    for a in arms:
        if a is None:
            continue
        c = {k: np.concatenate([x[k] for x in a.cells]) for k in SGN if k in a.cells[0]}
        land = np.isfinite(c["miss_along"])
        r = {"n": int(land.sum())}
        for k in ("miss_along", "miss_left"):
            v = c[k][land]
            bs = [np.mean(v[rng.integers(0, v.size, v.size)]) for _ in range(2000)]
            r[k] = {"mean": float(v.mean()), "ci": [float(x) for x in np.percentile(bs, [2.5, 97.5])],
                    "med": float(np.median(v)), "abs_med": float(np.median(np.abs(v)))}
        for ax in ("along", "left"):
            x, y = c[f"wind_{ax}"][land], c[f"miss_{ax}"][land]
            A = np.stack([x, np.ones_like(x)], 1)
            sl, ic = np.linalg.lstsq(A, y, rcond=None)[0]
            r[f"slope_{ax}"] = float(sl)
        rel = np.isfinite(c["pred_nom_along"])
        for ax in ("along", "left"):
            r[f"gate_shift_{ax}_mean"] = float(np.mean((c[f"pred_gate_{ax}"] - c[f"pred_nom_{ax}"])[rel]))
            r[f"pred_nom_{ax}_med"] = float(np.median(c[f"pred_nom_{ax}"][rel]))
        rows[a.name] = r
    return rows


def main():
    res = {"meta": {"B": B, "rng": RNG, "seeds": SEEDS, "orientation": "rule - RMR, relative CEP50 change %"}}
    L0, RMR = learned("SY_L0"), learned("SY_HAND")
    R = {t: rule(f"SY_{t}") for t in RULES}
    R = {t: a for t, a in R.items() if a is not None}
    allarms = [x for x in [L0, RMR] if x] + list(R.values())
    res["scenario_check"] = scenario_check(allarms)
    res["wind_check"] = wind_check(allarms)
    print("# E5 — 규칙 팔과 학습 팔의 쌍 시나리오 (exp_070)\n")
    print(f"시나리오 점검: {res['scenario_check']}\n\n돌풍(3 s 시점 바람) 점검: {res['wind_check']}\n")
    if res["scenario_check"]["mismatch"]:
        print("**시나리오 불일치가 있어 쌍 비교를 하지 않는다.**")
        json.dump(res, open(f"{HERE}/pair_stats.json", "w"), indent=1)
        return
    res["arm"] = {a.name: SB.summarise(a.pt, SB.stats(a.d, IDX)) for a in allarms}
    print("## 팔별 값 (시나리오 600, 학습 팔은 정책 seed 3 × 600)\n")
    print("| 팔 | 배달률 % | 시간 s | CEP50 m | CEP90 m |\n|---|---|---|---|---|")
    for a in allarms:
        s = res["arm"][a.name]
        print(f"| {NAMES.get(a.name[3:], a.name)} | {s['dl'][0]:.1f} | {s['t'][0]:.2f} | {s['cep50'][0]:.3f} "
              f"[{s['cep50'][1]:.3f}, {s['cep50'][2]:.3f}] | {s['cep90'][0]:.3f} |")
    res["diff"] = {}
    print("\n## 규칙 팔 − 잔차 (CEP50 상대 변화 %, 95% 구간)\n")
    print("| 규칙 팔 | 쌍 (시나리오) | 쌍 2단계 (정책 seed → 시나리오) | 같은 자료 비쌍 | 기존 비쌍 (seed 집합) | 폭 비 쌍/비쌍 | 착지 오차 상관 (정책 s1/s2/s4) | 규칙 팔 오차가 더 큰 시나리오 % |")
    print("|---|---|---|---|---|---|---|---|")
    for t, a in R.items():
        d = comp(a, RMR)
        o = old_ref(t)
        d["old_unpaired"] = o
        res["diff"][f"{t}-RMR"] = d
        print(f"| {NAMES[t]} | {f3(d['paired'])} | {f3(d['two_level'])} | {f3(d['unpaired_same_data'])} | "
              f"{f3(o['r50']) + ' (' + o['set'].split(' ')[0] + ')' if o else '—'} | "
              f"{w(d['paired']) / w(d['unpaired_same_data']):.2f} | {' / '.join(f'{c:.2f}' for c in d['corr_err'])} | "
              f"{d['share_rule_worse'][0]:.1f} [{d['share_rule_worse'][1]:.1f}, {d['share_rule_worse'][2]:.1f}] |")
    if L0 and RMR:
        d = comp(RMR, L0)
        res["diff"]["RMR-L0"] = d
        print(f"\n참고 RMR − L0 (학습 팔끼리, 같은 방식): 쌍 {f3(d['paired'])}, 2단계 {f3(d['two_level'])}, "
              f"상관 {' / '.join(f'{c:.2f}' for c in d['corr_err'][:1])}")
    print("\n## 배달률·시간 차이 (쌍, 규칙 팔 − 잔차)\n")
    print("| 규칙 팔 | 배달률 %p | 시간 s | 0.5 m 성공 %p |\n|---|---|---|---|")
    for t in R:
        p = res["diff"][f"{t}-RMR"]["paired_all"]
        print(f"| {NAMES[t]} | {f3(p['ddl'])} | {p['dt'][0]:+.2f} [{p['dt'][1]:+.2f}, {p['dt'][2]:+.2f}] | {f3(p['ds05'])} |")

    # ---------------- E6: rule arms on the observed state ----------------
    O = {t: rule(f"SYOB_{t}") for t in RULES}
    O = {t: a for t, a in O.items() if a is not None}
    if O:
        res["scenario_check_e6"] = scenario_check(allarms + list(O.values()))
        res["e6"] = {}
        print("\n# E6 — 규칙 팔이 정책의 관측(잡음·지연·편향)을 읽을 때\n")
        print(f"시나리오 점검: {res['scenario_check_e6']['mismatch'] or '불일치 0'}\n")
        print("| 규칙 팔 | CEP50 참 상태 → 관측 | 배달률 참 → 관측 | 관측 − 참 (쌍) | 관측판 − 잔차 (쌍) | 관측판 − 잔차 (2단계) |\n|---|---|---|---|---|---|")
        for t, a in O.items():
            tr = R.get(t)
            d_self = comp(a, tr, two=False) if tr else None
            d_rmr = comp(a, RMR)
            res["e6"][t] = {"obs-true": d_self, "obs-RMR": d_rmr,
                            "arm": SB.summarise(a.pt, SB.stats(a.d, IDX))}
            s = res["e6"][t]["arm"]
            st = res["arm"].get(f"SY_{t}")
            print(f"| {NAMES[t]} | {st['cep50'][0]:.3f} → {s['cep50'][0]:.3f} | {st['dl'][0]:.1f} → {s['dl'][0]:.1f} | "
                  f"{f3(d_self['paired']) if d_self else '—'} | {f3(d_rmr['paired'])} | {f3(d_rmr['two_level'])} |")

    # ---------------- E11: signed landing error ----------------
    e11 = {}
    for tag in ("SY_L0", "SY_HAND", "SY_OBSPATH", "SY_GATE", "SY_TRUEW", "SY0_L0", "SY0_HAND", "SY0_OBSPATH",
                "SY0_GATE", "SY0_TRUEW"):
        a = learned(tag)
        if a is not None:
            e11[tag] = a
    rr = {f"SY_{t}": R[t] for t in ("T0", "T0fix_r0.3_v0.3", "T2v1.0", "WCv1.0") if t in R}
    if e11:
        res["e11"] = signed_table(list(e11.values()) + list(rr.values()))
        print("\n# E11 — 부호 있는 착지 오차 (진행·왼쪽; 진행 방향 = 낙하 명령 순간의 수평 속도, 0.5 m/s 미만이면 접근 축)\n")
        print("| 팔 | n | 진행 평균 [95%] | 왼쪽 평균 [95%] | 진행 |중앙| | 왼쪽 |중앙| | 기울기 진행/평균풍 진행 | 기울기 왼쪽/평균풍 왼쪽 | 낙하 판정 보정 이동 진행/왼쪽 (평균) |")
        print("|---|---|---|---|---|---|---|---|---|")
        for k, r in res["e11"].items():
            ma, ml = r["miss_along"], r["miss_left"]
            print(f"| {k} | {r['n']} | {ma['mean']:+.3f} [{ma['ci'][0]:+.3f}, {ma['ci'][1]:+.3f}] | "
                  f"{ml['mean']:+.3f} [{ml['ci'][0]:+.3f}, {ml['ci'][1]:+.3f}] | {ma['abs_med']:.3f} | {ml['abs_med']:.3f} | "
                  f"{r['slope_along']:+.3f} | {r['slope_left']:+.3f} | "
                  f"{r['gate_shift_along_mean']:+.3f} / {r['gate_shift_left_mean']:+.3f} |")
        # paired CEP50 of the E11 arms against L0 at each s
        res["e11_diff"] = {}
        print("\n| 비교 (같은 s, 쌍) | CEP50 변화 % [쌍] | 2단계 |\n|---|---|---|")
        for pre in ("SY_", "SY0_"):
            base = e11.get(f"{pre}L0")
            for t in ("HAND", "OBSPATH", "GATE", "TRUEW"):
                a = e11.get(f"{pre}{t}")
                if base is None or a is None:
                    continue
                d = comp(a, base)
                res["e11_diff"][f"{pre}{t}-L0"] = d
                print(f"| {pre}{t} − {pre}L0 | {f3(d['paired'])} | {f3(d['two_level'])} |")
    json.dump(res, open(f"{HERE}/pair_stats.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
