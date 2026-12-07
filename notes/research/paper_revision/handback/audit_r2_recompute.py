"""감사 r2 (25b_number_audit_r2.md): r2 원고(2단, 12쪽)의 수치를 paper/data/ 의 원자료에서 다시 계산해 대조한다. CPU 수십 초.

실행: ~/yoonho_ws/env_isaaclab/bin/python notes/research/paper_revision/handback/audit_r2_recompute.py
아무 파일도 쓰지 않는다(paper/data 의 집계 스크립트를 실행하면 출력 파일을 덮어쓰므로, 같은 정의를 여기서 다시 구현한다).

절
  (A) 표 II 쌍 묶음·본문(m4_fresh/m4_stats.json)          (B) 표 II 기준선·표 VI·본문(r1_ext/r1_ext_stats.json)
  (C) 기준선 보조 수치 재계산(r1exp/eval)                 (D) 표 IX 기준선 행·공통 실패 시나리오 재계산(r1exp/eval)
  (E) 표 IX 학습 팔·쌍 차이·그림 7 재계산(m4_fresh/eval)  (F) 그림 6과 "언제" 본문(stat10/stats.json)
  (G) 표 VII(stat10 cross, xfer/xfer_ci.json)              (H) 부록 표 A2(abl_ci/ablation_ci.json variants)
  (I) 학습 곡선·학습 시간(train_curves/train_curves.json)  (J) 구 seed 제거 실험 값(abl_ci)
  (K) 상수 편향 벡터 크기(exp_066 결과 3의 벡터)            (L) Dryden 척도 L_u(8 m), tau
"""
import json, os, math
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
PD = os.path.join(ROOT, "paper", "data")
NBAD = []


def J(*p):
    return json.load(open(os.path.join(PD, *p)))


def chk(label, got, want, tol):
    """got: 계산값, want: 원고 값, tol: 허용 반올림 폭"""
    ok = abs(got - want) <= tol + 1e-12
    if not ok:
        NBAD.append((label, got, want))
    print(f"  [{'OK' if ok else 'XX'}] {label}: 원고 {want} / 계산 {got:.4f}")
    return ok


def ci(label, v, want, nd=1):
    tol = 0.5 * 10 ** (-nd)
    for nm, g, w in zip(("점", "하", "상"), v, want):
        chk(f"{label} {nm}", g, w, tol)


# ---------------------------------------------------------------- (A)
print("(A) 표 II 쌍 묶음, 본문 05:127-130 (m4_fresh/m4_stats.json, 새 seed 6000-8000, 로컬)")
M = J("m4_fresh", "m4_stats.json")
N = M["new_local"]
assert N["eval_seeds"] == [6000, 7000, 8000]
for arm, want in (("L0", (97.9, 6.17, 0.347, 0.866, 68.2)), ("RMR", (97.9, 6.18, 0.213, 0.475, 89.4))):
    a = N["arm"][arm]
    for k, w, nd in zip(("dl", "t", "cep50", "cep90", "s05"), want, (1, 2, 3, 3, 1)):
        chk(f"{arm} {k}", a[k][0], w, 0.5 * 10 ** (-nd))
d = N["diff"]["RMR-L0"]
ci("RMR-L0 r50", d["r50"], (-38.6, -43.0, -35.6))
ci("RMR-L0 r90", d["r90"], (-45.1, -47.9, -41.0))
ci("RMR-L0 ds05", d["ds05"], (21.2, 18.6, 23.9))
ci("RMR-L0 ddl", d["ddl"], (0.0, 0.0, 0.0))
ci("RMR-L0 dt", d["dt"], (0.01, -0.00, 0.02), nd=2)
print("  정책 seed별:", {k: round(v["RMR-L0"]["r50"][0], 1) if "RMR-L0" in v else None for k, v in N["per_l0"].items()} if isinstance(N["per_l0"], dict) else N["per_l0"])
print("  평가 seed별:", {k: round(v["RMR-L0"]["r50"][0], 1) for k, v in N["per_eval"].items()})
print("  2단계:", N["two_level_RMR-L0"])
print("  새-구:", json.dumps(M["new_minus_old"])[:400])
print("  로컬 대 서버:", json.dumps(M["local_vs_server"])[:600])
for st in ("old_local", "old_server"):
    print(f"  {st} RMR-L0 r50 {M[st]['diff']['RMR-L0']['r50'][0]:.2f}, RMR-GRU r50 {M[st]['diff']['RMR-GRU']['r50'][0]:.2f}, "
          f"L0 cep50 {M[st]['arm']['L0']['cep50'][0]:.4f}, RMR {M[st]['arm']['RMR']['cep50'][0]:.4f}, GRU {M[st]['arm']['GRU']['cep50'][0]:.4f}")
