"""[exp_075 사본] paper/data/abl_ci/ablation_ci.py 그대로이고, L0 경로를 ABL_ROOT로, REPO를 이 위치 기준으로,
meta의 출처 문구만 바꿨다. 사용: ABL_ROOT=<로컬 재실행 sel 폴더> python ablation_ci_local.py --out <폴더>

M4 (3): paired cluster-bootstrap intervals for the RMR ablation rows (exp_058 results 1-5, exp_059 GRU row).

CPU re-analysis of existing evaluation JSONs only (no simulation, no GPU). All inputs are SERVER values
(container isaac-verify, 2026-11-26..28); local reruns are NOT mixed in.

Method follows isaac_lab/_stat10_boot.py (read, not modified):
  * metric definitions of _agg_table1.py: error statistics (P50 = median, P90 = 90th percentile, linear
    interpolation) over DELIVERED episodes; delivery rate and succ@0.5 over ALL episodes;
  * pairing: rows of an eval JSON are in completion order, so each cell (arm, L0 seed, eval seed) is re-ordered
    by the scenario id (round(payload_bc_scale, 7), round(release_delay, 7)); ids must be unique within a cell
    and identical to the L0-alone cell of the same eval seed (asserted);
  * bootstrap: percentile 95 %, resampling unit = scenario (600 = 3 eval seeds x 200); one drawn scenario
    carries every L0 seed, every fitting subsample and every arm (cluster bootstrap, so all arm differences
    are paired). L0 training seeds and residual fitting seeds are treated as fixed.
Differences from _stat10_boot.py: B = 10000 (not 5000), RNG seed 20261207, resampling done in chunks.

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/abl_ci/ablation_ci.py [--out DIR]
r1.1 (2026-12-07): moved to paper/data/abl_ci. Inputs are read from paper/data (abl10, grus8, hand9, gru10, var10)
by default; ABL_ROOT=<dir> points them at another copy with the same layout (e.g. the server backup restore
~/yoonho_ws/isaac_verify_restore/tmp, where the extra L0-copy check against the container files also runs).
"""
import argparse, glob, json, os, re
import numpy as np

HOME = os.path.expanduser("~")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
RESTORE = os.environ.get("ABL_ROOT", f"{REPO}/paper/data")
ABL = f"{RESTORE}/abl10/eval"
EVAL, L0S = (3000, 4000, 5000), ("s1", "s2", "s4")
B, RNG_SEED, CHUNK = 10000, 20261207, 1000

