#!/usr/bin/env python3
"""Aggregate the second-simulator rerun (exp_074, scripts/sitl/run_sitl_batch.sh) into table tab:sitl
(same rows / columns), the fixed-scenario sentence (exp_063 result A), the appendix A numbers (offline R2
of the Isaac residual on the fine-tune records, cruise pitch), and put the original server values beside.

  python3 scripts/sitl/agg_sitl.py RUNS_DIR [--server_data RESTORE/tmp] [--md out.md] [--json out.json]

RUNS_DIR holds the stage directories (gz_rand_*, gzd_rand_*, gz_ft_data, gzd_data, gz_ft, gzd_ft,
gz_eval_exp063b, pitch_*); episode files may be *.json or *.json.gz (paper/data/sitl copy).
Statistics as in exp_063 / exp_064: paired over the 50 random scenarios (seed 8), 5000 bootstrap
resamples of scenarios, percentile 95% intervals; change = median(arm) / median(base policy) - 1;
"wins" = scenarios where the arm's landing error is smaller than the base policy's. numpy only
(pyulog for the pitch, optional).
"""
import argparse, glob, gzip, json, math, os, re
import numpy as np

B = 5000
# original server values (PX4 v1.15.4, ROS 2 Humble container): exp_063 rerun result B, exp_064 result 2, tab:sitl
SERVER = {
    "match": {"L0": dict(med=0.422, mean=0.472, rms=0.563, p90=0.882, le05=70),
              "RMR": dict(med=0.259, mean=0.316, rms=0.373, p90=0.674, le05=84, chg=(-38.6, -52.2, -13.1), dmean=(-0.156, -0.242, -0.071), wins=34),
              "ft20": dict(med=0.375, mean=0.415, rms=0.477, p90=0.721, le05=70, chg=(-11.1, -27.2, 26.5), dmean=(-0.057, -0.155, 0.036), wins=25),
              "ft100": dict(med=0.291, mean=0.311, rms=0.344, p90=0.523, le05=86, chg=(-31.0, -41.3, -2.3), dmean=(-0.162, -0.244, -0.082), wins=36)},
    "drag": {"L0": dict(med=0.455, mean=0.441, rms=0.514, p90=0.834, mx=1.029, le05=54, bias=(0.07, 0.08)),
             "RMR": dict(med=0.360, mean=0.395, rms=0.440, p90=0.687, mx=1.077, le05=70, bias=(0.28, -0.01), chg=(-20.8, -37.1, 35.9), dmean=(-0.046, -0.137, 0.044), wins=30),
             "ft20": dict(med=0.308, mean=0.353, rms=0.421, p90=0.670, mx=1.019, le05=72, bias=(0.09, -0.02), chg=(-32.4, -55.8, 16.0), dmean=(-0.089, -0.187, 0.004), wins=25),
             "ft50": dict(med=0.283, mean=0.284, rms=0.319, p90=0.494, mx=0.693, le05=94, bias=(0.05, -0.01), chg=(-37.8, -56.7, 3.7), dmean=(-0.157, -0.240, -0.079), wins=38),
             "ft100": dict(med=0.227, mean=0.260, rms=0.306, p90=0.563, mx=0.699, le05=90, bias=(-0.01, -0.07), chg=(-50.0, -62.1, -20.4), dmean=(-0.181, -0.259, -0.102), wins=38)},
}
SERVER_VS_RMR = {("match", "ft100"): ((12.3, -15.9, 51.9), (-0.006, -0.067, 0.053), 26),
                 ("match", "ft20"): ((44.8, 9.0, 96.6), (0.099, 0.027, 0.175), 17),
                 ("drag", "ft20"): ((-14.7, -42.8, 11.8), (-0.043, -0.109, 0.029), 30),
                 ("drag", "ft50"): ((-21.5, -45.7, -0.1), (-0.111, -0.170, -0.052), 34),
                 ("drag", "ft100"): ((-36.9, -56.4, -16.2), (-0.136, -0.200, -0.071), 35)}
SERVER_FIXED = {"T0": dict(med=0.228, le05=100, mx=0.392), "T2": dict(med=0.234, le05=87, mx=0.541),
                "L0": dict(med=0.287, le05=83, mx=0.618), "RMR": dict(med=0.303, le05=97, mx=0.611)}
SERVER_FIXED_SCN = {"S1": (0.076, 0.103, 0.309, 0.143), "S2": (0.285, 0.216, 0.336, 0.343), "S3": (0.267, 0.188, 0.389, 0.368),
                    "W1": (0.202, 0.273, 0.301, 0.182), "W2": (0.374, 0.535, 0.281, 0.279), "W3": (0.198, 0.240, 0.181, 0.342)}