print(f"  new RMR-GRU r50 {N['diff']['RMR-GRU']['r50']}")

# ---------------------------------------------------------------- (B)
print("\n(B) 표 II 기준선, 표 VI, 본문 (r1_ext/r1_ext_stats.json)")
R = J("r1_ext", "r1_ext_stats.json")["A"]
B = R["base_new"]
print("  기준선 공유 시나리오(학습 팔):", B["shared_with_learned"], " 기준선끼리 정렬:", B["aligned_among"])
TAB2 = {"T0": (5.31, 91.2, 8.09, 0.495, 0.962, 46.3), "T0fix_r0.3_v0.3": (5.31, 89.0, 9.57, 0.361, 0.914, 59.7),
        "T2v1.0": (5.31, 91.0, 8.61, 0.391, 0.898, 58.2), "T2v1.5": (5.32, 91.3, 7.23, 0.394, 0.960, 58.5),
        "T2v2.5": (5.33, 91.7, 6.20, 0.761, 1.439, 25.3)}
for arm, w in TAB2.items():
    a = B["arm"][arm]
    chk(f"{arm} 고도(중앙값)", a["alt_med"], w[0], 0.005)
    for k, ww, nd in zip(("dl", "t", "cep50", "cep90", "s05"), w[1:], (1, 2, 3, 3, 1)):
        chk(f"{arm} {k}", a[k][0], ww, 0.5 * 10 ** (-nd))
print("  기준선 고도 평균:", {k: round(B["arm"][k]["alt"][0], 3) for k in TAB2})
dd = B["diff"]
key = [k for k in dd if k.startswith("T0fix_r0.3_v0.3-T0")][0]
ci("근접 저속 낙하 수정-기존 r50", dd[key]["r50"], (-26.9, -31.0, -20.0))
ci("근접 저속 낙하 수정-기존 ddl", dd[key]["ddl"], (-2.2, -3.5, -1.2))
ci("근접 저속 낙하 수정-기존 dt", dd[key]["dt"], (1.48, 1.32, 1.65), nd=2)
S1 = R["s1"]
TAB6 = {"L0": (0.347, 0.866), "RMR": (0.213, 0.475), "CONST": (0.354, 0.844), "DRIFT_g1": (0.348, 0.800),
        "DRIFT_g0.5": (0.274, 0.600), "TRUEW": (0.261, 0.574), "OBSPATH": (0.218, 0.481), "GATE": (0.334, 0.828),
        "OBS": (0.282, 0.637), "GRU": (0.237, 0.509), "N300": (0.272, 0.638), "N1000": (0.224, 0.496)}
for arm, (c5, c9) in TAB6.items():
    chk(f"표 VI {arm} cep50", S1["arm"][arm]["cep50"][0], c5, 0.0005)
    chk(f"표 VI {arm} cep90", S1["arm"][arm]["cep90"][0], c9, 0.0005)
print("  diff keys:", list(S1["diff"].keys())[:60])
TAB6D = {"CONST-L0": (2.2, -2.2, 5.5), "DRIFT_g1-L0": (0.4, -6.6, 6.7), "DRIFT_g0.5-L0": (-20.9, -26.2, -17.4),
         "TRUEW-L0": (-24.6, -29.7, -20.9), "OBSPATH-L0": (-37.1, -41.4, -33.9), "GATE-L0": (-3.6, -7.6, -1.8),
         "OBS-L0": (-18.8, -23.5, -14.2), "GRU-L0": (-31.5, -36.2, -27.9), "N300-L0": (-21.5, -27.1, -17.6),
         "N1000-L0": (-35.3, -39.7, -31.8), "RMR-L0": (-38.6, -43.0, -35.6),
         "CONST-RMR": (66.4, 57.7, 77.5), "DRIFT_g1-RMR": (63.5, 56.4, 73.8), "DRIFT_g0.5-RMR": (28.7, 22.7, 35.1),
         "TRUEW-RMR": (22.9, 17.3, 29.4), "OBSPATH-RMR": (2.5, -0.4, 6.1), "GATE-RMR": (57.0, 48.4, 66.8),
         "OBS-RMR": (32.3, 26.7, 40.6), "GRU-RMR": (11.5, 6.5, 17.2), "N300-RMR": (27.8, 21.8, 34.2),
         "N1000-RMR": (5.4, 1.2, 10.5), "L0-RMR": (62.9, 55.1, 75.6),
         "DRIFT_g0.5-DRIFT_g1": (-21.2, -25.6, -18.0), "TRUEW-DRIFT_g0.5": (-4.6, -7.9, -0.6)}
