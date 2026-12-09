"""exp_081 (A3) aggregation (preregistration 0.5-0.7 with addendum 0.9). CPU only:
  ~/yoonho_ws/env_isaaclab/bin/python a3_agg.py
Inputs (local run copies): out/a3/eval (scenario-synced main), out/a3/evaln (non-synced A3/A3C), out/ea/eval (exp_079),
out/e0/eval (exp_080, regression reference). Writes a3_stats.json and agg_a3.md next to this file.

Main (synced) arms: L0, A0 (proposed label), A1 (predictor-error x 1), R (original RMR, both paths), A2 (A1, gate only),
A3 (A1 x g*), A3C (A1 x (1-k_par, 1-k_perp) on the approach axis), A0S (A0 x g0*), A0G (A0, gate only).
Statistics as exp_079: _stat10_boot, scenario-cluster paired bootstrap, B = 10,000, rng 20261128 (IDX drawn first),
percentile 95%. Slopes s^X as exp_080 analysis 4 (approach axis; stage 1 on this run's L0; both stages refitted per
replicate; same IDX). Supplement (table X'): non-synced A3/A3C with the exp_079 files and exactly ea_stats.json's
resampling indices (asserted by reproducing its arms and pairs).
Decision: rule of 0.7 on A3-A0 and A3C-A0 (and A3-A0S); the manuscript follows the less favourable to C,
ranking (i) = (iii) > (ii) > (iv).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

sys.argv = sys.argv[:1]
sys.path.insert(0, f"{REPO}/paper/data/e0")
import e0_agg as E0  # noqa: E402

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
EVAL, EVALN, EA, E0DIR = f"{OUT}/a3/eval", f"{OUT}/a3/evaln", f"{OUT}/ea/eval", f"{OUT}/e0/eval"
EVS, POL = (6000, 7000, 8000), ("s1", "s2", "s4")
ARMS = ("L0", "A0", "A1", "R", "A2", "A3", "A3C", "A0S", "A0G")
B, RNG = 10_000, SB.RNG_SEED
SEL = json.load(open(f"{HERE}/g_selected.json"))
KD = json.load(open(f"{HERE}/k_dump.json"))
PAIRS = (("A3", "A0"), ("A3", "L0"), ("A3", "A1"), ("A3", "R"), ("A3C", "A0"), ("A3C", "L0"), ("A3C", "A1"), ("A3C", "R"),
         ("A3C", "A3"), ("A3", "A0S"), ("A0S", "A0"), ("A1", "A0"), ("A1", "L0"), ("A0", "L0"), ("R", "L0"), ("A0", "R"),
         ("A1", "R"), ("A0G", "L0"), ("A0G", "A0"), ("A2", "A0G"), ("A2", "L0"), ("A2", "A0"))
PAIRS_N = (("A3", "A0"), ("A3", "L0"), ("A3", "A1"), ("A3", "R"), ("A3C", "A0"), ("A3C", "L0"), ("A3C", "R"), ("A3C", "A3"))
LABEL = {"L0": "기반 정책", "A0": "A0 제안 정답", "A1": "A1 예측기 오차 × 1", "R": "R 기존 잔차(참조)",
         "A2": "A2 예측기 오차·판정 경로만", "A3": "A3 예측기 오차 × g*", "A3C": "A3C 예측기 오차 × (1−k∥, 1−k⊥)",
         "A0S": "A0S 제안 정답 × g0*", "A0G": "A0G 제안 정답·판정 경로만"}
RANK = {"(i)": 2, "(iii)": 2, "(ii)": 1, "(iv)": 0}


def load(d, arm, pol):
    cols, ids = {k: [] for k in SB.FIELDS}, []
    for s in EVS:
        j = json.load(open(f"{d}/{arm}_{pol}_s{s}.json"))
        assert j["meta"]["seed"] == s, (d, arm, pol, s)
        r = j["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200 and len(set(key)) == 200, (arm, pol, s)
        o = sorted(range(200), key=key.__getitem__)
        ids += [(s,) + key[i] for i in o]
        for k in SB.FIELDS:
            cols[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
    x = {k: np.concatenate(v) for k, v in cols.items()}
    x["landed"] = x["landed"].astype(bool)
    return x, ids


def block(src, arms, pairs):
    cells = {a: [load(src[a], a, p) for p in POL] for a in arms}
    ref = cells[arms[0]][0][1]
    assert all(c[1] == ref for a in arms for c in cells[a]), "arms / policy seeds not on the same scenarios"
    d = {a: {k: np.stack([c[0][k] for c in cells[a]]) for k in SB.FIELDS} for a in arms}
    rng = np.random.default_rng(RNG)
    IDX = rng.integers(0, 600, (B, 600))
    pt = {a: SB.stats(d[a]) for a in arms}
    bs = {a: SB.stats(d[a], IDX) for a in arms}
    res = {"arm": {a: SB.summarise(pt[a], bs[a]) for a in arms},
           "diff": {f"{a}-{b}": SB.diff(pt[a], bs[a], pt[b], bs[b]) for a, b in pairs}, "per_policy": {}}
    for k, p in enumerate(POL):
        one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in arms}
        p1 = {a: SB.stats(one[a]) for a in arms}
        b1 = {a: SB.stats(one[a], IDX) for a in arms}
        res["per_policy"][p] = {"arm": {a: SB.summarise(p1[a], b1[a]) for a in arms},
                                "diff": {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b]) for a, b in pairs}}
    r2 = np.random.default_rng(RNG + 1)
    tl = {f"{a}-{b}": [] for a, b in pairs}
    for _ in range(2000):
        ks = r2.integers(0, 3, 3)
        ix = r2.integers(0, 600, (1, 600))
        sa = {a: SB.stats({f: v[ks] for f, v in d[a].items()}, ix) for a in arms}
        for a, b in pairs:
            tl[f"{a}-{b}"].append(100 * (sa[a]["cep50"][0] / sa[b]["cep50"][0] - 1))
    res["two_level_r50"] = {k: SB.ci(res["diff"][k]["r50"][0], np.array(v)) for k, v in tl.items()}
    return res, IDX


def regression():
    out = {}
    ref = {"L0": "L0", "A0": "A0", "A1": "A1", "R": "HAND"}
    for arm, e0 in ref.items():
        same = [json.load(open(f"{EVAL}/{arm}_{p}_s{s}.json"))["episodes"] == json.load(open(f"{E0DIR}/{e0}_{p}_s{s}.json"))["episodes"]
                for p in POL for s in EVS]
        out[f"{arm}_vs_exp080_{e0}"] = f"{sum(same)}/{len(same)}"
    same = [json.load(open(f"{EVAL}/A0S_{p}_s{s}.json"))["episodes"] == json.load(open(f"{EVAL}/A0_{p}_s{s}.json"))["episodes"]
            for p in POL if SEL["A0S"][p] == 1.0 for s in EVS]
    out["A0S_g1_vs_A0"] = f"{sum(same)}/{len(same)}"
    return out


def slopes(IDX):
    E0.ARMS = ARMS
    E0.EVAL_DIR = EVAL
    D = E0.load()

    def one(idx):
        a1 = E0.analysis1(D, idx)
        coefs = {c: a1[c][2] for c in E0.COMP}
        r = {f"k_{c}": a1[c][0] for c in E0.COMP}
        for arm in ARMS:
            s = E0.slope_e_on_mhat(D, arm, idx, coefs)
            for c in E0.COMP:
                r[f"s_{arm}_{c}"] = s[c]
        for c in E0.COMP:
            for arm in ("A3", "A3C", "A1"):
                r[f"s{arm}-sA0_{c}"] = r[f"s_{arm}_{c}"] - r[f"s_A0_{c}"]
        return r

    pt = one(np.arange(600))
    bs = {k: [] for k in pt}
    for b in range(B):
        for k, v in one(IDX[b]).items():
            bs[k].append(v)
    return {k: SB.ci(pt[k], np.array(v)) for k, v in bs.items()}


def branch(dv, dl):
    lo, hi = dv[1], dv[2]
    if hi < 0:
        return "(iv) A0보다 좋다"
    if lo <= 0 <= hi:
        return "(ii) A0과 구별되지 않는다"
    return "(i) 기반 정책보다 뚜렷이 좋고 A0보다 뚜렷이 나쁘다" if dl[2] < 0 else "(iii) 기반 정책과 구별되지 않는다(또는 나쁘다)"


def main():
    reg = regression()
    assert all(v.split("/")[0] == v.split("/")[1] for v in reg.values()), reg
    res, IDX = block({a: EVAL for a in ARMS}, ARMS, PAIRS)
    res["meta"] = dict(B=B, rng_seed=RNG, sync=True, eval_dir=EVAL, gains=dict(A3=SEL["A3"], A0S=SEL["A0S"]),
                       gains_app={p: (KD[p]["g_par"], KD[p]["g_perp"]) for p in POL},
                       k_dump={p: (KD[p]["k_par"], KD[p]["k_perp"]) for p in POL})
    res["regression"] = reg
    res["slopes"] = slopes(IDX)
    D = res["diff"]
    bA3, bA3C = branch(D["A3-A0"]["r50"], D["A3-L0"]["r50"]), branch(D["A3C-A0"]["r50"], D["A3C-L0"]["r50"])
    bF = branch(D["A3-A0S"]["r50"], D["A3-L0"]["r50"])
    worst = min((bA3, bA3C, bF), key=lambda b: RANK[b.split()[0]])
    res["decision"] = {"A3_vs_A0": bA3, "A3C_vs_A0": bA3C, "fair_A3_vs_A0S": bF, "manuscript_follows": worst,
                       "gate_path_same_sample": bool(D["A2-A0G"]["r50"][1] <= 0 <= D["A2-A0G"]["r50"][2] and D["A0G-A0"]["r50"][1] > 0)}
    # supplement: non-synced A3 / A3C on the exp_079 sample with ea_stats.json's indices
    src = {a: EA for a in ("L0", "A0", "A1", "A2", "R")} | {"A3": EVALN, "A3C": EVALN}
    sup, _ = block(src, ("L0", "A0", "A1", "A2", "R", "A3", "A3C"), PAIRS_N + (("A1", "A0"), ("A1", "L0"), ("A0", "L0"), ("R", "L0"), ("A1", "R"), ("A0", "R")))
    ea = json.load(open(f"{REPO}/paper/data/ea/ea_stats.json"))
    for a in ("L0", "A0", "A1", "A2", "R"):
        assert sup["arm"][a] == ea["arm"][a], a
    for k in ("A1-A0", "A1-L0", "A0-L0", "R-L0", "A1-R", "A0-R"):
        assert sup["diff"][k] == ea["diff"][k], k
    sup["reproduces_ea_stats"] = True
    res["nonsync_supplement"] = sup
    json.dump(res, open(f"{HERE}/a3_stats.json", "w"), indent=1, ensure_ascii=False)
    md(res)


def f(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def tables(L, r, arms, title):
    L += [f"## {title} — 팔별", "", "| 팔 | 배달률 % | 배달 시간 s | 중앙값 m | 90 백분위 m | 0.5 m 이내 % |", "|---|---|---|---|---|---|"]
    for a in arms:
        x = r["arm"][a]
        L.append(f"| {LABEL[a]} | {f(x['dl'], 1)} | {f(x['t'], 2)} | {f(x['cep50'])} | {f(x['cep90'])} | {f(x['s05'], 1)} |")
    L += ["", f"## {title} — 차이 (쌍, * = 구간이 0을 포함하지 않음)", "",
          "| 비교 | 중앙값 변화 % | 중앙값 차 m | 90 백분위 변화 % | 0.5 m 이내 %p | 배달률 %p | 배달 시간 s | 2단계 중앙값 % |", "|---|---|---|---|---|---|---|---|"]
    for k, v in r["diff"].items():
        st = lambda m: "*" if v["sig"][m] else ""  # noqa: E731
        L.append(f"| {k} | {f(v['r50'], 1, True)}{st('r50')} | {f(v['d50'], 3, True)}{st('d50')} | {f(v['r90'], 1, True)}{st('r90')} | "
                 f"{f(v['ds05'], 1, True)}{st('ds05')} | {f(v['ddl'], 1, True)}{st('ddl')} | {f(v['dt'], 2, True)}{st('dt')} | {f(r['two_level_r50'][k], 1, True)} |")
    L.append("")


def md(res):
    m = res["meta"]
    L = ["# exp_081 (A3) 집계 — 예측기 오차 정답 × 배율", "",
         f"주 표본: 평가 seed {EVS} × 200 × 정책 {POL}, `--scenario_sync`, 로컬. 쌍 부트스트랩 B = {B:,}, rng {RNG}. "
         f"배율 A3 $g^*$ {m['gains']['A3']}, A0S $g_0^*$ {m['gains']['A0S']}, A3C $(g_\\parallel, g_\\perp)$ "
         + ", ".join(f"{p} ({g[0]:.3f}, {g[1]:.3f})" for p, g in m["gains_app"].items()) + ".", "",
         f"회귀 확인: {json.dumps(res['regression'])}", "", "## 판정 (사전 등록 0.7·0.9절)", ""]
    for k, v in res["decision"].items():
        L.append(f"- {k}: **{v}**")
    L.append("")
    tables(L, res, ARMS, "주 표본(동기)")
    L += ["## 정책 seed별 (주 표본, 중앙값 m; 변화 %)", "",
          "| 정책 | g* | (g∥, g⊥) | L0 | A0 | A1 | A3 | A3C | A3 − A0 % | A3C − A0 % | A3 − L0 % | A3C − L0 % |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p, v in res["per_policy"].items():
        c = lambda a: f"{v['arm'][a]['cep50'][0]:.3f}"  # noqa: E731
        dd = lambda k: f(v["diff"][k]["r50"], 1, True) + ("*" if v["diff"][k]["sig"]["r50"] else "")  # noqa: E731
        ga = m["gains_app"][p]
        L.append(f"| {p} | {m['gains']['A3'][p]:g} | ({ga[0]:.2f}, {ga[1]:.2f}) | {c('L0')} | {c('A0')} | {c('A1')} | {c('A3')} | {c('A3C')} | "
                 f"{dd('A3-A0')} | {dd('A3C-A0')} | {dd('A3-L0')} | {dd('A3C-L0')} |")
    S = res["slopes"]
    L += ["", "## 기울기 $s^X$ (탐색적, exp_080 분석 4와 같은 방법; 가설의 예측: A0·A3C ≈ 0, A1 ≈ −k)", "", "| 항목 | ∥ | ⊥ |", "|---|---|---|"]
    for k in ["k"] + [f"s_{a}" for a in ARMS] + ["sA3-sA0", "sA3C-sA0", "sA1-sA0"]:
        L.append(f"| {k} | {f(S[f'{k}_par'])} | {f(S[f'{k}_perp'])} |")
    L.append("")
    tables(L, res["nonsync_supplement"], ("L0", "A0", "A1", "A2", "R", "A3", "A3C"), "보조: 비동기 표본(exp_079와 같은 표본·재표집 인덱스, 표 X′용)")
    open(f"{HERE}/agg_a3.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
