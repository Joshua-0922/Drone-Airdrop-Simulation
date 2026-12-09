"""exp_082 POST-HOC (advisor 49, E-E section, instructions 1-2) -- added after the results on the advisor's request.
(1) Mean cancellation on the EVALUATION sample (scenario-synced, out/ee/eval), per policy seed, approach-axis
    components (scn_cruise_yaw) and world x: mean landing error e_bar, policy part a_bar (nominal predicted landing
    point at release - target), predictor error m_bar = e_bar - a_bar; mean cancellation ratio c = -a_bar / m_bar;
    shift of the predictor-error arm A = (e_bar_A - e_bar_L0) / m_bar_L0, for A in {A1 (fixed), A1c (NW refit)};
    harm = median change A - L0 (from ee_stats.json). Conditions N, B, D, NW. Scenario bootstrap B = 2,000,
    rng 20261212 + 3 (same rows for every arm of a policy).
(2) Per-policy range table of the no-wind conditions (fixed R, refit A0c / A1c) from ee_stats.json, plus the
    training-dump e / a statistics (dump_var.json).
  ~/yoonho_ws/env_isaaclab/bin/python ee_posthoc.py"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/ee/eval")
POL, EVS = ("s1", "s2", "s4"), (6000, 7000, 8000)
B, RNG = 2000, 20261212 + 3
ST = json.load(open(f"{HERE}/ee_stats.json"))
DV = json.load(open(f"{HERE}/dump_var.json"))
F = ("miss_x", "miss_y", "pred_nom_x", "pred_nom_y", "landed", "released", "scn_cruise_yaw")


def load(c, a, p):
    out = {k: [] for k in F}
    for s in EVS:
        r = json.load(open(f"{EV}/{c}_{a}_{p}_s{s}.json"))["episodes"]
        o = np.argsort(r["slot"])
        for k in F:
            out[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
    d = {k: np.concatenate(v) for k, v in out.items()}
    u = np.stack([np.cos(d["scn_cruise_yaw"]), np.sin(d["scn_cruise_yaw"])], -1)
    rot = lambda x, y: (x * u[:, 0] + y * u[:, 1], u[:, 0] * y - u[:, 1] * x)  # noqa: E731
    v = {}
    v["e_par"], v["e_perp"] = rot(d["miss_x"], d["miss_y"])
    v["a_par"], v["a_perp"] = rot(d["pred_nom_x"], d["pred_nom_y"])
    v["e_x"], v["a_x"] = d["miss_x"], d["pred_nom_x"]
    v["ok"] = (d["landed"] > 0.5) & (d["released"] > 0.5) & np.isfinite(v["e_par"]) & np.isfinite(v["a_par"])
    return v


def means(v, ix):
    ok = v["ok"][ix]
    r = {}
    for c in ("par", "perp", "x"):
        e, a = v[f"e_{c}"][ix][ok], v[f"a_{c}"][ix][ok]
        r[c] = (e.mean(), a.mean(), e.mean() - a.mean())
    return r


def ci(pt, bs):
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return [float(pt), float(lo), float(hi)]


def main():
    rng = np.random.default_rng(RNG)
    IDX = rng.integers(0, 600, (B, 600))
    full = np.arange(600)
    res = {"meta": dict(B=B, rng=RNG, eval_dir=EV), "mean": {}}
    arms = {"N": ("L0", "A1"), "B": ("L0", "A1"), "D": ("L0", "A1"), "NW": ("L0", "A1", "A1c", "A0c")}
    for c, aa in arms.items():
        res["mean"][c] = {}
        for p in POL:
            V = {a: load(c, a, p) for a in aa}
            row = {}
            for comp in ("par", "perp", "x"):
                def stat(ix):
                    m0 = means(V["L0"], ix)[comp]
                    o = {"e_L0": m0[0], "a_L0": m0[1], "m_L0": m0[2], "cancel": -m0[1] / m0[2]}
                    for a in aa[1:]:
                        ma = means(V[a], ix)[comp]
                        o[f"e_{a}"] = ma[0]
                        o[f"shift_{a}"] = (ma[0] - m0[0]) / m0[2]
                    return o
                pt = stat(full)
                bs = [stat(ix) for ix in IDX]
                row[comp] = {k: ci(pt[k], np.array([b[k] for b in bs])) for k in pt}
            for a in aa[1:]:
                key = f"{a}-L0"
                row[f"harm_{a}"] = ST["per_policy"][c][p].get(key)
            res["mean"][c][p] = row
    # (2) per-policy range table
    rows = []
    for c in ("N", "B", "D", "NW"):
        for k in ("R-L0", "A0c-L0", "A1c-L0", "A0c-A1c"):
            if k in ST["diff"][c]:
                rows.append((c, k, ST["diff"][c][k]["r50"], [ST["per_policy"][c][p][k] for p in POL]))
    res["range"] = [dict(cond=c, cmp=k, pooled=v, per_policy=pp) for c, k, v, pp in rows]
    json.dump(res, open(f"{HERE}/posthoc_ee.json", "w"), indent=1)
    f3 = lambda v: f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]"  # noqa: E731
    f2 = lambda v: f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"  # noqa: E731
    f1 = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_082 사후 분석 (지도교수 지시로 사후 추가, 49번 E-E 절 지시 1·2)", "",
         f"동기 평가 표본(`out/ee/eval`), 정책별 600 에피소드, 시나리오 재표집 B = {B}, rng {RNG}. 성분: 접근 축 진행(par)·옆(perp), 세계 x.",
         "평균 상쇄 비율 = $-\\bar a/\\bar m$(기반 정책). A1 이동 = $(\\bar e_{A1} - \\bar e_{L0})/\\bar m_{L0}$. 손해 = 중앙값 변화 %(`ee_stats.json` 정책별).", "",
         "## (1) 평균 상쇄와 예측기 오차 정답의 손해", "",
         "| 조건 | 정책 | 성분 | $\\bar e$ (m) | $\\bar a$ (m) | $\\bar m$ (m) | 평균 상쇄 비율 | A1 이동 | A1 손해 (%) | A1^NW 이동 | A1^NW 손해 (%) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c, d in res["mean"].items():
        for p, row in d.items():
            for comp in ("par", "perp", "x"):
                r = row[comp]
                h1 = row.get("harm_A1")
                hc = row.get("harm_A1c")
                L.append(f"| {c} | {p} | {comp} | {f3(r['e_L0'])} | {f3(r['a_L0'])} | {f3(r['m_L0'])} | {f2(r['cancel'])} | "
                         f"{f2(r['shift_A1'])} | {f1(h1) if h1 else '—'} | {f2(r['shift_A1c']) if 'shift_A1c' in r else '—'} | "
                         f"{f1(hc) if hc else '—'} |")
    L += ["", "## (2) 바람 없는 조건의 정책별 범위 (중앙값 변화 %, 95% 구간)", "",
          "| 조건 | 비교 | 합산 | s1 | s2 | s4 |", "|---|---|---|---|---|---|"]
    for r in res["range"]:
        L.append(f"| {r['cond']} | {r['cmp']} | {f1(r['pooled'])} | " + " | ".join(f1(v) for v in r["per_policy"]) + " |")
    L += ["", "학습 덤프(seed 1000·2000, 기반 정책)의 착지 오차 통계: " + "; ".join(
        f"{k}: 중앙값 |e| {v['med_e']:.3f} m, Var(e) {v['var_e']:.3f}, ē {v['mean_e']}, ā {v['mean_a']}" for k, v in DV.items())]
    open(f"{HERE}/posthoc_ee.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
