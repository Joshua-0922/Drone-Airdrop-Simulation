"""exp_079 (E-A) aggregation. CPU only:
  ~/yoonho_ws/env_isaaclab/bin/python ea_agg.py [EVAL_DIR] [FIT_DIR] [DUMP_DIR]
defaults: ~/yoonho_ws/isaac_verify_restore/out/ea/{eval,fit,dump}. Writes ea_stats.json and agg_ea.md next to this file.

Arms (policy seeds s1, s2, s4; eval seeds 6000/7000/8000 x 200, exp_065 settings, all run on this PC):
  L0 (--no_residual), A0 (proposed label = miss, refit on the new dumps), A1 (predictor-error label = prederr,
  both paths), A2 (A1's model, release-gate path only), R (original server-fitted RMR abl9/fit/<s>/mlp_gi.pt, reference).
Metrics and paired percentile bootstrap from isaac_lab/_stat10_boot.py (stats / diff / summarise / ci), but
B = 10,000 (46d 1.2) with RNG 20261128; one scenario-resample index set shared by every arm (paired, clustered over
the three policy seeds, policy seeds fixed). Supplementary: two-level bootstrap (policy seed -> scenario, 2,000),
per-policy-seed differences. Seed-set asserts: eval seeds == {6000,7000,8000}, policy seeds == {s1,s2,s4},
200 unique scenario ids per file, identical scenario-id lists across all arms and policy seeds.
Decision (preregistered, exp_079 0.6): A1 - A0 relative CEP50 change, 95% interval: lower > 0 -> A1 worse;
upper < 0 -> A1 better; else not distinguished.
"""
import glob
import json
import os
import re
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, f"{REPO}/isaac_lab")
import _stat10_boot as SB  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/ea")
EVAL_DIR = sys.argv[1] if len(sys.argv) > 1 else f"{OUT}/eval"
FIT_DIR = sys.argv[2] if len(sys.argv) > 2 else f"{OUT}/fit"
DUMP_DIR = sys.argv[3] if len(sys.argv) > 3 else f"{OUT}/dump"
EVS, POL = (6000, 7000, 8000), ("s1", "s2", "s4")
ARMS = ("L0", "A0", "A1", "A2", "R")
B, RNG = 10_000, SB.RNG_SEED
PAIRS = (("A1", "A0"), ("A2", "A0"), ("A1", "A2"), ("A0", "L0"), ("A1", "L0"), ("A2", "L0"), ("R", "L0"), ("A0", "R"),
         ("A1", "R"), ("A2", "R"))  # last two: added after the advisor review (49, E-A 5) for table X'; not the decision
LABEL = {"L0": "기반 정책", "A0": "A0 제안 정답(재적합)", "A1": "A1 예측기 오차·두 경로", "A2": "A2 예측기 오차·판정 경로만", "R": "R 기존 RMR(참조)"}


def load(arm, pol):
    cols, ids = {k: [] for k in SB.FIELDS}, []
    for s in EVS:
        f = f"{EVAL_DIR}/{arm}_{pol}_s{s}.json"
        j = json.load(open(f))
        assert j["meta"]["seed"] == s, f
        r = j["episodes"]
        key = list(zip(np.round(r["payload_bc_scale"], 7), np.round(r["release_delay"], 7)))
        assert len(key) == 200 and len(set(key)) == 200, f
        o = sorted(range(200), key=key.__getitem__)
        ids += [(s,) + key[i] for i in o]
        for k in SB.FIELDS:
            cols[k].append(np.asarray(r[k], float)[o])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["landed"] = d["landed"].astype(bool)
    return d, ids


def seedset_assert():
    files = glob.glob(f"{EVAL_DIR}/*_s*_s*.json")
    seen = {}
    for f in files:
        m = re.match(r"(\w+?)_(s\d)_s(\d+)\.json$", os.path.basename(f))
        if m and m.group(1) in ARMS:
            seen.setdefault(m.group(1), set()).add((m.group(2), int(m.group(3))))
    want = {(p, s) for p in POL for s in EVS}
    for a in ARMS:
        assert seen.get(a) == want, f"seed set of {a}: {sorted(seen.get(a, []))}"


def fit_summary():
    out = {}
    for p in POL:
        for a in ("A0", "A1"):
            f = f"{FIT_DIR}/{p}/{a}.log"
            if not os.path.exists(f):
                continue
            t = open(f).read()
            g = lambda pat: re.search(pat, t)  # noqa: E731
            row = g(r"MLP\(obs \+ tilt \+ gi accum\)\s+<- gain-invariant\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)")
            rel = g(r"release frame only \((\d+) eps\).*R2 = ([-\d.]+)\s+RMSE = ([-\d.]+)")
            tr = g(r"train (\d+) frames / (\d+) eps\s+test (\d+) frames / (\d+) eps")
            lab = g(r"\|drift\| mean ([-\d.]+) m\s+p50 ([-\d.]+)\s+p90 ([-\d.]+)")
            out[f"{a}_{p}"] = dict(r2=float(row.group(1)), r2_x=float(row.group(2)), r2_y=float(row.group(3)), rmse=float(row.group(4)),
                                   rel_eps=int(rel.group(1)), rel_r2=float(rel.group(2)), rel_rmse=float(rel.group(3)),
                                   train_frames=int(tr.group(1)), train_eps=int(tr.group(2)), test_frames=int(tr.group(3)), test_eps=int(tr.group(4)),
                                   label_mean=float(lab.group(1)), label_p50=float(lab.group(2)), label_p90=float(lab.group(3)))
    return out


