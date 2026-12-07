"""exp_069 aggregation (M1, re-review condition 1): external comparison methods of the other session on the fresh eval seeds
{6000,7000,8000}, side by side with the old eval seeds {3000,4000,5000}.

  ~/yoonho_ws/env_isaaclab/bin/python m1_agg.py > agg_m1.md      (CPU only; writes m1_stats.json next to this file)

Inputs
  EV  = <this dir>/eval                  new runs of m1_run.sh (WIND / TRUEW on the frozen policy, rule arms, NMPC, sweep;
                                          + old-seed WIND_g0.75_s2 / TRUEW_g0.75_s4 completing the per-policy gain rule)
  M4  = paper/data/m4_fresh/eval         L0 / HAND (= RMR) at s = 1, old and new seeds, local (exp_065)
  E66 = paper/data/r1_ext/r1exp/eval     T0, T0fix, T2v*, HWfix at s = 1, new seeds (exp_066), and L0 / HAND at s = 0
  R2  = paper/data/r2exp/eval            L0 / HAND at the sweep conditions, T0 / T2v1.0 at s != 1, alt 6.1 baselines (exp_068)
  FIN = paper/data/r1_ext/final          other session's old-seed runs (side-by-side columns)
Helpers (Arm, load, dif, two_level, verdict) are imported from paper/data/r1_ext/agg_r1_ext.py: scenario-id alignment
(eval seed, payload_bc_scale, release_delay), identical id lists share one resample index (paired), otherwise independent
(unpaired); percentile 95%, B = 10,000 scenario resamples (cluster over policy seeds), rng 20261207. Two-level bootstrap here
with 10,000 resamples (policy seed -> scenario). s = 0 has a constant scenario id -> every arm unpaired there.
Gain rule (pre-registered, 11 sec. 4.1 (b)): per-policy gain = validation seed 1000 CEP50 minimum (r1_ext/windreg/val_tables.md):
WIND s1/s2/s4 = 0.5/0.75/0.5, TRUEW = 0.5/0.5/0.75. The common gain 0.5 is reported for continuity.
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get("REPO", "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation")
PD = f"{REPO}/paper/data"
sys.path.insert(0, f"{PD}/r1_ext")
sys.path.insert(0, f"{REPO}/isaac_lab")
import agg_r1_ext as G  # noqa: E402
from agg_r1_ext import Arm, load, learned, single, dif, shared, verdict, SB  # noqa: E402

EV, M4, E66, R2, FIN = f"{HERE}/eval", f"{PD}/m4_fresh/eval", f"{PD}/r1_ext/r1exp/eval", f"{PD}/r2exp/eval", f"{PD}/r1_ext/final"
NEW, OLD, L0S = (6000, 7000, 8000), (3000, 4000, 5000), ("s1", "s2", "s4")
SEL = {"WIND": {"s1": "0.5", "s2": "0.75", "s4": "0.5"}, "TRUEW": {"s1": "0.5", "s2": "0.5", "s4": "0.75"}}
OLDST = json.load(open(f"{PD}/r1_ext/r1_ext_stats.json"))["B"]
ex = lambda *ps: all(os.path.exists(p) for p in ps)


def find(name, seeds, dirs):
    """first dir holding <name>_s<seed>.json for every seed -> pattern with %d"""
    for d in dirs:
        if ex(*[f"{d}/{name}_s{s}.json" for s in seeds]):
            return f"{d}/{name}_s%d.json"
    return None


def pol_arm(name, fam, gains, cond, seeds, dirs, l0s=L0S):
    """WIND / TRUEW arm over the 3 policies, gain per policy (dict) -> Arm or None"""
    cells = []
    for l in l0s:
        p = find(f"{fam}_g{gains[l]}_{l}_{cond}", seeds, dirs)
        if p is None:
            return None
        cells.append(load(p, seeds))
    return Arm(name, cells, unpaired_key=(f"u_{name}_{cond}" if cond == "dr0" else None))


def two_level(arms, pairs, reps=10000):
    return G.two_level(arms, pairs, reps)


def p_verdict(pool, tl, per):
    """14 sec. 4.2 axis P on RMR - WIND"""
    if pool[1] > 0:
        return "P-병"
    if pool[2] < 0 and tl[2] < 0:
        return "P-갑" if all(v[2] < 0 for v in per.values()) else "P-갑′"
    return "P-을"


# ================================================================================================= E1: frozen policy
def e1(seeds, tag):
    A = {"L0": learned("L0", f"{M4}/L0_%s_dr1.0_s%d.json", seeds), "RMR": learned("RMR", f"{M4}/HAND_%s_dr1.0_s%d.json", seeds)}
    dirs = [EV, FIN]
    for fam in ("WIND", "TRUEW"):
        a = pol_arm(f"{fam}_sel", fam, SEL[fam], "dr1.0", seeds, dirs)
        if a: A[f"{fam}_sel"] = a
        for g in ("0.5", "1.0"):
            a = pol_arm(f"{fam}_g{g}", fam, {l: g for l in L0S}, "dr1.0", seeds, dirs)
            if a: A[f"{fam}_g{g}"] = a
    # TRUEW_sel of exp_066 (fresh seeds) as a fallback / regression reference
    if "TRUEW_sel" not in A and tag == "new" and ex(*[f"{E66}/TRUEW_{l}_dr1.0_s{s}.json" for l in L0S for s in seeds]):
        A["TRUEW_sel"] = learned("TRUEW_sel", f"{E66}/TRUEW_%s_dr1.0_s%d.json", seeds)
    ref = A["L0"]
    assert all(A[a].ids == ref.ids for a in A), f"{tag}: arms on the frozen policy not aligned"
    pairs = [(a, b) for a in A for b in ("L0", "RMR") if a != b]
    pairs += [("RMR", a) for a in A if a.startswith(("WIND", "TRUEW"))]
    pairs += [(t, w) for t, w in (("TRUEW_sel", "WIND_sel"), ("TRUEW_g0.5", "WIND_g0.5")) if t in A and w in A]
    pairs = list(dict.fromkeys(pairs))
    r = {"arm": {a: A[a].summary for a in A}, "diff": {f"{a}-{b}": dif(A[a], A[b]) for a, b in pairs}, "per_l0": {}}
    for k, l in enumerate(L0S):
        Sx = {a: A[a].sub(k) for a in A}
        r["per_l0"][l] = {"arm": {a: Sx[a].summary for a in Sx}, "diff": {f"{a}-{b}": dif(Sx[a], Sx[b]) for a, b in pairs}}
    tl_pairs = [(p, q) for p, q in (("RMR", "WIND_sel"), ("RMR", "WIND_g0.5"), ("WIND_sel", "L0"), ("WIND_g0.5", "L0"),
                                    ("RMR", "L0"), ("RMR", "TRUEW_sel")) if p in A and q in A]
    r["two_level_r50"] = two_level(A, tl_pairs)
    r["verdict"] = {}
    for w in ("WIND_sel", "WIND_g0.5"):
        if w not in A:
            continue
        pool = r["diff"][f"RMR-{w}"]["r50"]
        per = {l: r["per_l0"][l]["diff"][f"RMR-{w}"]["r50"] for l in L0S}
        tl = r["two_level_r50"][f"RMR-{w}"]
        r["verdict"][w] = {"pooled": pool, "two_level": tl, "per_l0": per, "P": p_verdict(pool, tl, per),
                           "gap_eul_byung": verdict(pool), "rule_conform": w == "WIND_sel"}
    return r, A


# ================================================================================================= E2 / E4: rule arms
RULE_NEW = ["WCv1.0", "WCv1.5", "WCv2.5", "BDv1.0", "BDv1.5", "BDv2.5", "HW", "NMPCv1.0", "NMPCv2.5", "WCTRUEv1.0", "WCTRUEv2.5",
            "HWTRUE"]
OURS = ["T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5", "HWfix_r0.5_v0.1"]
ALT = ["WCv1.0", "WCv1.5", "WCv2.5", "BDv1.0", "BDv1.5", "BDv2.5", "HW", "HWfix_r0.5_v0.1", "NMPCv1.0", "NMPCv2.5",
       "T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5"]


def rule_arms(seeds, names, cond="dr1.0", dirs=(EV, E66, R2, FIN, f"{PD}/base9/eval"), suffix=""):
    R = {}
    for b in names:
        n = f"{b}{suffix}_{cond}"
        p = find(n, seeds, dirs)
        if p:
            R[b + suffix] = single(b + suffix, p, seeds, align=(cond != "dr0"), ukey=(f"u_{n}" if cond == "dr0" else None))
    return R


def u_axis(R, rmr, arms):
    """14 sec. 4.2 axis U on rule arm vs RMR (unpaired): smaller = r50 upper < 0, slower = dt lower > 0"""
    rows = {}
    for b in arms:
        d = dif(R[b], rmr)
        rows[b] = {"r50": d["r50"], "dt": d["dt"], "paired": d["paired"], "smaller": d["r50"][2] < 0, "larger": d["r50"][1] > 0,
                   "slower": d["dt"][1] > 0}
    if any(v["smaller"] and not v["slower"] for v in rows.values()):
        u = "U-4"
    elif any(v["smaller"] and v["slower"] for v in rows.values()):
        u = "U-3"
    elif all(v["larger"] for v in rows.values()):
        u = "U-2"
    else:
        best = min(rows, key=lambda b: R[b].pt["cep50"][0])
        u = "U-1" if (not rows[best]["smaller"] and not rows[best]["larger"] and rows[best]["slower"]) else "U-1?(조건 불완전)"
    return u, rows


def wind_est(names, seeds, cond="dr1.0", dirs=(EV, FIN, E66)):
    we = {}
    for b in names:
        est, tru, trm = [], [], []
        for s in seeds:
            for d_ in dirs:
                f = f"{d_}/{b}_{cond}_s{s}.windest.json"
                if os.path.exists(f):
                    w = json.load(open(f)); est += w["est_xy"]; tru += w["true_xy"]; trm += w["true_mean_xy"]; break
        if est:
            e = np.linalg.norm(np.array(est) - np.array(tru), axis=1)
            we[b] = dict(n=len(e), rmse=float(np.sqrt((e ** 2).mean())), p50=float(np.median(e)), p90=float(np.percentile(e, 90)))
    return we


def e2(seeds, tag, A):
    R = rule_arms(seeds, OURS + RULE_NEW)
    if not R:
        return None, R
    r0 = R.get("T0") or next(iter(R.values()))
    out = {"arm": {b: R[b].summary for b in R}, "aligned_with_T0": {b: R[b].ids == r0.ids for b in R},
           "shared_with_learned": {b: shared(R[b], A["L0"]) for b in R}, "diff": {}}
    for b in R:
        for a in ("L0", "RMR"):
            out["diff"][f"{b}-{a}"] = dif(R[b], A[a])
    import re
    for b in R:   # paired within the rule script: wind estimate vs none at the same speed, true vs estimated wind, NMPC
        m = re.match(r"^(WC|BD|NMPC|WCTRUE)v([0-9.]+)$", b)
        if m:
            fam, v = m.groups()
            for y in [f"T2v{v}"] + ([f"WCv{v}"] if fam in ("BD", "WCTRUE", "NMPC") else []):
                if y in R:
                    out["diff"][f"{b}-{y}"] = dif(R[b], R[y])
        for x, y in (("HW", "T0"), ("HWTRUE", "HW"), ("HWfix_r0.5_v0.1", "HW"), ("HWfix_r0.5_v0.1", "T0fix_r0.3_v0.3")):
            if b == x and y in R:
                out["diff"][f"{x}-{y}"] = dif(R[x], R[y])
    dep = [b for b in R if "TRUE" not in b]      # deployable (no true wind); U axis over all non-privileged rule arms
    out["U"], out["U_rows"] = u_axis(R, A["RMR"], dep)
    out["wind_estimate"] = wind_est([b for b in R if b.startswith(("WC", "BD", "HW")) and "TRUE" not in b and "fix" not in b], seeds)
    # common undelivered within the rule group (one scenario list) and per-arm causes
    ids = r0.ids
    und = [b for b in R if R[b].ids == ids]
    m = np.all([~R[b].d["landed"][0] for b in und], axis=0)
    out["common_undelivered"] = {"arms": und, "n": int(m.sum())}
    return out, R


def e4(A):
    R5 = rule_arms(NEW, ALT)
    R6 = rule_arms(NEW, ALT, suffix="_alt6.1")
    out = {"arm": {b: R6[b].summary for b in R6}, "diff": {}}
    for b in R6:
        b5 = b[:-len("_alt6.1")]
        if b5 in R5:
            out["diff"][f"{b}-{b5}"] = dif(R6[b], R5[b5])
        out["diff"][f"{b}-RMR"] = dif(R6[b], A["RMR"])
    dep = [b for b in R6 if "TRUE" not in b]
    if dep:
        out["U"], out["U_rows"] = u_axis(R6, A["RMR"], dep)
    return out


# ================================================================================================= sweep (E9)
SW_COND = ["dr0", "dr0.5", "dr1.5", "dr2.0", "dr2.5", "steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
SW_RULE = ["T0", "T2v1.0", "T2v2.5", "WCv1.0", "WCv2.5", "BDv1.0", "HW"]


def sweep():
    res = {}
    for c in SW_COND:
        lp = lambda a: (f"{R2}/{a}_%s_{c}_s%d.json" if ex(f"{R2}/{a}_s1_{c}_s6000.json") else f"{E66}/{a}_%s_{c}_s%d.json")
        if not ex(lp("L0") % ("s1", 6000)):
            continue
        uk = (lambda n: f"u_{n}_{c}") if c == "dr0" else (lambda n: None)
        A = {"L0": Arm("L0", [load(lp("L0"), NEW, l, align=c != "dr0") for l in L0S], unpaired_key=uk("L0")),
             "RMR": Arm("RMR", [load(lp("HAND"), NEW, l, align=c != "dr0") for l in L0S], unpaired_key=uk("RMR"))}
        for fam in ("WIND", "TRUEW"):
            a = pol_arm(f"{fam}_sel", fam, SEL[fam], c, NEW, [EV])
            if a: A[f"{fam}_sel"] = a
        R = rule_arms(NEW, SW_RULE, cond=c, dirs=(EV, R2))
        o = {"arm": {a: A[a].summary for a in A} | {b: R[b].summary for b in R}, "diff": {}}
        for a in A:
            if a != "RMR":
                o["diff"][f"RMR-{a}"] = dif(A["RMR"], A[a])
        if "WIND_sel" in A:
            o["diff"]["WIND_sel-L0"] = dif(A["WIND_sel"], A["L0"])
        for b in R:
            o["diff"][f"{b}-RMR"] = dif(R[b], A["RMR"])
        for x, y in (("WCv1.0", "T2v1.0"), ("WCv2.5", "T2v2.5"), ("HW", "T0")):
            if x in R and y in R:
                o["diff"][f"{x}-{y}"] = dif(R[x], R[y])
        old = OLDST["sweep"]["cond"].get(c, {})
        o["old_cep50"] = {k: v["cep50"] for k, v in old.items()}
        res[c] = o
    return res


# ================================================================================================= markdown
def c3(v): return f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"
def c2(v): return f"{v[0]:.2f} [{v[1]:.2f}, {v[2]:.2f}]"
def c1(v): return f"{v[0]:.1f} [{v[1]:.1f}, {v[2]:.1f}]"
def cs(v, d=1): return f"{v[0]:+.{d}f} [{v[1]:+.{d}f}, {v[2]:+.{d}f}]" + ("*" if (v[1] > 0 or v[2] < 0) else "")
def tbl(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows]) + "\n"


def arm_row(name, s, extra=()):
    return [name, f"{s['alt_med']:.2f}", f"{s['dl'][0]:.1f}", c2(s["t"]), c3(s["cep50"]), f"{s['cep90'][0]:.3f}", f"{s['s05'][0]:.1f}",
            f"{s['v_med']:.2f}", str(s["n_undelivered"])] + list(extra)


NAMES = {"L0": "기반 정책", "RMR": "+ 잔차(제안)", "WIND_sel": "+ 추정 바람 표류 × 정책별 이득", "WIND_g0.5": "+ 추정 바람 표류 × 0.5",
         "WIND_g1.0": "+ 추정 바람 표류 × 1.0", "TRUEW_sel": "(참조) + 참 바람 표류 × 정책별 이득", "TRUEW_g0.5": "(참조) + 참 바람 표류 × 0.5",
         "TRUEW_g1.0": "(참조) + 참 바람 표류 × 1.0",
         "WCv1.0": "바람 인지 규칙 통과 1.0", "WCv1.5": "바람 인지 규칙 통과 1.5", "WCv2.5": "바람 인지 규칙 통과 2.5",
         "BDv1.0": "PX4 낙하 기능 재현 1.0", "BDv1.5": "PX4 낙하 기능 재현 1.5", "BDv2.5": "PX4 낙하 기능 재현 2.5",
         "HW": "바람 보정 정지 낙하(기존 판정)", "HWfix_r0.5_v0.1": "바람 보정 정지 낙하(수정 판정 0.5 m·0.1 m/s)",
         "NMPCv1.0": "NMPC 통과 1.0", "NMPCv2.5": "NMPC 통과 2.5", "WCTRUEv1.0": "(참조) 바람 인지 1.0, 참 바람",
         "WCTRUEv2.5": "(참조) 바람 인지 2.5, 참 바람", "HWTRUE": "(참조) 바람 보정 정지 낙하, 참 바람",
         "T0": "정지 낙하(기존 판정)", "T0fix_r0.3_v0.3": "근접 저속 낙하(수정 판정)", "T2v1.0": "등속 통과 1.0", "T2v1.5": "등속 통과 1.5",
         "T2v2.5": "등속 통과 2.5"}
nm = lambda b: NAMES.get(b, NAMES.get(b.replace("_alt6.1", ""), b) + (" @6.1 m" if b.endswith("_alt6.1") else ""))


def md(res):
    o = []
    p = o.append
    p("# exp_069 집계 — M1 외부 비교 방법, 새 평가 seed {6000, 7000, 8000} (로컬)\n")
    p("부트스트랩: 시나리오 군집 10,000회(정책 seed 고정), 백분위 95%. 2단계: 정책 seed → 시나리오 10,000회. `*` = 구간이 0을 포함하지 않음.")
    p("차이는 (앞 − 뒤). r50 = CEP50 상대 변화 %, dt = 평균 배달 시간 차이 s. 비쌍 = 시나리오 공유 0, 독립 재표집.\n")
    for tag in ("new", "old"):
        r = res["E1"][tag]
        p(f"## E1 ({'새 seed 6000–8000' if tag == 'new' else '구 seed 3000–5000, 연속성'}) — 같은 정책 위 보정, 쌍\n")
        rows = []
        for a, s in r["arm"].items():
            dl0 = r["diff"].get(f"{a}-L0"); drm = r["diff"].get(f"{a}-RMR")
            rows.append(arm_row(nm(a), s, [cs(dl0["r50"]) if dl0 else "—", cs(drm["r50"]) if drm else "—"]))
        p(tbl(["팔", "고도", "배달률 %", "시간 s", "CEP50 m", "CEP90", "≤0.5 m %", "낙하 속도", "미배달", "대 기반 정책 %", "대 잔차 %"], rows))
        p("정책 seed별 CEP50 (대 기반 정책 % / 대 잔차 %):\n")
        rows = []
        for a in r["arm"]:
            rr = [nm(a)]
            for l in L0S:
                q = r["per_l0"][l]
                s = q["arm"][a]["cep50"][0]
                d0 = q["diff"].get(f"{a}-L0"); d1 = q["diff"].get(f"{a}-RMR")
                rr.append(f"{s:.3f} ({cs(d0['r50']) if d0 else '—'} / {cs(d1['r50']) if d1 else '—'})")
            rows.append(rr)
        p(tbl(["팔"] + list(L0S), rows))
        p("2단계 구간(CEP50 상대 변화 %): " + "; ".join(f"{k} {cs(v)}" for k, v in r["two_level_r50"].items()) + "\n")
        for w, v in r["verdict"].items():
            p(f"- **판정 {w}{' (사전 규칙)' if v['rule_conform'] else ' (연속성 참고)'}: {v['P']}** — 잔차 − {w} 합산 {cs(v['pooled'])}, "
              f"2단계 {cs(v['two_level'])}, 정책별 " + ", ".join(f"{l} {cs(x)}" for l, x in v["per_l0"].items()) + f" (갑/을/병: {v['gap_eul_byung']})")
        for k in ("TRUEW_sel-WIND_sel", "TRUEW_g0.5-WIND_g0.5", "RMR-L0"):
            if k in r["diff"]:
                d = r["diff"][k]
                p(f"- {k}: r50 {cs(d['r50'])}, r90 {cs(d['r90'])}, dt {cs(d['dt'], 2)}, 배달률 {cs(d['ddl'])}")
        p("")
    for tag in ("new", "old"):
        r = res["E2"].get(tag)
        if not r:
            continue
        p(f"## E2 ({'새 seed' if tag == 'new' else '구 seed, 같은 코드로 재집계'}) — 규칙 팔·NMPC, $s=1$, 낙하 고도 5.3 m (학습 팔과 비쌍)\n")
        rows = []
        for b, s in r["arm"].items():
            d = r["diff"][f"{b}-RMR"]
            rows.append(arm_row(nm(b), s, [cs(d["r50"]), cs(d["r90"]), cs(d["dt"], 2), "비쌍" if not d["paired"] else "쌍"]))
        p(tbl(["팔", "고도", "배달률 %", "시간 s", "CEP50 m", "CEP90", "≤0.5 m %", "낙하 속도", "미배달", "대 잔차 r50 %", "대 잔차 r90 %",
               "대 잔차 dt s", "쌍"], rows))
        p("규칙 팔끼리(같은 baseline_drop.py, 같은 시나리오 → 쌍): " + "; ".join(
            f"{k} {cs(v['r50'])}" for k, v in r["diff"].items() if not k.endswith(("-RMR", "-L0"))) + "\n")
        p(f"- 축 U 판정: **{r['U']}** (참 바람 판 제외 규칙 팔 대상)")
        p(f"- 규칙 팔 공통 미배달: {r['common_undelivered']['n']} 시나리오 / 600 ({len(r['common_undelivered']['arms'])}팔)")
        p("- 온보드 바람 추정 오차(낙하 순간, m/s): " + "; ".join(f"{b} RMSE {v['rmse']:.3f}, 중앙 {v['p50']:.3f}, 90% {v['p90']:.3f}"
                                                   for b, v in r["wind_estimate"].items()))
        p(f"- 학습 팔과의 공유 시나리오: {sorted(set(r['shared_with_learned'].values()))}\n")
    r = res["E4"]
    p("## E4 — 낙하 고도 6.1 m (새 seed; 대 5.3 m는 쌍, 대 잔차는 비쌍)\n")
    rows = []
    for b, s in r["arm"].items():
        d5 = r["diff"].get(f"{b}-{b[:-len('_alt6.1')]}"); d = r["diff"][f"{b}-RMR"]
        rows.append(arm_row(nm(b), s, [cs(d5["r50"]) if d5 else "—", cs(d["r50"]), cs(d["dt"], 2)]))
    p(tbl(["팔", "고도", "배달률 %", "시간 s", "CEP50 m", "CEP90", "≤0.5 m %", "낙하 속도", "미배달", "대 5.3 m r50 %", "대 잔차 r50 %", "대 잔차 dt s"], rows))
    if "U" in r:
        p(f"- 축 U 판정(6.1 m 팔만): **{r['U']}**\n")
    p("## E9 — 조건 스윕 (새 seed; 규칙 팔 대 잔차는 비쌍, s = 0은 모든 팔 비쌍). 괄호 = 구 seed CEP50(다른 세션·서버 stat10)\n")
    for c, r in res["sweep"].items():
        rows = []
        for a, s in r["arm"].items():
            oc = r["old_cep50"].get(a) or r["old_cep50"].get({"L0": "L0_server", "RMR": "RMR_server"}.get(a, ""), None)
            d = r["diff"].get(f"RMR-{a}") or r["diff"].get(f"{a}-RMR")
            lab = ("잔차 − 팔 " if f"RMR-{a}" in r["diff"] else "팔 − 잔차 ") if d else ""
            rows.append([nm(a), c3(s["cep50"]) + (f" ({oc[0]:.3f})" if oc else ""), f"{s['cep90'][0]:.3f}", f"{s['dl'][0]:.1f}", f"{s['t'][0]:.2f}",
                         (lab + cs(d["r50"]) + ("" if d["paired"] else " 비쌍")) if d else "—"])
        p(f"### {c}\n")
        p(tbl(["팔", "CEP50 m (구 seed)", "CEP90", "배달률 %", "시간 s", "대 잔차 r50 %"], rows))
        extra = [f"{k} {cs(v['r50'])}" for k, v in r["diff"].items() if k in ("WCv1.0-T2v1.0", "WCv2.5-T2v2.5", "HW-T0", "WIND_sel-L0")]
        if extra:
            p("쌍: " + "; ".join(extra) + "\n")
    p("## 점검\n")
    for k, v in res["check"].items():
        p(f"- {k}: {v}")
    print("\n".join(o))


def main():
    res = {"meta": dict(B=G.B, rng=G.RNG, two_level_reps=10000, new=NEW, old=OLD, sel=SEL, doc=__doc__.strip().splitlines()[0])}
    e1n, An = e1(NEW, "new")
    e1o, Ao = e1(OLD, "old")
    res["E1"] = {"new": e1n, "old": e1o}
    e2n, Rn = e2(NEW, "new", An)
    e2o, Ro = e2(OLD, "old", Ao)
    res["E2"] = {"new": e2n, "old": e2o}
    res["E4"] = e4(An)
    res["sweep"] = sweep()
    chk = {"shared learned_new vs rule_new": shared(An["L0"], Rn["T0"]) if "T0" in Rn else None,
           "rule_new arms aligned with T0": all(e2n["aligned_with_T0"].values()) if e2n else None}
    if "WCv1.0" in Rn and "NMPCv1.0" in Rn:
        chk["shared WCv1.0 vs NMPCv1.0 (new)"] = shared(Rn["WCv1.0"], Rn["NMPCv1.0"])
    res["check"] = chk
    json.dump(res, open(f"{HERE}/m1_stats.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    md(res)


if __name__ == "__main__":
    main()
