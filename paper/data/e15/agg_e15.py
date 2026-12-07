"""E15 (exp_067): constant-bias row at s = 0 with the s = 0-specific vector (CONST0V), against L0 alone, L0 + RMR and
the exp_066 constant-bias row that used the s = 1 vector (CONST1). s = 0, fresh eval seeds {6000,7000,8000},
policies s1 / s2 / s4, 200 episodes each, same local machine.

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/e15/agg_e15.py > paper/data/e15/agg_e15.md   (writes e15_stats.json)

Pairing: at s = 0 the scenario id used by agg_r1_ext.py (payload_bc_scale, release_delay) is constant and the harness
stores episodes in completion order, so the rows of two arms cannot be matched. As in exp_066 (agg_r1_ext.py A2),
each arm gets its own independent resample index (unpaired), B = 10,000 resamples of the 600 scenarios (one resample
carries all 3 policy seeds), rng 20261207, percentile 95%. Reuses Arm / load / dif of paper/data/r1_ext/agg_r1_ext.py.
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "r1_ext"))
import agg_r1_ext as G  # noqa: E402

G.rng = np.random.default_rng(G.RNG)
E66, E15 = G.E66, f"{HERE}/eval"
P = {"L0": f"{E66}/L0_%s_dr0_s%d.json", "RMR": f"{E66}/HAND_%s_dr0_s%d.json",
     "CONST1": f"{E66}/CONST_%s_dr0_s%d.json", "CONST0V": f"{E15}/CONST0V_%s_dr0_s%d.json"}
A = {a: G.Arm(a, [G.load(p, G.NEW, l, align=False) for l in G.L0S], unpaired_key=f"e15_{a}") for a, p in P.items()}
PAIRS = [("CONST0V", "L0"), ("RMR", "CONST0V"), ("RMR", "L0"), ("CONST1", "L0"), ("CONST0V", "CONST1")]


def share(arms):
    """fraction of the RMR gain (L0 - RMR, CEP50) reproduced by CONST0V: (L0 - CONST0V) / (L0 - RMR), %"""
    g = lambda a, st: st[a]["cep50"]
    pt = {a: arms[a].pt for a in ("L0", "RMR", "CONST0V")}
    bs = {a: arms[a].bs for a in ("L0", "RMR", "CONST0V")}
    f = lambda s: 100 * (g("L0", s) - g("CONST0V", s)) / (g("L0", s) - g("RMR", s))
    return G.SB.ci(f(pt)[0], f(bs))


res = {"meta": dict(B=G.B, rng=G.RNG, pairing="unpaired (independent index per arm)", ci="percentile 95%"),
       "vec": json.load(open(f"{HERE}/const_bias_vec_s0.json")),
       "arm": {a: A[a].summary for a in A}, "diff": {f"{a}-{b}": G.dif(A[a], A[b]) for a, b in PAIRS},
       "share_of_rmr_gain": share(A), "per_l0": {}}
for k, l in enumerate(G.L0S):
    S = {a: A[a].sub(k) for a in A}
    res["per_l0"][l] = {a: S[a].summary for a in S} | {f"{a}-{b}": G.dif(S[a], S[b]) for a, b in PAIRS} \
        | {"share_of_rmr_gain": share(S)}
json.dump(res, open(f"{HERE}/e15_stats.json", "w"), indent=1)

f3, sig = G.f3, G.sig
print("# E15 — 상수 편향 행, $s=0$ 전용 벡터 (exp_067)\n")
print("비쌍(팔마다 독립 재표집) 부트스트랩 10,000회, 시나리오 600개, 백분위 95% 구간. \\* = 구간이 0을 포함하지 않음.\n")
print("## 벡터 (진행 방향 좌표, 진행 / 왼쪽, m; 검증 seed 1000 덤프, L0 단독)\n")
print("| 정책 | $s=0$ 평균 (표준오차) | n | $s=1$ 평균 (exp_066 사용) | 차이 $s=0-s=1$ | z |\n|---|---|---|---|---|---|")
for l in G.L0S:
    v = res["vec"][f"{l}_s0_seed1000"]
    print(f"| {l} | ({v['track_mean'][0]:+.4f}, {v['track_mean'][1]:+.4f}) ({v['track_se'][0]:.4f}, {v['track_se'][1]:.4f}) | {v['n']} | "
          f"({v['s1_track_mean'][0]:+.4f}, {v['s1_track_mean'][1]:+.4f}) | ({v['diff_s0_minus_s1'][0]:+.4f}, {v['diff_s0_minus_s1'][1]:+.4f}) | "
          f"({v['diff_z'][0]:+.1f}, {v['diff_z'][1]:+.1f}) |")
print("\n## 팔 (정책 3개 합산, 1800 에피소드)\n")
print("| 팔 | 배달률 % | CEP50 m | CEP90 m | ≤0.5 m % |\n|---|---|---|---|---|")
for a, x in res["arm"].items():
    print(f"| `{a}` | {x['dl'][0]:.1f} | {f3(x['cep50'])} | {f3(x['cep90'])} | {x['s05'][0]:.1f} |")
print("\n## 차이\n")
for k, v in res["diff"].items():
    print(f"- {k}: ΔCEP50 {f3(v['r50'], 1, 1)}{sig(v, 'r50')} %, ΔCEP90 {f3(v['r90'], 1, 1)}{sig(v, 'r90')} % (paired={v['paired']})")
print(f"- RMR 이득(L0 − RMR, CEP50) 가운데 CONST0V가 재현한 몫: {f3(res['share_of_rmr_gain'], 1, 1)} %")
print("\n## 정책 seed별 (600 에피소드)\n")
print("| 정책 | L0 | RMR | CONST1 | CONST0V | CONST0V − L0 | RMR − CONST0V | RMR − L0 | 몫 % |\n|---|---|---|---|---|---|---|---|---|")
for l in G.L0S:
    q = res["per_l0"][l]
    print(f"| {l} | {q['L0']['cep50'][0]:.3f} | {q['RMR']['cep50'][0]:.3f} | {q['CONST1']['cep50'][0]:.3f} | {q['CONST0V']['cep50'][0]:.3f} | "
          f"{f3(q['CONST0V-L0']['r50'], 1, 1)}{sig(q['CONST0V-L0'], 'r50')} | {f3(q['RMR-CONST0V']['r50'], 1, 1)}{sig(q['RMR-CONST0V'], 'r50')} | "
          f"{f3(q['RMR-L0']['r50'], 1, 1)}{sig(q['RMR-L0'], 'r50')} | {f3(q['share_of_rmr_gain'], 1, 1)} |")
