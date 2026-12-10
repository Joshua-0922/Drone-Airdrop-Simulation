"""exp_084 (E-D1) aggregation. CPU: ~/yoonho_ws/env_isaaclab/bin/python ed_agg.py
Confirmatory (0.9 (6)): R - RL on the non-synced E-A sample (L0 / R / A1 from ea/eval, RL from out/ed/evaln), resample
rows = first draw of rng 20261128 (B = 10,000) as ea_agg / ec_agg, 98.3% percentile interval (0.85, 99.15).
Exploratory (95%): RL - L0, R - L0, RL - A1, per policy; synced sample (L0 / R(HAND) from e0/eval, RL from out/ed/eval,
rng 20261210) with slopes s^X (exp_080 stage 1), mean cancellation, correction at release, RL-vs-R correction
correlation; supplementary sample seeds 3000-5000 (out/ed/sup, rng 20261213); output regression on exp_079 dump
release frames (RL vs A0 / R / A1); learning curve vs policy steps; cost table.
Writes agg_ed.md, ed_stats.json, curve_ed.json."""
import glob
import importlib.util
import json
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(f"{HERE}/../../..")
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

_argv = sys.argv
sys.argv = sys.argv[:1]
sys.path.insert(0, f"{REPO}/paper/data/a3")
import a3_agg as A3  # noqa: E402
import e0_agg as E0  # noqa: E402
sys.argv = _argv
_spec = importlib.util.spec_from_file_location("mu", f"{REPO}/isaac_lab/drone_airdrop/math_utils.py")
MU = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MU)

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
TMP = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/tmp")
POL, B = ("s1", "s2", "s4"), 10_000
STEPS_IT = 2048 * 96
R_STEPS = {"s1": 204_800, "s2": 197_376, "s4": 198_400}   # exp_079 dump policy steps (exp_083 0.5)
N_SRC = {"L0": (f"{OUT}/ea/eval", "L0"), "R": (f"{OUT}/ea/eval", "R"), "A1": (f"{OUT}/ea/eval", "A1"),
         "RL": (f"{OUT}/ed/evaln", "RL")}
Y_SRC = {"L0": (f"{OUT}/e0/eval", "L0"), "R": (f"{OUT}/e0/eval", "HAND"), "RL": (f"{OUT}/ed/eval", "RL")}
S_SRC = {"L0": (f"{OUT}/ed/sup", "L0"), "R": (f"{OUT}/ed/sup", "R"), "RL": (f"{OUT}/ed/sup", "RL")}
PAIRS_N = (("R", "RL"), ("RL", "L0"), ("R", "L0"), ("RL", "A1"), ("R", "A1"))
PAIRS_Y = (("R", "RL"), ("RL", "L0"), ("R", "L0"))
CONF = ("R", "RL")


def r50(a, b):
    return 100 * (a["cep50"] / b["cep50"] - 1)


def ci(pt, bs, lo=2.5, hi=97.5):
    l, h = np.nanpercentile(bs, [lo, hi])
    return [float(pt), float(l), float(h)]


def load_slot(dd, name, p, evs):
    cols = {k: [] for k in SB.FIELDS}
    for s in evs:
        j = json.load(open(f"{dd}/{name}_{p}_s{s}.json"))
        assert j["meta"]["seed"] == s and j["meta"].get("scenario_sync"), (dd, name, p, s)
        r = j["episodes"]
        o = np.argsort(r["slot"])
        for k in SB.FIELDS:
            cols[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
    x = {k: np.concatenate(v) for k, v in cols.items()}
    x["landed"] = x["landed"].astype(bool)
    return x


def block(src, pairs, rng_seed, mode):
    d = {}
    ref = None
    for a, (dd, name) in src.items():
        cells = []
        for p in POL:
            if mode == "sync":
                cells.append(load_slot(dd, name, p, (6000, 7000, 8000)))
            else:
                A3.EVS = (3000, 4000, 5000) if mode == "sup" else (6000, 7000, 8000)
                x, ids = A3.load(dd, name, p)
                ref = ids if ref is None else ref
                assert ids == ref, (a, p, "scenarios differ")
                cells.append(x)
        d[a] = {k: np.stack([c[k] for c in cells]) for k in SB.FIELDS}
    A3.EVS = (6000, 7000, 8000)
    IDX = np.random.default_rng(rng_seed).integers(0, 600, (B, 600))
    pt = {a: SB.stats(v) for a, v in d.items()}
    bs = {a: SB.stats(v, IDX) for a, v in d.items()}
    res = {"arm": {a: SB.summarise(pt[a], bs[a]) for a in d}, "diff": {}, "per_policy": {}}
    for a, b in pairs:
        dd = SB.diff(pt[a], bs[a], pt[b], bs[b])
        if (a, b) == CONF:
            dd["r50_983"] = ci(r50(pt[a], pt[b])[0], r50(bs[a], bs[b]), 0.85, 99.15)
            dd["r50_9875"] = ci(r50(pt[a], pt[b])[0], r50(bs[a], bs[b]), 0.625, 99.375)  # prereg 0.4 "also"
        res["diff"][f"{a}-{b}"] = dd
    for k, p in enumerate(POL):
        one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in d}
        p1 = {a: SB.stats(one[a]) for a in d}
        b1 = {a: SB.stats(one[a], IDX) for a in d}
        res["per_policy"][p] = {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b])["r50"] for a, b in pairs}
    return res, IDX


