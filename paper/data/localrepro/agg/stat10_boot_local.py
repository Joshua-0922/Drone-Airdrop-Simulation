"""[exp_075 사본] isaac_lab/_stat10_boot.py 그대로이고, 서버 값 대조 assert(want)만 기록으로 바꿨다(로컬 재실행 값은
서버 값과 소수 셋째 자리가 다를 수 있음). 사용: PAPER_DATA=<로컬 재실행 sel 폴더> python stat10_boot_local.py

Bootstrap CIs + final tables v7 (new plant, main method = L0 + RMR). Re-analysis only, no simulation.

  docker exec isaac-verify /workspace/isaaclab/_isaac_sim/python.sh /tmp/rebuild/_stat10_boot.py
Writes /tmp/stat10/stats.json (every number) and /tmp/stat10/tables_v7_body.md (markdown tables).

Metric definitions are those of _agg_table1.py: error / time / release statistics over DELIVERED
episodes, success and delivery rates over all episodes.

Pairing. eval_harness writes episodes in completion order, so rows of two JSONs are NOT aligned.
Each env slot draws its own (payload_bc_scale, release_delay) before any action, so that pair is a
scenario id: rows are re-ordered by it and the id sets are asserted identical across arms. Learned
arms (L0 / GRU / RMR, all three L0 seeds) share the 600 scenarios; the scripted baselines share a
different 600 among themselves. At DR 0 the id is constant (nothing is randomised), so alignment
cannot be recovered and every arm is resampled independently there.

Bootstrap. Percentile, B resamples of the 600 scenarios (cluster: one scenario carries all three L0
seeds and all learned arms), so differences between learned arms are paired; learned-vs-baseline
uses independent resamples (unpaired). L0 training seeds are treated as fixed.
"""
import json, os
import numpy as np

