"""exp_082 (E-E) aggregation. CPU: ~/yoonho_ws/env_isaaclab/bin/python ee_agg.py [EVAL_DIR]
Scenario-synced evaluation, conditions F W B D N NW (slot = scenario; every condition shares the 600 scenarios).
Arms per condition: L0, R (abl9 RMR), A1 (exp_079 predictor-error label); F + A0 (exp_079 proposed-label refit);
NW, W + A0c / A1c (refit on that condition's dumps); W + A3Cc (A1c x (1 - k) from the W dumps).
Statistics (0.4 / 0.8): _stat10_boot.stats/diff, scenario-cluster paired percentile bootstrap, B = 10,000, rng 20261212,
one resample-index matrix for every condition and arm; Delta_X = (R - L0 | X) - (R - L0 | N).
Exploratory k / slopes per condition with exp_080's two-stage method (e0_agg), B_k = 2,000 of the same rows.
Writes agg_ee.md, ee_stats.json."""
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
sys.path.insert(0, f"{REPO}/paper/data/e0")
import e0_agg as E0  # noqa: E402
sys.argv = _argv

OUT = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
EV = sys.argv[1] if len(sys.argv) > 1 else f"{OUT}/ee/eval"
EVS, POL = (6000, 7000, 8000), ("s1", "s2", "s4")
B, RNG, BK = 10_000, 20261212, 2_000
COND = ("F", "W", "B", "D", "N", "NW")
ARMS = {"F": ("L0", "R", "A1", "A0"), "W": ("L0", "R", "A1", "A0c", "A1c", "A3Cc"), "B": ("L0", "R", "A1"),
        "D": ("L0", "R", "A1"), "N": ("L0", "R", "A1"), "NW": ("L0", "R", "A1", "A0c", "A1c")}
CNAME = {"F": "F 전체", "W": "W 바람만", "B": "B 화물만", "D": "D 지연만", "N": "N 외란 없음", "NW": "NW 바람 끔(화물·지연)"}
ANAME = {"L0": "기반 정책", "R": "R 제안 잔차(고정)", "A1": "A1 예측기 오차(고정)", "A0": "A0 제안 정답 재적합(F 덤프)",
         "A0c": "A0^c 제안 정답 재적합(그 조건)", "A1c": "A1^c 예측기 오차 재적합(그 조건)", "A3Cc": "A3C^W 예측기 오차 × (1−k)"}
NONERR = ("scn_spawn_x", "scn_spawn_y", "scn_spawn_z", "scn_target_x", "scn_target_y", "scn_vel0_x", "scn_vel0_y",
          "scn_cruise_yaw", "scn_d0")
ERR = {"wind": ("scn_wind_x", "scn_wind_y"), "bc": ("payload_bc_scale",), "dl": ("release_delay",)}
ON = {"F": "wind bc dl", "W": "wind", "B": "bc", "D": "dl", "N": "", "NW": "bc dl"}


def load(c, a):
    keys = SB.FIELDS + NONERR + sum(ERR.values(), ())
    out = {k: [] for k in keys}
    for p in POL:
        row = {k: [] for k in keys}
        for s in EVS:
            j = json.load(open(f"{EV}/{c}_{a}_{p}_s{s}.json"))
            assert j["meta"]["seed"] == s and j["meta"].get("scenario_sync"), (c, a, p, s)
            r = j["episodes"]
            assert sorted(r["slot"]) == list(range(200)), (c, a, p, s)
            o = np.argsort(r["slot"])
            for k in keys:
                row[k].append(np.array([np.nan if v is None else v for v in r[k]], float)[o])
        for k in keys:
            out[k].append(np.concatenate(row[k]))
    d = {k: np.stack(v) for k, v in out.items()}
    d["landed"] = d["landed"].astype(bool)
    return d


