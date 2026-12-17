"""exp_086 (G-3) aggregation: payload mass, observation noise, target distance; base policy (L0) vs L0 + residual (R).

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/g3/g3_agg.py     (CPU only) -> agg_g3.md, g3_stats.json
Inputs: ./eval/{L0,HAND}_{s1,s2,s4}_{cond}_s{6000,7000,8000}.json (this exp); trained condition = ../m4_fresh/eval (exp_065).
Metrics, pairing (scenario id) and percentile bootstrap are those of r2exp/r2_agg.py, imported unchanged (B = 10,000 scenario
resamples, rng 20261207). The resample tables are drawn in r2_agg's order so the trained row repeats agg_r2.md exactly.
Rule fixed before the run: the 95% paired interval of the median change below 0 = reduced, containing 0 = not distinguished,
above 0 = increased. Errors and delivery time are over delivered flights; rates are over all flights.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "r2exp"))
import r2_agg as R2  # noqa: E402

SB = R2.SB
for k in ("u_L0", "u_RMR", "learned"):  # r2_agg draws these first, in this order
    R2.IDX(k)
AXES = (("화물 질량", (("m0.05", "0.05 kg"), ("m0.075", "0.075 kg"), ("base", "0.1 kg (학습)"), ("m0.15", "0.15 kg"), ("m0.2", "0.2 kg"))),
        ("관측 잡음", (("n0", "0배"), ("base", "1배 (학습)"), ("n2", "2배"), ("n4", "4배"))),
        ("목표 거리", (("d14-18", "14–18 m"), ("base", "18–22 m (학습)"), ("d22-26", "22–26 m"), ("d26-30", "26–30 m"))))


def pat(arm, cond, l0):
    a = {"L0": "L0", "RMR": "HAND"}[arm]
    return f"{R2.M4}/{a}_{l0}_dr1.0_s%d.json" if cond == "base" else f"{HERE}/eval/{a}_{l0}_{cond}_s%d.json"


def causes(arm, cond):
    c = collections.Counter()
    for l in R2.L0S:
        for s in R2.NEW:
            r = json.load(open(pat(arm, cond, l) % s)); e = r["episodes"]
            c.update(r["cause_labels"][k] if isinstance(k, int) else str(k) for k, ok in zip(e["cause"], e["landed"]) if not ok)
    return dict(c)


def verdict(v):
    return "감소" if v[2] < 0 else "증가" if v[1] > 0 else "구별되지 않음"


def main():
    res = {"meta": dict(B=R2.B, rng_seed=R2.RNG, eval_seeds=R2.NEW, policies=R2.L0S, flights_per_cell=1800,
                        method="r2exp/r2_agg.py metrics; paired percentile 95%, 600 scenarios resampled, 3 policies move together")}
    for cond in dict.fromkeys(c for _, cs in AXES for c, _ in cs):
        d, _ = R2.learned(cond, ("L0", "RMR"), pat)   # asserts identical scenario ids in all six cells per eval seed
        pl, pr, bl, br = R2.cmp_pair(d["L0"], d["RMR"], "learned", "learned")
        dif = SB.diff(pr, br, pl, bl); tl = R2.two_level(d["RMR"], d["L0"], True)
        row = {"L0": SB.summarise(pl, bl), "R": SB.summarise(pr, br), "R-L0": dif, "verdict": verdict(dif["r50"]),
               "two_level": {m: SB.ci(dif[m][0], tl[m]) for m in ("r50", "r90")}, "per_policy": {},
               "not_delivered": {"L0": causes("L0", cond), "R": causes("RMR", cond)}}
        for k, l in enumerate(R2.L0S):
            one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in d}
            q0, q1, c0, c1 = R2.cmp_pair(one["L0"], one["RMR"], "learned", "learned")
            row["per_policy"][l] = {"L0": SB.summarise(q0, c0), "R": SB.summarise(q1, c1), "R-L0": SB.diff(q1, c1, q0, c0)}
        res[cond] = row
    b, old = res["base"], json.load(open(os.path.join(HERE, "..", "r2exp", "r2_stats.json")))["fig6"]["dr1.0"]
    assert (round(b["L0"]["cep50"][0], 3), round(b["R"]["cep50"][0], 3)) == (0.347, 0.213)
    res["meta"]["trained_row_equals_r2_stats"] = (b["L0"] == old["L0"] and b["R"] == old["RMR"] and b["R-L0"] == old["RMR-L0"])
    json.dump(res, open(f"{HERE}/g3_stats.json", "w"), indent=1, ensure_ascii=False)

    s1 = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"
    s2 = lambda v: f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"
    o = ["# exp_086 (G-3) 집계 — 화물 질량, 관측 잡음, 목표 거리\n",
         f"평가 seed 6000/7000/8000 × 정책 1·2·4 × 200 비행 = 조건·방법마다 1800 비행. 시나리오 짝 재표집 {R2.B}회, rng {R2.RNG}, 백분위 95% 구간. "
         "오차와 배달 시간은 배달된 비행, 비율은 전체 비행 기준. 학습 조건 행은 `m4_fresh/eval`(exp_065) 재사용. "
         "기반 = 기반 정책(L0), 잔차 = 기반 정책 + 잔차(R).\n",
         f"학습 조건 행이 `r2exp/r2_stats.json`과 같음(점추정·구간 전부): {res['meta']['trained_row_equals_r2_stats']}\n"]
    for name, cs in AXES:
        o += [f"## {name}\n", SB.tbl(
            ["조건", "기반 중앙값 m", "잔차 중앙값 m", "중앙값 변화 %", "판정", "90 백분위 기반 / 잔차 m", "0.5 m 이내 기반 / 잔차 %",
             "배달률 기반 / 잔차 %", "배달 시간 기반 / 잔차 s"],
            [[lab, SB.c3(r["L0"]["cep50"]), SB.c3(r["R"]["cep50"]), s1(r["R-L0"]["r50"]), r["verdict"],
              f"{SB.c3(r['L0']['cep90'])} / {SB.c3(r['R']['cep90'])}", f"{SB.c1(r['L0']['s05'])} / {SB.c1(r['R']['s05'])}",
              f"{SB.c1(r['L0']['dl'])} / {SB.c1(r['R']['dl'])}", f"{SB.c2(r['L0']['t'])} / {SB.c2(r['R']['t'])}"]
             for c, lab in cs for r in (res[c],)]),
              f"차이(잔차 − 기반, 짝 구간)와 정책별 중앙값 변화 %. 2단계 = 정책 3개도 함께 재표집한 구간(참고, 판정에는 쓰지 않음)\n", SB.tbl(
            ["조건", "90 백분위 변화 %", "0.5 m 이내 %p", "배달률 %p", "배달 시간 s", "중앙값 변화 2단계 %", "정책 1", "정책 2", "정책 4"],
            [[lab, s1(r["R-L0"]["r90"]), s1(r["R-L0"]["ds05"]), s1(r["R-L0"]["ddl"]), s2(r["R-L0"]["dt"]), s1(r["two_level"]["r50"])]
             + [s1(r["per_policy"][l]["R-L0"]["r50"]) for l in R2.L0S] for c, lab in cs for r in (res[c],)]),
              "정책별 중앙값 기반 → 잔차 m, 배달률 기반 / 잔차 %\n", SB.tbl(
            ["조건", "정책 1", "정책 2", "정책 4"],
            [[lab] + [f"{q['L0']['cep50'][0]:.3f} → {q['R']['cep50'][0]:.3f}, {q['L0']['dl'][0]:.1f} / {q['R']['dl'][0]:.1f}"
                      for q in (r["per_policy"][l] for l in R2.L0S)] for c, lab in cs for r in (res[c],)])]
    o += ["## 배달되지 않은 비행의 종료 원인 (1800 비행 중 수)\n", SB.tbl(
        ["조건", "기반", "잔차"], [[c, str(r["not_delivered"]["L0"]), str(r["not_delivered"]["R"])] for c, r in res.items() if c != "meta"])]
    open(f"{HERE}/agg_g3.md", "w").write("\n".join(o))
    print("\n".join(o))


if __name__ == "__main__":
    main()