B, RNG_SEED = 5000, 20261128
EVAL, L0S = tuple(int(x) for x in os.environ.get("EVAL_SEEDS", "3000,4000,5000").split(",")), ("s1", "s2", "s4")  # exp_075: 환경변수
ROOT = os.environ.get("PAPER_DATA", "/tmp")  # container default; outside it: PAPER_DATA=paper/data (same layout, in git)
D_G, D_B, D_W, D_H, D_X = (f"{ROOT}/{d}/" for d in ("grus8/pool", "base9/eval", "wind9/eval", "hand9/eval", "a9x/eval"))
OUT = os.environ.get("STAT_OUT", f"{ROOT}/stat10")  # exp_075: 출력 폴더 환경변수
DR = ["dr0", "dr0.5", "dr1.0", "dr1.5", "dr2.0", "dr2.5"]
WIND = ["steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
RNG_COND = "R26-30_dr1.0"
LEARNED, BASE = ("L0", "GRU", "RMR"), ("T0", "T2v1.0", "T2v1.5")
FIELDS = ("landed", "release_impact_err", "deliver_time_s", "release_speed_xy", "release_alt", "wind_speed")
METRICS = ("dl", "t", "cep50", "cep90", "s05", "s10", "v", "alt")
BINS = (("<2", 0, 2), ("2-4", 2, 4), (">=4", 4, 99))


def pattern(arm, cond, l0=None):
    if arm in LEARNED:
        if arm == "RMR":
            return f"{D_H}HAND_{l0}_{cond}_s%d.json"
        if arm == "GRU":   # no-EMA rerun (exp_059)
            return f"{ROOT}/gru10/eval/GRU_{l0}_{cond}_s%d.json"
        d = D_W if cond in WIND else D_B if cond in ("dr2.0", "dr2.5") else D_G
        return f"{d}L0_{l0}_{cond}_s%d.json"
    return f"{D_B}{arm}_{cond}_s%d.json"


def load(pat, align=True):
    """Pool the three eval seeds of one arm -> ({field: (600,)}, [scenario ids]). align: sort by scenario id."""
    cols, ids = {k: [] for k in FIELDS}, []
    for s in EVAL:
        r = json.load(open(pat % s))["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200, (pat, s, len(key))
        o = sorted(range(200), key=key.__getitem__) if align else range(200)
        if align:
            assert len(set(key)) == 200, f"scenario id not unique: {pat % s}"
        ids += [(s,) + key[i] for i in o]
        for k in FIELDS:
            cols[k].append(np.asarray(r[k], float)[list(o)])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d, ids


def stack(cells):
    """[(dict, ids)] of one arm over L0 seeds -> {field: (K, 600)}."""
    return {k: np.stack([c[0][k] for c in cells]) for k in FIELDS}


def stats(d, idx=None, valid=None):
    """Metrics of one arm. d: {field: (K, 600)}; idx: (B, 600) scenario resamples or None for the point estimate."""
    take = (lambda a: a.reshape(1, -1)) if idx is None else (lambda a: a[:, idx].transpose(1, 0, 2).reshape(len(idx), -1))
    val = np.ones_like(d["landed"]) if valid is None else np.broadcast_to(valid, d["landed"].shape)
    val = take(val)
    land = take(d["landed"]) & val
    n = val.sum(1)
    cond = lambda k: np.where(land, take(d[k]), np.nan)
    e = np.sort(cond("release_impact_err"), axis=1)  # NaN (undelivered / out of bin) sorts last
    m, rows = land.sum(1), np.arange(len(land))

    def q(f):  # np.percentile(..., linear) over the delivered episodes of each row
        pos = f * (m - 1)
        lo = np.floor(pos).astype(int)
        return e[rows, lo] + (e[rows, np.minimum(lo + 1, m - 1)] - e[rows, lo]) * (pos - lo)

    with np.errstate(invalid="ignore"):
        return dict(dl=100 * land.sum(1) / n, t=np.nanmean(cond("deliver_time_s"), 1), cep50=q(0.5), cep90=q(0.9),
                    s05=100 * (e <= 0.5).sum(1) / n, s10=100 * (e <= 1.0).sum(1) / n,
                    v=np.nanmean(cond("release_speed_xy"), 1), alt=np.nanmean(cond("release_alt"), 1), n=n.astype(float))


def ci(pt, bs):
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return [float(pt), float(lo), float(hi)]


def summarise(pt, bs):
    return {m: ci(pt[m][0], bs[m]) for m in METRICS} | {"n": int(pt["n"][0])}


def diff(pa, ba, pb, bb):
    """a minus b: relative CEP change in %, success / delivery in points, time in s."""
    f = {"r50": lambda x, y: 100 * (x["cep50"] / y["cep50"] - 1), "d50": lambda x, y: x["cep50"] - y["cep50"],
         "r90": lambda x, y: 100 * (x["cep90"] / y["cep90"] - 1), "ds05": lambda x, y: x["s05"] - y["s05"],
         "ddl": lambda x, y: x["dl"] - y["dl"], "dt": lambda x, y: x["t"] - y["t"]}
    out = {k: ci(g(pa, pb)[0], g(ba, bb)) for k, g in f.items()}
    out["sig"] = {k: bool(v[1] > 0 or v[2] < 0) for k, v in out.items()}
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(RNG_SEED)
    IDX = {k: rng.integers(0, 600, (B, 600)) for k in ("learned", "base") + LEARNED + BASE + ("T2v2.5",)}
    res = {"meta": dict(B=B, rng_seed=RNG_SEED, ci="percentile 95%", unit="scenario (600), clustered over L0 seeds"),
           "pairing": {}, "arm": {}, "diff": {}, "seed": {}, "cross": {}, "bins": {}}
    raw = {}  # (cond, arm) -> ({field: (K,600)}, [cells])

    for cond in DR + [RNG_COND] + WIND:
        paired = cond != "dr0"
        arms = LEARNED + (BASE if cond not in WIND else ()) + (("T2v2.5",) if cond == "dr1.0" else ())
        ids = {}
        for a in arms:
            cells = [load(pattern(a, cond, l0), paired) for l0 in (L0S if a in LEARNED else (None,))]
            raw[cond, a] = (stack(cells), cells)
            ids[a] = [c[1] for c in cells]
        if paired:  # every learned cell must hold the same scenarios; same for the baselines
            ref = ids["L0"][0]
            assert all(i == ref for a in LEARNED for i in ids[a]), f"learned arms not aligned at {cond}"
            b = [a for a in arms if a not in LEARNED]
            assert all(ids[a][0] == ids[b[0]][0] for a in b), f"baselines not aligned at {cond}"
            shared = len(set(ref) & set(ids[b[0]][0])) if b else None
            res["pairing"][cond] = dict(learned_aligned=True, baselines_aligned=bool(b) or None,
                                        scenarios_shared_learned_vs_baseline=shared)
        else:
            res["pairing"][cond] = dict(learned_aligned=None, note="scenario id constant at DR 0 -> unpaired bootstrap")
        grp = lambda a: (("learned" if a in LEARNED else "base") if paired else a)
        pt = {a: stats(raw[cond, a][0]) for a in arms}
        bs = {a: stats(raw[cond, a][0], IDX[grp(a)]) for a in arms}
        res["arm"][cond] = {a: summarise(pt[a], bs[a]) for a in arms}
        pairs = [("RMR", "L0"), ("RMR", "GRU"), ("GRU", "L0")] + [(a, b) for a in LEARNED for b in arms if b not in LEARNED]
        pairs += [("T2v1.0", "T0"), ("T2v1.5", "T0")] if cond not in WIND else []
        res["diff"][cond] = {f"{a}-{b}": diff(pt[a], bs[a], pt[b], bs[b]) | {"paired": paired and grp(a) == grp(b)}
                             for a, b in pairs}
        if cond in ("dr1.0", RNG_COND):  # per-L0-seed rows (600 scenarios each, paired)
            res["seed"][cond] = {}
            for k, l0 in enumerate(L0S):
                one = {a: {f: v[k:k + 1] for f, v in raw[cond, a][0].items()} for a in LEARNED}
                p1 = {a: stats(one[a]) for a in LEARNED}
                b1 = {a: stats(one[a], IDX["learned"]) for a in LEARNED}
                res["seed"][cond][l0] = {a: summarise(p1[a], b1[a]) for a in LEARNED} | {
                    f"{a}-{b}": diff(p1[a], b1[a], p1[b], b1[b]) for a, b in pairs[:3]}

    # ---- cross-check against exp_055 / exp_056 / exp_059 ----
    want = {"L0": 0.345, "GRU": 0.249, "RMR": 0.212, "T0": 0.489, "T2v1.0": 0.401}
    got = {a: round(res["arm"]["dr1.0"][a]["cep50"][0], 3) for a in want}
    res["crosscheck_server_want"] = want  # exp_075: assert 대신 서버 값을 함께 기록
    res["crosscheck_dr1.0_cep50"] = got

    # ---- cross-injection 3 x 3 (DR 1.0): flight policy P, residual fitted on R ----
    ref_ids = raw["dr1.0", "L0"][1][0][1]
    for k, P in enumerate(L0S):
        l0 = {f: v[k:k + 1] for f, v in raw["dr1.0", "L0"][0].items()}
        own = {f: v[k:k + 1] for f, v in raw["dr1.0", "RMR"][0].items()}
        pl, bl, po, bo = stats(l0), stats(l0, IDX["learned"]), stats(own), stats(own, IDX["learned"])
        res["cross"][P] = {"L0": summarise(pl, bl)}
        for R in L0S:
            c, ids = load(f"{D_X}RMR_P{P}_R{R}_s%d.json")
            assert ids == ref_ids, f"cross cell P{P} R{R} not aligned"
            c = {f: v[None] for f, v in c.items()}
            pc, bc = stats(c), stats(c, IDX["learned"])
            res["cross"][P][R] = summarise(pc, bc) | {"vsL0": diff(pc, bc, pl, bl), "vsOwn": diff(pc, bc, po, bo)}

    # ---- wind-speed bins ----
    # JSON wind_speed is the wind at the terminal step. In 'steady' (gust model off) that IS the episode mean
    # wind, identical for every arm. At DR 1.0 (mean + Dryden gust, sigma 10-25% of mean) it differs per run, so
    # the bin variable there is a proxy: the mean of the 9 terminal samples (3 arms x 3 L0 seeds) of the scenario.
    # (The steady runs do not reuse the DR 1.0 scenarios, so the exact mean wind cannot be borrowed from them.)
    for cond in ("dr1.0", "steady"):
        w9 = np.concatenate([raw[cond, a][0]["wind_speed"] for a in LEARNED])  # (9, 600)
        wmean = w9.mean(0)
        res["bins"][cond] = {"meta": dict(
            variable="episode mean wind (exact)" if cond == "steady" else "mean of 9 terminal-step wind samples (proxy)",
            max_spread_across_runs=float(np.abs(w9 - wmean).max()), rms_spread_across_runs=float(np.sqrt(((w9 - wmean) ** 2).mean())),
            wind_min=float(wmean.min()), wind_max=float(wmean.max()))}
        for name, lo, hi in BINS:
            m = (wmean >= lo) & (wmean < hi)
            pt = {a: stats(raw[cond, a][0], valid=m) for a in LEARNED}
            bs = {a: stats(raw[cond, a][0], IDX["learned"], valid=m) for a in LEARNED}
            res["bins"][cond][name] = {a: summarise(pt[a], bs[a]) for a in LEARNED} | {
                f"{a}-{b}": diff(pt[a], bs[a], pt[b], bs[b]) for a, b in (("RMR", "L0"), ("RMR", "GRU"), ("GRU", "L0"))} | {
                "scenarios": int(m.sum())}

    json.dump(res, open(f"{OUT}/stats.json", "w"), indent=1)
    open(f"{OUT}/tables_v7_body.md", "w").write(markdown(res))
    print(json.dumps(res["pairing"]), json.dumps({c: res["bins"][c]["meta"] for c in ("dr1.0", "steady")}))


# ------------------------------------------------------------------ markdown
NAME = {"T0": "T0 정지 낙하", "T2v1.0": "T2 규칙 낙하 1.0 m/s", "T2v1.5": "T2 규칙 낙하 1.5 m/s", "T2v2.5": "T2 규칙 낙하 2.5 m/s (참고)",
        "L0": "L0", "GRU": "L0 + GRU 잔차", "RMR": "**L0 + RMR (본 방법)**"}
CNAME = {"dr0": "0", "dr0.5": "0.5", "dr1.0": "1.0 (학습 조건)", "dr1.5": "1.5 (미학습)", "dr2.0": "2.0 (미학습)", "dr2.5": "2.5 (미학습)",
         "steady": "정상 (평균풍만)", "realA": "현실 A (돌풍 20%, τ 10 s)", "realB": "현실 B (돌풍 30%, τ 3 s)",
         "tau10": "돌풍만 τ 10 s (스트레스)", "tau3": "돌풍만 τ 3 s (스트레스)", "tau1": "돌풍만 τ 1 s (스트레스)",
         "tau0.3": "돌풍만 τ 0.3 s (스트레스)", RNG_COND: "26–30 m"}


def c3(v): return f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"
def c2(v): return f"{v[0]:.2f} [{v[1]:.2f}, {v[2]:.2f}]"
def c1(v): return f"{v[0]:.1f} [{v[1]:.1f}, {v[2]:.1f}]"
def cs(v, sig): return f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]" + ("\\*" if sig else "")
def tbl(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows]) + "\n"


