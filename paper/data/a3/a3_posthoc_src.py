"""exp_081 post-hoc, advisor instructions (49, A3 section, 1(a) and 1(c)) -- added after the results on the advisor's request.
Scenario-synced sample (out/a3/eval: eval seeds 6000/7000/8000 x 200 x policies s1/s2/s4, slot = scenario).
(a) A3C - A0 and A3 - A0 median change within bins of mean wind speed |scn_wind| (<2, 2-4, >=4 m/s), initial target
    distance scn_d0 (tertiles), payload factor and release delay (tertiles). Scenario-cluster bootstrap within the bin
    (same resample rows for every bin; bins are scenario properties, identical across arms). B = 10,000, rng 20261210.
(c) Correction at the release command (resid_rel, approach axis from scn_cruise_yaw): per component, OLS of A0's
    correction on A1's correction (policy intercepts), then the remainder r = d_A0 - fit against the base policy's
    a = nominal predicted landing point - target (same scenario, L0 file): slope and correlation. Descriptive only;
    the arms release at different states. Bootstrap over scenarios (B = 2,000, rng 20261210 + 2).
  ~/yoonho_ws/env_isaaclab/bin/python a3_posthoc_src.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(f"{HERE}/../../..")
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

EV = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/a3/eval")
EVS, POL = (6000, 7000, 8000), ("s1", "s2", "s4")
B, RNG = 10_000, 20261210
EXTRA = ("scn_wind_x", "scn_wind_y", "scn_d0", "payload_bc_scale", "release_delay", "scn_cruise_yaw", "resid_rel_x",
         "resid_rel_y", "pred_nom_x", "pred_nom_y", "released", "miss_x", "miss_y")


def load(arm):
    out = {k: [] for k in SB.FIELDS + EXTRA}
    for p in POL:
        row = {k: [] for k in out}
        for s in EVS:
            j = json.load(open(f"{EV}/{arm}_{p}_s{s}.json"))
            assert j["meta"]["seed"] == s and j["meta"].get("scenario_sync"), (arm, p, s)
            r = j["episodes"]
            o = np.argsort(r["slot"])
            assert sorted(r["slot"]) == list(range(200))
            for k in out:
                row[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
        for k in out:
            out[k].append(np.concatenate(row[k]))
    d = {k: np.stack(v) for k, v in out.items()}
    d["landed"] = d["landed"].astype(bool)
    return d


def main():
    arms = ("L0", "A0", "A1", "A3", "A3C")
    D = {a: load(a) for a in arms}
    for k in ("scn_wind_x", "scn_d0", "payload_bc_scale", "release_delay", "scn_cruise_yaw"):
        for a in arms:
            assert np.array_equal(D[a][k], D["L0"][k]), (a, k)
    z = D["L0"]
    ws = np.hypot(z["scn_wind_x"], z["scn_wind_y"])[0]

    def terc(x):
        q = np.quantile(x, [1 / 3, 2 / 3])
        return [(f"하 (< {q[0]:.3g})", x < q[0]), (f"중 ({q[0]:.3g}–{q[1]:.3g})", (x >= q[0]) & (x < q[1])),
                (f"상 (≥ {q[1]:.3g})", x >= q[1])]
    bins = {"평균풍 세기 (m/s)": [(f"{lab}", (ws >= lo) & (ws < hi)) for lab, lo, hi in SB.BINS],
            "초기 목표 거리 scn_d0 (m)": terc(z["scn_d0"][0]),
            "화물 배율": terc(z["payload_bc_scale"][0]), "낙하 지연 (s)": terc(z["release_delay"][0])}
    IDX = np.random.default_rng(RNG).integers(0, 600, (B, 600))
    res = {"meta": dict(eval_dir=EV, B=B, rng=RNG), "bins": {}}
    for g, lst in bins.items():
        res["bins"][g] = []
        for lab, msk in lst:
            v = np.broadcast_to(msk, (3, 600))
            pt = {a: SB.stats(D[a], valid=v) for a in arms}
            bs = {a: SB.stats(D[a], IDX, valid=v) for a in arms}
            row = {"bin": lab, "n_scn": int(msk.sum())}
            for a in arms:
                row[a] = SB.summarise(pt[a], bs[a])["cep50"]
            for a, b in (("A3C", "A0"), ("A3", "A0"), ("A1", "A0"), ("A0", "L0"), ("A3C", "L0")):
                row[f"{a}-{b}"] = SB.diff(pt[a], bs[a], pt[b], bs[b])["r50"]
            res["bins"][g].append(row)
    # (c)
    yaw = z["scn_cruise_yaw"]
    u = np.stack([np.cos(yaw), np.sin(yaw)], -1)
    rot = lambda x, y: (x * u[..., 0] + y * u[..., 1], u[..., 0] * y - u[..., 1] * x)  # noqa: E731
    dA0, dA1, aL0 = rot(D["A0"]["resid_rel_x"], D["A0"]["resid_rel_y"]), rot(D["A1"]["resid_rel_x"], D["A1"]["resid_rel_y"]), \
        rot(D["L0"]["pred_nom_x"], D["L0"]["pred_nom_y"])
    ok = np.ones((3, 600), bool)
    for a in ("A0", "A1", "L0"):
        ok &= (D[a]["released"] > 0.5) & np.isfinite(D[a]["resid_rel_x"] if a != "L0" else D[a]["pred_nom_x"])
    ok &= np.isfinite(aL0[0])
    pol = np.repeat(np.arange(3)[:, None], 600, 1)

    def fitc(c, ix):
        o = ok[:, ix].reshape(-1)
        P = np.eye(3)[pol[:, ix].reshape(-1)][o]
        y, x, a = (v[c][:, ix].reshape(-1)[o] for v in (dA0, dA1, aL0))
        X = np.c_[P, x]
        bta = np.linalg.lstsq(X, y, rcond=None)[0]
        r = y - X @ bta
        r2 = 1 - (r ** 2).sum() / ((y - P @ np.linalg.lstsq(P, y, rcond=None)[0]) ** 2).sum()
        Xa = np.c_[P, a]
        ga = np.linalg.lstsq(Xa, r, rcond=None)[0][-1]
        ra = r - Xa @ np.linalg.lstsq(Xa, r, rcond=None)[0]
        rr = r - P @ np.linalg.lstsq(P, r, rcond=None)[0]
        aa = a - P @ np.linalg.lstsq(P, a, rcond=None)[0]
        corr = float((rr * aa).sum() / np.sqrt((rr ** 2).sum() * (aa ** 2).sum()))
        return np.array([bta[-1], r2, ga, corr, float(rr.std()), float(aa.std()), 1 - (ra ** 2).sum() / (rr ** 2).sum()])
    names = ("gamma_A0_on_A1", "r2_A0_on_A1", "slope_rem_on_aL0", "corr_rem_aL0", "sd_rem", "sd_aL0", "r2_rem_on_aL0")
    rb = np.random.default_rng(RNG + 2)
    res["corr_reg"] = {"n_valid": int(ok.sum())}
    full = np.arange(600)
    bsi = rb.integers(0, 600, (2000, 600))
    for ci_, cn in enumerate(("par", "perp")):
        pt = fitc(ci_, full)
        bs = np.array([fitc(ci_, ix) for ix in bsi])
        res["corr_reg"][cn] = {n: [float(pt[i]), *map(float, np.percentile(bs[:, i], [2.5, 97.5]))] for i, n in enumerate(names)}
    json.dump(res, open(f"{HERE}/posthoc_src.json", "w"), indent=1)
    f = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_081 사후 분석 (지도교수 지시로 사후 추가, 49번 A3 절 지시 1(a)·1(c))", "",
         f"동기 표본(`out/a3/eval`, 600 시나리오 × 정책 3), 구간 안 시나리오 군집 부트스트랩 B = {B}, rng {RNG}. 중앙값 변화율 %.", "",
         "| 묶음 | 구간 | 시나리오 | A0 중앙값 (m) | A3C (m) | A3C − A0 | A3 − A0 | A1 − A0 | A0 − 기반 |", "|---|---|---|---|---|---|---|---|---|"]
    for g, rows in res["bins"].items():
        for r in rows:
            L.append(f"| {g} | {r['bin']} | {r['n_scn']} | {r['A0'][0]:.3f} | {r['A3C'][0]:.3f} | {f(r['A3C-A0'])} | "
                     f"{f(r['A3-A0'])} | {f(r['A1-A0'])} | {f(r['A0-L0'])} |")
    L += ["", f"## 1(c) 낙하 순간 보정량 회귀 (참고용, 유효 {res['corr_reg']['n_valid']} 에피소드, B = 2,000)", "",
          "| 성분 | A0 보정량 ~ A1 보정량 기울기 | $R^2$ | 나머지 ~ 기반 정책 a 기울기 | 상관 | 나머지 SD (m) | a SD (m) |", "|---|---|---|---|---|---|---|"]
    g3 = lambda v: f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]"  # noqa: E731
    for cn in ("par", "perp"):
        c = res["corr_reg"][cn]
        L.append(f"| {cn} | {g3(c['gamma_A0_on_A1'])} | {c['r2_A0_on_A1'][0]:.3f} | {g3(c['slope_rem_on_aL0'])} | "
                 f"{g3(c['corr_rem_aL0'])} | {c['sd_rem'][0]:.3f} | {c['sd_aL0'][0]:.3f} |")
    open(f"{HERE}/posthoc_src.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
