"""exp_066 aggregation (CPU): Table III rows, rule baselines, hover-rule fix, constant-bias row on the fresh eval
seeds {6000,7000,8000}. Same metrics / pairing / bootstrap as out/m4/m4_agg.py (imports isaac_lab/_stat10_boot.py:
percentile 95%, B=5000, rng 20261128, resampling unit = scenario (600), cluster over the three L0 seeds, L0 seeds fixed).

  ~/yoonho_ws/env_isaaclab/bin/python r1_agg.py > agg.md        (writes r1_stats.json)

Pairing: rows re-ordered by the scenario id (round(payload_bc_scale,7), round(release_delay,7)) and the id sets
asserted equal. All learned arms at s=1 share one resample index (paired). Rule baselines share their own index
(paired among themselves). Learned-vs-baseline: the number of shared scenario ids is reported; if it is 0 the two
are resampled independently (unpaired). At s=0 the id is constant (nothing randomised), so every arm is resampled
independently (unpaired), as in _stat10_boot.py.
"""
import json, os, sys
import numpy as np
REPO = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation"
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
E, M4 = f"{HERE}/eval", f"{HERE}/../m4/eval"
NEW = (6000, 7000, 8000)
L0S = ("s1", "s2", "s4")
FIELDS = SB.FIELDS + ("cause",)

# learned arms at s = 1: name -> filename pattern (% (l0, seed))
LEARN1 = {
    "L0": f"{M4}/L0_%s_dr1.0_s%d.json", "RMR": f"{M4}/HAND_%s_dr1.0_s%d.json", "GRU": f"{M4}/GRU_%s_dr1.0_s%d.json",
    "CONST": f"{E}/CONST_%s_dr1.0_s%d.json", "DRIFT_g1": f"{E}/DRIFT_g1_%s_dr1.0_s%d.json",
    "DRIFT_g0.5": f"{E}/DRIFT_g0.5_%s_dr1.0_s%d.json", "TRUEW": f"{E}/TRUEW_%s_dr1.0_s%d.json",
    "GATE": f"{E}/GATE_%s_dr1.0_s%d.json", "OBSPATH": f"{E}/OBSPATH_%s_dr1.0_s%d.json",
    "OBS": f"{E}/OBS_%s_dr1.0_s%d.json", "N300": f"{E}/N300_%s_dr1.0_s%d.json", "N1000": f"{E}/N1000_%s_dr1.0_s%d.json",
}
LEARN0 = {"L0": f"{E}/L0_%s_dr0_s%d.json", "RMR": f"{E}/HAND_%s_dr0_s%d.json", "CONST": f"{E}/CONST_%s_dr0_s%d.json"}
BASE = ("T0", "T2v1.0", "T2v1.5", "T2v2.5", "HW")   # + T0fix*/HWfix* found on disk
LABEL = {"L0": "기반 정책 단독", "RMR": "L0 + RMR (정책 착지 오차, 둘 다, 누적 평균 + MLP, 약 1950)",
         "CONST": "상수 편향 보정", "DRIFT_g1": "바람 표류 × 1", "DRIFT_g0.5": "바람 표류 × 0.5",
         "TRUEW": "(참조) 참 바람 표류 × 이득", "GATE": "주입: 낙하 판정만", "OBSPATH": "주입: 관측만",
         "OBS": "추정기: 순간 관측 MLP", "GRU": "추정기: GRU", "N300": "학습 기록 300", "N1000": "학습 기록 1000"}


