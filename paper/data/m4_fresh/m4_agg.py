"""M4 aggregation: main-table learned arms (L0, L0+GRU, L0+RMR) on three seed sets, same bootstrap as _stat10_boot.py.

  ~/yoonho_ws/env_isaaclab/bin/python m4_agg.py   (CPU only)
Sets: new_local = eval seeds {6000,7000,8000} on this PC; old_local = {3000,4000,5000} rerun on this PC;
      old_server = {3000,4000,5000} from paper/data (server L4, = final_tables_v7 Table V).
Metrics / pairing / percentile bootstrap (B=5000, rng 20261128, scenario-cluster, L0 seeds fixed) are imported
from isaac_lab/_stat10_boot.py. Extra: per-L0-seed and per-eval-seed rows, two-level bootstrap (L0 seed -> scenario),
new-vs-old difference of the relative reduction (independent resamples).
Writes m4_stats.json next to this file and prints markdown.
"""
import json, os, sys
import numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))  # r1.1: 저장소 상대 경로
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # stats(), diff(), summarise(), FIELDS, B, RNG_SEED

HERE = os.path.dirname(os.path.abspath(__file__))
L0S = ("s1", "s2", "s4")
ARMS = ("L0", "GRU", "RMR")
PD = f"{REPO}/paper/data"
SETS = {
    "new_local": ((6000, 7000, 8000), {a: f"{HERE}/eval/{p}_%s_dr1.0_s%d.json" for a, p in (("L0", "L0"), ("GRU", "GRU"), ("RMR", "HAND"))}),
    "old_local": ((3000, 4000, 5000), {a: f"{HERE}/eval/{p}_%s_dr1.0_s%d.json" for a, p in (("L0", "L0"), ("GRU", "GRU"), ("RMR", "HAND"))}),
    "old_server": ((3000, 4000, 5000), {"L0": f"{PD}/grus8/pool/L0_%s_dr1.0_s%d.json", "GRU": f"{PD}/gru10/eval/GRU_%s_dr1.0_s%d.json",
                                        "RMR": f"{PD}/hand9/eval/HAND_%s_dr1.0_s%d.json"}),
}


def load(pat, l0, evs):
    cols, ids = {k: [] for k in SB.FIELDS}, []
    for s in evs:
        r = json.load(open(pat % (l0, s)))["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200 and len(set(key)) == 200, (pat, l0, s)
        o = sorted(range(200), key=key.__getitem__)
        ids += [(s,) + key[i] for i in o]
        for k in SB.FIELDS:
            cols[k].append(np.asarray(r[k], float)[o])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d, ids


def main():
    rng = np.random.default_rng(SB.RNG_SEED)
    IDX = rng.integers(0, 600, (SB.B, 600))
    res, raw = {"meta": dict(B=SB.B, rng_seed=SB.RNG_SEED, method="_stat10_boot.py: percentile 95%, 600 scenarios, cluster over L0 seeds, paired")}, {}
    for name, (evs, pats) in SETS.items():
        arms = [a for a in ARMS if all(os.path.exists(pats[a] % (l, s)) for l in L0S for s in evs)]
        if "L0" not in arms or "RMR" not in arms:
            print(f"skip {name}: arms present {arms}"); continue
        cells = {a: [load(pats[a], l, evs) for l in L0S] for a in arms}
        ref = cells["L0"][0][1]
        assert all(c[1] == ref for a in arms for c in cells[a]), f"{name}: learned arms not aligned"
        d = {a: {k: np.stack([c[0][k] for c in cells[a]]) for k in SB.FIELDS} for a in arms}
        raw[name] = (d, ref)
        pt = {a: SB.stats(d[a]) for a in arms}; bs = {a: SB.stats(d[a], IDX) for a in arms}
        pairs = [p for p in (("RMR", "L0"), ("GRU", "L0"), ("RMR", "GRU")) if p[0] in arms and p[1] in arms]
        out = {"eval_seeds": evs, "arms": arms, "arm": {a: SB.summarise(pt[a], bs[a]) for a in arms},
               "diff": {f"{a}-{b}": SB.diff(pt[a], bs[a], pt[b], bs[b]) for a, b in pairs}, "per_l0": {}, "per_eval": {}}
        for k, l in enumerate(L0S):  # per L0 training seed, 600 scenarios, paired
            one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in arms}
            p1 = {a: SB.stats(one[a]) for a in arms}; b1 = {a: SB.stats(one[a], IDX) for a in arms}
            out["per_l0"][l] = {a: SB.summarise(p1[a], b1[a]) for a in arms} | {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b]) for a, b in pairs}
        for j, s in enumerate(evs):  # per eval seed, 200 scenarios x 3 L0 seeds, paired
            sl = slice(200 * j, 200 * j + 200)
            one = {a: {f: v[:, sl] for f, v in d[a].items()} for a in arms}
            ix = rng.integers(0, 200, (SB.B, 200))
            p1 = {a: SB.stats(one[a]) for a in arms}; b1 = {a: SB.stats(one[a], ix) for a in arms}
            out["per_eval"][str(s)] = {a: SB.summarise(p1[a], b1[a]) for a in arms} | {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b]) for a, b in pairs}
        # two-level bootstrap: resample L0 seeds (3 of 3 with replacement), then scenarios
        r2 = np.random.default_rng(SB.RNG_SEED + 1); tl = {"r50": [], "r90": []}
        for _ in range(2000):
            ks = r2.integers(0, 3, 3); ix = r2.integers(0, 600, (1, 600))
            sa = {a: SB.stats({f: v[ks] for f, v in d[a].items()}, ix) for a in ("RMR", "L0")}
            tl["r50"].append(100 * (sa["RMR"]["cep50"][0] / sa["L0"]["cep50"][0] - 1)); tl["r90"].append(100 * (sa["RMR"]["cep90"][0] / sa["L0"]["cep90"][0] - 1))
        out["two_level_RMR-L0"] = {m: SB.ci(out["diff"]["RMR-L0"][m][0], np.array(v)) for m, v in tl.items()} | {"B": 2000}
        res[name] = out
    # episode-level local vs server on the old seeds (same scenarios expected)
    if "old_local" in raw and "old_server" in raw:
        (dl_, il), (ds, is_) = raw["old_local"], raw["old_server"]
        res["local_vs_server"] = {"same_scenarios": il == is_}
        if il == is_:
            for a in set(dl_) & set(ds):
                both = dl_[a]["landed"] & ds[a]["landed"]
                de = np.abs(dl_[a]["release_impact_err"] - ds[a]["release_impact_err"])[both]
                res["local_vs_server"][a] = dict(landed_agree=float((dl_[a]["landed"] == ds[a]["landed"]).mean()),
                    abs_err_diff_median=float(np.median(de)), p90=float(np.percentile(de, 90)), max=float(de.max()))
    # new vs old: difference of relative reductions (independent resamples, different scenarios)
    ix2 = np.random.default_rng(SB.RNG_SEED + 2).integers(0, 600, (SB.B, 600))
    def rel(name, idx):
        d = raw[name][0]; a, b = SB.stats(d["RMR"], idx), SB.stats(d["L0"], idx)
        return {m: 100 * (a[k] / b[k] - 1) for m, k in (("r50", "cep50"), ("r90", "cep90"))}
    res["new_minus_old"] = {}
    for old in ("old_local", "old_server"):
        if "new_local" in raw and old in raw:
            pn, po, bn, bo = rel("new_local", None), rel(old, None), rel("new_local", IDX), rel(old, ix2)
            res["new_minus_old"][old] = {m: SB.ci(pn[m][0] - po[m][0], bn[m] - bo[m]) for m in ("r50", "r90")}
    json.dump(res, open(f"{HERE}/m4_stats.json", "w"), indent=1)
    md(res)