def label_summary():
    sys.path.insert(0, HERE)
    import ea_check
    out = {}
    for p in POL:
        for h in ("a", "b"):
            f = f"{DUMP_DIR}/{p}/v3_s1{h}.npz"
            if os.path.exists(f):
                out[f"{p}_{h}"] = ea_check.ident(f)
    return out


def main():
    seedset_assert()
    cells = {a: [load(a, p) for p in POL] for a in ARMS}
    ref = cells["L0"][0][1]
    assert all(c[1] == ref for a in ARMS for c in cells[a]), "arms / policy seeds not on the same scenarios"
    d = {a: {k: np.stack([c[0][k] for c in cells[a]]) for k in SB.FIELDS} for a in ARMS}
    rng = np.random.default_rng(RNG)
    IDX = rng.integers(0, 600, (B, 600))
    pt = {a: SB.stats(d[a]) for a in ARMS}
    bs = {a: SB.stats(d[a], IDX) for a in ARMS}
    res = {"meta": dict(B=B, rng_seed=RNG, eval_seeds=EVS, policy_seeds=POL, scenarios=600, episodes_per_arm=1800,
                        method="_stat10_boot.stats/diff; percentile 95%; scenario-cluster paired bootstrap, shared index",
                        eval_dir=EVAL_DIR),
           "arm": {a: SB.summarise(pt[a], bs[a]) for a in ARMS},
           "diff": {f"{a}-{b}": SB.diff(pt[a], bs[a], pt[b], bs[b]) for a, b in PAIRS},
           "per_policy": {}, "two_level": {}}
    for k, p in enumerate(POL):
        one = {a: {f: v[k:k + 1] for f, v in d[a].items()} for a in ARMS}
        p1 = {a: SB.stats(one[a]) for a in ARMS}
        b1 = {a: SB.stats(one[a], IDX) for a in ARMS}
        res["per_policy"][p] = {"arm": {a: SB.summarise(p1[a], b1[a]) for a in ARMS},
                                "diff": {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b]) for a, b in PAIRS}}
    r2 = np.random.default_rng(RNG + 1)
    tl = {f"{a}-{b}": {"r50": [], "r90": []} for a, b in PAIRS}
    for _ in range(2000):
        ks = r2.integers(0, 3, 3)
        ix = r2.integers(0, 600, (1, 600))
        sa = {a: SB.stats({f: v[ks] for f, v in d[a].items()}, ix) for a in ARMS}
        for a, b in PAIRS:
            tl[f"{a}-{b}"]["r50"].append(100 * (sa[a]["cep50"][0] / sa[b]["cep50"][0] - 1))
            tl[f"{a}-{b}"]["r90"].append(100 * (sa[a]["cep90"][0] / sa[b]["cep90"][0] - 1))
    res["two_level"] = {k: {m: SB.ci(res["diff"][k][m][0], np.array(v)) for m, v in t.items()} | {"B": 2000} for k, t in tl.items()}
    v = res["diff"]["A1-A0"]["r50"]
    res["decision"] = dict(value="A1-A0 relative CEP50 change %, paired 95%", ci=v,
                           branch="A1 worse (lower > 0)" if v[1] > 0 else "A1 better (upper < 0)" if v[2] < 0 else "not distinguished (interval contains 0)")
    # episode-level check against exp_065's L0 / RMR (same machine, older code, no dump flags)
    chk = {}
    for arm, old in (("L0", "L0"), ("R", "HAND")):
        same, n = 0, 0
        maxd = 0.0
        for p in POL:
            for s in EVS:
                f_old = f"{REPO}/paper/data/m4_fresh/eval/{old}_{p}_dr1.0_s{s}.json"
                if not os.path.exists(f_old):
                    continue
                a_ = json.load(open(f"{EVAL_DIR}/{arm}_{p}_s{s}.json"))["episodes"]
                b_ = json.load(open(f_old))["episodes"]
                n += 1
                same += int(a_ == b_)
                fl = lambda x: np.array([np.nan if v is None else v for v in x], float)  # noqa: E731
                ea, eb = fl(a_["release_impact_err"]), fl(b_["release_impact_err"])
                ok = np.isfinite(ea) & np.isfinite(eb)
                maxd = max(maxd, float(np.abs(ea[ok] - eb[ok]).max()) if ok.any() else 0.0)
        chk[arm] = dict(files_compared=n, files_episode_identical=same, max_abs_err_diff_m=maxd)
    res["vs_exp065"] = chk
    res["fit"] = fit_summary()
    res["labels"] = label_summary()
    json.dump(res, open(f"{HERE}/ea_stats.json", "w"), indent=1)
    md(res)


