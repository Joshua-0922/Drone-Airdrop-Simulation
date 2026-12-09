"""Table X' on one sample (지도교수 지시로 사후 추가, 49번 A3 절 지시 2). CPU only:
  ~/yoonho_ws/env_isaaclab/bin/python xprime_agg.py
Writes xprime_stats.json and xprime_table.md next to this file.

Sample = exp_079 (E-A): eval seeds 6000/7000/8000 x 200 x policy seeds s1/s2/s4, --paired_eval --dr_scale 1.0
--marker_dist 18 22, not scenario-synced (600 scenarios, 1800 episodes per row).
Rows and files (all inside paper/data):
  base policy        ea/eval/L0_*            (episode-identical to m4_fresh/eval/L0_*_dr1.0_*, exp_065)
  proposed           ea/eval/R_*             (episode-identical to m4_fresh/eval/HAND_*_dr1.0_*, exp_065)
  constant bias      r1_ext/r1exp/eval/CONST_*_dr1.0_*      (exp_066, manuscript table VI)
  predictor x 1      ea/eval/A1_*                           (exp_079)
  predictor x g*     a3/evaln/A3_*                          (exp_081, non-synced)
  predictor x (1-k)  a3/evaln/A3C_*                         (exp_081, non-synced)
  drift full         r1_ext/r1exp/eval/DRIFT_g1_*_dr1.0_*   (exp_066, table VI)
  drift x 0.5        r1_ext/r1exp/eval/DRIFT_g0.5_*_dr1.0_* (exp_066, table VI)
  true wind x g*     r1_ext/r1exp/eval/TRUEW_*_dr1.0_*      (exp_066, table VI; reference, not deployable)
  footnote control   ea/eval/A0_*            (proposed label refitted on the E-A dumps)
Episodes are aligned by the scenario id (eval seed, round(payload_bc_scale, 7), round(release_delay, 7)), exactly as
ea_agg.py; the id lists of every row and policy seed are asserted identical. Statistics: _stat10_boot.stats / summarise /
diff, scenario-cluster paired percentile bootstrap, B = 10,000, rng 20261128, IDX = the first draw of that generator
(= ea_stats.json's resampling indices). Asserted: L0 / R / A1 / A0 arms and their pairs equal ea_stats.json, A3 / A3C
arms and pairs equal a3_stats.json nonsync_supplement.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(DATA))
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

EVS, POL = (6000, 7000, 8000), ("s1", "s2", "s4")
B, RNG = 10_000, SB.RNG_SEED
assert RNG == 20261128
SRC = {"L0": "ea/eval/L0_{p}_s{s}", "R": "ea/eval/R_{p}_s{s}", "CONST": "r1_ext/r1exp/eval/CONST_{p}_dr1.0_s{s}",
       "A1": "ea/eval/A1_{p}_s{s}", "A3": "a3/evaln/A3_{p}_s{s}", "A3C": "a3/evaln/A3C_{p}_s{s}",
       "DRIFT_g1": "r1_ext/r1exp/eval/DRIFT_g1_{p}_dr1.0_s{s}", "DRIFT_g0.5": "r1_ext/r1exp/eval/DRIFT_g0.5_{p}_dr1.0_s{s}",
       "TRUEW": "r1_ext/r1exp/eval/TRUEW_{p}_dr1.0_s{s}", "A0": "ea/eval/A0_{p}_s{s}"}
ROWS = ("L0", "R", "CONST", "A1", "A3", "A3C", "DRIFT_g1", "DRIFT_g0.5", "TRUEW")
GROUPS = (("", ("L0",)), ("정책 결과 정답", ("R", "CONST")), ("예측 모형 정답", ("A1", "A3", "A3C")),
          ("바람 정답", ("DRIFT_g1", "DRIFT_g0.5", "TRUEW")))
LABEL = {"L0": "기반 정책", "R": "제안(정책 결과 정답)", "CONST": "정책 결과 평균(상수 편향)", "A1": "예측기 오차 × 1",
         "A3": "예측기 오차 × g*", "A3C": "예측기 오차 × (1−k)", "DRIFT_g1": "바람 표류 전량", "DRIFT_g0.5": "바람 표류 × 0.5",
         "TRUEW": "참 바람 × g*(참조)", "A0": "A0 제안 정답(E-A 덤프 재적합)"}
FOOT = (("A3", "A0"), ("A3C", "A0"), ("A1", "A0"))
PAIRS = tuple((a, "L0") for a in ROWS if a != "L0") + tuple((a, "R") for a in ROWS if a != "R") + FOOT + (("A0", "L0"), ("A0", "R"))


def load(arm, pol):
    cols, ids, meta = {k: [] for k in SB.FIELDS}, [], []
    for s in EVS:
        f = f"{DATA}/{SRC[arm].format(p=pol, s=s)}.json"
        j = json.load(open(f))
        assert j["meta"]["seed"] == s and j["meta"].get("paired") is True and j["meta"]["episodes_requested"] == 200, f
        r = j["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200 and len(set(key)) == 200, f
        o = sorted(range(200), key=key.__getitem__)
        ids += [(s,) + key[i] for i in o]
        meta.append(dict(file=os.path.relpath(f, DATA), arm=j["meta"]["arm"], policy=j["meta"]["policy"],
                         **{k: j["meta"][k] for k in ("wind_gain",) if k in j["meta"]}))
        for k in SB.FIELDS:
            cols[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
    x = {k: np.concatenate(v) for k, v in cols.items()}
    x["landed"] = x["landed"].astype(bool)
    return x, ids, meta


def main():
    arms = ROWS + ("A0",)
    cells = {a: [load(a, p) for p in POL] for a in arms}
    ref = cells["L0"][0][1]
    assert {i[0] for i in ref} == set(EVS) and len(set(ref)) == 600
    assert all(c[1] == ref for a in arms for c in cells[a]), "rows / policy seeds not on the same scenarios"
    for k, p in enumerate(POL):  # every row of a policy seed flies the same checkpoint
        assert all(cells[a][k][2][i]["policy"] == cells["L0"][k][2][i]["policy"] for a in arms for i in range(3)), p
    d = {a: {k: np.stack([c[0][k] for c in cells[a]]) for k in SB.FIELDS} for a in arms}
    rng = np.random.default_rng(RNG)
    IDX = rng.integers(0, 600, (B, 600))
    pt = {a: SB.stats(d[a]) for a in arms}
    bs = {a: SB.stats(d[a], IDX) for a in arms}
    res = {"meta": dict(note="지도교수 지시로 사후 추가 (49번 A3 절 지시 2)", B=B, rng_seed=RNG, eval_seeds=EVS, policy_seeds=POL,
                        scenarios=600, episodes_per_row=1800, flags="--paired_eval --dr_scale 1.0 --marker_dist 18 22, not scenario-synced",
                        alignment="eval seed, round(payload_bc_scale,7), round(release_delay,7); identical id lists asserted",
                        method="_stat10_boot.stats/diff; percentile 95%; scenario-cluster paired bootstrap; IDX = first draw of default_rng(20261128)",
                        files={a: [m for c in cells[a] for m in c[2]] for a in arms}),
           "arm": {a: SB.summarise(pt[a], bs[a]) for a in arms},
           "diff": {f"{a}-{b}": SB.diff(pt[a], bs[a], pt[b], bs[b]) for a, b in PAIRS}}
    # reproduction checks
    ea = json.load(open(f"{DATA}/ea/ea_stats.json"))
    for a in ("L0", "R", "A1", "A0"):
        assert res["arm"][a] == ea["arm"][a], a
    for k in ("A1-L0", "R-L0", "A1-R", "A0-L0", "A1-A0", "A0-R"):
        assert res["diff"][k] == ea["diff"][k], k
    sup = json.load(open(f"{HERE}/a3_stats.json"))["nonsync_supplement"]
    for a in ("A3", "A3C"):
        assert res["arm"][a] == sup["arm"][a], a
    for k in ("A3-L0", "A3-R", "A3C-L0", "A3C-R", "A3-A0", "A3C-A0"):
        assert res["diff"][k] == sup["diff"][k], k
    # table VI rows: same data, other rng (20261207) -> point estimates must agree, intervals may not
    r1 = json.load(open(f"{DATA}/r1_ext/r1_ext_stats.json"))["A"]["s1"]
    tv = {}
    for a, k in (("CONST", "CONST"), ("DRIFT_g1", "DRIFT_g1"), ("DRIFT_g0.5", "DRIFT_g0.5"), ("TRUEW", "TRUEW"), ("R", "RMR"), ("L0", "L0")):
        tv[a] = dict(cep50_here=res["arm"][a]["cep50"][0], cep50_r1ext=r1["arm"][k]["cep50"][0],
                     r50_vs_L0_r1ext=r1["diff"].get(f"{k}-L0", {}).get("r50"), r50_vs_R_r1ext=r1["diff"].get(f"{k}-RMR", {}).get("r50"))
        assert abs(tv[a]["cep50_here"] - tv[a]["cep50_r1ext"]) < 1e-12, a
    res["checks"] = dict(reproduces_ea_stats=True, reproduces_a3_nonsync_supplement=True, table_vi_point_estimates_equal=True,
                         table_vi_r1_ext=tv)
    json.dump(res, open(f"{HERE}/xprime_stats.json", "w"), indent=1, ensure_ascii=False)
    md(res)


def f(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def dd(res, k):
    v = res["diff"][k]
    return f(v["r50"], 1, True) + ("*" if v["sig"]["r50"] else "")


def md(res):
    m = res["meta"]
    L = ["# 표 X′ — 한 표본(E-A, exp_079)으로 통일한 정답 비교", "",
         f"> {m['note']}", "",
         f"표본: 평가 seed {EVS} × 200 × 정책 seed {POL}, `--paired_eval --dr_scale 1.0 --marker_dist 18 22`, 시나리오 동기 아님 "
         f"(행당 1800 에피소드, 600 시나리오). 쌍 부트스트랩 B = {B:,}, rng {RNG}(ea_stats.json과 같은 재표집 인덱스), 백분위 95% 구간, "
         "시나리오 군집. 정렬 키 (평가 seed, payload_bc_scale, release_delay), 모든 행·정책 seed의 키 목록이 같음을 확인했다. "
         "* = 구간이 0을 포함하지 않음. 스크립트 `xprime_agg.py`.", "",
         "| 묶음 | 행 | 중앙값 m | 90 백분위 m | 기반 정책 대비 중앙값 % | 제안 대비 중앙값 % |", "|---|---|---|---|---|---|"]
    for g, rows in GROUPS:
        for a in rows:
            r = res["arm"][a]
            vl = "—" if a == "L0" else dd(res, f"{a}-L0")
            vr = "—" if a == "R" else dd(res, f"{a}-R")
            L.append(f"| {g} | {LABEL[a]} | {f(r['cep50'])} | {f(r['cep90'])} | {vl} | {vr} |")
    L += ["", "행 출처: " + "; ".join(f"{LABEL[a]} `{res['meta']['files'][a][0]['file'].replace('s1_', '{s1,s2,s4}_').replace('s6000', 's{6000,7000,8000}')}`"
                                     for a in ROWS) + ".",
          "참 바람 × g*의 정책별 배율(JSON meta wind_gain): " + ", ".join(
              f"{p} {res['meta']['files']['TRUEW'][3 * k]['wind_gain']:g}" for k, p in enumerate(POL)) + ".", "",
          "## 각주: 같은 덤프 대조(E-A 덤프에 제안 정답을 다시 적합한 A0 대비)", "",
          f"A0 중앙값 {f(res['arm']['A0']['cep50'])} m, 90 백분위 {f(res['arm']['A0']['cep90'])} m.", "",
          "| 비교 | 중앙값 변화 % | 90 백분위 변화 % |", "|---|---|---|"]
    for a, b in FOOT:
        v = res["diff"][f"{a}-{b}"]
        L.append(f"| {LABEL[a]} − A0 | {dd(res, f'{a}-{b}')} | {f(v['r90'], 1, True)}{'*' if v['sig']['r90'] else ''} |")
    L += ["", "## 점검", "",
          "- 기반 정책·제안·예측기 오차 × 1·A0의 팔별 값과 쌍 차이가 `paper/data/ea/ea_stats.json`과 같다(assert).",
          "- 예측기 오차 × g*·× (1−k)의 팔별 값과 쌍 차이가 `a3_stats.json` nonsync_supplement와 같다(assert).",
          "- 상수 편향·바람 표류 두 행·참 바람 행의 중앙값 점추정은 원고 표 VI의 출처(`r1_ext/r1_ext_stats.json` A.s1)와 같다(assert). "
          "구간은 재표집 rng가 다르므로(표 VI 20261207, 여기 20261128) 끝값이 다를 수 있다.", ""]
    L += ["| 행 | 표 VI 출처 기반 대비 % (rng 20261207) | 여기 (rng 20261128) | 표 VI 출처 제안 대비 % | 여기 |", "|---|---|---|---|---|"]
    for a, v in res["checks"]["table_vi_r1_ext"].items():
        L.append(f"| {LABEL[a]} | {f(v['r50_vs_L0_r1ext'], 1, True) if v['r50_vs_L0_r1ext'] else '—'} | {'—' if a == 'L0' else dd(res, f'{a}-L0')} | "
                 f"{f(v['r50_vs_R_r1ext'], 1, True) if v['r50_vs_R_r1ext'] else '—'} | {'—' if a == 'R' else dd(res, f'{a}-R')} |")
    open(f"{HERE}/xprime_table.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