def checks(D):
    ref = D["F"]["L0"]
    res = {}
    for c in COND:
        for a, d in D[c].items():
            assert all(np.array_equal(d[k], ref[k]) for k in NONERR), (c, a, "non-error scenario fields")
            for f, ks in ERR.items():
                same = all(np.array_equal(d[k], ref[k]) for k in ks)
                if f in ON[c].split():
                    assert same, (c, a, f, "factor on but differs from F")
                else:
                    assert not same and all(len(np.unique(d[k])) == 1 for k in ks), (c, a, f, "factor off but varies")
        res[c] = "ok"
    return res


def r50(bs_a, bs_b):
    return 100 * (bs_a["cep50"] / bs_b["cep50"] - 1)


def kslopes(c, arms, IDX):
    E0.ARMS, E0.EVAL_DIR = tuple(f"{c}_{a}" for a in arms), EV
    raw = E0.load()
    Dk = {a: raw[f"{c}_{a}"] for a in arms}

    def one(idx):
        a1 = E0.analysis1(Dk, idx)
        coefs = {k: a1[k][2] for k in E0.COMP}
        r = {f"k_{k}": a1[k][0] for k in E0.COMP} | {f"r2_{k}": a1[k][1] for k in E0.COMP}
        for arm in arms:
            s = E0.slope_e_on_mhat(Dk, arm, idx, coefs)
            r |= {f"s_{arm}_{k}": s[k] for k in E0.COMP}
        return r
    pt = one(np.arange(600))
    bs = {k: [] for k in pt}
    for b in range(BK):
        for k, v in one(IDX[b]).items():
            bs[k].append(v)
    return {k: SB.ci(pt[k], np.array(v)) for k, v in bs.items()}


def main():
    D = {c: {a: load(c, a) for a in ARMS[c]} for c in COND}
    chk = checks(D)
    IDX = np.random.default_rng(RNG).integers(0, 600, (B, 600))
    PT = {c: {a: SB.stats(d) for a, d in D[c].items()} for c in COND}
    BS = {c: {a: SB.stats(d, IDX) for a, d in D[c].items()} for c in COND}
    res = {"meta": dict(eval_dir=EV, B=B, rng=RNG, B_k=BK, checks=chk), "arm": {}, "diff": {}, "delta": {}, "per_policy": {}}
    pairs = {c: [("R", "L0"), ("A1", "L0"), ("A1", "R")] for c in COND}
    pairs["F"] += [("A0", "L0"), ("A1", "A0"), ("A0", "R")]
    for c in ("NW", "W"):
        pairs[c] += [("A0c", "L0"), ("A1c", "L0"), ("A0c", "A1c"), ("A0c", "R"), ("A1c", "A1")]
    pairs["W"] += [("A3Cc", "A0c"), ("A3Cc", "L0"), ("A3Cc", "A1c")]
    for c in COND:
        res["arm"][c] = {a: SB.summarise(PT[c][a], BS[c][a]) for a in ARMS[c]}
        res["diff"][c] = {f"{a}-{b}": SB.diff(PT[c][a], BS[c][a], PT[c][b], BS[c][b]) for a, b in pairs[c]}
        res["per_policy"][c] = {}
        for k, p in enumerate(POL):
            one = {a: {f: v[k:k + 1] for f, v in D[c][a].items()} for a in ARMS[c]}
            p1 = {a: SB.stats(one[a]) for a in ARMS[c]}
            b1 = {a: SB.stats(one[a], IDX) for a in ARMS[c]}
            res["per_policy"][c][p] = {f"{a}-{b}": SB.diff(p1[a], b1[a], p1[b], b1[b])["r50"] for a, b in pairs[c]}
    rN = r50(BS["N"]["R"], BS["N"]["L0"])
    pN = r50(PT["N"]["R"], PT["N"]["L0"])[0]
    for c in ("W", "B", "D", "F", "NW"):
        res["delta"][c] = SB.ci(r50(PT[c]["R"], PT[c]["L0"])[0] - pN, r50(BS[c]["R"], BS[c]["L0"]) - rN)
    # 0.6 classification (fixed model R, auxiliary) and 0.8 (5) primary branch
    cls = {}
    for c in ("B", "D", "NW"):
        d, dl = res["diff"][c]["R-L0"]["r50"], res["delta"][c]
        cls[c] = "해롭다" if d[1] > 0 else ("뚜렷한 감소" if d[2] < 0 and dl[2] < 0 else "s=0 수준")
    w = res["diff"]["W"]["R-L0"]["r50"]
    cls["W_large"] = bool(w[2] < 0 and res["delta"]["W"][2] < 0)
    res["class"] = cls
    a01, a0l = res["diff"]["NW"]["A0c-A1c"]["r50"], res["diff"]["NW"]["A0c-L0"]["r50"]
    res["branch_P1"] = "(가)" if a01[2] < 0 and a0l[2] < 0 else ("(다)" if a01[1] > 0 else "(나)")
    res["kslopes"] = {}
    for c in COND:
        try:
            res["kslopes"][c] = kslopes(c, ARMS[c], IDX)
        except Exception as ex:  # noqa: BLE001
            res["kslopes"][c] = {"error": repr(ex)}
    json.dump(res, open(f"{HERE}/ee_stats.json", "w"), indent=1)
    md(res)