for k, w in TAB6D.items():
    if k in S1["diff"]:
        ci(f"표 VI/본문 {k} r50", S1["diff"][k]["r50"], w)
    else:
        print(f"  [??] {k} 없음")
ci("DRIFT_g1-L0 r90", S1["diff"]["DRIFT_g1-L0"]["r90"], (-7.6, -15.6, 1.2))
print("  gain_share:", json.dumps(S1["gain_share"])[:900])
print("  per_l0 DRIFT_g1-L0:", {s: [round(x, 1) for x in v["DRIFT_g1-L0"]["r50"]] for s, v in S1["per_l0"].items() if "DRIFT_g1-L0" in v})
S0 = R["s0"]
print("  s0 diff:", {k: [round(x, 1) for x in v["r50"]] for k, v in S0["diff"].items()})
print("  RMR-L0 행 구간 비교: m4_stats", [round(x, 2) for x in N["diff"]["RMR-L0"]["r50"]], " r1_ext", [round(x, 2) for x in S1["diff"]["RMR-L0"]["r50"]])
print("  배달률·시간 범위(표 VI 전 행):", min(S1["arm"][a]["dl"][0] for a in TAB6), max(S1["arm"][a]["dl"][0] for a in TAB6),
      min(S1["arm"][a]["t"][0] for a in TAB6), max(S1["arm"][a]["t"][0] for a in TAB6))
HV = R["hover_val"]["hover"]
print("  문턱 선택(검증 seed 1000):", json.dumps(HV)[:1200])

# ---------------------------------------------------------------- (C)
print("\n(C) 기준선 보조 수치 재계산 (r1_ext/r1exp/eval, 새 seed)")
EV = os.path.join(PD, "r1_ext", "r1exp", "eval")
SEEDS = (6000, 7000, 8000)
G = 9.81


def cat(arm, field, cond="dr1.0"):
    return np.concatenate([np.asarray(json.load(open(os.path.join(EV, f"{arm}_{cond}_s{s}.json")))["episodes"][field], float) for s in SEEDS])


for arm, wv, wc in (("T0", 0.52, 0.58), ("T0fix_r0.3_v0.3", 0.22, 0.25)):
    v, vz, h, dl, land = (cat(arm, k) for k in ("release_speed_xy", "release_vz", "release_alt", "release_delay", "landed"))
    m = land > 0.5
    tf = (vz + np.sqrt(np.maximum(vz ** 2 + 2 * G * h, 0))) / G
    chk(f"{arm} 낙하 수평 속도 중앙값", float(np.median(v[m])), wv, 0.005)
    chk(f"{arm} 운반 거리 중앙값", float(np.median((v * (dl + tf))[m])), wc, 0.005)
am, land = cat("T2v2.5", "aim_err_min"), cat("T2v2.5", "landed") > 0.5
chk("T2v2.5 최소 예측 거리 중앙값(착지)", float(np.nanmedian(am[land])), 0.60, 0.005)
print(f"  (유한값 전체 {np.nanmedian(am[np.isfinite(am)]):.3f})")

# ---------------------------------------------------------------- (D)
print("\n(D) 표 IX 기준선 행과 공통 미배달 (r1exp/eval)")
ARMS5 = ("T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5")
rows = {}
labels = None
for arm in ARMS5:
    rr = {}
    for s in SEEDS:
        dj = json.load(open(os.path.join(EV, f"{arm}_dr1.0_s{s}.json")))
        e, labels = dj["episodes"], dj["cause_labels"]
        key = list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))
        assert len(set(key)) == 200
        for i, k in enumerate(key):
            rr[(s,) + k] = (bool(e["landed"][i]), labels[int(e["cause"][i])], bool(e["released"][i]))
    rows[arm] = rr
keys = set(rows["T0"])
assert all(set(rows[a]) == keys for a in ARMS5)
for arm in ARMS5:
    nd = [k for k in keys if not rows[arm][k][0]]
    by = {}
    for k in nd:
        by[rows[arm][k][1]] = by.get(rows[arm][k][1], 0) + 1
    print(f"  {arm}: 배달 {600 - len(nd)} ({100 * (600 - len(nd)) / 600:.1f}%), 미배달 {len(nd)} {by}, 낙하 후 미착지 {sum(rows[arm][k][2] for k in nd)}")
