"""exp_068 aggregation (r2 re-review conditions): Fig. 6 conditions on fresh eval seeds, residual fit-seed variation,
release-altitude-matched rule baselines.

  ~/yoonho_ws/env_isaaclab/bin/python r2_agg.py > agg_r2.md     (CPU only)
Inputs (eval seeds 6000/7000/8000, local PC):
  EV = <this dir>/eval   : new runs of r2_run.sh + L0/HAND at s = 0 copied from out/r1exp/eval (exp_066 const0)
  M4 = paper/data/m4_fresh/eval   : L0, HAND (= RMR, fit seed 0), GRU at s = 1 (exp_065)
  R1 = paper/data/r1_ext/r1exp/eval : rule baselines at s = 1, release alt 5.3 m (exp_066)
  old seeds 3000-5000 (server): paper/data/stat10/stats.json (point + 95% CI as in the manuscript) and the raw JSONs under
  paper/data (grus8/pool, base9, wind9, hand9, gru10) for the new-minus-old difference.
Metrics / pairing / percentile CI: isaac_lab/_stat10_boot.py (stats, diff, summarise). Here B = 10,000 scenario resamples,
rng 20261207. Learned arms are paired by scenario id (payload_bc_scale, release_delay); s = 0 has a constant id -> unpaired.
Rule baselines vs learned arms: unpaired (no shared scenarios). Writes r2_stats.json next to this file, markdown to stdout.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
_rel = os.path.abspath(os.path.join(HERE, "..", "..", ".."))   # when run from paper/data/r2exp
REPO = os.environ.get("REPO", _rel if os.path.isdir(f"{_rel}/isaac_lab") else "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation")
PD = f"{REPO}/paper/data"
os.environ.setdefault("PAPER_DATA", PD)
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

B, RNG = int(os.environ.get("BOOT", 10000)), 20261207
EV, M4, R1 = f"{HERE}/eval", f"{PD}/m4_fresh/eval", f"{PD}/r1_ext/r1exp/eval"
NEW, L0S = (6000, 7000, 8000), ("s1", "s2", "s4")
DRC = ["dr0", "dr0.5", "dr1.0", "dr1.5", "dr2.0", "dr2.5"]
WIND = ["steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
COND = os.environ.get("CONDS", " ".join(DRC + WIND)).split()   # CONDS: dry-run subset only
FITS = (0, 1, 2, 3, 4)
rng = np.random.default_rng(RNG)
_IDX = {}


def IDX(name):  # one fixed (B, 600) resample table per name (shared name = paired)
    if name not in _IDX:
        _IDX[name] = rng.integers(0, 600, (B, 600))
    return _IDX[name]


def load(pat, evs=NEW, align=True):
    cols, ids = {k: [] for k in SB.FIELDS}, []
    for s in evs:
        r = json.load(open(pat % s))["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200, (pat, s)
        o = sorted(range(200), key=key.__getitem__) if align else list(range(200))
        if align:
            assert len(set(key)) == 200, f"scenario id not unique: {pat % s}"
        ids += [(s,) + key[i] for i in o]
        for k in SB.FIELDS:
            cols[k].append(np.asarray(r[k], float)[o])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d, ids


def stack(cells):
    return {k: np.stack([c[0][k] for c in cells]) for k in SB.FIELDS}


def newpat(arm, cond, l0):
    if cond == "dr1.0":
        return f"{M4}/{ {'L0': 'L0', 'RMR': 'HAND', 'GRU': 'GRU'}[arm]}_{l0}_dr1.0_s%d.json"
    return f"{EV}/{ {'L0': 'L0', 'RMR': 'HAND'}[arm]}_{l0}_{cond}_s%d.json"


def learned(cond, arms, patf, evs=NEW):
    paired = cond != "dr0"
    cells = {a: [load(patf(a, cond, l), evs, paired) for l in L0S] for a in arms}
    if paired:
        ref = cells[arms[0]][0][1]
        assert all(c[1] == ref for a in arms for c in cells[a]), f"learned arms not aligned at {cond}"
    return {a: stack(cells[a]) for a in arms}, paired


def rel(pa, pb, m="cep50"):
    return 100 * (pa[m] / pb[m] - 1)


def two_level(dA, dB, paired, reps=B, seed=RNG + 1):
    """Resample policy seeds (3 of 3 with replacement), then scenarios. Returns CI of r50, r90 (A vs B)."""
    r2 = np.random.default_rng(seed); out = {"r50": [], "r90": []}
    for _ in range(reps):
        ks = r2.integers(0, 3, 3); ia = r2.integers(0, 600, (1, 600)); ib = ia if paired else r2.integers(0, 600, (1, 600))
        a = SB.stats({f: v[ks] for f, v in dA.items()}, ia); b = SB.stats({f: v[ks] for f, v in dB.items()}, ib)
        out["r50"].append(rel(a, b)[0]); out["r90"].append(rel(a, b, "cep90")[0])
    return {m: np.array(v) for m, v in out.items()}


def cmp_pair(dA, dB, nA, nB):
    pa, pb = SB.stats(dA), SB.stats(dB)
    ba, bb = SB.stats(dA, IDX(nA)), SB.stats(dB, IDX(nB))
    return pa, pb, ba, bb


def main():
    res = {"meta": dict(B=B, rng_seed=RNG, eval_seeds=NEW, method="_stat10_boot.py metrics; percentile 95%; scenario-cluster bootstrap "
                        "(600 scenarios, 3 policies move together); s=0 unpaired; two-level = policy seeds then scenarios")}
    old = json.load(open(f"{PD}/stat10/stats.json"))
    # ------------------------------------------------------------ A. Fig. 6 conditions (L0, RMR)
    A = res["fig6"] = {}; raw = {}
    for cond in COND:
        d, paired = learned(cond, ("L0", "RMR"), newpat)
        raw[cond] = d
        nl, nr = ("learned", "learned") if paired else ("u_L0", "u_RMR")
        pl0, prm, bl0, brm = cmp_pair(d["L0"], d["RMR"], nl, nr)
        dif = SB.diff(prm, brm, pl0, bl0)
        tl = two_level(d["RMR"], d["L0"], paired)
        row = {"paired": paired, "L0": SB.summarise(pl0, bl0), "RMR": SB.summarise(prm, brm), "RMR-L0": dif,
               "two_level": {m: SB.ci(dif[m][0], tl[m]) for m in ("r50", "r90")}, "per_policy": {}}
        for k, l in enumerate(L0S):
            one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in ("L0", "RMR")}
            q0, q1, c0, c1 = cmp_pair(one["L0"], one["RMR"], nl, nr)
            row["per_policy"][l] = {"L0_cep50": float(q0["cep50"][0]), "RMR_cep50": float(q1["cep50"][0]), "RMR-L0": SB.diff(q1, c1, q0, c0)}
        # old seeds (server): manuscript values + new-minus-old (independent resamples)
        o = {"L0": old["arm"][cond]["L0"], "RMR": old["arm"][cond]["RMR"], "RMR-L0": old["diff"][cond]["RMR-L0"]}
        try:
            od = {a: SB.stack([SB.load(SB.pattern(a, cond, l), paired) for l in L0S]) for a in ("L0", "RMR")}
            ix = np.random.default_rng(RNG + 7).integers(0, 600, (B, 600)) if paired else None
            if paired:
                po = {a: SB.stats(od[a]) for a in od}; bo = {a: SB.stats(od[a], ix) for a in od}
            else:
                g = np.random.default_rng(RNG + 8)
                po = {a: SB.stats(od[a]) for a in od}; bo = {a: SB.stats(od[a], g.integers(0, 600, (B, 600))) for a in od}
            for m, key in (("r50", "cep50"), ("r90", "cep90")):
                pn = rel(prm, pl0, key)[0]; bn = rel(brm, bl0, key)
                pO = rel(po["RMR"], po["L0"], key)[0]; bO = rel(bo["RMR"], bo["L0"], key)
                o[f"new_minus_old_{m}"] = SB.ci(pn - pO, bn - bO)
            o["recomputed_old_r50"] = float(rel(po["RMR"], po["L0"])[0])
        except FileNotFoundError as x:
            o["new_minus_old_r50"] = None; o["note"] = f"old raw missing: {x}"
        row["old_server"] = o
        A[cond] = row
    # trend between conditions (independent resamples: scenario ids differ across s)
    tr = res["fig6_trend"] = {}
    for a_, b_ in (("dr1.5", "dr1.0"), ("dr2.0", "dr1.5"), ("dr2.5", "dr1.5"), ("dr2.5", "dr1.0"), ("dr2.5", "dr2.0"), ("dr0.5", "dr1.0")):
        if a_ not in raw or b_ not in raw:
            continue
        ia, ib = np.random.default_rng(RNG + 11).integers(0, 600, (B, 600)), np.random.default_rng(RNG + 12).integers(0, 600, (B, 600))
        ra = rel(SB.stats(raw[a_]["RMR"], ia), SB.stats(raw[a_]["L0"], ia)); rb = rel(SB.stats(raw[b_]["RMR"], ib), SB.stats(raw[b_]["L0"], ib))
        tr[f"{a_}-{b_}"] = SB.ci(A[a_]["RMR-L0"]["r50"][0] - A[b_]["RMR-L0"]["r50"][0], ra - rb)
    # ------------------------------------------------------------ A2. wind-speed bins (Fig. 6(a)), s = 1 and steady
    bins = res["fig6_bins"] = {}
    d1, _ = learned("dr1.0", ("L0", "GRU", "RMR"), newpat)
    for cond, d, arms in (("dr1.0", d1, ("L0", "GRU", "RMR")), ("steady", raw.get("steady"), ("L0", "RMR"))):
        if d is None:
            continue
        w = np.concatenate([d[a]["wind_speed"] for a in arms]); wm = w.mean(0)
        bins[cond] = {"meta": dict(variable=f"mean of {len(w)} terminal-step wind samples" + (" (exact mean wind)" if cond == "steady" else " (proxy)"),
                                   rms_spread=float(np.sqrt(((w - wm) ** 2).mean())))}
        for name, lo, hi in SB.BINS:
            m = (wm >= lo) & (wm < hi)
            p = {a: SB.stats(d[a], valid=m) for a in ("L0", "RMR")}; b = {a: SB.stats(d[a], IDX("learned"), valid=m) for a in ("L0", "RMR")}
            bins[cond][name] = {"scenarios": int(m.sum()), "L0": SB.summarise(p["L0"], b["L0"]), "RMR": SB.summarise(p["RMR"], b["RMR"]),
                                "RMR-L0": SB.diff(p["RMR"], b["RMR"], p["L0"], b["L0"]),
                                "old_server": {"scenarios": old["bins"][cond][name].get("scenarios"), "RMR-L0": old["bins"][cond][name]["RMR-L0"]}}
    # ------------------------------------------------------------ A3. rule baselines across s (Fig. 6(c)), alt 5.3
    fb = res["fig6_baselines"] = {}
    for cond in [c for c in DRC if c in raw]:
        fb[cond] = {}
        for arm in ("T0", "T2v1.0"):
            pat = f"{R1}/{arm}_dr1.0_s%d.json" if cond == "dr1.0" else f"{EV}/{arm}_{cond}_s%d.json"
            if not all(os.path.exists(pat % x) for x in NEW):
                continue
            db = stack([load(pat, NEW, cond != "dr0")]); pb_, bb_ = SB.stats(db), SB.stats(db, IDX(f"base_{cond}"))
            prm, brm = SB.stats(raw[cond]["RMR"]), SB.stats(raw[cond]["RMR"], IDX("learned" if cond != "dr0" else "u_RMR"))
            fb[cond][arm] = SB.summarise(pb_, bb_) | {"RMR-arm": SB.diff(prm, brm, pb_, bb_) | {"paired": False},
                                                     "old_server": old["arm"][cond].get(arm)}
    # ------------------------------------------------------------ B. fit-seed variation (s = 1)
    fpat = lambda k: (lambda a, c, l: f"{M4}/HAND_{l}_dr1.0_s%d.json" if k == 0 else f"{EV}/FS{k}_{l}_dr1.0_s%d.json")
    FS = {}
    for k in FITS:
        if all(os.path.exists(fpat(k)("RMR", "dr1.0", l) % s) for l in L0S for s in NEW):
            FS[k] = learned("dr1.0", ("RMR",), fpat(k))[0]["RMR"]
    L0 = d1["L0"]
    ids0 = load(newpat("L0", "dr1.0", "s1"))[1]
    for k in FS:
        assert load(fpat(k)("RMR", "dr1.0", "s1"))[1] == ids0
    Bf = res["fitseed"] = {"fit_seeds": sorted(FS), "note": "0 = abl9 mlp_gi.pt (main model, server fit), 1-2 = abl10 seed1/seed2 (server fit), 3-4 = local fit (exp_068)"}
    pL, bL = SB.stats(L0), SB.stats(L0, IDX("learned"))
    Bf["L0"] = SB.summarise(pL, bL)
    pf = {k: SB.stats(FS[k]) for k in FS}; bf = {k: SB.stats(FS[k], IDX("learned")) for k in FS}
    Bf["per_fit"] = {k: SB.summarise(pf[k], bf[k]) | {"RMR-L0": SB.diff(pf[k], bf[k], pL, bL), "vs_fit0": SB.diff(pf[k], bf[k], pf[0], bf[0])} for k in FS}
    cell = {}
    for j, l in enumerate(L0S):
        o0 = SB.stats({f: v[j:j + 1] for f, v in L0.items()})
        for k in FS:
            o1 = SB.stats({f: v[j:j + 1] for f, v in FS[k].items()})
            cell[f"{l}_fit{k}"] = dict(cep50=float(o1["cep50"][0]), r50=float(rel(o1, o0)[0]), r90=float(rel(o1, o0, "cep90")[0]))
    Bf["cells"] = cell
    r50s = np.array([Bf["per_fit"][k]["RMR-L0"]["r50"][0] for k in FS]); c50s = np.array([Bf["per_fit"][k]["cep50"][0] for k in FS])
    r90s = np.array([Bf["per_fit"][k]["RMR-L0"]["r90"][0] for k in FS])
    Bf["sd_across_fit"] = dict(r50_sd=float(r50s.std(ddof=1)), r50_range=[float(r50s.min()), float(r50s.max())],
                               r90_sd=float(r90s.std(ddof=1)), cep50_sd=float(c50s.std(ddof=1)), cep50_range=[float(c50s.min()), float(c50s.max())],
                               per_policy_r50_sd={l: float(np.std([cell[f"{l}_fit{k}"]["r50"] for k in FS], ddof=1)) for l in L0S},
                               per_policy_r50_range={l: [float(min(cell[f"{l}_fit{k}"]["r50"] for k in FS)), float(max(cell[f"{l}_fit{k}"]["r50"] for k in FS))] for l in L0S})
    # pooled-over-fit-seeds point estimate and random-effects intervals
    K = sorted(FS); nf = len(K)
    allR = {f: np.concatenate([FS[k][f] for k in K]) for f in SB.FIELDS}           # (3*nf, 600): row = k*3 + policy
    allL = {f: np.concatenate([L0[f]] * nf) for f in SB.FIELDS}
    pa, pb = SB.stats(allR), SB.stats(allL)
    point = {"r50": float(rel(pa, pb)[0]), "r90": float(rel(pa, pb, "cep90")[0]), "RMR_cep50": float(pa["cep50"][0]), "L0_cep50": float(pb["cep50"][0])}
    g = np.random.default_rng(RNG + 21); RE = {}
    for name, pol_rand, fit_rand in (("scenario_only_pooled", False, False), ("fit_random", False, True), ("policy_random_fit0", True, False),
                                     ("policy_fit_random", True, True)):
        out = {"r50": [], "r90": [], "ds05": []}
        for _ in range(B):
            ks = g.integers(0, 3, 3) if pol_rand else np.arange(3)
            ix = g.integers(0, 600, (1, 600))
            if fit_rand:
                fs = np.array(K)[g.integers(0, nf, 3)]
                rows = {f: np.stack([FS[fs[j]][f][ks[j]] for j in range(3)]) for f in SB.FIELDS}
            elif name == "scenario_only_pooled":
                rows = allR
            else:
                rows = {f: FS[0][f][ks] for f in SB.FIELDS}
            lrows = allL if name == "scenario_only_pooled" else {f: L0[f][ks] for f in SB.FIELDS}
            a, b = SB.stats(rows, ix), SB.stats(lrows, ix)
            out["r50"].append(rel(a, b)[0]); out["r90"].append(rel(a, b, "cep90")[0]); out["ds05"].append((a["s05"] - b["s05"])[0])
        pt = point if name != "policy_random_fit0" else {"r50": Bf["per_fit"][0]["RMR-L0"]["r50"][0], "r90": Bf["per_fit"][0]["RMR-L0"]["r90"][0]}
        pts05 = float((pa["s05"] - pb["s05"])[0]) if name != "policy_random_fit0" else Bf["per_fit"][0]["RMR-L0"]["ds05"][0]
        RE[name] = {"r50": SB.ci(pt["r50"], np.array(out["r50"])), "r90": SB.ci(pt["r90"], np.array(out["r90"])), "ds05": SB.ci(pts05, np.array(out["ds05"]))}
    Bf["pooled_point"] = point; Bf["random_effects"] = RE
    # ------------------------------------------------------------ C. release-altitude-matched rule baselines (s = 1)
    C = res["altitude"] = {}
    pR, bR = SB.stats(d1["RMR"]), SB.stats(d1["RMR"], IDX("learned"))
    ids_l = load(newpat("L0", "dr1.0", "s1"))[1]
    for arm, base in (("T0fix_r0.3_v0.3", "T0fix_r0.3_v0.3"), ("T2v1.0", "T2v1.0"), ("T2v1.5", "T2v1.5"), ("T2v2.5", "T2v2.5"), ("T0", "T0")):
        p61 = f"{EV}/{arm}_alt6.1_dr1.0_s%d.json"; p53 = f"{R1}/{base}_dr1.0_s%d.json"
        if not os.path.exists(p61 % NEW[-1]):
            continue
        c61, c53 = load(p61), load(p53)
        same = c61[1] == c53[1]
        d61, d53 = stack([c61]), stack([c53])
        a61, b61 = SB.stats(d61), SB.stats(d61, IDX("base_alt"))
        a53, b53 = SB.stats(d53), SB.stats(d53, IDX("base_alt") if same else IDX("base_alt53"))
        C[arm] = {"alt6.1": SB.summarise(a61, b61), "alt5.3": SB.summarise(a53, b53), "same_scenarios_6.1_vs_5.3": same,
                  "alt6.1-alt5.3": SB.diff(a61, b61, a53, b53) | {"paired": same},
                  "RMR-arm6.1": SB.diff(pR, bR, a61, b61) | {"paired": False}, "RMR-arm5.3": SB.diff(pR, bR, a53, b53) | {"paired": False},
                  "L0-arm6.1": SB.diff(pL, bL, a61, b61) | {"paired": False},
                  "shared_scenarios_with_learned": len(set(c61[1]) & set(ids_l))}
    C["learned_ref"] = {"L0": Bf["L0"], "RMR": SB.summarise(pR, bR)}
    json.dump(res, open(f"{HERE}/r2_stats.json", "w"), indent=1)
    md(res)


def f(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def sg(d, m):
    return "\\*" if d["sig"][m] else ""


NAME = {"dr0": "s=0", "dr0.5": "s=0.5", "dr1.0": "s=1 (학습)", "dr1.5": "s=1.5", "dr2.0": "s=2", "dr2.5": "s=2.5", "steady": "평균풍만",
        "realA": "약한 돌풍(0.49, 10 s)", "realB": "강한 돌풍(0.735, 3 s)", "tau10": "돌풍만 τ 10 s", "tau3": "돌풍만 τ 3 s", "tau1": "돌풍만 τ 1 s", "tau0.3": "돌풍만 τ 0.3 s"}


def md(r):
    print("# exp_068 집계 (평가 seed 6000/7000/8000, 로컬; 구 seed = 3000/4000/5000, 서버)\n")
    print(f"부트스트랩 {B}회(시나리오 군집), rng {RNG}. s=0은 시나리오 식별값이 상수라 비쌍. `\\*` = 95% 구간이 0을 포함하지 않음.\n")
    print("## A. 그림 6 조건별 — L0 대 L0 + 잔차(RMR)\n")
    print("| 조건 | 쌍 | L0 CEP50 | RMR CEP50 | L0 CEP90 | RMR CEP90 | 배달률 L0 / RMR % | 배달 시간 L0 / RMR s | ΔCEP50 % (새) | 2단계 | ΔCEP90 % | Δ배달률 pp | Δ배달 시간 s | ΔCEP50 % (구, 서버) | 새 − 구 pp |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c, v in r["fig6"].items():
        d, o = v["RMR-L0"], v["old_server"]
        nmo = f(o["new_minus_old_r50"], 1, 1) if o.get("new_minus_old_r50") else "–"
        print(f"| {NAME[c]} | {'쌍' if v['paired'] else '비쌍'} | {f(v['L0']['cep50'])} | {f(v['RMR']['cep50'])} | {v['L0']['cep90'][0]:.3f} | {v['RMR']['cep90'][0]:.3f} | "
              f"{v['L0']['dl'][0]:.1f} / {v['RMR']['dl'][0]:.1f} | {v['L0']['t'][0]:.2f} / {v['RMR']['t'][0]:.2f} | {f(d['r50'],1,1)}{sg(d,'r50')} | {f(v['two_level']['r50'],1,1)} | "
              f"{f(d['r90'],1,1)}{sg(d,'r90')} | {f(d['ddl'],1,1)}{sg(d,'ddl')} | {f(d['dt'],2,1)}{sg(d,'dt')} | {f(o['RMR-L0']['r50'],1,1)} | {nmo} |")
    print("\n### 정책 seed별 ΔCEP50 % (RMR − L0, 600 시나리오)\n")
    print("| 조건 | seed 1 | seed 2 | seed 4 |\n|---|---|---|---|")
    for c, v in r["fig6"].items():
        print(f"| {NAME[c]} | " + " | ".join(f"{f(v['per_policy'][l]['RMR-L0']['r50'],1,1)}{sg(v['per_policy'][l]['RMR-L0'],'r50')}" for l in L0S) + " |")
    print("\n### 조건 간 감소율 차이 (새 seed, 독립 재표집; 음수 = 앞 조건의 감소가 더 큼)\n")
    for k, v in r["fig6_trend"].items():
        print(f"- ΔCEP50 감소율 {k}: {f(v,1,1)} pp")
    print("\n## A2. 풍속 구간 (그림 6(a))\n")
    print("| 조건 | 구간 | 시나리오 (새/구) | L0 CEP50 | RMR CEP50 | ΔCEP50 % (새) | ΔCEP50 % (구) |\n|---|---|---|---|---|---|---|")
    for c, v in r["fig6_bins"].items():
        for name, _, _ in SB.BINS:
            b = v[name]
            print(f"| {c} | {name} | {b['scenarios']}/{b['old_server']['scenarios']} | {b['L0']['cep50'][0]:.3f} | {b['RMR']['cep50'][0]:.3f} | {f(b['RMR-L0']['r50'],1,1)}{sg(b['RMR-L0'],'r50')} | {f(b['old_server']['RMR-L0']['r50'],1,1)} |")
        print(f"\n({c}: {v['meta']})\n")
    print("## A3. 규칙 기준선의 외란 세기 스윕 (낙하 고도 5.3 m, 비쌍)\n")
    print("| 조건 | 팔 | CEP50 (새) | CEP50 (구, 서버) | 배달률 % | 배달 시간 s | RMR − 팔 ΔCEP50 % |\n|---|---|---|---|---|---|---|")
    for c, v in r["fig6_baselines"].items():
        for a, x in v.items():
            oc = f"{x['old_server']['cep50'][0]:.3f}" if x.get("old_server") else "–"
            print(f"| {NAME[c]} | {a} | {f(x['cep50'])} | {oc} | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f(x['RMR-arm']['r50'],1,1)}{sg(x['RMR-arm'],'r50')} |")
    Bf = r["fitseed"]
    print("\n## B. 잔차 적합 seed 변동 (s = 1)\n")
    print(Bf["note"] + "\n")
    print("| 적합 seed | CEP50 | CEP90 | succ@0.5 % | 배달률 % | ΔCEP50 % vs L0 | ΔCEP90 % vs L0 | vs 적합 seed 0 ΔCEP50 % |\n|---|---|---|---|---|---|---|---|")
    print(f"| (L0) | {f(Bf['L0']['cep50'])} | {f(Bf['L0']['cep90'])} | {Bf['L0']['s05'][0]:.1f} | {Bf['L0']['dl'][0]:.1f} | – | – | – |")
    for k, v in Bf["per_fit"].items():
        print(f"| {k} | {f(v['cep50'])} | {f(v['cep90'])} | {v['s05'][0]:.1f} | {v['dl'][0]:.1f} | {f(v['RMR-L0']['r50'],1,1)}{sg(v['RMR-L0'],'r50')} | {f(v['RMR-L0']['r90'],1,1)} | {f(v['vs_fit0']['r50'],1,1)}{sg(v['vs_fit0'],'r50')} |")
    print("\n정책 seed × 적합 seed별 ΔCEP50 % (RMR − L0, 600 시나리오):\n")
    print("| 정책 | " + " | ".join(f"적합 {k}" for k in Bf["fit_seeds"]) + " | SD |\n|---|" + "---|" * (len(Bf["fit_seeds"]) + 1))
    for l in L0S:
        print(f"| {l} | " + " | ".join(f"{Bf['cells'][f'{l}_fit{k}']['r50']:+.1f}" for k in Bf["fit_seeds"]) + f" | {Bf['sd_across_fit']['per_policy_r50_sd'][l]:.1f} |")
    print(f"\n적합 seed 간 SD: {json.dumps(Bf['sd_across_fit'], ensure_ascii=False)}\n")
    print(f"적합 seed 합산 점추정: {json.dumps(Bf['pooled_point'])}\n")
    print("| 구간 종류 | ΔCEP50 % | ΔCEP90 % | Δsucc@0.5 pp |\n|---|---|---|---|")
    lab = {"scenario_only_pooled": "시나리오만 (적합 seed 합산 모델)", "fit_random": "적합 seed + 시나리오 (정책 고정)",
           "policy_random_fit0": "정책 seed + 시나리오 (적합 seed 0, 원고 방식)", "policy_fit_random": "**정책 seed + 적합 seed + 시나리오**"}
    for k, v in Bf["random_effects"].items():
        print(f"| {lab[k]} | {f(v['r50'],1,1)} | {f(v['r90'],1,1)} | {f(v['ds05'],1,1)} |")
    print("\n## C. 규칙 기준선의 낙하 고도 맞춤 (s = 1, 6.1 m 대 5.3 m)\n")
    print("| 팔 | 고도 | 낙하 고도 평균 m | CEP50 | CEP90 | succ@0.5 % | 배달률 % | 배달 시간 s | 6.1 − 5.3 ΔCEP50 % (쌍) | RMR − 팔 ΔCEP50 % (비쌍) |\n|---|---|---|---|---|---|---|---|---|---|")
    for a, v in r["altitude"].items():
        if a == "learned_ref":
            continue
        for h in ("alt5.3", "alt6.1"):
            x = v[h]
            extra = f"{f(v['alt6.1-alt5.3']['r50'],1,1)}{sg(v['alt6.1-alt5.3'],'r50')}" if h == "alt6.1" else ""
            rm = v["RMR-arm6.1"] if h == "alt6.1" else v["RMR-arm5.3"]
            print(f"| {a} | {h[3:]} | {x['alt'][0]:.2f} | {f(x['cep50'])} | {x['cep90'][0]:.3f} | {x['s05'][0]:.1f} | {f(x['dl'],1)} | {x['t'][0]:.2f} | {extra} | {f(rm['r50'],1,1)}{sg(rm,'r50')} |")
    lr = r["altitude"]["learned_ref"]
    for a in ("L0", "RMR"):
        x = lr[a]
        print(f"| {a} (학습 팔) | – | {x['alt'][0]:.2f} | {f(x['cep50'])} | {x['cep90'][0]:.3f} | {x['s05'][0]:.1f} | {f(x['dl'],1)} | {x['t'][0]:.2f} | | |")
    print("\n쌍 여부: " + ", ".join(f"{a}: 6.1/5.3 같은 시나리오 {v['same_scenarios_6.1_vs_5.3']}, 학습 팔과 공유 {v['shared_scenarios_with_learned']}" for a, v in r["altitude"].items() if a != "learned_ref"))


if __name__ == "__main__":
    main()