def load(pat, l0, evs, align=True):
    cols, ids = {k: [] for k in FIELDS}, []
    for s in evs:
        f = pat % ((l0, s) if l0 else s)
        r = json.load(open(f))
        assert r["meta"]["seed"] == s, f
        r = r["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200, f
        if align:
            assert len(set(key)) == 200, f"scenario id not unique: {f}"
        o = sorted(range(200), key=key.__getitem__) if align else list(range(200))
        ids += [(s,) + key[i] for i in o]
        for k in FIELDS:
            cols[k].append(np.asarray(r[k], float)[o])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d, ids


def stackK(cells):
    return {k: np.stack([c[0][k] for c in cells]) for k in FIELDS}


def extra(d):
    """point-only extras: median release speed and carry-free numbers over delivered episodes, timeouts."""
    land = d["landed"]
    return dict(v_med=float(np.median(d["release_speed_xy"][land])), alt_med=float(np.median(d["release_alt"][land])),
                t_med=float(np.median(d["deliver_time_s"][land])),
                n_timeout=int((d["cause"] == 8).sum()), n_undelivered=int((~land).sum()), n=int(land.size))


def per_seed(d, arms, ref, IDX, pairs):
    out = {}
    for k, l in enumerate(L0S):
        one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in arms}
        p1 = {a: SB.stats(one[a]) for a in arms}; b1 = {a: SB.stats(one[a], IDX) for a in arms}
        out[l] = {a: SB.summarise(p1[a], b1[a]) for a in arms} | {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b]) for a, b in pairs}
    return out