common = [k for k in keys if all(not rows[a][k][0] for a in ARMS5)]
same_cause = [k for k in common if len({rows[a][k][1] for a in ARMS5}) == 1]
cc = {}
for k in common:
    cc[rows["T0"][k][1]] = cc.get(rows["T0"][k][1], 0) + 1
print(f"  공통 미배달 {len(common)} ({100 * len(common) / 600:.1f}%), 다섯 팔 원인 같음 {len(same_cause)}, 원인(T0 기준) {cc}")
for arm in ARMS5:
    extra = [k for k in keys if (not rows[arm][k][0]) and k not in common]
    print(f"  {arm}: 공통 밖 미배달 {len(extra)}, 그중 낙하 후 미착지 {sum(rows[arm][k][2] for k in extra)}, 원인 "
          f"{ {c: sum(rows[arm][k][1] == c for k in extra) for c in set(rows[arm][k][1] for k in extra)} }")

# ---------------------------------------------------------------- (E)
print("\n(E) 학습 팔 미배달·쌍 차이·그림 7 (m4_fresh/eval)")
EV4 = os.path.join(PD, "m4_fresh", "eval")
L0S = ("s1", "s2", "s4")
data = {}
for arm, fn in (("L0", "L0"), ("RMR", "HAND"), ("GRU", "GRU")):
    for l0 in L0S:
        rr = {}
        for s in SEEDS:
            dj = json.load(open(os.path.join(EV4, f"{fn}_{l0}_dr1.0_s{s}.json")))
            e, lab = dj["episodes"], dj["cause_labels"]
            key = list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))
            for i, k in enumerate(key):
                rr[(s,) + k] = dict(landed=bool(e["landed"][i]), cause=lab[int(e["cause"][i])], released=bool(e["released"][i]),
                                    err=e["release_impact_err"][i], wind=e["wind_speed"][i], vz=e["release_vz"][i])
        data[(arm, l0)] = rr
for arm in ("L0", "RMR", "GRU"):
    nd = [(l0, k) for l0 in L0S for k, r in data[(arm, l0)].items() if not r["landed"]]
    causes = {c: sum(data[(arm, l0)][k]["cause"] == c for l0, k in nd) for c in {data[(arm, l0)][k]["cause"] for l0, k in nd}}
    print(f"  {arm}: 미배달 {len(nd)} ({100 * len(nd) / 1800:.2f}%), 원인 {causes}, 낙하 후 미착지 {sum(data[(arm, l0)][k]['released'] for l0, k in nd)}")
same = sum(1 for l0 in L0S for k in data[("L0", l0)] if (not data[("L0", l0)][k]["landed"]) and (not data[("RMR", l0)][k]["landed"]))
one = sum(1 for l0 in L0S for k in data[("L0", l0)] if data[("L0", l0)][k]["landed"] != data[("RMR", l0)][k]["landed"])
s1n = sum(1 for k in data[("L0", "s1")] if not data[("L0", "s1")][k]["landed"])
print(f"  L0·RMR 같은 미배달 {same}, 한쪽만 {one}, 정책 seed 1의 미배달 {s1n}")
D, W, VZ, E0, SS = [], [], [], [], []
for l0 in L0S:
    for k, r0 in data[("L0", l0)].items():
        r1 = data[("RMR", l0)][k]
        if r0["landed"] and r1["landed"]:
            D.append(r1["err"] - r0["err"]); W.append(0.5 * (r0["wind"] + r1["wind"])); VZ.append(r0["vz"]); E0.append(r0["err"]); SS.append(l0)
D, W, VZ, E0, SS = map(np.asarray, (D, W, VZ, E0, SS))
chk("쌍 수", len(D), 1763, 0)
chk("키운 비율 %", 100 * (D > 0).mean(), 23.5, 0.05)
chk("0.1 m 초과 %", 100 * (D > 0.1).mean(), 8.6, 0.05)
chk("0.3 m 초과 %", 100 * (D > 0.3).mean(), 1.7, 0.05)
for p, w in ((5, -0.72), (50, -0.14), (95, 0.17)):
    chk(f"차이 {p} 백분위", float(np.percentile(D, p)), w, 0.005)
