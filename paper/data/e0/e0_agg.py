"""exp_080 (E-0) analysis. CPU only:
  ~/yoonho_ws/env_isaaclab/bin/python e0_agg.py [EVAL_DIR] [DUMP_DIR]
defaults: ~/yoonho_ws/isaac_verify_restore/out/e0/eval, ~/yoonho_ws/isaac_verify_restore/out/ea/dump.
Writes e0_stats.json and agg_e0.md next to this file. Definitions: exp_080 section 0 (preregistered, commit 19c4b4f).

Frame: approach axis of the scenario (scn_cruise_yaw; identical for every arm): along (par), left (perp, +left).
e = miss_x/y, a = pred_nom_x/y (nominal predicted landing point at the release command - true target),
m = e - a, delta = resid_rel_x/y (correction at the release command), z = scenario mean wind (scn_wind), payload_bc_scale,
release_delay. Valid episode = landed and released.
Bootstrap: 600 scenarios resampled (the three policy seeds of a scenario move together), both regression stages refitted
in every replicate, B = 10,000, rng 20261210, percentile 95%. Dump analyses: episodes resampled within policy seed.
"""
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
EVAL_DIR = sys.argv[1] if len(sys.argv) > 1 else f"{OUT}/e0/eval"
DUMP_DIR = sys.argv[2] if len(sys.argv) > 2 else f"{OUT}/ea/dump"
EVS, POL = (6000, 7000, 8000), ("s1", "s2", "s4")
ARMS = ("L0", "OBS", "GATE", "HAND", "A0", "A1")
B, RNG = 10_000, 20261210
SCN = ("scn_bc", "scn_cruise_yaw", "scn_d0", "scn_delay", "scn_spawn_x", "scn_spawn_y", "scn_spawn_z",
       "scn_target_x", "scn_target_y", "scn_vel0_x", "scn_vel0_y", "scn_wind_x", "scn_wind_y",
       "payload_bc_scale", "release_delay")
COMP = ("par", "perp")
A1_MINUS_L0 = {"s1": 11.5, "s2": -13.9, "s4": -8.5}   # exp_079 per-policy A1 - L0 median change, %


def arr(x):
    return np.array([np.nan if v is None else v for v in x], float)


# ------------------------------------------------------------------ evaluation records
def seedset_assert():
    seen = {}
    for f in glob.glob(f"{EVAL_DIR}/*_s*_s*.json"):
        m = re.match(r"(\w+?)_(s\d)_s(\d+)\.json$", os.path.basename(f))
        if m and m.group(1) in ARMS:
            seen.setdefault(m.group(1), set()).add((m.group(2), int(m.group(3))))
    want = {(p, s) for p in POL for s in EVS}
    for a in ARMS:
        assert seen.get(a) == want, f"seed set of {a}: {sorted(seen.get(a, []))}"