def main():
    rng = np.random.default_rng(SB.RNG_SEED)
    IDX = rng.integers(0, 600, (SB.B, 600))           # learned, s = 1 (paired)
    IDXB = rng.integers(0, 600, (SB.B, 600))          # rule baselines (paired among themselves)
    res = {"meta": dict(B=SB.B, rng_seed=SB.RNG_SEED, eval_seeds=NEW, method=__doc__.strip().splitlines()[0])}

    # ---------------- learned arms, s = 1 ----------------
    arms = [a for a in LEARN1 if all(os.path.exists(LEARN1[a] % (l, s)) for l in L0S for s in NEW)]
    cells = {a: [load(LEARN1[a], l, NEW) for l in L0S] for a in arms}
    ref = cells["L0"][0][1]
    assert all(c[1] == ref for a in arms for c in cells[a]), "learned arms not aligned"
    d = {a: stackK(cells[a]) for a in arms}
    pt = {a: SB.stats(d[a]) for a in arms}; bs = {a: SB.stats(d[a], IDX) for a in arms}
    pairs = [(a, b) for a in arms for b in ("L0", "RMR") if a != b]
    xp = [p for p in (("DRIFT_g0.5", "DRIFT_g1"), ("N1000", "N300"), ("OBSPATH", "GRU"), ("RMR", "TRUEW"),
                      ("RMR", "CONST"), ("CONST", "L0")) if p[0] in arms and p[1] in arms]
    r1 = {"arms": arms, "shared_scenarios_learned": len(ref),
          "arm": {a: SB.summarise(pt[a], bs[a]) | extra({k: v.ravel() for k, v in d[a].items()}) for a in arms},
          "diff": {f"{a}-{b}": SB.diff(pt[a], bs[a], pt[b], bs[b]) for a, b in pairs + xp},
          "per_l0": per_seed(d, arms, ref, IDX, pairs)}
    # share of the full RMR gain (CEP50 reduction in m), as 23_ablation_intervals.md section 4.2
    if all(a in arms for a in ("GATE", "OBSPATH")):
        g = lambda a, p: p["L0"]["cep50"] - p[a]["cep50"]
        sh = {}
        for a in ("OBSPATH", "GATE", "DRIFT_g0.5", "OBS", "CONST", "TRUEW"):
            if a in arms:
                sh[f"{a}/RMR gain %"] = SB.ci(100 * (g(a, pt) / g("RMR", pt))[0], 100 * g(a, bs) / g("RMR", bs))
        sh["interaction m (RMR - OBSPATH - GATE gains)"] = SB.ci(
            (g("RMR", pt) - g("OBSPATH", pt) - g("GATE", pt))[0], g("RMR", bs) - g("OBSPATH", bs) - g("GATE", bs))
        r1["gain_share"] = sh
    # two-level bootstrap (L0 seed -> scenario) for every arm vs L0 and vs RMR
    r2 = np.random.default_rng(SB.RNG_SEED + 1); tl = {f"{a}-{b}": [] for a, b in pairs}
    for _ in range(2000):
        ks = r2.integers(0, 3, 3); ix = r2.integers(0, 600, (1, 600))
        sa = {a: SB.stats({f: v[ks] for f, v in d[a].items()}, ix) for a in arms}
        for a, b in pairs:
            tl[f"{a}-{b}"].append(100 * (sa[a]["cep50"][0] / sa[b]["cep50"][0] - 1))
    r1["two_level_r50"] = {k: SB.ci(r1["diff"][k]["r50"][0], np.array(v)) for k, v in tl.items()}
    res["s1"] = r1

    # ---------------- learned arms, s = 0 (unpaired) ----------------
    a0 = [a for a in LEARN0 if all(os.path.exists(LEARN0[a] % (l, s)) for l in L0S for s in NEW)]
    if a0:
        d0 = {a: stackK([load(LEARN0[a], l, NEW, align=False) for l in L0S]) for a in a0}
        rr = {a: np.random.default_rng(SB.RNG_SEED + 10 + i).integers(0, 600, (SB.B, 600)) for i, a in enumerate(a0)}
        p0 = {a: SB.stats(d0[a]) for a in a0}; b0 = {a: SB.stats(d0[a], rr[a]) for a in a0}
        pr0 = [(a, b) for a in a0 for b in ("L0", "RMR") if a != b and b in a0]
        res["s0"] = {"arms": a0, "paired": False, "note": "scenario id constant at s=0 -> independent resamples",
                     "arm": {a: SB.summarise(p0[a], b0[a]) | extra({k: v.ravel() for k, v in d0[a].items()}) for a in a0},
                     "diff": {f"{a}-{b}": SB.diff(p0[a], b0[a], p0[b], b0[b]) for a, b in pr0}, "per_l0": {}}
        for k, l in enumerate(L0S):
            one = {a: {f: v[k:k + 1] for f, v in d0[a].items()} for a in a0}
            q = {a: SB.stats(one[a]) for a in a0}; qb = {a: SB.stats(one[a], rr[a]) for a in a0}
            res["s0"]["per_l0"][l] = {a: SB.summarise(q[a], qb[a]) for a in a0} | {f"{a}-{b}": SB.diff(q[a], qb[a], q[b], qb[b]) for a, b in pr0}

    # ---------------- rule baselines, s = 1 ----------------
    names = list(BASE) + sorted({f.rsplit("_dr1.0", 1)[0] for f in os.listdir(E) if f.startswith(("T0fix", "HWfix")) and f.endswith(".json")})
    bn = [b for b in names if all(os.path.exists(f"{E}/{b}_dr1.0_s{s}.json") for s in NEW)]
    if bn:
        bc = {b: load(f"{E}/{b}_dr1.0_s%d.json", None, NEW) for b in bn}
        bref = bc[bn[0]][1]
        aligned = all(bc[b][1] == bref for b in bn)
        db = {b: {k: v[None] for k, v in bc[b][0].items()} for b in bn}
        shared = len(set(bref) & set(ref))
        pb = {b: SB.stats(db[b]) for b in bn}; bb = {b: SB.stats(db[b], IDXB) for b in bn}
        out = {"arms": bn, "aligned_among_baselines": aligned, "shared_scenarios_with_learned": shared,
               "arm": {b: SB.summarise(pb[b], bb[b]) | extra(bc[b][0]) for b in bn}, "diff": {}}
        # vs learned: paired only if the scenario sets coincide (then the same IDX must index both)
        assert shared in (0, 600), f"partial overlap {shared}: handle explicitly"
        bbL = {b: SB.stats(db[b], IDX) for b in bn} if shared == 600 else bb
        for b in bn:
            for a in ("L0", "RMR"):
                out["diff"][f"{b}-{a}"] = SB.diff(pb[b], bbL[b], pt[a], bs[a]) | {"paired": shared == 600}
        for x, y in (("T0fix", "T0"), ("HWfix", "HW"), ("T2v1.0", "T0"), ("T2v1.5", "T0")):
            for b in bn:
                if b.startswith(x) and y in bn and b != y:
                    out["diff"][f"{b}-{y}"] = SB.diff(pb[b], bb[b], pb[y], bb[y]) | {"paired": aligned}
        res["base"] = out

    # ---------------- hover-rule validation grid, seed 1000 ----------------
    val = sorted(f[:-5] for f in os.listdir(E) if f.startswith("VAL_") and f.endswith(".json") and not f.endswith(".windest.json"))
    if val:
        vt = {}
        for v in val:
            dd, _ = load(f"{E}/{v}.json".replace("_s1000.json", "_s%d.json"), None, (1000,), align=False)
            st = SB.stats({k: x[None] for k, x in dd.items()})
            vt[v] = {m: float(st[m][0]) for m in ("dl", "t", "cep50", "cep90", "s05")} | extra(dd)
        res["hover_val"] = vt
    json.dump(res, open(f"{HERE}/r1_stats.json", "w"), indent=1)
    md(res)