# Reference arms. /tmp/grus8/pool in the restore holds symlinks to absolute container paths (/tmp/l0_s2r7/...),
# which are broken on this host; paper/data/grus8/pool holds the same files (episode arrays checked below).
REF = {
    "L0": [f"{RESTORE}/grus8/pool/L0_{{l0}}_dr1.0_s{{s}}.json"],
    "RMR": [f"{RESTORE}/hand9/eval/HAND_{{l0}}_dr1.0_s{{s}}.json"],
    "GRU": [f"{RESTORE}/gru10/eval/GRU_{{l0}}_dr1.0_s{{s}}.json"],
}
# (row key, label, [file templates]; several templates = pooled fitting subsamples)
ROWS = [
    ("L0", "L0 단독 (잔차 없음)", REF["L0"]),
    ("RMR", "전체 L0 + RMR", REF["RMR"]),
    ("GATE", "주입: 낙하 판정 게이트만", [f"{ABL}/GATE_{{l0}}_s{{s}}.json"]),
    ("OBSPATH", "주입: L0 관측만", [f"{ABL}/OBSPATH_{{l0}}_s{{s}}.json"]),
    ("DRIFT_g1", "정답: 바람 표류량, 계수 1", [f"{ABL}/DRIFT_g1_{{l0}}_s{{s}}.json"]),
    ("DRIFT_g0.5", "정답: 바람 표류량, 계수 0.5", [f"{ABL}/DRIFT_g0.5_{{l0}}_s{{s}}.json"]),
    ("OBS", "특징: 관측 26채널만 (누적 평균 없음)", [f"{ABL}/OBS_{{l0}}_s{{s}}.json"]),
    ("NOGI", "특징: 평균 가속도 2채널 제외", [f"{ABL}/NOGI_{{l0}}_s{{s}}.json"]),
    ("GRU", "구조: 누적 평균 → GRU (exp_059)", REF["GRU"]),
    ("H64", "은닉 폭 64", [f"{ABL}/H64_{{l0}}_s{{s}}.json"]),
    ("H256", "은닉 폭 256", [f"{ABL}/H256_{{l0}}_s{{s}}.json"]),
    ("SEED1", "적합 seed 1", [f"{ABL}/SEED1_{{l0}}_s{{s}}.json"]),
    ("SEED2", "적합 seed 2", [f"{ABL}/SEED2_{{l0}}_s{{s}}.json"]),
    ("N30", "정답 수 30 (부분표본 3개 합산)", [f"{ABL}/N30_k{k}_{{l0}}_s{{s}}.json" for k in range(3)]),
    ("N30_k0", "정답 수 30, 부분표본 0", [f"{ABL}/N30_k0_{{l0}}_s{{s}}.json"]),
    ("N30_k1", "정답 수 30, 부분표본 1", [f"{ABL}/N30_k1_{{l0}}_s{{s}}.json"]),
    ("N30_k2", "정답 수 30, 부분표본 2", [f"{ABL}/N30_k2_{{l0}}_s{{s}}.json"]),
    ("N100", "정답 수 100 (부분표본 3개 합산)", [f"{ABL}/N100_k{k}_{{l0}}_s{{s}}.json" for k in range(3)]),
    ("N100_k0", "정답 수 100, 부분표본 0", [f"{ABL}/N100_k0_{{l0}}_s{{s}}.json"]),
    ("N100_k1", "정답 수 100, 부분표본 1", [f"{ABL}/N100_k1_{{l0}}_s{{s}}.json"]),
    ("N100_k2", "정답 수 100, 부분표본 2", [f"{ABL}/N100_k2_{{l0}}_s{{s}}.json"]),
    ("N100u", "정답 수 100, 갱신 600회 (미일치)", [f"{ABL}/N100u_{{l0}}_s{{s}}.json"]),
    ("N300", "정답 수 300", [f"{ABL}/N300_{{l0}}_s{{s}}.json"]),
    ("N1000", "정답 수 1000", [f"{ABL}/N1000_{{l0}}_s{{s}}.json"]),
]
VARIANTS = [("C0", "s1"), ("C05", "s2"), ("C15", "s1"), ("B1", "s1"), ("B2", "s1"), ("B3", "s1"), ("B4a", "s1"), ("B4b", "s1")]
VAR_LABEL = {"C0": "모델 오차 랜덤화 없음 (s=0 학습)", "C05": "학습 세기 0.5 (seed 2)", "C15": "학습 세기 1.5",
             "B1": "PX4 PID와 로터·믹서 모델 없음 (P 제어기)", "B2": "로터·믹서 모델 없음", "B3": "지연 없음",
             "B4a": "돌풍 없음 (평균풍만)", "B4b": "바람 없음"}


def load_cell(path):
    r = json.load(open(path))["episodes"]
    key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
    assert len(key) == 200, (path, len(key))
    assert len(set(key)) == 200, f"scenario id not unique: {path}"
    o = sorted(range(200), key=key.__getitem__)
    return dict(ids=[key[i] for i in o], landed=np.asarray(r["landed"], bool)[o],
                err=np.asarray(r["release_impact_err"], float)[o])


def load_arm(templates):
    """-> landed (K, 600) bool, err (K, 600), ids {(l0, eval seed): ids}; K = len(L0S) * len(templates)."""
    land, err, ids = [], [], {}
    for t in templates:
        for l0 in L0S:
            files = [t.format(l0=l0, s=s) for s in EVAL]
            assert all(os.path.exists(f) for f in files), files
            cells = [load_cell(f) for f in files]
            land.append(np.concatenate([c["landed"] for c in cells]))
            err.append(np.concatenate([c["err"] for c in cells]))
            for s, c in zip(EVAL, cells):
                ids.setdefault((l0, s), []).append(c["ids"])
    return np.stack(land), np.stack(err), ids