def load():
    """{arm: {var: (3, 600)}}, scenario fields asserted identical across arms and policies."""
    D, ref = {}, None
    for a in ARMS:
        cols = {}
        for p in POL:
            rows = {}
            for s in EVS:
                j = json.load(open(f"{EVAL_DIR}/{a}_{p}_s{s}.json"))
                assert j["meta"]["seed"] == s and j["meta"].get("scenario_sync"), (a, p, s)
                r = j["episodes"]
                assert len(r["slot"]) == 200 and sorted(r["slot"]) == list(range(200)), (a, p, s)
                o = np.argsort(r["slot"])
                for k, v in r.items():
                    if isinstance(v, list) and len(v) == 200 and all(x is None or isinstance(x, (int, float, bool)) for x in v):
                        rows.setdefault(k, []).append(arr(v)[o])
            for k, v in rows.items():
                cols.setdefault(k, []).append(np.concatenate(v))
        d = {k: np.stack(v) for k, v in cols.items()}
        scn = np.stack([d[k] for k in SCN])
        if ref is None:
            ref = scn
            assert all(np.array_equal(scn[:, 0], scn[:, i]) for i in range(3)), "policies not on the same scenarios"
        assert np.array_equal(scn, ref), f"{a}: scenarios differ"
        yaw = d["scn_cruise_yaw"]
        u = np.stack([np.cos(yaw), np.sin(yaw)], -1)
        rot = lambda x, y: ((x * u[..., 0] + y * u[..., 1]), (u[..., 0] * y - u[..., 1] * x))  # noqa: E731
        v = {}
        v["e_par"], v["e_perp"] = rot(d["miss_x"], d["miss_y"])
        v["a_par"], v["a_perp"] = rot(d["pred_nom_x"], d["pred_nom_y"])
        v["m_par"], v["m_perp"] = v["e_par"] - v["a_par"], v["e_perp"] - v["a_perp"]
        v["d_par"], v["d_perp"] = rot(d["resid_rel_x"], d["resid_rel_y"])
        v["w_par"], v["w_perp"] = rot(d["scn_wind_x"], d["scn_wind_y"])
        v["c_par"], v["c_perp"] = rot(d["chk_wind_x"], d["chk_wind_y"])
        v["bc"], v["dl"] = d["payload_bc_scale"], d["release_delay"]
        v["ok"] = (d["landed"] > 0.5) & (d["released"] > 0.5) & np.isfinite(v["e_par"]) & np.isfinite(v["a_par"])
        D[a] = v
    return D


def ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta


def dummies(n_per):  # policy intercepts for a (3, n) layout flattened row-major
    return np.repeat(np.eye(3), n_per, axis=0)


def stack(D, arm, keys, idx, extra_ok=None):
    """Rows over policies x resampled scenarios; returns dict of 1-D arrays and policy dummies, valid rows only."""
    ok = D[arm]["ok"][:, idx]
    if extra_ok is not None:
        ok = ok & extra_ok[:, idx]
    flat = ok.reshape(-1)
    P = dummies(len(idx))[flat]
    return {k: D[arm][k][:, idx].reshape(-1)[flat] if k in D[arm] else None for k in keys}, P, flat


def zmat(v, P, spec):
    cols = [P]
    if spec in ("main", "inter", "chk"):
        w = ("c_par", "c_perp") if spec == "chk" else ("w_par", "w_perp")
        cols += [v[w[0]][:, None], v[w[1]][:, None], v["bc"][:, None], v["dl"][:, None]]
        if spec == "inter":
            for wk in w:
                cols += [(v[wk] * v["bc"])[:, None], (v[wk] * v["dl"])[:, None]]
    elif spec == "nowind":
        cols += [v["bc"][:, None], v["dl"][:, None]]
    return np.hstack(cols)


ZK = ["w_par", "w_perp", "c_par", "c_perp", "bc", "dl"]


def analysis1(D, idx, spec="main", pol=None):
    """-> {c: (k, R2_stage1)}; pol = restrict to one policy index (per-policy, no dummies effect)."""
    keys = ZK + ["a_par", "a_perp", "m_par", "m_perp"]
    v, P, _ = stack(D, "L0", keys, idx)
    if pol is not None:
        sel = P[:, pol] > 0.5
        v = {k: x[sel] for k, x in v.items()}
        P = P[sel][:, [pol]]
    X = zmat(v, P, spec)
    out = {}
    for c in COMP:
        m, a = v[f"m_{c}"], v[f"a_{c}"]
        bz = ols(X, m)
        mh = X @ bz
        r2 = 1 - ((m - mh) ** 2).sum() / ((m - m.mean()) ** 2).sum()
        b2 = ols(np.hstack([P, mh[:, None]]), a)
        out[c] = (-b2[-1], r2, bz)
    return out