def sync_extra(IDX, nb=2000):
    link = f"{OUT}/ed/sync_all"
    os.makedirs(link, exist_ok=True)
    for a, (dd, name) in Y_SRC.items():
        for p in POL:
            for s in (6000, 7000, 8000):
                dst = f"{link}/{a}_{p}_s{s}.json"
                if not os.path.exists(dst):
                    os.symlink(f"{dd}/{name}_{p}_s{s}.json", dst)
    E0.ARMS, E0.EVAL_DIR = tuple(Y_SRC), link
    D = E0.load()
    both = D["RL"]["ok"] & D["R"]["ok"]

    def one(idx):
        kl = E0.analysis1(D, idx)
        coefs = {c: kl[c][2] for c in E0.COMP}
        r = {}
        for arm in Y_SRC:
            s = E0.slope_e_on_mhat(D, arm, idx, coefs)
            for c in E0.COMP:
                r[f"s_{arm}_{c}"] = s[c]
        for arm in Y_SRC:
            v, P, _ = E0.stack(D, arm, ["a_par", "m_par", "e_par", "d_par", "d_perp"], idx)
            for k, p in enumerate(POL):
                sel = P[:, k] > 0.5
                am, mm = v["a_par"][sel].mean(), v["m_par"][sel].mean()
                r[f"cancel_{arm}_{p}"] = -am / mm
                r[f"abar_{arm}_{p}"] = am
                if arm != "L0":
                    r[f"|d|_{arm}_{p}"] = float(np.hypot(v["d_par"][sel], v["d_perp"][sel]).mean())
        for c in E0.COMP:   # same-scenario correction at release, RL vs R
            x = D["RL"][f"d_{c}"][:, idx][both[:, idx]]
            y = D["R"][f"d_{c}"][:, idx][both[:, idx]]
            r[f"corr_d_RL_R_{c}"] = float(np.corrcoef(x, y)[0, 1])
        x = np.stack([D["RL"]["d_par"], D["RL"]["d_perp"]], -1)[:, idx][both[:, idx]]
        y = np.stack([D["R"]["d_par"], D["R"]["d_perp"]], -1)[:, idx][both[:, idx]]
        r["cos_d_RL_R"] = float(np.nanmean((x * y).sum(1) / (np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1) + 1e-9)))
        okl = D["RL"]["ok"] & D["L0"]["ok"]
        for c in E0.COMP:
            r[f"da_RL-L0_{c}"] = float((D["RL"][f"a_{c}"] - D["L0"][f"a_{c}"])[:, idx][okl[:, idx]].mean())
        return r
    pt = one(np.arange(600))
    bs = {k: [] for k in pt}
    for b in range(min(nb, len(IDX))):
        for k, v in one(IDX[b]).items():
            bs[k].append(v)
    return {k: ci(pt[k], np.array(v)) for k, v in bs.items()}


# ---------------- output regression on dump release frames ----------------
def release_frames(f):
    d = np.load(f)
    obs, ep_len, att = d["obs"].astype(np.float32), d["ep_len"], d["attached"] > 0.5
    T, N = ep_len.shape
    new = np.ones((T, N), bool)
    new[1:] = ep_len[1:] <= ep_len[:-1]
    o = torch.from_numpy(obs)
    acc = torch.zeros(N, MU.TILT_ACCUM_N)
    cnt = torch.zeros(N, 1)
    v0 = torch.zeros(N, 2)
    X = np.zeros((T, N, obs.shape[-1] + MU.TILT_ACCUM_N + 2), np.float32)
    for t in range(T):
        r = torch.from_numpy(new[t])
        acc[r] = 0.0
        cnt[r] = 0.0
        v0[r] = o[t][r][:, 6:8]
        acc += MU.tilt_channels(o[t])
        cnt += 1.0
        X[t] = torch.cat([o[t], acc / cnt, (o[t][:, 6:8] - v0) / cnt], -1).numpy()
    rel = att.copy()
    rel[-1] = False
    rel[:-1] &= ~new[1:] & ~att[1:]
    vel = d["state"][..., 2:4]
    return X[rel], vel[rel]