up, dn = D > 0, D < 0
chk("키운 쪽 바람 중앙값", float(np.median(W[up])), 1.91, 0.005)
chk("줄인 쪽 바람 중앙값", float(np.median(W[dn])), 3.18, 0.005)
chk("키운 쪽 기반 정책 오차 중앙값", float(np.median(E0[up])), 0.16, 0.005)
chk("줄인 쪽 기반 정책 오차 중앙값", float(np.median(E0[dn])), 0.42, 0.005)
chk("키운 쪽 |vz|>0.45 %", 100 * (np.abs(VZ[up]) > 0.45).mean(), 40.7, 0.05)
chk("줄인 쪽 |vz|>0.45 %", 100 * (np.abs(VZ[dn]) > 0.45).mean(), 38.5, 0.05)
chk("풍속 < 2 키운 비율 %", 100 * up[W < 2].mean(), 35.0, 0.05)
chk("풍속 >= 4 키운 비율 %", 100 * up[W >= 4].mean(), 8.1, 0.05)
# 정책 seed 구성 비교(카이제곱, 2 x 3)
tab = np.array([[np.sum(up & (SS == s)) for s in L0S], [np.sum(dn & (SS == s)) for s in L0S]], float)
exp = tab.sum(1, keepdims=True) * tab.sum(0, keepdims=True) / tab.sum()
chi2 = float(((tab - exp) ** 2 / exp).sum())
print(f"  정책 seed 구성: 키운 {np.round(100 * tab[0] / tab[0].sum(), 1)}, 줄인 {np.round(100 * tab[1] / tab[1].sum(), 1)}, "
      f"카이제곱 {chi2:.2f} (자유도 2, p = {math.exp(-chi2 / 2):.4f})")
zero = int((D == 0).sum())
print(f"  차이가 정확히 0인 쌍 {zero}")
edges = np.arange(-1.6, 0.65, 0.05)
cnt, _ = np.histogram(np.clip(D, -1.6, 0.649), edges)
print(f"  그림 7(a) 칸 끝 {edges[0]:.2f}..{edges[-1]:.4f}; 히스토그램에 들어간 쌍 {cnt.sum()} / {len(D)}; "
      f"0.60 초과 {int((D > edges[-1]).sum())}, 0.65 초과 {int((D > 0.65).sum())}, -1.6 미만 {int((D < -1.6).sum())}")
# 바람 변수: 두 팔의 종료 시점 값이 다른지
dif = np.array([data[("L0", l0)][k]["wind"] - data[("RMR", l0)][k]["wind"] for l0 in L0S for k in data[("L0", l0)]])
print(f"  wind_speed 가 팔마다 다른 비율 {100 * (np.abs(dif) > 1e-6).mean():.1f}%, |차| 최대 {np.abs(dif).max():.2f} m/s "
      f"→ 평균풍(시나리오 상수)이 아니라 종료 시점 순간 바람")

# ---------------------------------------------------------------- (F)
print("\n(F) 그림 6과 '언제' 본문 (stat10/stats.json, 구 seed 3000-5000, 서버)")
S = J("stat10", "stats.json")
print("  meta:", S["meta"], " bins meta:", S["bins"]["dr1.0"]["meta"])
for b, w, n in (("<2", 21.2, 215), ("2-4", 42.1, 201), (">=4", 53.1, 184)):
    v = S["bins"]["dr1.0"][b]
    chk(f"풍속 구간 {b} r50", -v["RMR-L0"]["r50"][0], w, 0.05)
    print(f"     구간 {[round(x, 1) for x in v['RMR-L0']['r50']]} sig {v['RMR-L0']['sig']['r50']}; 시나리오 {v['scenarios']}")
for c, w in (("steady", 46.3), ("realA", 42.7), ("realB", 36.0), ("tau10", 7.1), ("tau3", -1.8), ("tau1", -4.3), ("tau0.3", -2.7)):
    v = S["diff"][c]["RMR-L0"]
    chk(f"{c} 감소 %", -v["r50"][0], w, 0.05)
    print(f"     구간 {[round(x, 1) for x in v['r50']]}, sig {v['sig']['r50']}, ds05 {[round(x, 1) for x in v['ds05']]} sig {v['sig']['ds05']}")