def f(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def st(v, m):
    return "\\*" if v["sig"][m] else ""


def md(res):
    r = res["s1"]
    print("## 표 III 행, s = 1, 새 seed {6000, 7000, 8000}, L0 seed 1·2·4 합산 1800 에피소드 (쌍)\n")
    print(f"공유 시나리오: 학습 팔 사이 {r['shared_scenarios_learned']} / 600\n")
    print("| 행 | 배달률 % | CEP50 m | CEP90 m | succ@0.5 % | ΔCEP50 % 대 L0 | ΔCEP90 % 대 L0 | ΔCEP50 % 대 RMR | ΔCEP50 m 대 RMR | Δ배달률 pp 대 L0 | 2단계 ΔCEP50 % 대 L0 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for a in r["arms"]:
        x = r["arm"][a]; dl = r["diff"].get(f"{a}-L0"); dr = r["diff"].get(f"{a}-RMR"); tl = r["two_level_r50"].get(f"{a}-L0")
        c = lambda dd, m, p=1: (f(dd[m], p, 1) + st(dd, m)) if dd else "—"
        print(f"| {LABEL.get(a, a)} (`{a}`) | {x['dl'][0]:.1f} | {f(x['cep50'])} | {f(x['cep90'])} | {x['s05'][0]:.1f} | "
              f"{c(dl, 'r50')} | {c(dl, 'r90')} | {c(dr, 'r50')} | {c(dr, 'd50', 3)} | {c(dl, 'ddl')} | {f(tl, 1, 1) if tl else '—'} |")
    print("\n### 추가 비교\n")
    for k in ("DRIFT_g0.5-DRIFT_g1", "N1000-N300", "OBSPATH-GRU", "RMR-TRUEW", "RMR-CONST", "CONST-L0"):
        if k in r["diff"]:
            v = r["diff"][k]; print(f"- {k}: ΔCEP50 {f(v['r50'], 1, 1)}{st(v, 'r50')} %, {f(v['d50'], 3, 1)} m; ΔCEP90 {f(v['r90'], 1, 1)}{st(v, 'r90')} %")
    for k, v in r.get("gain_share", {}).items():
        print(f"- {k}: {f(v, 1 if '%' in k else 3, 1)}")
    print("\n### L0 seed별 ΔCEP50 % (600 시나리오, 쌍)\n")
    print("| 행 | s1 CEP50 | 대 L0 | 대 RMR | s2 CEP50 | 대 L0 | 대 RMR | s4 CEP50 | 대 L0 | 대 RMR |\n|---|---|---|---|---|---|---|---|---|---|")
    for a in r["arms"]:
        cells = []
        for l in L0S:
            p = r["per_l0"][l]; cells.append(f"{p[a]['cep50'][0]:.3f}")
            for b in ("L0", "RMR"):
                k = f"{a}-{b}"; cells.append(f(p[k]["r50"], 1, 1) + st(p[k], "r50") if k in p else "—")
        print(f"| `{a}` | " + " | ".join(cells) + " |")
    if "s0" in res:
        r = res["s0"]
        print("\n## s = 0 (비쌍: 시나리오 식별값이 상수)\n")
        print("| 팔 | 배달률 % | CEP50 m | CEP90 m | ΔCEP50 % 대 L0 | ΔCEP50 % 대 RMR |\n|---|---|---|---|---|---|")
        for a in r["arms"]:
            x = r["arm"][a]; dl = r["diff"].get(f"{a}-L0"); dr = r["diff"].get(f"{a}-RMR")
            print(f"| `{a}` | {x['dl'][0]:.1f} | {f(x['cep50'])} | {f(x['cep90'])} | {f(dl['r50'], 1, 1) + st(dl, 'r50') if dl else '—'} | {f(dr['r50'], 1, 1) + st(dr, 'r50') if dr else '—'} |")
        print("\nL0 seed별 CEP50 (L0 / RMR / CONST): " + "; ".join(
            f"{l}: " + " / ".join(f"{r['per_l0'][l][a]['cep50'][0]:.3f}" for a in r["arms"]) +
            (f", CONST−L0 {f(r['per_l0'][l]['CONST-L0']['r50'], 1, 1)}{st(r['per_l0'][l]['CONST-L0'], 'r50')}" if "CONST-L0" in r['per_l0'][l] else "")
            for l in L0S))
    if "base" in res:
        r = res["base"]
        print(f"\n## 규칙 기준선, s = 1, 새 seed (기준선끼리 시나리오 일치: {r['aligned_among_baselines']}, "
              f"학습 팔과 공유 시나리오: {r['shared_scenarios_with_learned']} / 600)\n")
        print("| 팔 | 배달률 % | 배달 시간 s (평균) | CEP50 m | CEP90 m | succ@0.5 % | 낙하 수평 속도 중앙값 m/s | 시간 초과 | ΔCEP50 % 대 L0 | ΔCEP50 % 대 RMR |\n|---|---|---|---|---|---|---|---|---|---|")
        for b in r["arms"]:
            x = r["arm"][b]; dl = r["diff"][f"{b}-L0"]; dr = r["diff"][f"{b}-RMR"]
            print(f"| `{b}` | {x['dl'][0]:.1f} | {x['t'][0]:.2f} | {f(x['cep50'])} | {f(x['cep90'])} | {x['s05'][0]:.1f} | {x['v_med']:.2f} | {x['n_timeout']} | "
                  f"{f(dl['r50'], 1, 1)}{st(dl, 'r50')} | {f(dr['r50'], 1, 1)}{st(dr, 'r50')} |")
        for k, v in r["diff"].items():
            if not k.endswith(("-L0", "-RMR")):
                print(f"- {k} (쌍 {v['paired']}): ΔCEP50 {f(v['r50'], 1, 1)}{st(v, 'r50')} %, Δ배달률 {f(v['ddl'], 1, 1)} pp, Δ배달 시간 {f(v['dt'], 2, 1)} s")
    if "hover_val" in res:
        print("\n## 정지 낙하 판정 문턱, 검증 seed 1000 (200 에피소드)\n")
        print("| 설정 | 배달률 % | CEP50 m | CEP90 m | 낙하 수평 속도 중앙값 m/s | 배달 시간 s (평균) | 시간 초과 |\n|---|---|---|---|---|---|---|")
        for k, x in res["hover_val"].items():
            print(f"| `{k}` | {x['dl']:.1f} | {x['cep50']:.3f} | {x['cep90']:.3f} | {x['v_med']:.2f} | {x['t']:.2f} | {x['n_timeout']} |")


if __name__ == "__main__":
    main()