def md(r):
    f3 = lambda v: f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"  # noqa: E731
    fs = lambda v: f"{v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]" + ("\\*" if v[1] > 0 or v[2] < 0 else "")  # noqa: E731
    L = ["# exp_082 (E-E) 오차원 분해 집계", "",
         f"동기 평가 600 시나리오 × 정책 3(s1/s2/s4), 시나리오 군집 쌍 부트스트랩 B = {r['meta']['B']}, rng {r['meta']['rng']}, "
         "모든 조건·팔이 같은 재표집 인덱스. 변화율 = 중앙값 변화 %(\\* = 95% 구간이 0을 포함하지 않음).", "",
         f"외란 분리 확인: {r['meta']['checks']}", "", "## 조건별 팔", "",
         "| 조건 | 팔 | 중앙값 (m) | 90 백분위 (m) | 배달률 (%) | 배달 시간 (s) |", "|---|---|---|---|---|---|"]
    for c in COND:
        for a, v in r["arm"][c].items():
            L.append(f"| {CNAME[c]} | {ANAME[a]} | {f3(v['cep50'])} | {f3(v['cep90'])} | {v['dl'][0]:.1f} | {v['t'][0]:.2f} |")
    L += ["", "## 쌍 비교 (중앙값 변화 %, 90 백분위 변화 %, 정책별 중앙값 변화 s1 / s2 / s4)", "",
          "| 조건 | 비교 | 중앙값 | 90 백분위 | 배달률 차 (%p) | s1 | s2 | s4 |", "|---|---|---|---|---|---|---|---|"]
    for c in COND:
        for k, v in r["diff"][c].items():
            pp = [r["per_policy"][c][p][k][0] for p in POL]
            L.append(f"| {CNAME[c]} | {k} | {fs(v['r50'])} | {fs(v['r90'])} | {v['ddl'][0]:+.1f} | " + " | ".join(f"{x:+.1f}" for x in pp) + " |")
    L += ["", "## 외란 없음 대비 Δ (R − L0 변화율 차, %p)", "", "| 조건 | Δ |", "|---|---|"]
    L += [f"| {CNAME[c]} | {fs(v)} |" for c, v in r["delta"].items()]
    L += ["", f"분류(0.6, 고정 모형 R): {r['class']}", "", f"**주 판정(0.8 (5), NW): 갈래 {r['branch_P1']}**", "",
          "## 탐색적: 조건별 상쇄 비율 k와 기울기 s (L0 1단계 R² < 0.3이면 해석하지 않음)", ""]
    for c, v in r["kslopes"].items():
        if "error" in v:
            L.append(f"- {CNAME[c]}: 계산 불가 ({v['error'][:80]})")
            continue
        s = ", ".join(f"{k} {x[0]:+.3f} [{x[1]:+.3f}, {x[2]:+.3f}]" for k, x in v.items())
        L.append(f"- {CNAME[c]}: {s}")
    open(f"{HERE}/agg_ee.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
