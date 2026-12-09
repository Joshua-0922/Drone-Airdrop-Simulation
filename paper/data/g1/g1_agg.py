"""exp_085 (G-1) aggregation (0.3-0.4). CPU: ~/yoonho_ws/env_isaaclab/bin/python g1_agg.py
Synced sample, seeds 6000-8000 x 200 x policies 1, 2, 4; scenario-cluster resampling B = 10,000, rng 20261216 (95%).
Transfer t = -mean(landing shift) / mean(injected correction at release). Deviation 2: primary frame = the arm's own
release-velocity heading (the frame --const_residual track injects in); the preregistered approach-axis frame
(scn_cruise_yaw) is reported next to it ('app').
MB (track frame, preregistered) and MBa (approach frame, deviation 1): mean shift ratio (e - e_L0) / mbar in the approach
axis (as exp_082 'A1 shift'), median change vs NW L0, A1c^NW - MB.
Writes agg_g1.md, g1_stats.json."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(f"{HERE}/../../..")
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
POL, EVS, B, RNG = ("s1", "s2", "s4"), (6000, 7000, 8000), 10_000, 20261216
SCN = ("scn_bc", "scn_cruise_yaw", "scn_d0", "scn_delay", "scn_wind_x", "scn_wind_y")
KEYS = tuple(SB.FIELDS) + ("miss_x", "miss_y", "resid_rel_x", "resid_rel_y", "released", "release_vx", "release_vy") + SCN
MBAR = json.load(open(f"{HERE}/../ee/posthoc_ee.json"))["mean"]["NW"]


def load(path_fmt):
    """-> {key: (3, 600)} sorted by slot; path_fmt has {p} and {s}."""
    out = {k: [] for k in KEYS}
    for p in POL:
        cols = {k: [] for k in KEYS}
        for s in EVS:
            j = json.load(open(path_fmt.format(p=p, s=s)))
            assert j["meta"]["seed"] == s and j["meta"].get("scenario_sync"), (path_fmt, p, s)
            r = j["episodes"]
            o = np.argsort(r["slot"])
            for k in KEYS:
                cols[k].append(np.array([np.nan if v is None else float(v) for v in r[k]])[o])
        for k in KEYS:
            out[k].append(np.concatenate(cols[k]))
    d = {k: np.stack(v) for k, v in out.items()}
    yaw = d["scn_cruise_yaw"]
    c, s_ = np.cos(yaw), np.sin(yaw)
    rot = lambda x, y: (x * c + y * s_, -x * s_ + y * c)  # noqa: E731
    d["e_par"], d["e_perp"] = rot(d["miss_x"], d["miss_y"])
    d["d_par"], d["d_perp"] = rot(d["resid_rel_x"], d["resid_rel_y"])
    d["landed"] = d["landed"] > 0.5
    return d


def same_scn(a, b):
    return all(np.array_equal(a[k], b[k], equal_nan=True) for k in SCN)


def wmeans(x, ok, W):
    """point and bootstrap means of x over ok, per policy row and pooled. W: (B, 600) counts."""
    xv = np.where(ok, x, 0.0)
    num_p, den_p = xv.sum(1), ok.sum(1)                       # (3,)
    num_b, den_b = W @ xv.T, W @ ok.T.astype(float)           # (B, 3)
    return (num_p, den_p), (num_b, den_b)


def ci(pt, bs):
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    return [float(pt), float(lo), float(hi)]


def vel_frame(X, L):
    """misses of X and L and X's correction in X's own release-velocity frame."""
    psi = np.arctan2(X["release_vy"], X["release_vx"])
    c, s_ = np.cos(psi), np.sin(psi)
    rot = lambda x, y: (x * c + y * s_, -x * s_ + y * c)  # noqa: E731
    out = {}
    for nm, d in (("X", X), ("L", L)):
        out[f"{nm}_par"], out[f"{nm}_perp"] = rot(d["miss_x"], d["miss_y"])
    out["d_par"], out["d_perp"] = rot(X["resid_rel_x"], X["resid_rel_y"])
    return out


def transfer(X, L, W, comp, frame):
    ok = X["landed"] & L["landed"]
    if frame == "vel":
        v = vel_frame(X, L)
        ok = ok & np.isfinite(v["X_par"]) & np.isfinite(v["L_par"])
        ex = {c: v[f"X_{c}"] for c in ("par", "perp")}
        el = {c: v[f"L_{c}"] for c in ("par", "perp")}
        dx = {c: v[f"d_{c}"] for c in ("par", "perp")}
    else:
        ex = {c: X[f"e_{c}"] for c in ("par", "perp")}
        el = {c: L[f"e_{c}"] for c in ("par", "perp")}
        dx = {c: X[f"d_{c}"] for c in ("par", "perp")}
    (ne, de), (nbe, dbe) = wmeans(ex[comp] - el[comp], ok, W)
    (nd, dd), (nbd, dbd) = wmeans(dx[comp], ok, W)
    oth = "perp" if comp == "par" else "par"
    (no, do), (nbo, dbo) = wmeans(ex[oth] - el[oth], ok, W)
    res = {}
    for k, sl in [(p, slice(i, i + 1)) for i, p in enumerate(POL)] + [("pooled", slice(0, 3))]:
        t_pt = -(ne[sl].sum() / de[sl].sum()) / (nd[sl].sum() / dd[sl].sum())
        t_bs = -(nbe[:, sl].sum(1) / dbe[:, sl].sum(1)) / (nbd[:, sl].sum(1) / dbd[:, sl].sum(1))
        res[k] = {"t": ci(t_pt, t_bs), "shift": ci(ne[sl].sum() / de[sl].sum(), nbe[:, sl].sum(1) / dbe[:, sl].sum(1)),
                  "delta": ci(nd[sl].sum() / dd[sl].sum(), nbd[:, sl].sum(1) / dbd[:, sl].sum(1)),
                  f"cross_shift_{oth}": ci(no[sl].sum() / do[sl].sum(), nbo[:, sl].sum(1) / dbo[:, sl].sum(1)),
                  "n": int(ok[sl].sum())}
    res["t_bs"] = t_bs  # pooled replicates, for differences
    return res


def r50_rows(arms, IDX):
    """median change % vs arms['L0'] per policy and pooled, plus bootstrap replicates."""
    st = {}
    for a, d in arms.items():
        st[a] = {"all": (SB.stats(d), SB.stats(d, IDX))}
        for i, p in enumerate(POL):
            one = {f: v[i:i + 1] for f, v in d.items()}
            st[a][p] = (SB.stats(one), SB.stats(one, IDX))
    return st


def main():
    IDX = np.random.default_rng(RNG).integers(0, 600, (B, 600))
    W = np.zeros((B, 600))
    np.add.at(W, (np.repeat(np.arange(B), 600), IDX.ravel()), 1.0)
    L0F = load(f"{OUT}/e0/eval/L0_{{p}}_s{{s}}.json")
    L0N = load(f"{OUT}/ee/eval/NW_L0_{{p}}_s{{s}}.json")
    A1c = load(f"{OUT}/ee/eval/NW_A1c_{{p}}_s{{s}}.json")
    A1 = load(f"{OUT}/ee/eval/NW_A1_{{p}}_s{{s}}.json")
    arms = {a: load(f"{OUT}/g1/eval/{a}_{{p}}_s{{s}}.json") for a in ("Cpa", "Cma", "Cpl", "Opa", "Opl", "MB", "MBa")}
    for a in ("Cpa", "Cma", "Cpl", "Opa", "Opl"):
        assert same_scn(arms[a], L0F), a
    for nm, d in (("MB", arms["MB"]), ("MBa", arms["MBa"]), ("A1c", A1c), ("A1", A1)):
        assert same_scn(d, L0N), nm
    res = {"transfer": {}, "transfer_app": {}, "mb": {}}
    tb = {}
    for a, comp in (("Cpa", "par"), ("Cma", "par"), ("Cpl", "perp"), ("Opa", "par"), ("Opl", "perp")):
        res["transfer"][a] = transfer(arms[a], L0F, W, comp, "vel")
        tb[a] = res["transfer"][a].pop("t_bs")
        res["transfer_app"][a] = transfer(arms[a], L0F, W, comp, "app")
        res["transfer_app"][a].pop("t_bs")
    pt_sym = res["transfer"]["Cpa"]["pooled"]["t"][0] - res["transfer"]["Cma"]["pooled"]["t"][0]
    res["sym_Cpa_minus_Cma"] = ci(pt_sym, tb["Cpa"] - tb["Cma"])
    # two-path pooled over C+a (par) and C+l (perp) is reported per component (prereg (가))
    # --- MB ---
    for nm, d in (("MB", arms["MB"]), ("MBa", arms["MBa"]), ("A1c", A1c), ("A1", A1)):
        ok = d["landed"] & L0N["landed"]
        (ne, de), (nbe, dbe) = wmeans(d["e_par"] - L0N["e_par"], ok, W)
        mb = np.array([MBAR[p]["par"]["m_L0"][0] for p in POL])
        res["mb"][nm] = {"shift_ratio": {p: ci(ne[i] / de[i] / mb[i], nbe[:, i] / dbe[:, i] / mb[i]) for i, p in enumerate(POL)}}
        (nd, dd), (nbd, dbd) = wmeans(d["d_par"], ok, W)
        res["mb"][nm]["delta_par"] = {p: ci(nd[i] / dd[i], nbd[:, i] / dbd[:, i]) for i, p in enumerate(POL)}
    f = lambda d: {k: d[k] for k in SB.FIELDS}  # noqa: E731
    st = r50_rows({"L0": f(L0N), "MB": f(arms["MB"]), "MBa": f(arms["MBa"]), "A1c": f(A1c), "A1": f(A1)}, IDX)
    r50 = lambda a, k: (100 * (st[a][k][0]["cep50"] / st["L0"][k][0]["cep50"] - 1)[0],  # noqa: E731
                        100 * (st[a][k][1]["cep50"] / st["L0"][k][1]["cep50"] - 1))
    for nm in ("MB", "MBa", "A1c", "A1"):
        res["mb"][nm]["r50_vs_L0"] = {k: ci(*r50(nm, k)) for k in POL + ("all",)}
        res["mb"][nm]["ddl_vs_L0"] = {k: float((st[nm][k][0]["dl"] - st["L0"][k][0]["dl"])[0]) for k in POL + ("all",)}
    for mb in ("MB", "MBa"):
        res["mb"][f"A1c_minus_{mb}"] = {}
        for k in POL + ("all",):
            a_pt, a_bs = r50("A1c", k)
            m_pt, m_bs = r50(mb, k)
            res["mb"][f"A1c_minus_{mb}"][k] = ci(a_pt - m_pt, a_bs - m_bs)
        s1p, s1b = r50(mb, "s1")
        s4p, s4b = r50(mb, "s4")
        res["mb"][f"{mb}_s4_minus_s1"] = ci(s4p - s1p, s4b - s1b)
    res["mb"]["mbar_used"] = {p: [MBAR[p]["par"]["m_L0"][0], MBAR[p]["perp"]["m_L0"][0]] for p in POL}
    res["mb"]["cancel_NW"] = {p: MBAR[p]["par"]["cancel"] for p in POL}
    # --- branches ---
    tp, tl = res["transfer"]["Cpa"]["pooled"]["t"], res["transfer"]["Cpl"]["pooled"]["t"]
    inc1 = lambda v: v[1] <= 1.0 <= v[2]  # noqa: E731
    if inc1(tp) and inc1(tl):
        bt = "가정 지지"
    elif tp[0] > 0.5 and tl[0] > 0.5:
        bt = "비례"
    else:
        bt = "가정 약함"
    bm = {}
    for mb in ("MB", "MBa"):
        am = res["mb"][f"A1c_minus_{mb}"]
        order = res["mb"][f"{mb}_s4_minus_s1"][1] > 0
        if order and all(am[p][1] <= 0 <= am[p][2] for p in POL):
            bm[mb] = "재현"
        elif order:
            bm[mb] = "부분"
        else:
            bm[mb] = "재현 안 됨"
    res["branch"] = {"transfer (release-velocity frame)": bt, "mean_bias MBa (원고)": bm["MBa"],
                     "mean_bias MB (사전 등록 track 틀)": bm["MB"]}
    json.dump(res, open(f"{HERE}/g1_stats.json", "w"), indent=1)
    f3 = lambda v: f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]"  # noqa: E731
    f2 = lambda v: f"{v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]"  # noqa: E731
    f1 = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_085 (G-1) 집계", "", f"동기 표본, seed 6000–8000 × 200 × 정책 1·2·4, B = {B}, rng {RNG}, 95%. 모두 탐색적.", "",
         "## 전달 비율 $t$ = −(착지 이동 평균) / (낙하 순간 보정량 평균), 접근 축 틀", "",
         "| 팔 | 성분 | 정책 | $t$ | 착지 이동 (m) | 보정량 (m) | 다른 성분 이동 (m) | n |", "|---|---|---|---|---|---|---|---|"]
    for fr, key in (("낙하 순간 속도 방향(주)", "transfer"), ("접근 축 scn_cruise_yaw(사전 등록, 참고)", "transfer_app")):
        L.append(f"| **{fr}** | | | | | | | |")
        for a, comp in (("Cpa", "진행"), ("Cma", "진행"), ("Cpl", "옆"), ("Opa", "진행"), ("Opl", "옆")):
            for k in POL + ("pooled",):
                v = res[key][a][k]
                cs = [x for x in v if x.startswith("cross_shift")][0]
                L.append(f"| {a} | {comp} | {k} | {f2(v['t'])} | {f3(v['shift'])} | {f3(v['delta'])} | {f3(v[cs])} | {v['n']} |")
    L += ["", f"부호 대칭 $t$(C+a) − $t$(C−a), 합산: {f2(res['sym_Cpa_minus_Cma'])}", "",
          "## 평균 편향 상수 팔 MB (바람 끔)", "",
          "| 팔 | 정책 | 평균 이동 비율 (ē − ē_L0)/m̄ | 낙하 순간 보정 진행 (m) | 중앙값 변화 % vs NW L0 | 배달률 차 (%p) |", "|---|---|---|---|---|---|"]
    for nm in ("MBa", "MB", "A1c", "A1"):
        for p in POL:
            v = res["mb"][nm]
            L.append(f"| {nm} | {p} | {f2(v['shift_ratio'][p])} | {f3(v['delta_par'][p])} | {f1(v['r50_vs_L0'][p])} | {v['ddl_vs_L0'][p]:+.1f} |")
        L.append(f"| {nm} | 합산 | — | — | {f1(res['mb'][nm]['r50_vs_L0']['all'])} | {res['mb'][nm]['ddl_vs_L0']['all']:+.1f} |")
    L.append("")
    for mb in ("MBa", "MB"):
        L += [f"A1c^NW − {mb} (중앙값 변화 %p): " + ", ".join(f"{k} {f1(v)}" for k, v in res["mb"][f"A1c_minus_{mb}"].items()),
              f"{mb} 손해 s4 − s1: {f1(res['mb'][f'{mb}_s4_minus_s1'])}", ""]
    L += [
          f"MB 상수(진행, 옆 m): {res['mb']['mbar_used']}; NW 평균 상쇄 비율(진행): {res['mb']['cancel_NW']}", "",
          f"**갈래**: {res['branch']}"]
    open(f"{HERE}/agg_g1.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