def metrics(land, err, idx):
    """land, err: (K, 600). idx: (b, 600) scenario resamples. -> dict of (b,) arrays."""
    L = land[:, idx].transpose(1, 0, 2).reshape(len(idx), -1)
    E = np.where(L, err[:, idx].transpose(1, 0, 2).reshape(len(idx), -1), np.inf)
    n = L.shape[1]
    m = L.sum(1)
    E.sort(axis=1)
    rows = np.arange(len(idx))

    def q(f):
        pos = f * (m - 1)
        lo = np.floor(pos).astype(int)
        hi = np.minimum(lo + 1, m - 1)
        return E[rows, lo] + (E[rows, hi] - E[rows, lo]) * (pos - lo)

    return dict(cep50=q(0.5), cep90=q(0.9), s05=100 * (E <= 0.5).sum(1) / n, dl=100 * m / n)


def boot(arms, idx_all):
    """arms: {key: (land, err)} -> point {key: {metric: float}}, bs {key: {metric: (B,)}}."""
    ident = np.arange(600)[None]
    pt = {k: {m: float(v[0]) for m, v in metrics(*a, ident).items()} for k, a in arms.items()}
    bs = {k: {m: [] for m in ("cep50", "cep90", "s05", "dl")} for k in arms}
    for c in range(0, len(idx_all), CHUNK):
        idx = idx_all[c:c + CHUNK]
        for k, a in arms.items():
            for m, v in metrics(*a, idx).items():
                bs[k][m].append(v)
    bs = {k: {m: np.concatenate(v) for m, v in d.items()} for k, d in bs.items()}
    return pt, bs


def ci(p, b):
    lo, hi = np.percentile(b, [2.5, 97.5])
    return [float(p), float(lo), float(hi)]


def diff(pa, ba, pb, bb):
    """a minus b."""
    out = {"r50": ci(100 * (pa["cep50"] / pb["cep50"] - 1), 100 * (ba["cep50"] / bb["cep50"] - 1)),
           "d50": ci(pa["cep50"] - pb["cep50"], ba["cep50"] - bb["cep50"]),
           "r90": ci(100 * (pa["cep90"] / pb["cep90"] - 1), 100 * (ba["cep90"] / bb["cep90"] - 1)),
           "ds05": ci(pa["s05"] - pb["s05"], ba["s05"] - bb["s05"]),
           "ddl": ci(pa["dl"] - pb["dl"], ba["dl"] - bb["dl"])}
    out["sig"] = {k: bool(v[1] > 0 or v[2] < 0) for k, v in out.items()}
    return out