for c, w in (("dr0", 16.9), ("dr0.5", 30.2), ("dr1.0", 38.7), ("dr1.5", 42.1), ("dr2.0", 39.3), ("dr2.5", 33.8)):
    v = S["diff"][c]["RMR-L0"]
    chk(f"{c} 감소 %", -v["r50"][0], w, 0.05)
    print(f"     paired {v.get('paired')}, 구간 {[round(x, 1) for x in v['r50']]}, ddl {[round(x, 2) for x in v['ddl']]} sig {v['sig']['ddl']}, "
          f"RMR 배달률 {S['arm'][c]['RMR']['dl'][0]:.1f}")
mx = max((abs(S["diff"][c]["RMR-L0"]["ddl"][0]), c) for c in S["diff"])
print(f"  잔차의 배달률 변화 최대 |점추정| {mx}")
v = S["diff"]["R26-30_dr1.0"]["RMR-L0"]["r50"]
ci("26-30 m 감소", [-x for x in (v[0], v[2], v[1])], (33.9, 29.4, 37.3))
ci("tau1 ds05", S["diff"]["tau1"]["RMR-L0"]["ds05"], (-3.4, -6.4, -0.4))
ci("tau10 r50", S["diff"]["tau10"]["RMR-L0"]["r50"], (-7.1, -12.7, -2.3))
print("  dr1.0 arm cep50:", {a: round(S["arm"]["dr1.0"][a]["cep50"][0], 3) for a in S["arm"]["dr1.0"]})

# ---------------------------------------------------------------- (G)
print("\n(G) 표 VII (stat10 cross, xfer/xfer_ci.json)")
X = J("xfer", "xfer_ci.json")
T7 = {("s1", "L0"): 0.320, ("s2", "L0"): 0.351, ("s4", "L0"): 0.368,
      ("s1", "s1"): (0.204, -36.2, -41.4, -29.5), ("s1", "s2"): (0.518, 61.9, 44.4, 76.3), ("s1", "s4"): (0.413, 29.0, 17.2, 44.3),
      ("s2", "s1"): (0.425, 21.3, 8.5, 33.0), ("s2", "s2"): (0.207, -41.1, -46.2, -36.0), ("s2", "s4"): (0.241, -31.3, -37.2, -24.0),
      ("s4", "s1"): (0.389, 5.6, -5.0, 15.6), ("s4", "s2"): (0.251, -31.8, -38.6, -25.0), ("s4", "s4"): (0.224, -39.3, -44.9, -33.7)}
print("  cross 칸 키:", {k: list(v[ "s1"].keys()) for k, v in S["cross"].items()})
for (fly, res), w in T7.items():
    a = S["cross"][fly][res]
    if res == "L0":
        chk(f"교차 {fly} 잔차 없음", a["cep50"][0], w, 0.0005)
        continue
    chk(f"교차 {fly}<-{res} cep50", a["cep50"][0], w[0], 0.0005)
    vs = a.get("vsL0") or a.get("diff") or {}
    if "r50" in vs:
        ci(f"교차 {fly}<-{res} r50", vs["r50"], w[1:])
    else:
        print("     (r50 키 없음)", list(a.keys()))
PP = X["per_policy"]
LOW = {"s1": {"POOL": (0.213, -33.4, -38.8, -26.9), "LOO": (0.403, 26.0, 16.5, 38.7), "FT_s2": (0.283, -11.4, -18.7, -3.8),
              "FT_s4": (0.272, -15.1, -22.2, -8.1), "OWN": (0.204, -36.2, -41.4, -29.5)},
       "s2": {"POOL": (0.214, -38.9, -43.9, -33.5), "LOO": (0.235, -32.9, -38.9, -26.7), "FT_s1": (0.243, -30.6, -35.9, -24.0),
              "OWN": (0.207, -41.1, -46.2, -36.0)},
       "s4": {"POOL": (0.218, -40.8, -46.7, -35.9), "LOO": (0.237, -35.7, -42.2, -29.6), "FT_s1": (0.244, -33.8, -39.4, -27.3),
              "OWN": (0.224, -39.3, -44.9, -33.7)}}
for s, dct in LOW.items():
    for arm, w in dct.items():
        chk(f"표 VII 아래 {s} {arm} cep50", PP[s][arm]["arm"]["cep50"][0], w[0], 0.0005)
        ci(f"표 VII 아래 {s} {arm} r50", PP[s][arm]["vsL0"]["r50"], w[1:])
        if arm != "OWN":
            print(f"     vsOwn {[round(x, 1) for x in PP[s][arm]['vsOwn']['r50']]} sig {PP[s][arm]['vsOwn']['sig']['r50']}")