def var_ineq(D, idx, arm="L0"):
    """C = Cov(a, m) + Var(a)/2 within policy (policy means removed), and corr(a, m) for reference."""
    v, P, _ = stack(D, arm, ["a_par", "a_perp", "m_par", "m_perp", "e_par", "e_perp"], idx)
    out = {}
    for c in COMP:
        a, m, e = (v[f"{x}_{c}"] for x in "ame")
        dm = lambda x: x - P @ ols(P, x)  # noqa: E731
        a, m, e = dm(a), dm(m), dm(e)
        out[c] = dict(C=float((a * m).mean() + (a * a).mean() / 2), var_e=float((e * e).mean()), var_m=float((m * m).mean()),
                      var_a=float((a * a).mean()), corr_am=float((a * m).mean() / np.sqrt((a * a).mean() * (m * m).mean())))
    return out


def slope_delta_a(D, arm, idx):
    """Delta a = a_arm - a_L0 ~ policy intercepts + gamma * delta_arm (paired, both valid)."""
    ok = D[arm]["ok"] & D["L0"]["ok"]
    out = {}
    for c in COMP:
        da = (D[arm][f"a_{c}"] - D["L0"][f"a_{c}"])[:, idx]
        x = D[arm][f"d_{c}"][:, idx]
        f = ok[:, idx].reshape(-1)
        P = dummies(len(idx))[f]
        b = ols(np.hstack([P, x.reshape(-1)[f][:, None]]), da.reshape(-1)[f])
        out[c] = b[-1]
    return out


def slope_e_on_mhat(D, arm, idx, coefs, spec="main"):
    """e_arm ~ policy intercepts + s * mhat(z), mhat from the L0 stage-1 coefficients of this replicate."""
    v, P, _ = stack(D, arm, ZK + ["e_par", "e_perp"], idx)
    X = zmat(v, P, spec)
    out = {}
    for c in COMP:
        mh = X @ coefs[c]
        b = ols(np.hstack([P, mh[:, None]]), v[f"e_{c}"])
        out[c] = b[-1]
    return out


def ci(pt, bs):
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return [float(pt), float(lo), float(hi)]


def run_eval():
    seedset_assert()
    D = load()
    n_valid = {a: int(D[a]["ok"].sum()) for a in ARMS}
    rng = np.random.default_rng(RNG)
    IDX = rng.integers(0, 600, (B, 600))
    full = np.arange(600)

    def one(idx):
        r = {}
        a1 = analysis1(D, idx)
        for c in COMP:
            r[f"k_{c}"], r[f"r2_{c}"] = a1[c][0], a1[c][1]
        coefs = {c: a1[c][2] for c in COMP}
        for spec in ("inter", "chk", "nowind"):
            s = analysis1(D, idx, spec)
            for c in COMP:
                r[f"k_{spec}_{c}"], r[f"r2_{spec}_{c}"] = s[c][0], s[c][1]
        for i, p in enumerate(POL):
            s = analysis1(D, idx, "main", pol=i)
            for c in COMP:
                r[f"k_{p}_{c}"], r[f"r2_{p}_{c}"] = s[c][0], s[c][1]
        vi = var_ineq(D, idx)
        for c in COMP:
            for k2, x in vi[c].items():
                r[f"{k2}_{c}"] = x
        for arm in ("OBS", "GATE", "HAND", "A0", "A1"):
            g = slope_delta_a(D, arm, idx)
            for c in COMP:
                r[f"gamma_{arm}_{c}"] = g[c]
        for arm in ("L0", "A0", "A1", "HAND"):
            s = slope_e_on_mhat(D, arm, idx, coefs)
            for c in COMP:
                r[f"s_{arm}_{c}"] = s[c]
        for c in COMP:
            r[f"sA1-sA0_{c}"] = r[f"s_A1_{c}"] - r[f"s_A0_{c}"]
            r[f"sA1+k_{c}"] = r[f"s_A1_{c}"] + r[f"k_{c}"]
        return r

    pt = one(full)
    bs = {k: [] for k in pt}
    for b in range(B):
        r = one(IDX[b])
        for k, v in r.items():
            bs[k].append(v)
    res = {k: ci(pt[k], np.array(bs[k])) for k in pt}
    return res, n_valid


