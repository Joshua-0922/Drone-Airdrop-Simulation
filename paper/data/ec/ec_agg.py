"""exp_083 (E-C) aggregation. CPU: ~/yoonho_ws/env_isaaclab/bin/python ec_agg.py
Non-synced E-A sample (confirmatory, 0.4): L0 / R from ea/eval, FT / A0FT / A1FT from out/ec/evaln; resample rows = first
draw of rng 20261128 (B = 10,000) as ea_agg.py; R - FT with a 98.3% percentile interval (0.85, 99.15), the rest 95%.
Synced sample (exploratory): L0 / R(HAND) from e0/eval, FT / A0FT / A1FT from out/ec/eval; rng 20261210; label
principle A0FT - A1FT (0.8 (2)(na)); closed-loop k of FT vs L0 (exp_080 analysis 1), slopes s^X, mean cancellation.
Writes agg_ec.md, ec_stats.json."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(f"{HERE}/../../..")
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

_argv = sys.argv
sys.argv = sys.argv[:1]
sys.path.insert(0, f"{REPO}/paper/data/a3")
import a3_agg as A3  # noqa: E402
import e0_agg as E0  # noqa: E402  (a3_agg put e0 on the path)
sys.argv = _argv

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
POL, EVS, B = ("s1", "s2", "s4"), (6000, 7000, 8000), 10_000
N_SRC = {"L0": (f"{OUT}/ea/eval", "L0"), "R": (f"{OUT}/ea/eval", "R"), "FT": (f"{OUT}/ec/evaln", "FT"),
         "A0FT": (f"{OUT}/ec/evaln", "A0FT"), "A1FT": (f"{OUT}/ec/evaln", "A1FT")}
Y_SRC = {"L0": (f"{OUT}/e0/eval", "L0"), "R": (f"{OUT}/e0/eval", "HAND"), "FT": (f"{OUT}/ec/eval", "FT"),
         "A0FT": (f"{OUT}/ec/eval", "A0FT"), "A1FT": (f"{OUT}/ec/eval", "A1FT")}
PAIRS = (("R", "FT"), ("FT", "L0"), ("R", "L0"), ("A0FT", "FT"), ("A1FT", "FT"), ("A0FT", "A1FT"), ("A0FT", "R"),
         ("A0FT", "L0"), ("A1FT", "L0"))
CONF = ("R", "FT")


def r50(a, b):
    return 100 * (a["cep50"] / b["cep50"] - 1)


def ci(pt, bs, lo=2.5, hi=97.5):
    l, h = np.percentile(bs, [lo, hi])
    return [float(pt), float(l), float(h)]


def block(src, rng_seed, aligned):
    d = {}
    for a, (dd, name) in src.items():
        cells = []
        for p in POL:
            if aligned == "key":
                x, ids = A3.load(dd, name, p)
                cells.append((x, ids))
            else:
                cols = {k: [] for k in SB.FIELDS}
                for s in EVS:
                    j = json.load(open(f"{dd}/{name}_{p}_s{s}.json"))
                    assert j["meta"]["seed"] == s and j["meta"].get("scenario_sync"), (a, p, s)
                    r = j["episodes"]
                    o = np.argsort(r["slot"])
                    for k in SB.FIELDS:
                        cols[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
                x = {k: np.concatenate(v) for k, v in cols.items()}
                x["landed"] = x["landed"].astype(bool)
                cells.append((x, None))
        if aligned == "key":
            ref = A3.load(*N_SRC["L0"], "s1")[1]
            assert all(c[1] == ref for c in cells), (a, "scenarios differ from E-A L0")
        d[a] = {k: np.stack([c[0][k] for c in cells]) for k in SB.FIELDS}
    IDX = np.random.default_rng(rng_seed).integers(0, 600, (B, 600))
    pt = {a: SB.stats(v) for a, v in d.items()}
    bs = {a: SB.stats(v, IDX) for a, v in d.items()}
    res = {"arm": {a: SB.summarise(pt[a], bs[a]) for a in d}, "diff": {}, "per_policy": {}}
    for a, b in PAIRS:
        dd = SB.diff(pt[a], bs[a], pt[b], bs[b])
        if (a, b) == CONF:
            dd["r50_983"] = ci(r50(pt[a], pt[b])[0], r50(bs[a], bs[b]), 0.85, 99.15)
            dd["r90_983"] = ci(100 * (pt[a]["cep90"] / pt[b]["cep90"] - 1)[0], 100 * (bs[a]["cep90"] / bs[b]["cep90"] - 1), 0.85, 99.15)
        res["diff"][f"{a}-{b}"] = dd
    for k, p in enumerate(POL):
        one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in d}
        p1 = {a: SB.stats(one[a]) for a in d}
        b1 = {a: SB.stats(one[a], IDX) for a in d}
        res["per_policy"][p] = {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b])["r50"] for a, b in PAIRS}
    return res, IDX


def sync_extra(IDX):
    """k (FT vs L0), slopes, mean cancellation on the synced sample (exp_080 machinery)."""
    link = f"{OUT}/ec/sync_all"
    os.makedirs(link, exist_ok=True)
    for a, (dd, name) in Y_SRC.items():
        for p in POL:
            for s in EVS:
                dst = f"{link}/{a}_{p}_s{s}.json"
                if not os.path.exists(dst):
                    os.symlink(f"{dd}/{name}_{p}_s{s}.json", dst)
    E0.ARMS, E0.EVAL_DIR = tuple(Y_SRC), link
    D = E0.load()

    def one(idx):
        kl = E0.analysis1(D, idx)
        kf = E0.analysis1({"L0": D["FT"]}, idx)
        coefs = {c: kl[c][2] for c in E0.COMP}
        r = {}
        for c in E0.COMP:
            r[f"k_L0_{c}"], r[f"r2_L0_{c}"] = kl[c][0], kl[c][1]
            r[f"k_FT_{c}"], r[f"r2_FT_{c}"] = kf[c][0], kf[c][1]
            r[f"kFT-kL0_{c}"] = kf[c][0] - kl[c][0]
        for arm in Y_SRC:
            s = E0.slope_e_on_mhat(D, arm, idx, coefs)
            for c in E0.COMP:
                r[f"s_{arm}_{c}"] = s[c]
        for arm in ("L0", "FT"):        # mean cancellation, policies pooled with per-policy means averaged
            v, P, _ = E0.stack(D, arm, ["a_par", "m_par", "e_par"], idx)
            for k, p in enumerate(POL):
                sel = P[:, k] > 0.5
                am, mm = v["a_par"][sel].mean(), v["m_par"][sel].mean()
                r[f"abar_{arm}_{p}"], r[f"mbar_{arm}_{p}"], r[f"cancel_{arm}_{p}"] = am, mm, -am / mm
        return r
    pt = one(np.arange(600))
    bs = {k: [] for k in pt}
    for b in range(min(2000, len(IDX))):
        for k, v in one(IDX[b]).items():
            bs[k].append(v)
    return {k: ci(pt[k], np.array(v)) for k, v in bs.items()}


def branches(n, y):
    d = n["diff"]["R-FT"]["r50_983"]
    if json.load(open(f"{HERE}/ckpt_selected.json")).get("any_fail"):
        acc = "실패"
    elif d[1] > 0:
        acc = "미세조정이 더 정확"
    elif d[2] < 0:
        acc = "제안이 더 정확"
    elif d[2] < 10:
        acc = "비열등"
    else:
        acc = "구별되지 않음"
    p = y["diff"]["A0FT-A1FT"]["r50"]
    pr = "원리 성립" if p[2] < 0 else ("반대" if p[1] > 0 else "구별되지 않음")
    c = y["diff"]["A0FT-FT"]["r50"]
    comp = "보완적" if c[2] < 0 else "같은 오차를 보정한다"
    return dict(accuracy=acc, principle=pr, complementary_sync=comp,
                complementary_nonsync="보완적" if n["diff"]["A0FT-FT"]["r50"][2] < 0 else "같은 오차를 보정한다")


def main():
    sel = json.load(open(f"{HERE}/ckpt_selected.json"))
    sel["any_fail"] = any(sel[p]["fail"] for p in POL)
    json.dump(sel, open(f"{HERE}/ckpt_selected.json", "w"), indent=1)
    n, _ = block(N_SRC, A3.RNG, "key")
    y, IDXy = block(Y_SRC, 20261210, "slot")
    ks = sync_extra(IDXy)
    res = {"nonsync": n, "sync": y, "k": ks, "branch": branches(n, y)}
    json.dump(res, open(f"{HERE}/ec_stats.json", "w"), indent=1)
    f3 = lambda v: f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"  # noqa: E731
    fs = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]"  # noqa: E731
    L = ["# exp_083 (E-C) 집계", ""]
    for nm, r, note in (("비동기 E-A 표본 (확인적, rng 20261128)", n, ""), ("동기 표본 (탐색적, rng 20261210)", y, "")):
        L += [f"## {nm}", "", "| 팔 | 중앙값 (m) | 90 백분위 (m) | 배달률 (%) | 배달 시간 (s) |", "|---|---|---|---|---|"]
        for a, v in r["arm"].items():
            L.append(f"| {a} | {f3(v['cep50'])} | {f3(v['cep90'])} | {v['dl'][0]:.1f} | {v['t'][0]:.2f} |")
        L += ["", "| 비교 | 중앙값 변화 % (95%) | 98.3% | 90 백분위 변화 % | 배달률 차 (%p) | 배달 시간 차 (s) | s1 | s2 | s4 |",
              "|---|---|---|---|---|---|---|---|---|"]
        for k, v in r["diff"].items():
            pp = " | ".join(f"{r['per_policy'][p][k][0]:+.1f}" for p in POL)
            L.append(f"| {k} | {fs(v['r50'])} | {fs(v['r50_983']) if 'r50_983' in v else '—'} | {fs(v['r90'])} | "
                     f"{v['ddl'][0]:+.1f} | {v['dt'][0]:+.2f} | {pp} |")
        L.append("")
    L += ["## 탐색적: 상쇄 비율 k, 기울기 s, 평균 상쇄 (동기, B = 2,000)", ""]
    L += [f"- {k}: {v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]" for k, v in ks.items()]
    L += ["", f"**갈래**: {res['branch']}"]
    open(f"{HERE}/agg_ec.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