def check_l0_copy():
    """paper/data L0 == container files behind the broken grus8/pool symlinks (episode arrays)."""
    n = 0
    for l0 in L0S:
        for s in EVAL:
            a = json.load(open(REF["L0"][0].format(l0=l0, s=s)))["episodes"]
            link = os.readlink(f"{RESTORE}/grus8/pool/L0_{l0}_dr1.0_s{s}.json")
            b = json.load(open(RESTORE + "/" + link[len("/tmp/"):]))["episodes"]
            assert a.keys() == b.keys() and all(a[k] == b[k] for k in a), (l0, s)
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    res = {"meta": dict(B=B, rng_seed=RNG_SEED, ci="percentile 95%", unit="scenario (600), clustered over L0 seeds,"
                        " fitting subsamples and arms", source="exp_075 local reruns (RTX 5070 Ti), same weights/seeds/args as the server JSONs"),
           "checks": {}, "arm": {}, "vsL0": {}, "vsRMR": {}, "seed": {}, "extra": {}}
    if os.path.islink(f"{RESTORE}/grus8/pool/L0_s1_dr1.0_s3000.json"):
        res["checks"]["l0_copy_equals_container_files"] = check_l0_copy()

    raw, ids = {}, {}
    for key, _, tmpl in ROWS:
        land, err, i = load_arm(tmpl)
        raw[key], ids[key] = (land, err), i
    # pairing: every cell must hold exactly the L0 scenario ids of its eval seed (and L0 seeds share them too)
    ref = ids["L0"]
    for (l0, s), v in ref.items():
        assert v[0] == ref[("s1", s)][0], f"L0 seeds not aligned at {l0} {s}"
    shared = {}
    for key, v in ids.items():
        ok = all(c == ref[("s1", s)][0] for (l0, s), cs in v.items() for c in cs)
        assert ok, f"{key} not aligned with L0"
        shared[key] = int(sum(len(set(ref[("s1", s)][0]) & set(v[(l0, s)][0])) for l0, s in v if l0 == "s1"))
    res["checks"]["shared_scenarios_with_L0"] = shared
    # VERIFY_both (default path rerun) == HAND s1 s3000
    vb = load_cell(f"{ABL}/VERIFY_both_s1_s3000.json")
    hb = load_cell(REF["RMR"][0].format(l0="s1", s=3000))
    res["checks"]["VERIFY_both_equals_HAND_s1_s3000"] = bool(vb["ids"] == hb["ids"] and np.array_equal(vb["landed"], hb["landed"])
                                                             and np.array_equal(vb["err"], hb["err"]))

    rng = np.random.default_rng(RNG_SEED)
    IDX = rng.integers(0, 600, (B, 600))
    pt, bs = boot(raw, IDX)
    for key, label, tmpl in ROWS:
        res["arm"][key] = {"label": label, "K": int(raw[key][0].shape[0]), "n": int(raw[key][0].size)} | {
            m: ci(pt[key][m], bs[key][m]) for m in ("cep50", "cep90", "s05", "dl")}
        if key != "L0":
            res["vsL0"][key] = diff(pt[key], bs[key], pt["L0"], bs["L0"])
        if key != "RMR":
            res["vsRMR"][key] = diff(pt[key], bs[key], pt["RMR"], bs["RMR"])
    json.dump(res, open(f"{args.out}/ablation_ci.json", "w"), indent=1)  # intermediate save

    # gate contribution and share of the RMR gain explained by the observation path alone
    g = lambda k: (pt["L0"]["cep50"] - pt[k]["cep50"], bs["L0"]["cep50"] - bs[k]["cep50"])  # noqa: E731
    gR, gO, gG = g("RMR"), g("OBSPATH"), g("GATE")
    res["extra"]["share_obs_of_full_gain_%"] = ci(100 * gO[0] / gR[0], 100 * gO[1] / gR[1])
    res["extra"]["share_gate_of_full_gain_%"] = ci(100 * gG[0] / gR[0], 100 * gG[1] / gR[1])
    res["extra"]["obs_minus_gate_gain_m"] = ci(gO[0] - gG[0], gO[1] - gG[1])
    res["extra"]["interaction_m (full - obs - gate gains)"] = ci(gR[0] - gO[0] - gG[0], gR[1] - gO[1] - gG[1])
    res["extra"]["share_drift_g0.5_of_full_gain_%"] = ci(100 * g("DRIFT_g0.5")[0] / gR[0], 100 * g("DRIFT_g0.5")[1] / gR[1])
    res["extra"]["share_OBS_features_of_full_gain_%"] = ci(100 * g("OBS")[0] / gR[0], 100 * g("OBS")[1] / gR[1])
    res["extra"]["DRIFT_g0.5_minus_g1_r50"] = diff(pt["DRIFT_g0.5"], bs["DRIFT_g0.5"], pt["DRIFT_g1"], bs["DRIFT_g1"])
    res["extra"]["N1000_minus_N300_r50"] = diff(pt["N1000"], bs["N1000"], pt["N300"], bs["N300"])
    res["extra"]["N100_minus_N100u_r50"] = diff(pt["N100"], bs["N100"], pt["N100u"], bs["N100u"])
    res["extra"]["OBSPATH_minus_GRU"] = diff(pt["OBSPATH"], bs["OBSPATH"], pt["GRU"], bs["GRU"])
    json.dump(res, open(f"{args.out}/ablation_ci.json", "w"), indent=1)

    # per-L0-seed values (600 scenarios each, same resamples); pooled-subsample rows keep their 3 subsamples
    for j, l0 in enumerate(L0S):
        one = {}
        for key, _, tmpl in ROWS:
            land, err = raw[key]
            sel = [t * len(L0S) + j for t in range(len(tmpl))]
            one[key] = (land[sel], err[sel])
        p1, b1 = boot(one, IDX)
        res["seed"][l0] = {key: {"cep50": ci(p1[key]["cep50"], b1[key]["cep50"]), "cep90": p1[key]["cep90"],
                                 "dl": p1[key]["dl"]}
                           | ({"vsL0_r50": diff(p1[key], b1[key], p1["L0"], b1["L0"])["r50"]} if key != "L0" else {})
                           | ({"vsRMR_r50": diff(p1[key], b1[key], p1["RMR"], b1["RMR"])["r50"]} if key != "RMR" else {})
                           for key in one}
        json.dump(res, open(f"{args.out}/ablation_ci.json", "w"), indent=1)

    # ---- (b) training-environment variants (exp_060, /tmp/var10): one L0 seed each, 600 scenarios ----
    # Pairs within a variant (its L0 vs its RMR) and against the baseline L0 seed 1 (or seed 2 for C05),
    # which was trained on the full model; scenario ids are asserted identical to the baseline cell.
    V = f"{RESTORE}/var10"
    res["variants"] = {}
    for var, l0 in VARIANTS:
        j = L0S.index(l0)
        cells = {"L0v": [f"{V}/{var}_{l0}/eval/L0_{var}_{l0}_dr1.0_s{{s}}.json"],
                 "RMRv": [f"{V}/{var}_{l0}/eval/RMR_{var}_{l0}_dr1.0_s{{s}}.json"]}
        arms, ok = {}, True
        for k, t in cells.items():
            land, err, i = [], [], []
            for s in EVAL:
                c = load_cell(t[0].format(s=s))
                ok &= c["ids"] == ref[("s1", s)][0]
                land.append(c["landed"]); err.append(c["err"])
            arms[k] = (np.concatenate(land)[None], np.concatenate(err)[None])
        assert ok, f"variant {var} not aligned with baseline scenarios"
        arms["L0b"] = (raw["L0"][0][j:j + 1], raw["L0"][1][j:j + 1])
        arms["RMRb"] = (raw["RMR"][0][j:j + 1], raw["RMR"][1][j:j + 1])
        p, b = boot(arms, IDX)
        res["variants"][var] = {"l0_seed": l0, "label": VAR_LABEL[var]} | {
            k: {m: ci(p[k][m], b[k][m]) for m in ("cep50", "cep90", "s05", "dl")} for k in arms} | {
            "RMRv-L0v": diff(p["RMRv"], b["RMRv"], p["L0v"], b["L0v"]),
            "L0v-L0b": diff(p["L0v"], b["L0v"], p["L0b"], b["L0b"]),
            "RMRv-RMRb": diff(p["RMRv"], b["RMRv"], p["RMRb"], b["RMRb"])}
        json.dump(res, open(f"{args.out}/ablation_ci.json", "w"), indent=1)

    open(f"{args.out}/ablation_ci_tables.md", "w").write(markdown(res))
    print(markdown(res))