def f(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def md(res):
    sets = [s for s in SETS if s in res]
    print("\n### 팔별 (L0 seed 1·2·4 합산 1800 에피소드)\n")
    print("| 세트 | 팔 | 배달률 % | 배달 시간 s | CEP50 m | CEP90 m | succ@0.5 % |\n|---|---|---|---|---|---|---|")
    for s in sets:
        for a in res[s]["arms"]:
            r = res[s]["arm"][a]
            print(f"| {s} | {a} | {f(r['dl'],1)} | {f(r['t'],2)} | {f(r['cep50'])} | {f(r['cep90'])} | {f(r['s05'],1)} |")
    print("\n### 차이 (쌍)\n")
    print("| 세트 | 비교 | ΔCEP50 % | ΔCEP90 % | Δsucc@0.5 pp | Δ배달률 pp | Δ배달 시간 s |\n|---|---|---|---|---|---|---|")
    for s in sets:
        for k, v in res[s]["diff"].items():
            st = lambda m: "*" if v["sig"][m] else ""
            print(f"| {s} | {k} | {f(v['r50'],1,1)}{st('r50')} | {f(v['r90'],1,1)}{st('r90')} | {f(v['ds05'],1,1)}{st('ds05')} | {f(v['ddl'],1,1)}{st('ddl')} | {f(v['dt'],2,1)}{st('dt')} |")
    print("\n### 2단계 부트스트랩 (L0 seed 재표집 → 시나리오 재표집), RMR − L0\n")
    print("| 세트 | ΔCEP50 % | ΔCEP90 % |\n|---|---|---|")
    for s in sets:
        v = res[s]["two_level_RMR-L0"]; print(f"| {s} | {f(v['r50'],1,1)} | {f(v['r90'],1,1)} |")
    print("\n### L0 seed별 RMR − L0 (600 시나리오, 쌍)\n")
    print("| 세트 | L0 seed | L0 CEP50 | RMR CEP50 | ΔCEP50 % | ΔCEP90 % | Δ배달률 pp | Δ배달 시간 s |\n|---|---|---|---|---|---|---|---|")
    for s in sets:
        for l, v in res[s]["per_l0"].items():
            d = v["RMR-L0"]
            print(f"| {s} | {l} | {v['L0']['cep50'][0]:.3f} | {v['RMR']['cep50'][0]:.3f} | {f(d['r50'],1,1)} | {f(d['r90'],1,1)} | {f(d['ddl'],1,1)} | {f(d['dt'],2,1)} |")
    print("\n### 평가 seed별 RMR − L0 (200 시나리오 × L0 3개, 쌍)\n")
    print("| 세트 | 평가 seed | L0 CEP50 | RMR CEP50 | ΔCEP50 % | ΔCEP90 % |\n|---|---|---|---|---|---|")
    for s in sets:
        for e, v in res[s]["per_eval"].items():
            d = v["RMR-L0"]
            print(f"| {s} | {e} | {v['L0']['cep50'][0]:.3f} | {v['RMR']['cep50'][0]:.3f} | {f(d['r50'],1,1)} | {f(d['r90'],1,1)} |")
    print("\n### 새 seed − 구 seed (RMR−L0 상대 감소의 차이, 독립 재표집)\n")
    for o, v in res.get("new_minus_old", {}).items():
        print(f"- new_local − {o}: ΔCEP50 {f(v['r50'],1,1)} pp, ΔCEP90 {f(v['r90'],1,1)} pp")
    if "local_vs_server" in res:
        print("\n### 로컬 대 서버 (구 seed, 에피소드 단위)\n"); print(json.dumps(res["local_vs_server"], indent=1))


if __name__ == "__main__":
    main()
