"""exp_085 section 4 (G-1b) aggregation. CPU: ~/yoonho_ws/env_isaaclab/bin/python g1b_agg.py
(1) fixed-frame (approach) +0.3 m constants, full (F) and wind-off (N) conditions, synced: landing shift / 0.3 in the
approach frame (the injection frame), pooled and per policy, B = 10,000, rng 20261217; next to the rotating-frame C arms.
(2) A0 x {1.15, 1.3} on the E-A sample (non-synced) vs A0 (gain 1) and L0, first draw of rng 20261128.
Writes agg_g1b.md, g1b_stats.json."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(f"{HERE}/../../..")
sys.path.insert(0, HERE)
import g1_agg as G  # noqa: E402

_argv = sys.argv
sys.argv = sys.argv[:1]
sys.path.insert(0, f"{REPO}/paper/data/a3")
import a3_agg as A3  # noqa: E402
sys.argv = _argv
SB = G.SB
OUT, POL, B = G.OUT, G.POL, 10_000


def ratio(X, L, W, comp):
    ok = X["landed"] & L["landed"]
    (ne, de), (nbe, dbe) = G.wmeans(X[f"e_{comp}"] - L[f"e_{comp}"], ok, W)
    oth = "perp" if comp == "par" else "par"
    (no, do), (nbo, dbo) = G.wmeans(X[f"e_{oth}"] - L[f"e_{oth}"], ok, W)
    (nd, dd), (nbd, dbd) = G.wmeans(X[f"d_{comp}"], ok, W)
    r = {}
    for k, sl in [(p, slice(i, i + 1)) for i, p in enumerate(POL)] + [("pooled", slice(0, 3))]:
        r[k] = {"ratio": G.ci(-(ne[sl].sum() / de[sl].sum()) / 0.3, -(nbe[:, sl].sum(1) / dbe[:, sl].sum(1)) / 0.3),
                "cross": G.ci(no[sl].sum() / do[sl].sum(), nbo[:, sl].sum(1) / dbo[:, sl].sum(1)),
                "delta": G.ci(nd[sl].sum() / dd[sl].sum(), nbd[:, sl].sum(1) / dbd[:, sl].sum(1))}
    r["bs"] = -(nbe.sum(1) / dbe.sum(1)) / 0.3
    return r


def main():
    IDX = np.random.default_rng(20261217).integers(0, 600, (B, 600))
    W = np.zeros((B, 600))
    np.add.at(W, (np.repeat(np.arange(B), 600), IDX.ravel()), 1.0)
    L0F = G.load(f"{OUT}/e0/eval/L0_{{p}}_s{{s}}.json")
    L0N = G.load(f"{OUT}/ee/eval/NW_L0_{{p}}_s{{s}}.json")
    res = {"fixed": {}}
    bs = {}
    for a, comp, L in (("Fap", "par", L0F), ("Flp", "perp", L0F), ("Nap", "par", L0N), ("Nlp", "perp", L0N),
                       ("Cpa", "par", L0F), ("Cpl", "perp", L0F)):
        d = G.load(f"{OUT}/{'g1' if a.startswith('C') else 'g1b'}/eval/{a}_{{p}}_s{{s}}.json")
        assert G.same_scn(d, L), a
        res["fixed"][a] = ratio(d, L, W, comp)
        bs[a] = res["fixed"][a].pop("bs")
    pt = lambda a: res["fixed"][a]["pooled"]["ratio"][0]  # noqa: E731
    res["diff"] = {f"{a}-{b}": G.ci(pt(a) - pt(b), bs[a] - bs[b]) for a, b in
                   (("Fap", "Cpa"), ("Flp", "Cpl"), ("Nap", "Fap"), ("Nlp", "Flp"))}
    # A0 gains, E-A sample
    cells = {}
    for a, d in (("L0", f"{OUT}/ea/eval"), ("A0", f"{OUT}/ea/eval"), ("A0g1.15", f"{OUT}/g1b/eval"), ("A0g1.3", f"{OUT}/g1b/eval")):
        xs = [A3.load(d, a, p) for p in POL]
        cells[a] = xs
    ref = cells["L0"][0][1]
    assert all(x[1] == ref for v in cells.values() for x in v), "scenarios differ"
    dd = {a: {k: np.stack([x[0][k] for x in v]) for k in SB.FIELDS} for a, v in cells.items()}
    IDXa = np.random.default_rng(A3.RNG).integers(0, 600, (B, 600))
    st = {a: (SB.stats(v), SB.stats(v, IDXa)) for a, v in dd.items()}
    res["gain"] = {}
    for a, b in (("A0g1.15", "A0"), ("A0g1.3", "A0"), ("A0", "L0"), ("A0g1.15", "L0"), ("A0g1.3", "L0")):
        res["gain"][f"{a}-{b}"] = SB.diff(st[a][0], st[a][1], st[b][0], st[b][1])
        for k, p in enumerate(POL):
            one = {x: {f: v[k:k + 1] for f, v in dd[x].items()} for x in (a, b)}
            res["gain"][f"{a}-{b}"][p] = SB.diff(SB.stats(one[a]), SB.stats(one[a], IDXa), SB.stats(one[b]), SB.stats(one[b], IDXa))["r50"]
    res["gain_arm"] = {a: SB.summarise(*st[a]) for a in st}
    json.dump(res, open(f"{HERE}/g1b_stats.json", "w"), indent=1)
    f2 = lambda v: f"{v[0]:.2f} [{v[1]:.2f}, {v[2]:.2f}]"  # noqa: E731
    f3 = lambda v: f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]"  # noqa: E731
    fs = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_085 4절 (G-1b) 집계", "", f"동기 표본(고정 틀), E-A 표본(배율). B = {B}, 95%. 모두 탐색적.", "",
         "## 접근 축 틀 착지 이동 / 0.3 (넣은 상수와 같은 틀)", "",
         "| 팔 | 조건 | 주입 틀 | 성분 | 합산 | 정책 1 / 2 / 4 | 다른 성분 이동 (m) | 낙하 순간 보정량 (m) |", "|---|---|---|---|---|---|---|---|"]
    meta = {"Fap": ("전체", "고정", "진행"), "Flp": ("전체", "고정", "옆"), "Nap": ("바람 끔", "고정", "진행"),
            "Nlp": ("바람 끔", "고정", "옆"), "Cpa": ("전체", "회전(사전 등록)", "진행"), "Cpl": ("전체", "회전(사전 등록)", "옆")}
    for a, v in res["fixed"].items():
        L.append(f"| {a} | {' | '.join(meta[a])} | {f2(v['pooled']['ratio'])} | "
                 + " / ".join(f"{v[p]['ratio'][0]:.2f}" for p in POL) + f" | {f3(v['pooled']['cross'])} | {f3(v['pooled']['delta'])} |")
    L += ["", "차(합산 비율): " + ", ".join(f"{k} {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]" for k, v in res["diff"].items()), "",
          "## A0 × 배율 (E-A 표본)", "", "| 팔 | 중앙값 (m) | 90 백분위 (m) | 배달률 (%) |", "|---|---|---|---|"]
    for a, v in res["gain_arm"].items():
        L.append(f"| {a} | {v['cep50'][0]:.3f} | {v['cep90'][0]:.3f} | {v['dl'][0]:.1f} |")
    L += ["", "| 비교 | 중앙값 변화 % | 90 백분위 변화 % | 배달률 차 (%p) | 정책 1 | 정책 2 | 정책 4 |", "|---|---|---|---|---|---|---|"]
    for k, v in res["gain"].items():
        L.append(f"| {k} | {fs(v['r50'])} | {fs(v['r90'])} | {fs(v['ddl'])} | " + " | ".join(fs(v[p]) for p in POL) + " |")
    open(f"{HERE}/agg_g1b.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
