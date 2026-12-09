"""exp_081 POST-HOC (advisor 49, A3 section, instruction 3): upper-bound row for the predictor-error label x gain.
For each policy the gain in {0.25, 0.5, 0.75} with the smallest median ON THE EVALUATION SAMPLE (E-A sample, non-synced,
eval seeds 6000/7000/8000 x 200) is picked -- selection on the evaluation sample, so this is an optimistic upper bound,
not a validated arm. Files: evaln/A3_* (the validated gain) + evaln/A1g{G}_* (the other two, a3_run.sh upper).
Statistics as the E-A sample (rng 20261128, B = 10,000, first draw = ea_agg / xprime_agg resample rows).
  ~/yoonho_ws/env_isaaclab/bin/python a3_upper.py"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import a3_agg as A  # noqa: E402

SB = A.SB
SEL = json.load(open(f"{HERE}/g_selected.json"))["A3"]
G = (0.25, 0.5, 0.75)


def cell(arm_dir, arm, p):
    return A.load(arm_dir, arm, p)


def main():
    ref = {p: cell(A.EA, "L0", p) for p in A.POL}
    grid, pick = {}, {}
    for p in A.POL:
        grid[p] = {}
        for g in G:
            x, ids = cell(A.EVALN, "A3", p) if g == SEL[p] else cell(A.EVALN, f"A1g{g}", p)
            assert ids == ref[p][1], (p, g, "scenarios differ from E-A L0")
            grid[p][g] = x
        med = {g: float(np.median(grid[p][g]["release_impact_err"][grid[p][g]["landed"]])) for g in G}
        pick[p] = min(med, key=med.get)
        grid[p]["med"] = med
    d = {"L0": {k: np.stack([ref[p][0][k] for p in A.POL]) for k in SB.FIELDS},
         "R": {k: np.stack([cell(A.EA, "R", p)[0][k] for p in A.POL]) for k in SB.FIELDS},
         "A3": {k: np.stack([grid[p][SEL[p]][k] for p in A.POL]) for k in SB.FIELDS},
         "UP": {k: np.stack([grid[p][pick[p]][k] for p in A.POL]) for k in SB.FIELDS}}
    for g in G:  # fixed common gain, all policies
        d[f"g{g}"] = {k: np.stack([grid[p][g][k] for p in A.POL]) for k in SB.FIELDS}
    IDX = np.random.default_rng(A.RNG).integers(0, 600, (A.B, 600))
    pt = {a: SB.stats(v) for a, v in d.items()}
    bs = {a: SB.stats(v, IDX) for a, v in d.items()}
    res = {"pick_on_eval_sample": pick, "median_grid": {p: grid[p]["med"] for p in A.POL}, "validated": SEL,
           "arm": {a: SB.summarise(pt[a], bs[a]) for a in d},
           "diff": {f"{a}-{b}": SB.diff(pt[a], bs[a], pt[b], bs[b]) for a in d if a not in ("L0", "R") for b in ("L0", "R")}}
    res["diff"]["R-L0"] = SB.diff(pt["R"], bs["R"], pt["L0"], bs["L0"])
    json.dump(res, open(f"{HERE}/upper_stats.json", "w"), indent=1)
    fs = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_081 사후 분석 (지도교수 지시로 사후 추가, 49번 A3 절 지시 3) — 예측기 오차 정답 × 배율의 사후 최적(상한)", "",
         "E-A 표본(비동기), rng 20261128, B = 10,000. **배율은 평가 표본에서 골랐다(검증 seed 아님) — 낙관적 상한.**", "",
         "| 정책 | 배율 0.25 | 0.5 | 0.75 | 검증 선택 | 평가 표본 최소 |", "|---|---|---|---|---|---|"]
    for p in A.POL:
        m = grid[p]["med"]
        L.append(f"| {p} | {m[0.25]:.3f} | {m[0.5]:.3f} | {m[0.75]:.3f} | {SEL[p]} | {pick[p]} |")
    L += ["", "| 행 | 중앙값 (m) | 기반 정책 대비 | 제안 대비 |", "|---|---|---|---|"]
    for a, lab in (("UP", "예측기 오차 × 사후 최적 배율(상한)"), ("A3", "예측기 오차 × 검증 배율(A3)"),
                   ("g0.25", "× 0.25(공통)"), ("g0.5", "× 0.5(공통)"), ("g0.75", "× 0.75(공통)")):
        L.append(f"| {lab} | {res['arm'][a]['cep50'][0]:.3f} | {fs(res['diff'][f'{a}-L0']['r50'])} | {fs(res['diff'][f'{a}-R']['r50'])} |")
    L.append(f"| 제안 R | {res['arm']['R']['cep50'][0]:.3f} | {fs(res['diff']['R-L0']['r50'])} | — |")
    open(f"{HERE}/upper_table.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