PO = X["pooled_over_policies"]
for arm, w in (("OWN", (0.212, -38.7, -42.2, -34.7)), ("POOL", (0.216, -37.5, -41.3, -33.9)), ("LOO", (0.276, -20.0, -24.9, -14.4))):
    chk(f"세 정책 전체 {arm} cep50", PO[arm]["arm"]["cep50"][0], w[0], 0.0005)
    ci(f"세 정책 전체 {arm} r50", PO[arm]["vsL0"]["r50"], w[1:])
ci("캡션: 공동 - 자신", PO["POOL"]["vsOwn"]["r50"], (2.0, -2.9, 6.0))
print(f"  LOO 전체 vsOwn {[round(x, 1) for x in PO['LOO']['vsOwn']['r50']]}")
print("  대각선 밖 칸 대 자신의 잔차(stats cross에 vsOwn 없으면 생략):")
for fly in ("s1", "s2", "s4"):
    for res in ("s1", "s2", "s4"):
        if fly != res:
            a = S["cross"][fly][res]
            print(f"     {fly}<-{res}: 키 {list(a.keys())}")
            break
    break
# 교차 주입 미세조정 범위·본문 수치
ft = [PP["s1"]["FT_s2"], PP["s1"]["FT_s4"], PP["s2"]["FT_s1"], PP["s4"]["FT_s1"]]
print(f"  미세조정 이득 범위: {[round(-f['vsL0']['r50'][0], 1) for f in ft]} → 원고 11-34%")
print(f"  자신의 잔차 이득 범위: {[round(-PP[s]['OWN']['vsL0']['r50'][0], 1) for s in L0S]} → 원고 36-41%")

# ---------------------------------------------------------------- (H)
print("\n(H) 부록 표 A2 (abl_ci/ablation_ci.json variants)")
A = J("abl_ci", "ablation_ci.json")
V = A["variants"]
TA2 = {"C0": ("s1", 0.382, 0.195, 94.8, (-48.9, -54.2, -43.5)), "C05": ("s2", 0.404, 0.216, 96.8, (-46.6, -51.9, -41.5)),
       "C15": ("s1", 0.479, 0.277, 97.2, (-42.3, -46.7, -37.8)), "B1": ("s1", 0.667, 0.460, 67.7, (-31.0, -36.3, -22.8)),
       "B2": ("s1", 0.464, 0.250, 80.5, (-46.0, -50.6, -39.7)), "B3": ("s1", 0.897, 0.517, 95.8, (-42.4, -46.9, -38.2)),
       "B4a": ("s1", 0.445, 0.257, 96.2, (-42.3, -47.1, -36.6)), "B4b": ("s1", 0.452, 0.221, 96.7, (-51.2, -54.7, -46.1))}
for k, (sd, l0, rmr, dl, r) in TA2.items():
    v = V[k]
    print(f"  {k}: l0_seed {v['l0_seed']} (원고 {sd}), 이름 {v['label']}")
    chk(f"{k} L0", v["L0v"]["cep50"][0], l0, 0.0005)
    chk(f"{k} RMR", v["RMRv"]["cep50"][0], rmr, 0.0005)
    chk(f"{k} 배달률(L0)", v["L0v"]["dl"][0], dl, 0.05)
    ci(f"{k} 변화", v["RMRv-L0v"]["r50"], r)
    print(f"     L0v - L0b(최종 설정 seed {sd}) {[round(x, 1) for x in v['L0v-L0b']['r50']]}")
print("  변화 범위:", min(-V[k]["RMRv-L0v"]["r50"][0] for k in V), max(-V[k]["RMRv-L0v"]["r50"][0] for k in V))
print("  기준 행(L0b, RMRb):", V["C0"]["L0b"]["cep50"][0], V["C0"]["RMRb"]["cep50"][0], V["C0"]["L0b"]["dl"][0])

# ---------------------------------------------------------------- (I)
print("\n(I) 학습 곡선·학습 시간 (train_curves/train_curves.json)")
T = J("train_curves", "train_curves.json")
for s in ("s1", "s2", "s3", "s4"):
    t = T["train"][s]
    it, el, st = np.asarray(t["iterations"]), np.asarray(t["elapsed_s"]), np.asarray(t["steps"])
    i = np.where(it == 1000)[0]
    r = np.asarray(t["reward"], float)
    ma = np.convolve(r, np.ones(25) / 25, "valid")
    print(f"  {s}: 1000회 경과 {el[i][0] / 3600:.2f} h, 환경 스텝 {st[i][0]:.0f}, 25회 이동평균 500회 이후 [{ma[it[24:] >= 500].min():.1f}, "
          f"{ma[it[24:] >= 500].max():.1f}], 처음 {ma[0]:.1f}")