def f3(v): return f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"
def fs(v, s=None, p=1): return f"{v[0]:+.{p}f} [{v[1]:+.{p}f}, {v[2]:+.{p}f}]" + ("\\*" if s else "")


def markdown(r):
    o = [f"부트스트랩 {r['meta']['B']}회, 난수 seed {r['meta']['rng_seed']}. \\* = 95% 구간이 0을 포함하지 않음.\n",
         f"점검: {json.dumps(r['checks'], ensure_ascii=False)}\n"]
    o.append("| 행 | n | P50 m [95%] | P90 m | succ@0.5 % | 배달률 % | ΔP50 % vs L0 | ΔP90 % vs L0 | ΔP50 % vs RMR | ΔP50 m vs RMR | Δ배달률 pp vs L0 |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for k, a in r["arm"].items():
        l = r["vsL0"].get(k)
        m = r["vsRMR"].get(k)
        o.append(f"| {a['label']} (`{k}`) | {a['n']} | {f3(a['cep50'])} | {a['cep90'][0]:.3f} | {a['s05'][0]:.1f} | {a['dl'][0]:.1f} | "
                 + (fs(l['r50'], l['sig']['r50']) if l else "—") + " | " + (fs(l['r90'], l['sig']['r90']) if l else "—") + " | "
                 + (fs(m['r50'], m['sig']['r50']) if m else "—") + " | " + (fs(m['d50'], m['sig']['d50'], 3) if m else "—") + " | "
                 + (fs(l['ddl'], l['sig']['ddl']) if l else "—") + " |")
    o.append("\n추가 비교\n")
    for k, v in r["extra"].items():
        o.append(f"- {k}: " + (fs(v["r50"], v["sig"]["r50"]) + " % (P50), " + fs(v["d50"], v["sig"]["d50"], 3) + " m"
                                if isinstance(v, dict) else fs(v, None, 3 if "_m" in k else 1)))
    o.append("\nL0 seed별 P50 m [95%] / ΔP50 % vs L0 / vs RMR\n")
    o.append("| 행 | " + " | ".join(f"seed {l0[1]}" for l0 in r["seed"]) + " |")
    o.append("|---|" + "---|" * len(r["seed"]))
    for k in r["arm"]:
        cells = []
        for l0, d in r["seed"].items():
            x = d[k]
            cells.append(f"{f3(x['cep50'])}<br>L0 {fs(x['vsL0_r50']) if 'vsL0_r50' in x else '—'}<br>RMR {fs(x['vsRMR_r50']) if 'vsRMR_r50' in x else '—'}")
        o.append(f"| `{k}` | " + " | ".join(cells) + " |")
    if r.get("variants"):
        o.append("\n(b) 학습 환경 변형 (L0 seed 1개, 600 시나리오, 전체 모델에서 평가)\n")
        o.append("| 변형 | seed | L0 P50 m | +RMR P50 m | 배달률 % (L0 / RMR) | RMR − L0 (변형 내) % | L0 − 기준 L0 % | RMR − 기준 RMR % | Δ배달률 pp RMR − 기준 RMR |")
        o.append("|---|---|---|---|---|---|---|---|---|")
        for v, d in r["variants"].items():
            a, b_, c = d["RMRv-L0v"], d["L0v-L0b"], d["RMRv-RMRb"]
            o.append(f"| {d['label']} (`{v}`) | {d['l0_seed']} | {f3(d['L0v']['cep50'])} | {f3(d['RMRv']['cep50'])} | "
                     f"{d['L0v']['dl'][0]:.1f} / {d['RMRv']['dl'][0]:.1f} | {fs(a['r50'], a['sig']['r50'])} | "
                     f"{fs(b_['r50'], b_['sig']['r50'])} | {fs(c['r50'], c['sig']['r50'])} | {fs(c['ddl'], c['sig']['ddl'])} |")
        for l0 in sorted({d["l0_seed"] for d in r["variants"].values()}):
            d = next(x for x in r["variants"].values() if x["l0_seed"] == l0)
            o.append(f"\n기준 seed {l0[1]}: L0 {f3(d['L0b']['cep50'])}, RMR {f3(d['RMRb']['cep50'])}, 배달률 {d['L0b']['dl'][0]:.1f} / {d['RMRb']['dl'][0]:.1f} %")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    main()