def f(v, p=3, sign=False):
    s = f"{{:{'+' if sign else ''}.{p}f}}"
    return f"{s.format(v[0])} [{s.format(v[1])}, {s.format(v[2])}]"


def md(res):
    L = ["# exp_079 (E-A) 집계 — 예측기 오차 정답 잔차", "",
         f"평가 seed {res['meta']['eval_seeds']} × 200 × 정책 seed {res['meta']['policy_seeds']} (팔당 1800 에피소드, 600 시나리오), 로컬 RTX 5070 Ti. "
         f"쌍 부트스트랩 B = {res['meta']['B']:,}, rng {res['meta']['rng_seed']}, 백분위 95% 구간, 시나리오 군집(세 정책 seed 묶음). 지표 정의는 `_stat10_boot.py`.", "",
         "## 판정 (사전 등록 0.6절)", "",
         f"- A1 − A0 착지 오차 중앙값 변화: **{f(res['decision']['ci'], 1, True)} %** → **{res['decision']['branch']}**", "",
         "## 팔별", "",
         "| 팔 | 배달률 % | 배달 시간 s | 중앙값 m | 90 백분위 m | 0.5 m 이내 % |", "|---|---|---|---|---|---|"]
    for a in ARMS:
        r = res["arm"][a]
        L.append(f"| {LABEL[a]} | {f(r['dl'], 1)} | {f(r['t'], 2)} | {f(r['cep50'])} | {f(r['cep90'])} | {f(r['s05'], 1)} |")
    L += ["", "## 차이 (쌍, * = 구간이 0을 포함하지 않음)", "",
          "| 비교 | 중앙값 변화 % | 중앙값 차 m | 90 백분위 변화 % | 0.5 m 이내 %p | 배달률 %p | 배달 시간 s | 2단계 중앙값 % |",
          "|---|---|---|---|---|---|---|---|"]
    for k, v in res["diff"].items():
        st = lambda m: "*" if v["sig"][m] else ""  # noqa: E731
        L.append(f"| {k} | {f(v['r50'], 1, True)}{st('r50')} | {f(v['d50'], 3, True)}{st('d50')} | {f(v['r90'], 1, True)}{st('r90')} | "
                 f"{f(v['ds05'], 1, True)}{st('ds05')} | {f(v['ddl'], 1, True)}{st('ddl')} | {f(v['dt'], 2, True)}{st('dt')} | {f(res['two_level'][k]['r50'], 1, True)} |")
    L += ["", "## 정책 seed별 (600 시나리오, 쌍)", "",
          "| 정책 | L0 | A0 | A1 | A2 | R | A1 − A0 % | A2 − A0 % | A0 − L0 % | A1 − L0 % | A2 − L0 % |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p, v in res["per_policy"].items():
        c = lambda a: f"{v['arm'][a]['cep50'][0]:.3f}"  # noqa: E731
        dd = lambda k: f(v["diff"][k]["r50"], 1, True) + ("*" if v["diff"][k]["sig"]["r50"] else "")  # noqa: E731
        L.append(f"| {p} | {c('L0')} | {c('A0')} | {c('A1')} | {c('A2')} | {c('R')} | {dd('A1-A0')} | {dd('A2-A0')} | {dd('A0-L0')} | {dd('A1-L0')} | {dd('A2-L0')} |")
    L += ["", "## 적합 (보류 1/3, 오프라인)", "",
          "| 적합 | 학습 에피소드 / 프레임 | 보류 $R^2$ | 낙하 프레임 $R^2$ | 낙하 프레임 RMSE m | 정답 크기 중앙값 / 90 백분위 m |", "|---|---|---|---|---|---|"]
    for k, v in res["fit"].items():
        L.append(f"| {k} | {v['train_eps']} / {v['train_frames']} | {v['r2']:.3f} | {v['rel_r2']:.3f} | {v['rel_rmse']:.3f} | {v['label_p50']:.3f} / {v['label_p90']:.3f} |")
    L += ["", "## 덤프 정답 점검 (착지 에피소드, 덤프 파일별)", "",
          "| 덤프 | 착지 에피소드 | 마지막 프레임 낙하 | 항등식 최대 오차 m | 중앙값 |e| / |a| / |m| m | corr(a, m) x / y |", "|---|---|---|---|---|---|"]
    for k, v in res["labels"].items():
        L.append(f"| {k} | {v['landed_episodes']} | {v['released_on_last_frame']} | {v['max_abs_identity_err']:.1e} | "
                 f"{v['med_e']:.3f} / {v['med_a']:.3f} / {v['med_m']:.3f} | {v['corr_a_m_x']:+.2f} / {v['corr_a_m_y']:+.2f} |")
    L += ["", "## exp_065 파일과의 에피소드 대조 (같은 컴퓨터, 이전 코드)", "", "```", json.dumps(res["vs_exp065"], indent=1), "```", ""]
    open(f"{HERE}/agg_ea.md", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
