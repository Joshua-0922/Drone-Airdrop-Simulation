"""exp_083 post-hoc (advisor E-C review, instruction 1; not preregistered, verdict unchanged): R - FT sensitivity on the
E-A sample (non-synced, rng 20261128 first draw, B = 10,000):
  (a) pooled without policy 2 (policies 1 and 4), (b) pooled with policy 2's FT replaced by its 400-update checkpoint
  (out/ec/evaln/FT1400_s2_*), plus the per-policy 95% intervals of every pair from ec_stats.json.
Writes sens_ec.md / sens_ec.json and appends (replaces) the post-hoc section of agg_ec.md. CPU."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ec_agg as G  # noqa: E402

SB, A3 = G.SB, G.A3
EV = f"{G.OUT}/ec/evaln"
TAG = "## 사후: R − FT 민감도와 정책별 95% 구간"


def cells(src, pols):
    out = {}
    for a, (dd, name, pmap) in src.items():
        xs = []
        for p in pols:
            x, ids = A3.load(dd, pmap.get(p, name) if isinstance(pmap, dict) else name, p)
            assert ids == A3.load(*G.N_SRC["L0"], "s1")[1]
            xs.append(x)
        out[a] = {k: np.stack([x[k] for x in xs]) for k in SB.FIELDS}
    return out


def r_ft(d):
    IDX = np.random.default_rng(A3.RNG).integers(0, 600, (G.B, 600))
    pt = {a: SB.stats(v) for a, v in d.items()}
    bs = {a: SB.stats(v, IDX) for a, v in d.items()}
    dd = SB.diff(pt["R"], bs["R"], pt["FT"], bs["FT"])
    dd["r50_983"] = G.ci(G.r50(pt["R"], pt["FT"])[0], G.r50(bs["R"], bs["FT"]), 0.85, 99.15)
    return {"r50": dd["r50"], "r50_983": dd["r50_983"], "ddl": dd["ddl"], "dt": dd["dt"],
            "cep50_R": float(pt["R"]["cep50"][0]), "cep50_FT": float(pt["FT"]["cep50"][0])}


def main():
    R = (f"{G.OUT}/ea/eval", "R", None)
    res = {}
    res["a_without_s2"] = r_ft(cells({"R": R, "FT": (EV, "FT", None)}, ("s1", "s4")))
    # FT1400_s2 files are named FT1400_s2_s*, read through a per-policy name map
    res["b_s2_at_400"] = r_ft(cells({"R": R, "FT": (EV, "FT", {"s2": "FT1400"})}, ("s1", "s2", "s4")))
    res["b_s2_at_400_s2_only"] = r_ft(cells({"R": R, "FT": (EV, "FT", {"s2": "FT1400"})}, ("s2",)))
    st = json.load(open(f"{HERE}/ec_stats.json"))
    res["prereg_pooled"] = st["nonsync"]["diff"]["R-FT"]["r50"], st["nonsync"]["diff"]["R-FT"]["r50_983"]
    pp = {b: {p: st[b]["per_policy"][p] for p in G.POL} for b in ("nonsync", "sync")}
    json.dump({"sensitivity": res, "per_policy_r50_95": pp}, open(f"{HERE}/sens_ec.json", "w"), indent=1)
    fs = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = [TAG, "", "사후 분석(지도교수 E-C 검토 지시 1). 사전 등록 판정(갈래 \"제안이 더 정확\")은 바꾸지 않는다. 원고에는 한계 문장의 근거로만 쓴다.", "",
         "| 합산 | R 중앙값 (m) | FT 중앙값 (m) | R − FT 중앙값 변화 % (95%) | 98.3% | 배달률 차 (%p) | 배달 시간 차 (s) |", "|---|---|---|---|---|---|---|",
         f"| 사전 등록(정책 1·2·4, 정책 2 = 500회) | — | — | {fs(res['prereg_pooled'][0])} | {fs(res['prereg_pooled'][1])} | — | — |"]
    for k, nm in (("a_without_s2", "(a) 정책 2 제외(정책 1·4)"), ("b_s2_at_400", "(b) 정책 2를 400회 체크포인트로"),
                  ("b_s2_at_400_s2_only", "(b′) 정책 2만, 400회 체크포인트")):
        v = res[k]
        L.append(f"| {nm} | {v['cep50_R']:.3f} | {v['cep50_FT']:.3f} | {fs(v['r50'])} | {fs(v['r50_983'])} | "
                 f"{v['ddl'][0]:+.1f} | {v['dt'][0]:+.2f} |")
    L += ["", "정책별 중앙값 변화 % (95% 구간, 같은 재표집 인덱스):", "",
          "| 비교 | 표본 | 정책 1 | 정책 2 | 정책 4 |", "|---|---|---|---|---|"]
    for b, nm in (("nonsync", "E-A"), ("sync", "동기")):
        for k in pp[b]["s1"]:
            L.append(f"| {k} | {nm} | " + " | ".join(fs(pp[b][p][k]) for p in G.POL) + " |")
    md = "\n".join(L) + "\n"
    open(f"{HERE}/sens_ec.md", "w").write(md)
    agg = open(f"{HERE}/agg_ec.md").read().split(TAG)[0].rstrip("\n")
    open(f"{HERE}/agg_ec.md", "w").write(agg + "\n\n" + md)
    print(md)


if __name__ == "__main__":
    main()