# ------------------------------------------------------------------ dumps (exp_079)
def dump_rows():
    sys.path.insert(0, f"{HERE}/../ea")
    import ea_check
    rows = {}
    for i, p in enumerate(POL):
        R = []
        for h in ("a", "b"):
            d = dict(np.load(f"{DUMP_DIR}/{p}/v3_s1{h}.npz"))
            eps, _ = ea_check.episodes(d)
            att = d["attached"] > 0.5
            for n, s, E in eps:
                r = np.flatnonzero(att[s:E, n])
                rf = s + r[-1]
                e = d["miss"][E, n]
                a = d["pred_nom_rel"][E - 1, n]
                R.append(np.r_[e, a, d["wind"][rf, n], d["drift"][rf, n]])
        rows[p] = np.array(R, float)
    return rows


def dump_one(rows, idx):
    out = {}
    blocks = [rows[p][idx[p]] for p in POL]
    Z = np.vstack(blocks)
    P = np.vstack([np.tile(np.eye(3)[i], (len(b), 1)) for i, b in enumerate(blocks)])
    e, a, w, dr = Z[:, 0:2], Z[:, 2:4], Z[:, 4:6], Z[:, 6:8]
    m = e - a
    X = np.hstack([P, w, dr])
    for j, c in enumerate(("x", "y")):
        bz = ols(X, m[:, j])
        mh = X @ bz
        out[f"r2_{c}"] = 1 - ((m[:, j] - mh) ** 2).sum() / ((m[:, j] - m[:, j].mean()) ** 2).sum()
        out[f"k_{c}"] = -ols(np.hstack([P, mh[:, None]]), a[:, j])[-1]
        dm = lambda x: x - P @ ols(P, x)  # noqa: E731
        aa, mm, ee = dm(a[:, j]), dm(m[:, j]), dm(e[:, j])
        out[f"C_{c}"] = (aa * mm).mean() + (aa * aa).mean() / 2
        out[f"var_e_{c}"], out[f"var_m_{c}"] = (ee * ee).mean(), (mm * mm).mean()
        out[f"corr_am_{c}"] = (aa * mm).mean() / np.sqrt((aa * aa).mean() * (mm * mm).mean())
        for i, p in enumerate(POL):
            sel = P[:, i] > 0.5
            ai, mi = a[sel, j] - a[sel, j].mean(), m[sel, j] - m[sel, j].mean()
            out[f"C_{p}_{c}"] = (ai * mi).mean() + (ai * ai).mean() / 2
            Xi = np.hstack([np.ones((sel.sum(), 1)), w[sel], dr[sel]])
            mhi = Xi @ ols(Xi, m[sel, j])
            out[f"k_{p}_{c}"] = -ols(np.hstack([np.ones((sel.sum(), 1)), mhi[:, None]]), a[sel, j])[-1]
    return out


def run_dump():
    rows = dump_rows()
    n = {p: len(r) for p, r in rows.items()}
    rng = np.random.default_rng(RNG)   # prereg 0.3a: rng 20261210 (separate generator from the eval bootstrap)
    full = {p: np.arange(n[p]) for p in POL}
    pt = dump_one(rows, full)
    bs = {k: [] for k in pt}
    for _ in range(B):
        r = dump_one(rows, {p: rng.integers(0, n[p], n[p]) for p in POL})
        for k, v in r.items():
            bs[k].append(v)
    return {k: ci(pt[k], np.array(bs[k])) for k in pt}, n


# ------------------------------------------------------------------ decisions and report
def branch_slope(v, near0_first=False):
    lo, hi = v[1], v[2]
    neg1 = (lo <= -1 <= hi) or hi < -0.7
    zero = (lo <= 0 <= hi) or (lo > -0.3 and hi < 0.3)
    if neg1 and zero:
        return "판정 불가(구간이 −1 근처와 0 근처 조건을 모두 만족)"
    return "−1에 가깝다" if neg1 else "0에 가깝다" if zero else "중간(부분적 재비행)"