SERVER_OFFLINE = {"match": dict(r2=0.351, bias=(-0.134, -0.021), rms=0.453), "drag": dict(r2=-0.064, bias=(0.126, 0.049), rms=0.478)}
SERVER_PITCH = {"match": 3.15, "drag": 5.97, "isaac": 2.9}
ARMS = {"match": ["L0", "RMR", "ft20", "ft100"], "drag": ["L0", "RMR", "ft20", "ft50", "ft100"]}
LABEL = {"L0": "기반 정책", "RMR": "+ 잔차", "ft20": "+ 미세조정 20회", "ft50": "+ 미세조정 50회", "ft100": "+ 미세조정 100회"}
PREFIX = {"match": "gz", "drag": "gzd"}


def load(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        return json.load(f)


def episodes(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json")) + glob.glob(os.path.join(d, "*.json.gz"))):
        r = load(f)
        if "scenario" in r:
            out[(r["scenario"], r["arm"], r.get("rep", 0))] = r
    return out


def err(r):
    return r.get("impact_err") if r is not None else None


def desc(e, rs):
    e = np.asarray(e, float)
    b = np.array([[r["impact_w"][0] - r["target_w"][0], r["impact_w"][1] - r["target_w"][1]] for r in rs if r.get("impact_w")])
    return dict(n=len(e), med=float(np.median(e)), mean=float(e.mean()), rms=float(np.sqrt((e ** 2).mean())),
                p90=float(np.percentile(e, 90)), mx=float(e.max()), le05=100.0 * float((e <= 0.5).mean()),
                bias=tuple(float(x) for x in b.mean(0)) if len(b) else None)


def paired(a, b, rng):
    """a = arm, b = reference (same scenarios). -> change % [CI], mean diff [CI], wins."""
    a, b = np.asarray(a), np.asarray(b); n = len(a)
    idx = rng.integers(0, n, (B, n))
    ch = np.median(a[idx], 1) / np.median(b[idx], 1) - 1.0
    dm = (a[idx] - b[idx]).mean(1)
    pc = lambda x: (float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)))  # noqa: E731
    return dict(chg=(100 * (np.median(a) / np.median(b) - 1), *[100 * x for x in pc(ch)]),
                dmean=(float((a - b).mean()), *pc(dm)), wins=int((a < b).sum()), n=n)


def fmt_ci(t, d=1, pct=True):
    s = lambda x: f"{x:+.{d}f}"  # noqa: E731
    return f"{s(t[0])} [{s(t[1])}, {s(t[2])}]"