for s in ("s1", "s2", "s4"):
    v = T["val"][s]
    best = min(v, key=lambda x: x["median_m"])
    print(f"  검증 {s}: 최소 {best['it']}회 {best['median_m']:.3f}; 1000회 {[x['median_m'] for x in v if x['it'] == 1000][0]:.3f}; n {v[0]['n']}")
print("  meta:", T["meta"])

# ---------------------------------------------------------------- (J)
print("\n(J) 구 seed 제거 실험 값 (abl_ci/ablation_ci.json; 05:205-206)")
VL = A["vsL0"]; VR = A["vsRMR"]
print("  vsL0 키:", list(VL.keys())[:40])
for k in VL:
    if k.startswith("N100") or k.startswith("DRIFT_g1") or k.startswith("OBSPATH"):
        print(f"   vsL0 {k}: r50 {[round(x, 1) for x in VL[k]['r50']]}, r90 {[round(x, 1) for x in VL[k]['r90']]}")
for k in VR:
    if k.startswith("OBSPATH"):
        print(f"   vsRMR {k}: r50 {[round(x, 1) for x in VR[k]['r50']]}")
print("  extra 키:", list(A["extra"].keys()))

# ---------------------------------------------------------------- (K)
print("\n(K) 상수 편향 벡터 크기 (exp_066 결과 3: 진행/왼쪽 m)")
for s, (x, y) in (("s1", (-0.0848, 0.0236)), ("s2", (-0.0605, -0.0657)), ("s4", (-0.0512, -0.0542))):
    print(f"  {s}: |b| = {math.hypot(x, y):.4f} m")

# ---------------------------------------------------------------- (L)
print("\n(L) Dryden 저고도 종방향 척도 L_u(h = 8 m)와 상관 시간")
h_ft = 8 / 0.3048
Lu = h_ft / (0.177 + 0.000823 * h_ft) ** 1.2 * 0.3048
print(f"  L_u = {Lu:.2f} m; U = 3 m/s -> tau = {Lu / 3:.1f} s; U = 1 -> {Lu:.1f} s; U = 6 -> {Lu / 6:.1f} s")

print("\n== 불일치(허용 폭 밖) ==")
for b in NBAD:
    print("  ", b)
print(f"총 {len(NBAD)}건")

# ---------------------------------------------------------------- (M)
print("\n(M) 자체 보정 비율 (paper/data/selfcomp/rows_s*.npz; make_fig_selfcomp.py와 같은 식)")
for s in (1, 2, 4):
    z = np.load(os.path.join(PD, "selfcomp", f"rows_s{s}.npz"))
    gd = np.polyfit(z["Wr"].ravel(), z["D"].ravel(), 1)[0]
    gm = np.polyfit(z["Wpre"].ravel(), z["M"].ravel(), 1)[0]
    print(f"  seed {s}: 착지 {len(z['M'])}, 표류 기울기 {gd:.4f}, 착지 오차 기울기 {gm:.4f}, 자체 보정 {1 - gm / gd:.4f}")

# ---------------------------------------------------------------- (N)
print("\n(N) 근접 저속 낙하 문턱 선택 규칙의 재적용 (r1_ext_stats.json A.hover_val.hover, 검증 seed 1000)")
HV = J("r1_ext", "r1_ext_stats.json")["A"]["hover_val"]["hover"]
cur = HV["current"]
passed = {k: v for k, v in HV["grid"].items() if cur["dl"] - v["dl"] < 2.0}
best = min(passed, key=lambda k: passed[k]["cep50"])
print(f"  현재(0.8 m, 0.6 m/s): 배달률 {cur['dl']}, 낙하 속도 중앙값 {cur['v_med']:.3f}")
for k, v in sorted(HV["grid"].items()):
    print(f"  {k}: 배달률 {v['dl']} (하락 {cur['dl'] - v['dl']:.1f} %p), CEP50 {v['cep50']:.3f}, 낙하 속도 {v['v_med']:.3f}, "
          f"{'통과' if k in passed else '탈락'}")
print(f"  선택 {best} (낙하 속도 {passed[best]['v_med']:.3f} m/s → {'근접 저속 낙하' if passed[best]['v_med'] > 0.15 else '정지 낙하'})")