def rl_net(ck):
    sd = torch.load(ck, map_location="cpu", weights_only=False)["model_state_dict"]
    lin = sorted({int(k.split(".")[2]) for k in sd if k.startswith("actor.residual.") and k.endswith("weight")})
    layers = []
    for i, li in enumerate(lin):
        w, b = sd[f"actor.residual.{li}.weight"], sd[f"actor.residual.{li}.bias"]
        m = torch.nn.Linear(w.shape[1], w.shape[0])
        m.weight.data, m.bias.data = w, b
        layers += [m] + ([torch.nn.ELU()] if i < len(lin) - 1 else [])
    net = torch.nn.Sequential(*layers).eval()
    return lambda x: torch.clamp(net(x), -1, 1) * 2.0


def sl_net(pt):
    m = torch.jit.load(pt, map_location="cpu").eval()
    return lambda x: torch.clamp(m(x) / 2.0, -1, 1) * 2.0


def output_regression(sel):
    res = {}
    for p in POL:
        X, V = zip(*[release_frames(f) for f in sorted(glob.glob(f"{OUT}/ea/dump/{p}/v3_*.npz"))])
        X, V = torch.from_numpy(np.concatenate(X)), np.concatenate(V)
        psi = np.arctan2(V[:, 1], V[:, 0])
        u = np.stack([np.cos(psi), np.sin(psi)], -1)
        nets = {"RL": rl_net(sel[p]["ckpt"]), "A0": sl_net(f"{OUT}/ea/fit/{p}/A0.pt"),
                "R": sl_net(f"{TMP}/abl9/fit/{p}/mlp_gi.pt"), "A1": sl_net(f"{OUT}/ea/fit/{p}/A1.pt")}
        with torch.no_grad():
            out = {k: f(X).numpy() for k, f in nets.items()}
        tr = {k: {"par": (v * u).sum(1), "perp": u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]} for k, v in out.items()}
        r = {"n": int(len(X))}
        r["posthoc"] = joint_regression(tr)
        for k in ("RL", "A0", "R", "A1"):
            for c in ("par", "perp"):
                r[f"mean_{k}_{c}"] = float(tr[k][c].mean())
                r[f"sd_{k}_{c}"] = float(tr[k][c].std())
        for k in ("A0", "R", "A1"):
            for c in ("par", "perp"):
                x, y = tr[k][c], tr["RL"][c]
                b = np.polyfit(x, y, 1)
                r[f"slope_RL_on_{k}_{c}"] = float(b[0])
                r[f"corr_RL_{k}_{c}"] = float(np.corrcoef(x, y)[0, 1])
                r[f"rmsd_RL_{k}_{c}"] = float(np.sqrt(((y - x) ** 2).mean()))
        res[p] = r
    return res


def joint_regression(tr, nb=2000, seed=20261218):
    """POST HOC (advisor E-D1 P2): per component, RL ~ 1 + A0 + A1 jointly; coefficients, incremental R2, mean
    differences RL - A0 / RL - A1, and the zero-output baseline RMS(RL). Frames = one release frame per dump episode,
    resampled with replacement (B = 2,000)."""
    rng = np.random.default_rng(seed)
    out = {}
    for c in ("par", "perp"):
        y, a0, a1 = tr["RL"][c], tr["A0"][c], tr["A1"][c]
        n = len(y)

        def fit(idx):
            yy, x0, x1 = y[idx], a0[idx], a1[idx]
            def r2(X):
                b, *_ = np.linalg.lstsq(X, yy, rcond=None)
                res = yy - X @ b
                return 1 - res.var() / yy.var(), b
            one = np.ones_like(yy)
            r2j, bj = r2(np.stack([one, x0, x1], 1))
            r20, _ = r2(np.stack([one, x0], 1))
            r21, _ = r2(np.stack([one, x1], 1))
            return dict(b_A0=bj[1], b_A1=bj[2], r2_joint=r2j, r2_A0=r20, r2_A1=r21, dr2_A0_given_A1=r2j - r21,
                        dr2_A1_given_A0=r2j - r20, mean_RL_minus_A0=(yy - x0).mean(), mean_RL_minus_A1=(yy - x1).mean(),
                        rms_RL=np.sqrt((yy ** 2).mean()), rmsd_A0=np.sqrt(((yy - x0) ** 2).mean()),
                        rmsd_A1=np.sqrt(((yy - x1) ** 2).mean()))
        pt = fit(np.arange(n))
        bs = [fit(rng.integers(0, n, n)) for _ in range(nb)]
        out[c] = {k: ci(v, np.array([b[k] for b in bs])) for k, v in pt.items()}
    return out


