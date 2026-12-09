"""exp_080 (E-0) POST-HOC analyses added on the advisor's instruction (49, E-0 section 5-2 / 5-3). CPU only:
  ~/yoonho_ws/env_isaaclab/bin/python e0_posthoc.py
Not preregistered; they do not change the preregistered branches. Writes e0_posthoc.json / agg_e0_posthoc.md.

(1) Mechanical-path reference: the same two-stage regression (approach frame; stage 1 m_c ~ 1 + w_par + w_perp + b + d,
    stage 2 a_c ~ 1 + beta m_hat_c, k = -beta) on the CCIP rule arms without wind correction
    (paper/data/pair/eval/SY_T2v{1.0,1.5,2.5}_s{6000,7000,8000}.json, exp_070), same scenarios as the L0 arm.
    a is rebuilt in world coordinates from pred_nom_along/left (harness track frame = release-velocity heading,
    cruise axis below 0.5 m/s), then projected on the approach axis. L0 (pooled over policies, policy intercepts) is
    recomputed on the same scenario resamples; differences k_L0 - k_T2 are paired.
(2) Axis sensitivity of analyses 2/3: Delta a = a^X - a^L0 on delta^X with the components taken along / left of the
    horizontal velocity at the release command instead of the approach axis. F1: L0's release heading (one axis per
    pair); F2: arm X's own release heading. Cruise axis below 0.5 m/s.
Bootstrap: 600 scenarios, B = 10,000, rng 20261210 (as E-0), percentile 95%.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import e0_agg as E  # noqa: E402

E.EVAL_DIR = f"{HERE}/eval"
PAIR = os.path.abspath(f"{HERE}/../pair/eval")
SPEEDS = ("1.0", "1.5", "2.5")


def arr(x):
    return np.array([np.nan if v is None else v for v in x], float)


def load_rule(v):
    cols = {}
    for s in E.EVS:
        r = json.load(open(f"{PAIR}/SY_T2v{v}_s{s}.json"))["episodes"]
        o = np.argsort(r["slot"])
        for k, x in r.items():
            if isinstance(x, list) and len(x) == 200 and all(y is None or isinstance(y, (int, float, bool)) for y in x):
                cols.setdefault(k, []).append(arr(x)[o])
    return {k: np.concatenate(x) for k, x in cols.items()}


def heading(vx, vy, yaw):
    sp = np.hypot(vx, vy)
    ok = np.isfinite(sp) & (sp >= 0.5)
    ux = np.where(ok, vx / np.where(ok, sp, 1), np.cos(yaw))
    uy = np.where(ok, vy / np.where(ok, sp, 1), np.sin(yaw))
    return ux, uy


def rule_vars(d):
    yaw = d["scn_cruise_yaw"]
    ux, uy = heading(d["release_vx"], d["release_vy"], yaw)
    ax = d["pred_nom_along"] * ux - d["pred_nom_left"] * uy
    ay = d["pred_nom_along"] * uy + d["pred_nom_left"] * ux
    cx, cy = np.cos(yaw), np.sin(yaw)
    rot = lambda x, y: (x * cx + y * cy, cx * y - cy * x)  # noqa: E731
    v = {}
    v["e_par"], v["e_perp"] = rot(d["miss_x"], d["miss_y"])
    v["a_par"], v["a_perp"] = rot(ax, ay)
    v["m_par"], v["m_perp"] = v["e_par"] - v["a_par"], v["e_perp"] - v["a_perp"]
    v["w_par"], v["w_perp"] = rot(d["scn_wind_x"], d["scn_wind_y"])
    v["bc"], v["dl"] = d["payload_bc_scale"], d["release_delay"]
    v["ok"] = (d["landed"] > 0.5) & (d["released"] > 0.5) & np.isfinite(v["e_par"]) & np.isfinite(v["a_par"])
    return v, d


def k_two_stage(v, idx, P=None):
    keys = ["w_par", "w_perp", "bc", "dl", "a_par", "a_perp", "m_par", "m_perp"]
    if P is None:  # single arm: (600,) arrays
        ok = v["ok"][idx]
        X0 = {k: v[k][idx][ok] for k in keys}
        Pm = np.ones((ok.sum(), 1))
    else:
        X0, Pm, _ = E.stack(P, "L0", keys, idx)
    X = np.hstack([Pm, X0["w_par"][:, None], X0["w_perp"][:, None], X0["bc"][:, None], X0["dl"][:, None]])
    out = {}
    for c in E.COMP:
        m, a = X0[f"m_{c}"], X0[f"a_{c}"]
        mh = X @ E.ols(X, m)
        out[f"r2_{c}"] = 1 - ((m - mh) ** 2).sum() / ((m - m.mean()) ** 2).sum()
        out[f"k_{c}"] = -E.ols(np.hstack([Pm, mh[:, None]]), a)[-1]
    return out


def world_arm(Draw, arm):
    """world a (pred_nom_x/y), world delta (resid_rel_x/y), release velocity, yaw: (3, 600) each."""
    return Draw[arm]


def load_raw():
    raw = {}
    for a in ("L0", "OBS", "GATE", "HAND", "A0", "A1"):
        cols = {}
        for p in E.POL:
            rows = {}
            for s in E.EVS:
                r = json.load(open(f"{E.EVAL_DIR}/{a}_{p}_s{s}.json"))["episodes"]
                o = np.argsort(r["slot"])
                for k in ("pred_nom_x", "pred_nom_y", "resid_rel_x", "resid_rel_y", "release_vx", "release_vy",
                          "scn_cruise_yaw", "landed", "released"):
                    rows.setdefault(k, []).append(arr(r[k])[o])
            for k, x in rows.items():
                cols.setdefault(k, []).append(np.concatenate(x))
        raw[a] = {k: np.stack(x) for k, x in cols.items()}
    return raw


def gamma_frame(raw, arm, idx, frame):
    L, X = raw["L0"], raw[arm]
    yaw = L["scn_cruise_yaw"]
    src = L if frame == "F1" else X
    ux, uy = heading(src["release_vx"], src["release_vy"], yaw)
    proj = lambda x, y: (x * ux + y * uy, ux * y - uy * x)  # noqa: E731
    da = proj(X["pred_nom_x"] - L["pred_nom_x"], X["pred_nom_y"] - L["pred_nom_y"])
    dl = proj(X["resid_rel_x"], X["resid_rel_y"])
    ok = (L["landed"] > 0.5) & (L["released"] > 0.5) & (X["landed"] > 0.5) & (X["released"] > 0.5) & np.isfinite(da[0])
    out = {}
    for j, c in enumerate(E.COMP):
        f = ok[:, idx].reshape(-1)
        P = E.dummies(len(idx))[f]
        y, x = da[j][:, idx].reshape(-1)[f], dl[j][:, idx].reshape(-1)[f]
        out[c] = E.ols(np.hstack([P, x[:, None]]), y)[-1]
    return out


def angle_stats(raw):
    out = {}
    for a in ("L0", "OBS", "GATE"):
        X = raw[a]
        ok = (X["released"] > 0.5) & (np.hypot(X["release_vx"], X["release_vy"]) >= 0.5)
        ang = np.degrees(np.angle(np.exp(1j * (np.arctan2(X["release_vy"], X["release_vx"]) - X["scn_cruise_yaw"]))))[ok]
        out[a] = dict(median_abs_deg=float(np.median(np.abs(ang))), p90_abs_deg=float(np.percentile(np.abs(ang), 90)))
    return out


def main():
    D = E.load()  # E-0 arms, asserted scenario alignment
    rules = {}
    for v in SPEEDS:
        rv, rd = rule_vars(load_rule(v))
        for k in ("scn_wind_x", "scn_wind_y", "payload_bc_scale", "release_delay", "scn_cruise_yaw"):
            ref = np.concatenate([json.load(open(f"{E.EVAL_DIR}/L0_s1_s{s}.json"))["episodes"][k] for s in E.EVS])
            refo = np.concatenate([np.argsort(json.load(open(f"{E.EVAL_DIR}/L0_s1_s{s}.json"))["episodes"]["slot"]) + 200 * i
                                   for i, s in enumerate(E.EVS)])
            assert np.allclose(rd[k], np.asarray(ref, float)[refo]), (v, k)
        rules[v] = rv
    raw = load_raw()
    rng = np.random.default_rng(E.RNG)
    IDX = rng.integers(0, 600, (E.B, 600))
    full = np.arange(600)

    def one(idx):
        r = {}
        kl = k_two_stage(None, idx, P=D)
        for c in E.COMP:
            r[f"k_L0_{c}"], r[f"r2_L0_{c}"] = kl[f"k_{c}"], kl[f"r2_{c}"]
        for v in SPEEDS:
            kr = k_two_stage(rules[v], idx)
            for c in E.COMP:
                r[f"k_T2v{v}_{c}"], r[f"r2_T2v{v}_{c}"] = kr[f"k_{c}"], kr[f"r2_{c}"]
                r[f"kL0-kT2v{v}_{c}"] = r[f"k_L0_{c}"] - kr[f"k_{c}"]
        for arm in ("OBS", "GATE", "HAND"):
            for fr in ("F1", "F2"):
                g = gamma_frame(raw, arm, idx, fr)
                for c in E.COMP:
                    r[f"gamma_{arm}_{fr}_{c}"] = g[c]
        return r

    pt = one(full)
    bs = {k: [] for k in pt}
    for b in range(E.B):
        for k, x in one(IDX[b]).items():
            bs[k].append(x)
    R = {k: E.ci(pt[k], np.array(bs[k])) for k in pt}
    nval = {f"T2v{v}": int(rules[v]["ok"].sum()) for v in SPEEDS}
    res = {"meta": dict(posthoc=True, B=E.B, rng=E.RNG, n_valid=nval), "stats": R, "release_heading_vs_cruise": angle_stats(raw)}
    json.dump(res, open(f"{HERE}/e0_posthoc.json", "w"), indent=1)
    f3 = E.f3
    L = ["# exp_080 사후 분석 (지도교수 지시 49번 E-0 절 5-2·5-3; 사전 등록 아님, 갈래 불변)", "",
         f"B = {E.B:,}, rng {E.RNG}, 시나리오 600 재표집(규칙 팔과 L0 같은 인덱스). 유효 에피소드 {nval}.", "",
         "## (1) 기계적 경로 참고 대조: 바람 보정 없는 CCIP 규칙 팔의 $k$ (접근 축)", "",
         "| 팔 | $k_\\parallel$ | $R^2_\\parallel$ | $k_\\perp$ | $R^2_\\perp$ | $k^{L0}-k$ ∥ | $k^{L0}-k$ ⊥ |", "|---|---|---|---|---|---|---|",
         f"| 기반 정책 L0(정책 3개 합산) | {f3(R['k_L0_par'])} | {R['r2_L0_par'][0]:.3f} | {f3(R['k_L0_perp'])} | {R['r2_L0_perp'][0]:.3f} | — | — |"]
    for v in SPEEDS:
        L.append(f"| CCIP 규칙 {v} m/s | {f3(R[f'k_T2v{v}_par'])} | {R[f'r2_T2v{v}_par'][0]:.3f} | {f3(R[f'k_T2v{v}_perp'])} | "
                 f"{R[f'r2_T2v{v}_perp'][0]:.3f} | {f3(R[f'kL0-kT2v{v}_par'])} | {f3(R[f'kL0-kT2v{v}_perp'])} |")
    L += ["", "## (2) 분석 2·3의 축 민감도: 낙하 순간 수평 속도 방향 축", "",
          "F1 = 기반 정책의 낙하 순간 속도 방향(쌍마다 한 축), F2 = 팔 X 자신의 낙하 순간 속도 방향. 사전 등록 값(접근 축)은 `agg_e0.md`.", "",
          "| 팔 | 축 | $\\gamma_\\parallel$ | $\\gamma_\\perp$ |", "|---|---|---|---|"]
    for arm in ("OBS", "GATE", "HAND"):
        for fr in ("F1", "F2"):
            L.append(f"| {arm} | {fr} | {f3(R[f'gamma_{arm}_{fr}_par'])} | {f3(R[f'gamma_{arm}_{fr}_perp'])} |")
    L += ["", "낙하 순간 속도 방향과 접근 축의 각도 |°| (중앙값 / 90 백분위): " +
          ", ".join(f"{a} {v['median_abs_deg']:.1f} / {v['p90_abs_deg']:.1f}" for a, v in res["release_heading_vs_cruise"].items()), ""]
    open(f"{HERE}/agg_e0_posthoc.md", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