def decide(R, DR):
    out = {}
    pos = [c for c in COMP if R[f"r2_{c}"][0] >= 0.3 and R[f"k_{c}"][1] > 0]
    out["analysis1"] = dict(components_k_pos=pos,
                            branch="k가 0보다 뚜렷이 크다" if pos else "k가 0과 구별되지 않거나 1단계 설명력이 낮다",
                            not_wind_bound=[c for c in COMP if R[f"r2_nowind_{c}"][0] >= 0.3 and R[f"k_nowind_{c}"][1] > 0])
    out["analysis1_var_ineq"] = {c: bool(R[f"C_{c}"][2] < 0) for c in COMP}
    out["analysis1_var_ineq_dump"] = {c: bool(DR[f"C_{c}"][2] < 0) for c in ("x", "y")} if DR else None
    out["analysis2_obs_perp"] = branch_slope(R["gamma_OBS_perp"])
    g = R["gamma_GATE_perp"]
    out["analysis3_gate_perp"] = "판정 경로만으로는 조향이 바뀌지 않는다(확인)" if ((g[1] <= 0 <= g[2]) or (g[1] > -0.3 and g[2] < 0.3)) else "이상: 판정 경로만 팔에서도 옆 성분이 움직인다"
    sup = [c for c in COMP if R[f"k_{c}"][1] > 0 and R[f"s_A1_{c}"][2] < 0 and R[f"sA1-sA0_{c}"][2] < 0]
    sup_full = [c for c in sup if R[f"C_{c}"][2] < 0]
    notsup = all(R[f"s_A1_{c}"][2] >= 0 for c in COMP)   # interval contains 0 or lies above 0, both components
    out["analysis4"] = dict(support_components=sup, support_with_var_ineq=sup_full,
                            verdict="H 지지(탐색적)" if sup_full else ("H 불지지" if notsup else "부분 지지"))
    return out