# ---------------- learning curve and cost ----------------
def val_median(f):
    j = json.load(open(f))
    st = SB.stats({k: np.array([[np.nan if v is None else v for v in j["episodes"][k]]], float) if k != "landed"
                   else np.array([j["episodes"][k]], bool) for k in SB.FIELDS})
    return float(st["cep50"][0]), float(st["dl"][0])


def curve(sel):
    c = {}
    for p in POL:
        c[p] = {"RL": [[k * STEPS_IT, *val_median(f"{OUT}/ed/main/val/RL_{p}_i{k}_s1000.json")] for k in range(100, 501, 100)],
                "R": [R_STEPS[p], *val_median(f"{OUT}/a3/val/R_{p}_s1000.json")],
                "L0_a3": val_median(f"{OUT}/a3/val/L0_{p}_s1000.json"),
                "L0_ec": val_median(f"{OUT}/ec/main/val/L0_{p}_s1000.json"),
                "picked_iter": sel[p]["selected"]}
    return c


def cost(sel):
    t = {}
    for p in POL:
        t[p] = {"R_steps": R_STEPS[p], "RL_steps": sel[p]["selected"] * STEPS_IT, "ratio": sel[p]["selected"] * STEPS_IT / R_STEPS[p]}
    t["std_selection_steps"] = 2 * 100 * STEPS_IT
    t["total_R"] = sum(R_STEPS.values())
    t["total_RL"] = sum(t[p]["RL_steps"] for p in POL)
    t["ratio_total"] = t["total_RL"] / t["total_R"]
    return t


def branch(n, sel):
    if any(sel[p]["fail"] for p in POL):
        return "(iv) 학습 실패"
    lo, hi = n["diff"]["R-RL"]["r50_983"][1:]
    if hi < 0:
        return "(i) 제안이 더 정확"
    if lo > 0:
        return "(iii) 강화학습이 더 정확"
    return "(ii) 구별되지 않음(비열등 한계 안)" if hi < 10 else "(ii′) 구별되지 않음"