def drow(label, d):
    s = d["sig"]
    return [label, cs(d["r50"], s["r50"]), cs(d["r90"], s["r90"]), cs(d["ds05"], s["ds05"]), cs(d["ddl"], s["ddl"]),
            f"{d['dt'][0]:+.2f} [{d['dt'][1]:+.2f}, {d['dt'][2]:+.2f}]" + ("\\*" if s["dt"] else "")]


DHEAD = ["ΔCEP50 %", "ΔCEP90 %", "Δsucc@0.5 pp", "Δ배달률 pp", "Δ배달 시간 s"]


def markdown(r):
    A, Dv, o = r["arm"], r["diff"], []
    o.append("## Table V — 기준선 비교 (DR 1.0, 18–22 m)\n")
    order = ("T0", "T2v1.0", "T2v1.5", "T2v2.5", "L0", "GRU", "RMR")
    o.append(tbl(["팔", "n", "배달률 %", "배달 시간 s", "CEP50 m", "CEP90 m", "succ@0.5 %", "succ@1.0 %", "낙하 속도 m/s", "낙하 고도 m"],
                 [[NAME[a], str(A["dr1.0"][a]["n"])] + [f(A["dr1.0"][a][m]) for m, f in
                   (("dl", c1), ("t", c2), ("cep50", c3), ("cep90", c3), ("s05", c1), ("s10", c1), ("v", c2), ("alt", c2))] for a in order]))
    o.append("Table V 차이 (앞 팔 − 뒤 팔; \\* = 95% 구간이 0을 포함하지 않음)\n")
    prs = ["RMR-L0", "RMR-GRU", "GRU-L0", "RMR-T0", "RMR-T2v1.0", "RMR-T2v1.5", "RMR-T2v2.5", "L0-T0", "L0-T2v1.0", "L0-T2v1.5", "T2v1.0-T0"]
    o.append(tbl(["비교", "방식"] + DHEAD, [[p.replace("-", " − ", 1), "쌍" if Dv["dr1.0"][p]["paired"] else "비쌍"] + drow("", Dv["dr1.0"][p])[1:] for p in prs]))

    o.append("## Table VI — DR 세기 스윕\n\nCEP50 m [95% 구간]\n")
    arms = ("T0", "T2v1.0", "T2v1.5", "L0", "GRU", "RMR")
    for m, f, cap in (("cep50", c3, None), ("s05", c1, "succ@0.5 % [95% 구간]"), ("cep90", c3, "CEP90 m [95% 구간]"), ("dl", c1, "배달률 % [95% 구간]")):
        if cap:
            o.append(cap + "\n")
        o.append(tbl(["DR 세기"] + [NAME[a] for a in arms], [[CNAME[c]] + [f(A[c][a][m]) for a in arms] for c in DR]))
    o.append("DR 세기별 차이 (DR 0은 비쌍, 나머지 학습 팔끼리는 쌍, 기준선 대비는 비쌍)\n")
    for p in ("RMR-L0", "RMR-GRU", "GRU-L0", "RMR-T2v1.0", "RMR-T2v1.5", "RMR-T0"):
        o.append(f"{p.replace('-', ' − ', 1)}\n")
        o.append(tbl(["DR 세기"] + DHEAD, [drow(CNAME[c], Dv[c][p]) for c in DR]))

    o.append("## Table VII — 바람 조건 (DR 1.0, 잔차 재적합 없음)\n\nCEP50 / CEP90 m, succ@0.5 % [95% 구간]\n")
    wc = ["dr1.0"] + WIND
    wn = dict(CNAME, **{"dr1.0": "기본 (평균풍 + Dryden)"})
    o.append(tbl(["조건"] + [NAME[a] for a in LEARNED],
                 [[wn[c]] + [f"{c3(A[c][a]['cep50'])} / {c3(A[c][a]['cep90'])}, {c1(A[c][a]['s05'])}" for a in LEARNED] for c in wc]))
    for p in ("RMR-L0", "RMR-GRU", "GRU-L0"):
        o.append(f"{p.replace('-', ' − ', 1)} (쌍)\n")
        o.append(tbl(["조건"] + DHEAD, [drow(wn[c], Dv[c][p]) for c in wc]))

    o.append("## Table VIII — 일반화: 미학습 거리 26–30 m (DR 1.0), L0 seed별\n")
    for c, cap in ((RNG_COND, "26–30 m"), ("dr1.0", "참고: 학습 거리 18–22 m (seed 편차)")):
        o.append(cap + " — CEP50 / CEP90 m, succ@0.5 %\n")
        rows = [[f"seed {l0[1]}"] + [f"{c3(r['seed'][c][l0][a]['cep50'])} / {r['seed'][c][l0][a]['cep90'][0]:.3f}, {r['seed'][c][l0][a]['s05'][0]:.1f}" for a in LEARNED]
                + [cs(r["seed"][c][l0][p]["r50"], r["seed"][c][l0][p]["sig"]["r50"]) for p in ("RMR-L0", "RMR-GRU")] for l0 in L0S]
        rows.append(["합산"] + [f"{c3(A[c][a]['cep50'])} / {A[c][a]['cep90'][0]:.3f}, {A[c][a]['s05'][0]:.1f}" for a in LEARNED]
                    + [cs(Dv[c][p]["r50"], Dv[c][p]["sig"]["r50"]) for p in ("RMR-L0", "RMR-GRU")])
        o.append(tbl(["L0 seed"] + [NAME[a] for a in LEARNED] + ["ΔCEP50 % RMR − L0", "ΔCEP50 % RMR − GRU"], rows))
    c = RNG_COND
    o.append("26–30 m 전체 팔 (합산)\n")
    o.append(tbl(["팔", "n", "배달률 %", "배달 시간 s", "CEP50 m", "CEP90 m", "succ@0.5 %"],
                 [[NAME[a], str(A[c][a]["n"])] + [f(A[c][a][m]) for m, f in (("dl", c1), ("t", c2), ("cep50", c3), ("cep90", c3), ("s05", c1))] for a in arms]))
    o.append(tbl(["비교 (26–30 m)"] + DHEAD, [drow(p.replace("-", " − ", 1), Dv[c][p]) for p in ("RMR-L0", "RMR-GRU", "GRU-L0", "RMR-T2v1.0", "RMR-T0")]))

    o.append("## 교차 주입 행렬 (DR 1.0, 칸당 600 시나리오, 쌍)\n\nCEP50 m [95% 구간]; 둘째 줄 = 그 정책의 L0 단독 대비 ΔCEP50 %\n")
    X = r["cross"]
    o.append(tbl(["비행 정책 ↓ / 잔차 →", "L0 단독"] + [f"R = seed {R[1]}" for R in L0S],
                 [[f"P = seed {P[1]}", c3(X[P]["L0"]["cep50"])] + [f"{c3(X[P][R]['cep50'])}<br>{cs(X[P][R]['vsL0']['r50'], X[P][R]['vsL0']['sig']['r50'])}" for R in L0S] for P in L0S]))
    o.append("succ@0.5 % [95% 구간]; 둘째 줄 = L0 단독 대비 pp\n")
    o.append(tbl(["비행 정책 ↓ / 잔차 →", "L0 단독"] + [f"R = seed {R[1]}" for R in L0S],
                 [[f"P = seed {P[1]}", c1(X[P]["L0"]["s05"])] + [f"{c1(X[P][R]['s05'])}<br>{cs(X[P][R]['vsL0']['ds05'], X[P][R]['vsL0']['sig']['ds05'])}" for R in L0S] for P in L0S]))
    o.append("자기 잔차(대각선) 대비 ΔCEP50 % (쌍)\n")
    o.append(tbl(["비행 정책 ↓ / 잔차 →"] + [f"R = seed {R[1]}" for R in L0S],
                 [[f"P = seed {P[1]}"] + ["—" if R == P else cs(X[P][R]["vsOwn"]["r50"], X[P][R]["vsOwn"]["sig"]["r50"]) for R in L0S] for P in L0S]))

    bn = lambda n: n.replace(">=", "≥ ").replace("<", "< ").replace("2-4", "2–4")
    for cond, cap in (("dr1.0", "기본 조건 DR 1.0 — 구간 변수 = 종료 시점 바람 9개 표본 평균(평균풍의 근사)"),
                      ("steady", "정상 바람 조건 — 구간 변수 = 에피소드 평균풍(정확)")):
        Bn = r["bins"][cond]
        o.append(f"## 풍속 구간별: {cap}\n")
        o.append(tbl(["풍속 m/s", "시나리오 수 (× L0 3 seed)"] + [NAME[a] + " CEP50 m, succ@0.5 %" for a in LEARNED],
                     [[bn(n), str(Bn[n]["scenarios"])] + [f"{c3(Bn[n][a]['cep50'])}, {c1(Bn[n][a]['s05'])}" for a in LEARNED] for n, _, _ in BINS]))
        for p in ("RMR-L0", "RMR-GRU", "GRU-L0"):
            o.append(f"{p.replace('-', ' − ', 1)} (쌍)\n")
            o.append(tbl(["풍속 m/s"] + DHEAD, [drow(bn(n), Bn[n][p]) for n, _, _ in BINS]))
    return "\n".join(o)


if __name__ == "__main__":
    main()