def f3(v, p=3, sign=True):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def md(R, DR, dec, nv, nd):
    L = ["# exp_080 (E-0) 집계 — 자체 보정 기울기·관측 경로 재비행·E-A 가설 검사", "",
         f"평가: seed {EVS} × 200 × 정책 {POL}, `--scenario_sync`, 로컬. 유효 에피소드(착지·낙하) {nv}. "
         f"구간: 시나리오 군집 부트스트랩 B = {B:,}, rng {RNG}, 두 단계 모두 재적합. 좌표: 접근 축(∥ 진행, ⊥ 옆).", "",
         "## 판정 요약", "", "```", json.dumps(dec, ensure_ascii=False, indent=1), "```", "",
         "## 분석 1 — 외생 변수 2단계 회귀(L0)", "",
         "| 설정 | $k_\\parallel$ | 1단계 $R^2_\\parallel$ | $k_\\perp$ | 1단계 $R^2_\\perp$ |", "|---|---|---|---|---|"]
    for lab, sfx in (("주: 평균풍·화물 배율·지연", ""), ("(i) + 교호작용", "inter_"), ("(ii) chk 바람", "chk_"), ("(iii) 바람 제외(화물·지연만)", "nowind_"),
                     ("(iv) 정책 s1", "s1_"), ("(iv) 정책 s2", "s2_"), ("(iv) 정책 s4", "s4_")):
        L.append(f"| {lab} | {f3(R[f'k_{sfx}par'])} | {R[f'r2_{sfx}par'][0]:.3f} | {f3(R[f'k_{sfx}perp'])} | {R[f'r2_{sfx}perp'][0]:.3f} |")
    L += ["", "### (가) 분산 부등식 $C = \\mathrm{Cov}(a,m) + \\mathrm{Var}(a)/2$ (정책 평균 제거), $C<0 \\Leftrightarrow \\mathrm{Var}(e)<\\mathrm{Var}(m)$", "",
          "| 자료 | 성분 | $C$ m² | Var(e) | Var(m) | Var(a) | corr(a,m) (참고, 순환) |", "|---|---|---|---|---|---|---|"]
    for c in COMP:
        L.append(f"| L0 평가(600 × 3) | {c} | {f3(R[f'C_{c}'], 4)} | {R[f'var_e_{c}'][0]:.4f} | {R[f'var_m_{c}'][0]:.4f} | {R[f'var_a_{c}'][0]:.4f} | {R[f'corr_am_{c}'][0]:+.2f} |")
    if DR:
        for c in ("x", "y"):
            L.append(f"| exp_079 덤프 {sum(nd.values()):,} | {c} | {f3(DR[f'C_{c}'], 4)} | {DR[f'var_e_{c}'][0]:.4f} | {DR[f'var_m_{c}'][0]:.4f} | — | {DR[f'corr_am_{c}'][0]:+.2f} |")
        L += ["", "### (나) 덤프 보조 회귀(1단계 z = 낙하 프레임 참 바람 2 + 바람 표류 추정 2, 세계 x·y)", "",
              "| 성분 | $k$ | 1단계 $R^2$ |", "|---|---|---|"]
        for c in ("x", "y"):
            L.append(f"| {c} | {f3(DR[f'k_{c}'])} | {DR[f'r2_{c}'][0]:.3f} |")
        L += ["", "### (다) 정책 seed별 (해석하지 않음)", "",
              "| 정책 | $k_\\parallel$ 평가 | $k_\\perp$ 평가 | $C_x$ 덤프 | $C_y$ 덤프 | $k_x$ 덤프 | $k_y$ 덤프 | exp_079 A1 − L0 % |", "|---|---|---|---|---|---|---|---|"]
        for p in POL:
            L.append(f"| {p} | {f3(R[f'k_{p}_par'])} | {f3(R[f'k_{p}_perp'])} | {f3(DR[f'C_{p}_x'], 4)} | {f3(DR[f'C_{p}_y'], 4)} | {f3(DR[f'k_{p}_x'])} | {f3(DR[f'k_{p}_y'])} | {A1_MINUS_L0[p]:+.1f} |")
    L += ["", "## 분석 2·3 — $\\Delta a = a^{X} - a^{L0}$ 대 낙하 순간 보정량 $\\hat\\delta^{X}$ 기울기 $\\gamma$", "",
          "| 팔 X | $\\gamma_\\parallel$ | $\\gamma_\\perp$ | 역할 |", "|---|---|---|---|"]
    role = {"OBS": "분석 2(주: ⊥)", "GATE": "분석 3", "HAND": "참고(두 경로)", "A0": "참고(분석 4)", "A1": "참고(분석 4)"}
    for a in ("OBS", "GATE", "HAND", "A0", "A1"):
        L.append(f"| {a} | {f3(R[f'gamma_{a}_par'])} | {f3(R[f'gamma_{a}_perp'])} | {role[a]} |")
    L += ["", "## 분석 4 — 착지 오차의 $\\hat m(z)$ 기울기 $s$ (탐색적; H가 맞으면 L0 ≈ 1−k, A0 ≈ 0, A1 ≈ −k)", "",
          "| 항목 | ∥ | ⊥ |", "|---|---|---|"]
    for k in ("s_L0", "s_A0", "s_A1", "s_HAND", "sA1-sA0", "sA1+k"):
        L.append(f"| {k} | {f3(R[f'{k}_par'])} | {f3(R[f'{k}_perp'])} |")
    L.append("")
    open(f"{HERE}/agg_e0.md", "w").write("\n".join(L))
    print("\n".join(L))


def main():
    R, nv = run_eval()
    DR, nd = (run_dump() if os.path.isdir(DUMP_DIR) else (None, None))
    dec = decide(R, DR)
    json.dump({"meta": dict(B=B, rng=RNG, eval_dir=EVAL_DIR, dump_dir=DUMP_DIR, n_valid=nv, n_dump=nd),
               "eval": R, "dump": DR, "decision": dec}, open(f"{HERE}/e0_stats.json", "w"), indent=1, ensure_ascii=False)
    md(R, DR, dec, nv, nd)


if __name__ == "__main__":
    main()