def main():
    sel = json.load(open(f"{HERE}/ckpt_selected.json"))
    n, _ = block(N_SRC, PAIRS_N, A3.RNG, "ea")
    res = {"nonsync": n, "branch": branch(n, sel)}
    if all(os.path.exists(f"{OUT}/ed/eval/RL_{p}_s{s}.json") for p in POL for s in (6000, 7000, 8000)):
        y, IDXy = block(Y_SRC, PAIRS_Y, 20261210, "sync")
        res["sync"], res["mech"] = y, sync_extra(IDXy)
    if all(os.path.exists(f"{OUT}/ed/sup/{a}_{p}_s{s}.json") for a in S_SRC for p in POL for s in (3000, 4000, 5000)):
        res["sup"], _ = block(S_SRC, PAIRS_Y, 20261213, "sup")
    res["outreg"] = output_regression(sel)
    res["curve"], res["cost"] = curve(sel), cost(sel)
    json.dump(res["curve"], open(f"{HERE}/curve_ed.json", "w"), indent=1)
    json.dump(res, open(f"{HERE}/ed_stats.json", "w"), indent=1)
    f3 = lambda v: f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"  # noqa: E731
    fs = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_084 (E-D1) 집계", ""]
    for key, nm in (("nonsync", "비동기 E-A 표본 (확인적 R − RL, rng 20261128)"), ("sync", "동기 표본 (탐색적, rng 20261210)"),
                    ("sup", "보조 표본 seed 3000–5000 (탐색적, rng 20261213)")):
        if key not in res:
            continue
        r = res[key]
        L += [f"## {nm}", "", "| 팔 | 중앙값 (m) | 90 백분위 (m) | 배달률 (%) | 배달 시간 (s) |", "|---|---|---|---|---|"]
        for a, v in r["arm"].items():
            L.append(f"| {a} | {f3(v['cep50'])} | {f3(v['cep90'])} | {v['dl'][0]:.1f} | {v['t'][0]:.2f} |")
        L += ["", "| 비교 | 중앙값 변화 % (95%) | 98.3% | 98.75% | 90 백분위 변화 % | 배달률 차 (%p) | 배달 시간 차 (s) | s1 | s2 | s4 |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for k, v in r["diff"].items():
            pp = " | ".join(fs(r["per_policy"][p][k]) for p in POL)
            L.append(f"| {k} | {fs(v['r50'])} | {fs(v['r50_983']) if 'r50_983' in v else '—'} | "
                     f"{fs(v['r50_9875']) if 'r50_9875' in v else '—'} | {fs(v['r90'])} | "
                     f"{fs(v['ddl'])} | {v['dt'][0]:+.2f} | {pp} |")
        L.append("")
    if "mech" in res:
        L += ["## 탐색적 기전 (동기, B = 2,000)", ""] + [f"- {k}: {v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]" for k, v in res["mech"].items()] + [""]
    L += ["## 출력 회귀 (exp_079 덤프 낙하 순간 프레임, 접근 축 = 현재 수평 속도 방향)", "",
          "| 정책 | n | 비교 X | 성분 | RL 평균 | X 평균 | 기울기 RL~X | 상관 | RMSD (m) |", "|---|---|---|---|---|---|---|---|---|"]
    for p in POL:
        r = res["outreg"][p]
        for k in ("A0", "R", "A1"):
            for c in ("par", "perp"):
                L.append(f"| {p} | {r['n']} | {k} | {c} | {r[f'mean_RL_{c}']:+.3f} | {r[f'mean_{k}_{c}']:+.3f} | "
                         f"{r[f'slope_RL_on_{k}_{c}']:+.2f} | {r[f'corr_RL_{k}_{c}']:+.2f} | {r[f'rmsd_RL_{k}_{c}']:.3f} |")
    L += ["", "## 사후 분석: RL 출력의 A0·A1 공동 회귀, 평균 차, 0 출력 기준선 (지도교수 E-D1 P2; 프레임 재표집 B = 2,000)", "",
          "| 정책 | 성분 | b_A0 | b_A1 | R² A0 / A1 / 공동 | ΔR² A0∣A1 | ΔR² A1∣A0 | 평균 RL − A0 (m) | 평균 RL − A1 (m) | RMS RL (0 출력) | RMSD A0 / A1 |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in POL:
        for c in ("par", "perp"):
            q = res["outreg"][p]["posthoc"][c]
            g = lambda k, d=2: f"{q[k][0]:+.{d}f} [{q[k][1]:+.{d}f}, {q[k][2]:+.{d}f}]"  # noqa: E731
            L.append(f"| {p} | {c} | {g('b_A0')} | {g('b_A1')} | {q['r2_A0'][0]:.2f} / {q['r2_A1'][0]:.2f} / {q['r2_joint'][0]:.2f} | "
                     f"{g('dr2_A0_given_A1', 3)} | {g('dr2_A1_given_A0', 3)} | {g('mean_RL_minus_A0', 3)} | {g('mean_RL_minus_A1', 3)} | "
                     f"{q['rms_RL'][0]:.3f} | {q['rmsd_A0'][0]:.3f} / {q['rmsd_A1'][0]:.3f} |")
    L += ["", "## 학습 곡선 (seed 1000 × 200 검증 중앙값 m / 배달률 %)", "",
          "| 정책 | " + " | ".join(f"RL {k}회" for k in range(100, 501, 100)) + " | R (덤프 스텝) | L0 (a3 / ec) | 선택 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for p in POL:
        c = res["curve"][p]
        L.append(f"| {p} | " + " | ".join(f"{m:.3f} / {d:.1f}" for _, m, d in c["RL"])
                 + f" | {c['R'][1]:.3f} / {c['R'][2]:.1f} | {c['L0_a3'][0]:.3f} / {c['L0_ec'][0]:.3f} | {c['picked_iter']} |")
    t = res["cost"]
    L += ["", "## 비용 (정책 스텝)", "", "| 정책 | 제안 R | RL (선택까지) | 배 |", "|---|---|---|---|"]
    L += [f"| {p} | {t[p]['R_steps']:,} | {t[p]['RL_steps']:,} | {t[p]['ratio']:.0f} |" for p in POL]
    L += [f"| 합계 | {t['total_R']:,} | {t['total_RL']:,} | {t['ratio_total']:.0f} |",
          f"\n표준편차 선택 {t['std_selection_steps']:,} 별도.", "", f"**갈래**: {res['branch']}"]
    open(f"{HERE}/agg_ed.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