def scenario_params(r):
    return (round(r["heading_deg"], 6), round(r["cruise_speed"], 6), round(r["cruise_alt"], 6), round(r["marker_dist"], 6),
            tuple(round(w, 6) for w in r["wind_enu"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("--server_data", default=None, help="restored server directory with gz_ft_data / gzd_data (seed-7 L0 flights)")
    ap.add_argument("--md", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rng = np.random.default_rng(20261208)
    L = []; J = {"tab_sitl": {}, "vs_rmr": {}, "checks": {}}
    P = lambda s="": L.append(s)  # noqa: E731

    # ---------- table tab:sitl ----------
    P("## 표 tab:sitl (무작위 시나리오 50개, seed 8, 쌍 비교, 재표집 5000회) — 이 컴퓨터 / 원 서버")
    P()
    P("| 플랜트 | 행 | 착지 | CEP50 [m] | CEP90 [m] | 변화율 [%] [95% 구간] | 작은 수 | 서버 CEP50 | 서버 CEP90 | 서버 변화율 | 서버 작은 수 |")
    P("|---|---|---|---|---|---|---|---|---|---|---|")
    for plant in ("match", "drag"):
        eps = {arm: episodes(os.path.join(a.runs, f"{PREFIX[plant]}_rand_{arm}")) for arm in ARMS[plant]}
        base = {k[0]: err(r) for k, r in eps["L0"].items()}
        J["tab_sitl"][plant] = {}
        for arm in ARMS[plant]:
            rs = list(eps[arm].values())
            e = [err(r) for r in rs if err(r) is not None]
            sv = SERVER[plant][arm]
            if not e:
                P(f"| {plant} | {LABEL[arm]} | 0 | - | - | - | - | {sv['med']:.3f} | {sv['p90']:.3f} | | |"); continue
            d = desc(e, rs); d["landed"] = len(e); d["flown"] = len(rs)
            row = f"| {plant} | {LABEL[arm]} | {len(e)}/{len(rs)} | {d['med']:.3f} | {d['p90']:.3f} | "
            if arm != "L0":
                sc = sorted(s for s in base if base[s] is not None and err(eps[arm].get((s, 'RMR', 0))) is not None)
                pr = paired([err(eps[arm][(s, 'RMR', 0)]) for s in sc], [base[s] for s in sc], rng)
                d["vs_L0"] = pr
                row += f"{fmt_ci(pr['chg'])} | {pr['wins']}/{pr['n']} | {sv['med']:.3f} | {sv['p90']:.3f} | {fmt_ci(sv['chg'])} | {sv['wins']} |"
            else:
                row += f"-- | -- | {sv['med']:.3f} | {sv['p90']:.3f} | -- | -- |"
            P(row); J["tab_sitl"][plant][arm] = d
    P()
    P("### 보조 지표 (평균, RMS, 최대, ≤ 0.5 m, 평균 편차 x·y; 괄호 = 서버)")
    P()
    P("| 플랜트 | 행 | 평균 m | RMS m | 최대 m | ≤ 0.5 m % | 편차 (x, y) m | 평균 차 vs 기반 [95% 구간] |")
    P("|---|---|---|---|---|---|---|---|")
    for plant in ("match", "drag"):
        for arm, d in J["tab_sitl"][plant].items():
            sv = SERVER[plant][arm]
            b = d["bias"]; sb = sv.get("bias")
            dm = fmt_ci(d["vs_L0"]["dmean"], 3) if "vs_L0" in d else "--"
            sdm = f" ({fmt_ci(sv['dmean'], 3)})" if "dmean" in sv else ""
            smx = f" ({sv['mx']:.3f})" if "mx" in sv else ""
            P(f"| {plant} | {LABEL[arm]} | {d['mean']:.3f} ({sv['mean']:.3f}) | {d['rms']:.3f} ({sv['rms']:.3f}) | {d['mx']:.3f}{smx}"
              f" | {d['le05']:.0f} ({sv['le05']}) | "
              f"{b[0]:+.2f}, {b[1]:+.2f}{f' ({sb[0]:+.2f}, {sb[1]:+.2f})' if sb else ''} | {dm}{sdm} |")
    P()
    P("### 미세조정 vs 재학습하지 않은 잔차 (같은 플랜트, 쌍)")
    P()
    P("| 플랜트 | 비교 | 변화율 [%] [95% 구간] | 평균 차 m [95% 구간] | 작은 수 | 서버 변화율 | 서버 평균 차 | 서버 작은 수 |")
    P("|---|---|---|---|---|---|---|---|")
    for plant in ("match", "drag"):
        eps = {arm: episodes(os.path.join(a.runs, f"{PREFIX[plant]}_rand_{arm}")) for arm in ARMS[plant]}
        ref = {k[0]: err(r) for k, r in eps["RMR"].items()}
        for arm in ARMS[plant][2:]:
            sc = sorted(s for s in ref if ref[s] is not None and err(eps[arm].get((s, 'RMR', 0))) is not None)
            if not sc:
                continue
            pr = paired([err(eps[arm][(s, 'RMR', 0)]) for s in sc], [ref[s] for s in sc], rng)
            J["vs_rmr"][f"{plant}_{arm}"] = pr
            sv = SERVER_VS_RMR.get((plant, arm))
            P(f"| {plant} | {LABEL[arm]} − 잔차 | {fmt_ci(pr['chg'])} | {fmt_ci(pr['dmean'], 3)} | {pr['wins']}/{pr['n']} | "
              + (f"{fmt_ci(sv[0])} | {fmt_ci(sv[1], 3)} | {sv[2]} |" if sv else "(미보고) | | |"))
    P()
    # ---------- fixed six scenarios (result A) ----------
    fx = episodes(os.path.join(a.runs, "gz_eval_exp063b"))
    if fx:
        P("## 고정 시나리오 6개 × 5회 (회전자 항력 0; exp_063 결과 A) — 오차 중앙값 m (괄호 = 서버)")
        P()
        P("| 시나리오 | T0 | T2 | L0 | L0 + RMR |")
        P("|---|---|---|---|---|")
        J["fixed"] = {}
        for sc in sorted({k[0] for k in fx}):
            vals = []
            for i, arm in enumerate(("T0", "T2", "L0", "RMR")):
                e = [err(r) for k, r in fx.items() if k[0] == sc and k[1] == arm and err(r) is not None]
                n = sum(1 for k in fx if k[0] == sc and k[1] == arm)
                vals.append(f"{np.median(e):.3f}{'' if len(e) == n else f' ({len(e)}/{n} 착지)'} ({SERVER_FIXED_SCN[sc[:2]][i]:.3f})" if e else "-")
            P(f"| {sc} | " + " | ".join(vals) + " |")
        for arm in ("T0", "T2", "L0", "RMR"):
            rs = [r for k, r in fx.items() if k[1] == arm]
            e = [err(r) for r in rs if err(r) is not None]
            if e:
                d = desc(e, rs); d["landed"] = len(e); d["flown"] = len(rs); J["fixed"][arm] = d
        P("| 전체 | " + " | ".join(f"{J['fixed'][x]['med']:.3f} ({SERVER_FIXED[x]['med']:.3f})" for x in ("T0", "T2", "L0", "RMR") if x in J["fixed"]) + " |")
        P("| ≤ 0.5 m % | " + " | ".join(f"{J['fixed'][x]['le05']:.0f} ({SERVER_FIXED[x]['le05']})" for x in ("T0", "T2", "L0", "RMR") if x in J["fixed"]) + " |")
        P("| 최대 m | " + " | ".join(f"{J['fixed'][x]['mx']:.3f} ({SERVER_FIXED[x]['mx']:.3f})" for x in ("T0", "T2", "L0", "RMR") if x in J["fixed"]) + " |")
        P("| 착지 | " + " | ".join(f"{J['fixed'][x]['landed']}/{J['fixed'][x]['flown']}" for x in ("T0", "T2", "L0", "RMR") if x in J["fixed"]) + " |")
        P()

    # ---------- appendix A: offline R2, cruise pitch ----------
    P("## 부록 A 수치")
    P()
    J["offline"] = {}
    for plant in ("match", "drag"):
        f = os.path.join(a.runs, f"{PREFIX[plant]}_ft", "finetune.log")
        if os.path.exists(f):
            t = open(f).read()
            m = re.search(r"mean \[([-\d. ]+)\] m, rms ([\d.]+) m; Isaac RMR at release: R2 ([-\d.]+)", t)
            if m:
                bx, by = map(float, m.group(1).split()); rms, r2 = float(m.group(2)), float(m.group(3))
                J["offline"][plant] = dict(r2=r2, bias=(bx, by), rms=rms)
                s = SERVER_OFFLINE[plant]
                P(f"- {plant}: 미세조정 기록 100회에 잔차를 그대로 적용한 결정계수 **{r2:.3f}** (서버 {s['r2']:.3f}); "
                  f"기반 정책 착지 편차 평균 ({bx:+.3f}, {by:+.3f}) m, RMS {rms:.3f} m (서버 ({s['bias'][0]:+.3f}, {s['bias'][1]:+.3f}), {s['rms']:.3f})")
            for line in t.splitlines():
                if line.startswith("N="):
                    P(f"  - {line.strip()}")
    J["pitch"] = {}
    for plant in ("match", "drag"):
        u = os.path.join(a.runs, f"pitch_{plant}", "S1_straight_L0_r0.ulg")
        rj = [f for f in glob.glob(os.path.join(a.runs, f"pitch_{plant}", "S1_straight_L0_r0.json*"))]
        if os.path.exists(u) and rj:
            try:
                from pyulog import ULog
            except ImportError:
                P("- 순항 피치: pyulog 없음"); break
            th = load(rj[0])["handoff_sim_t"]
            att = ULog(u, ["vehicle_attitude"]).get_dataset("vehicle_attitude").data
            t = att["timestamp"] * 1e-6; w, x, y, z = (att[f"q[{i}]"] for i in range(4))
            pitch = -np.degrees(np.arcsin(np.clip(2 * (w * y - z * x), -1, 1)))
            m = (t > th - 2.0) & (t < th)
            J["pitch"][plant] = float(pitch[m].mean())
            P(f"- 순항 피치 ({plant}, S1 4.0 m/s·7 m, 인수인계 직전 2 s 평균, 기수 내림 +): **{pitch[m].mean():.2f}°** (서버 {SERVER_PITCH[plant]:.2f}°; Isaac 약 {SERVER_PITCH['isaac']}°)")
    P()

    # ---------- timing ----------
    # ---------- verdicts J1-J7 (35_advisor_decision_r4.md 5.2 + 11.1 (da); fixed before the aggregation) ----------
    T = J["tab_sitl"]; V = J["vs_rmr"]; FX = J.get("fixed", {}); OF = J.get("offline", {}); PI = J.get("pitch", {})
    ver = {}
    try:
        c = T["match"]["RMR"]["vs_L0"]["chg"]; ver["J1"] = dict(holds=c[2] < 0, ci=c, edge=c[2], dagger=abs(c[2]) < 5.0,
            rule="정합 플랜트, + 잔차의 구간 상한 < 0")
    except KeyError: pass
    try:
        c = T["drag"]["RMR"]["vs_L0"]["chg"]; e = c[1] if abs(c[1]) < abs(c[2]) else c[2]
        ver["J2"] = dict(holds=c[1] < 0 < c[2], ci=c, edge=e, dagger=abs(e) < 5.0, rule="기본 회전자 항력, + 잔차의 구간이 0 포함")
    except KeyError: pass
    try:
        c = T["drag"]["ft100"]["vs_L0"]["chg"]; ver["J3"] = dict(holds=c[2] < 0, ci=c, edge=c[2], dagger=abs(c[2]) < 5.0,
            rule="기본 회전자 항력, + 미세조정 100회의 구간 상한 < 0")
    except KeyError: pass
    try:
        c = V["match_ft20"]["chg"]; ver["J4"] = dict(holds=c[1] > 0, ci=c, edge=c[1], dagger=abs(c[1]) < 5.0,
            rule="정합 플랜트, 미세조정 20회 − 잔차(쌍)의 구간 하한 > 0")
    except KeyError: pass
    if all(k in FX for k in ("T0", "T2", "L0", "RMR")):
        m = {k: FX[k]["med"] for k in FX}
        ver["J5"] = dict(holds=max(m["T0"], m["T2"]) < min(m["L0"], m["RMR"]), vals=m,
                         rule="고정 6 × 5: 근접 저속 낙하와 등속 통과의 중앙값이 둘 다 기반 정책과 잔차보다 작다")
    if "match" in OF and "drag" in OF:
        ver["J6"] = dict(holds=OF["match"]["r2"] > OF["drag"]["r2"], vals=(OF["match"]["r2"], OF["drag"]["r2"]),
                         rule="결정계수: 정합 > 기본 항력")
    if "match" in PI and "drag" in PI:
        ver["J7"] = dict(holds=PI["drag"] > PI["match"] and abs(PI["match"] - SERVER_PITCH["isaac"]) < abs(PI["drag"] - SERVER_PITCH["isaac"]),
                         vals=(PI["drag"], PI["match"]), rule="순항 피치: 기본 항력 > 정합, 정합이 학습 시뮬레이터(약 2.9°)에 더 가깝다")
    J["verdicts"] = ver
    P("## 판정 J1–J7 (35번 5.2절·11.1절 다; 서버 원 결과는 모두 성립)")
    P()
    P("| 코드 | 판정 | 값 | 성립 | † (판정 구간 끝이 0에서 5%p 안) |")
    P("|---|---|---|---|---|")
    for k in ("J1", "J2", "J3", "J4", "J5", "J6", "J7"):
        v = ver.get(k)
        if v is None:
            P(f"| {k} | (자료 없음) | | | |"); continue
        if "ci" in v:
            val = fmt_ci(v["ci"]); dg = "†" if v["dagger"] else "아님"
        elif k == "J5":
            val = ", ".join(f"{a} {v['vals'][a]:.3f}" for a in ("T0", "T2", "L0", "RMR")); dg = "(점 비교)"
        else:
            val = f"{v['vals'][0]:.3f} 대 {v['vals'][1]:.3f}"; dg = "(점 비교)"
        P(f"| {k} | {v['rule']} | {val} | **{'성립' if v['holds'] else '뒤집힘'}** | {dg} |")
    flipped = [k for k, v in ver.items() if not v["holds"]]
    if len(ver) == 7:
        br = ("갈래 밖(J1·J2 함께 뒤집힘)" if {"J1", "J2"} <= set(flipped) else
              "S-일치" if not flipped else "S-불일치: " + ", ".join(sorted(flipped)))
        P(); P(f"갈래: **{br}**"); J["branch"] = br
    P()

    P("## 실행 시간 (에피소드별; 실시간 비율 ≈ 착지 시뮬 시각 / 착지까지 벽시계)")
    P()
    P("| 단계 | 비행 | 착지 | 벽시계 중앙값 s | 실시간 비율 중앙값 [최소] | 바람 설정 확인 (구독자 2) |")
    P("|---|---|---|---|---|---|")
    J["timing"] = {}
    for d in sorted(glob.glob(os.path.join(a.runs, "*"))):
        ep = episodes(d) if os.path.isdir(d) else {}
        if not ep:
            continue
        rs = list(ep.values())
        ws = [r["wall_s"] for r in rs if r.get("wall_s")]
        rt = [r["land_sim_t"] / r["wall_to_result_s"] for r in rs if r.get("land_sim_t") and r.get("wall_to_result_s")]
        nl = sum(1 for r in rs if err(r) is not None)
        # wind audit from the launch logs (not in the paper/data copy): "WIND_SET x=.. y=.. subscribers=N"
        wa = None
        logs = [os.path.join(d, f"{r['tag']}.log") for r in rs]
        if all(os.path.exists(f) for f in logs):
            ok = sum(1 for f in logs if re.search(r"WIND_SET .*subscribers=([2-9])", open(f, errors="ignore").read()))
            wa = f"{ok}/{len(logs)}"
        J["timing"][os.path.basename(d)] = dict(n=len(rs), landed=nl, wall_med=float(np.median(ws)) if ws else None,
                                                rtf_med=float(np.median(rt)) if rt else None, rtf_min=float(min(rt)) if rt else None,
                                                wind_set=wa)
        P(f"| {os.path.basename(d)} | {len(rs)} | {nl} | {np.median(ws):.1f} | {np.median(rt):.2f} [{min(rt):.2f}] | {wa or '-'} |" if rt else
          f"| {os.path.basename(d)} | {len(rs)} | {nl} | - | - | {wa or '-'} |")
    P()

    # ---------- same scenarios, server vs this machine (seed-7 L0 records) ----------
    if a.server_data:
        P("## 같은 시나리오의 기반 정책 단독 비행: 원 서버(v1.15.4) 대 이 컴퓨터(v1.16.2) — 미세조정 기록(seed 7, 100개)")
        P()
        P("| 플랜트 | 쌍 | 시나리오 일치 | 서버 중앙값 m | 이 컴퓨터 중앙값 m | 차(이 컴퓨터 − 서버) 중앙값 [95% 구간] | 시나리오별 절대 차 중앙값 m | 서버 편차 (x, y) | 이 컴퓨터 편차 (x, y) |")
        P("|---|---|---|---|---|---|---|---|---|")
        J["server_vs_local"] = {}
        for plant in ("match", "drag"):
            sv = episodes(os.path.join(a.server_data, f"{PREFIX[plant]}{'_ft' if plant == 'match' else ''}_data"))
            lo = episodes(os.path.join(a.runs, f"{PREFIX[plant]}{'_ft' if plant == 'match' else ''}_data"))
            sc = sorted(set(k for k in sv if err(sv[k]) is not None) & set(k for k in lo if err(lo[k]) is not None))
            if not sc:
                continue
            same = all(scenario_params(sv[k]) == scenario_params(lo[k]) for k in sc)
            es, el = np.array([err(sv[k]) for k in sc]), np.array([err(lo[k]) for k in sc])
            dd = el - es; idx = rng.integers(0, len(sc), (B, len(sc)))
            md = np.median(el[idx], 1) - np.median(es[idx], 1)
            bs = desc(es, [sv[k] for k in sc])["bias"]; bl = desc(el, [lo[k] for k in sc])["bias"]
            J["server_vs_local"][plant] = dict(n=len(sc), same_params=same, server_med=float(np.median(es)), local_med=float(np.median(el)),
                                               dmed=(float(np.median(el) - np.median(es)), float(np.percentile(md, 2.5)), float(np.percentile(md, 97.5))),
                                               abs_diff_med=float(np.median(np.abs(dd))), corr=float(np.corrcoef(es, el)[0, 1]),
                                               server_bias=bs, local_bias=bl)
            g = J["server_vs_local"][plant]
            P(f"| {plant} | {len(sc)} | {'예' if same else '아니오'} | {g['server_med']:.3f} | {g['local_med']:.3f} | {fmt_ci(g['dmed'], 3)} | "
              f"{g['abs_diff_med']:.3f} (상관 {g['corr']:.2f}) | {bs[0]:+.3f}, {bs[1]:+.3f} | {bl[0]:+.3f}, {bl[1]:+.3f} |")
        P()

    txt = "\n".join(L)
    print(txt)
    if a.md:
        open(a.md, "w").write(txt + "\n")
    if a.json:
        json.dump(J, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
