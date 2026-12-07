"""감사 r3 (25c_number_audit_r3.md): r3.2 원고(2단 15쪽)의 수치 가운데 r2 감사 뒤 새로 들어오거나 바뀐 것을
paper/data/ 의 집계 JSON과 평가 JSON에서 다시 읽거나 다시 계산해 대조한다. CPU 약 1분. 아무 파일도 쓰지 않는다.

실행: ~/yoonho_ws/env_isaaclab/bin/python notes/research/paper_revision/handback/audit_r3_recompute.py
r2 감사 스크립트(audit_r2_recompute.py)는 그대로 다시 돌려 r2에서 확인한 값의 자료가 바뀌지 않았는지 본다(361 OK, 1 XX = 표 VII
제안 방법 행의 −35.6 → 원고 r3.2는 −35.5로 고쳐 해소).

절 (표 번호는 build/main.aux: V 주 비교, VI 규칙 기준선, VII 제거 실험, VIII 교차 주입, IX 두 번째 시뮬레이터, A1–A4 부록)
  (A) 표 V·V-B 본문(m1fresh/m1_stats.json E1.new; r2exp 적합 seed)   (B) 표 VI·그림 4·V-B 규칙 문단(pair, e20)
  (C) D-5 공통 배달·k = 0 대비·부록 C 관측 입력판(e20, pair e6)     (D) 표 A4(고도 6.1 m; e20, m1fresh E4)
  (E) 표 A3·V-D 규칙 문장(m1fresh sweep, E2)                         (F) 그림 5·V-D(r2exp) + dr2.0−dr1.0 재계산
  (G) 표 VII·V-C 본문(r1_ext A.s1, pair e11, e15)                     (H) V-F 동기 표본 미배달(pair undelivered)
  (I) 부록 B(k 선택, 바람 추정 RMSE, NMPC 진단)                      (J) 재표집 횟수(각 집계 JSON meta)
"""
import json, os, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
PD = os.path.join(ROOT, "paper", "data")
BAD = []


def J(*p):
    return json.load(open(os.path.join(PD, *p)))


def chk(label, got, want, tol):
    ok = abs(got - want) <= tol + 1e-9
    if not ok:
        BAD.append((label, round(float(got), 4), want))
    print(f"  [{'OK' if ok else 'XX'}] {label}: 원고 {want} / 자료 {got:.4f}")
    return ok


def ci(label, v, want, nd=1):
    for nm, g, w in zip(("점", "하", "상"), v, want):
        if w is not None:
            chk(f"{label} {nm}", g, w, 0.5 * 10 ** (-nd))


def info(s):
    print("  ..", s)


# ------------------------------------------------------------------ (A)
print("(A) 표 V, 05:191-206 (m1fresh/m1_stats.json E1.new, 표준 표본, 쌍)")
M1 = J("m1fresh", "m1_stats.json")
# 표 VI의 XX 4칸(SY_T0 Δ상 131, SY_T2v1.0 Δ하 61, SY_WCv1.0 P90 0.48, SY_WCv2.5 P90 1.22)은 agg_pair.md의 표시값
# (130.5, 60.5, 0.475, 1.215)을 한 번 더 반올림한 이중 반올림이다(25c §2).
assert M1["meta"]["B"] == 10000 and M1["meta"]["two_level_reps"] == 10000
N = M1["E1"]["new"]
T5 = {"L0": (6.04, 97.9, 6.17, 0.347, 0.866, 68.2), "WIND_sel": (6.04, 97.9, 6.17, 0.275, 0.603, 81.5),
      "RMR": (6.04, 97.9, 6.18, 0.213, 0.475, 89.4)}
for arm, w in T5.items():
    a = N["arm"][arm]
    for k, ww, nd in zip(("alt", "dl", "t", "cep50", "cep90", "s05"), w, (2, 1, 2, 3, 3, 1)):
        chk(f"표 V {arm} {k}", a[k][0], ww, 0.5 * 10 ** (-nd))
    info(f"{arm} 고도 중앙값 {a['alt_med']:.3f} (원고는 평균)")
d = N["diff"]["RMR-L0"]
ci("표 V Δ잔차−기반 r50", d["r50"], (-38.6, -43.0, -35.5))
ci("표 V Δ잔차−기반 ddl", d["ddl"], (0.0, 0.0, 0.0))
ci("표 V Δ잔차−기반 dt", d["dt"], (0.01, -0.00, 0.02), nd=2)
ci("05:191 r90", d["r90"], (-45.1, -47.9, -41.1))
ci("05:191 ds05", d["ds05"], (21.2, 18.6, 23.9))
d = N["diff"]["RMR-WIND_sel"]
ci("표 V Δ잔차−추정 r50", d["r50"], (-22.6, -26.5, -18.6))
ci("표 V Δ잔차−추정 ddl", d["ddl"], (0.0, -0.2, 0.2))
ci("표 V Δ잔차−추정 dt", d["dt"], (0.01, -0.00, 0.02), nd=2)
ci("05:205 r90", d["r90"], (-21.2, -25.5, -16.6))
ci("05:205 추정−기반 r50", N["diff"]["WIND_sel-L0"]["r50"], (-20.7, -26.2, -16.7))
ci("05:205 2단계 잔차−추정", N["two_level_r50"]["RMR-WIND_sel"], (-22.6, -28.3, -17.0))
ci("05:193 2단계 잔차−기반", N["two_level_r50"]["RMR-L0"], (-38.6, -44.6, -33.2))
ci("05:206 잔차−추정(이득 0.5)", N["diff"]["RMR-WIND_g0.5"]["r50"], (-21.3, None, None))
for s, w1, w2 in (("s1", -35.1, -24.9), ("s2", -41.3, -25.4), ("s4", -43.3, -20.1)):
    p = N["per_l0"][s]
    chk(f"05:193 정책 {s} 잔차−기반", p["diff"]["RMR-L0"]["r50"][0], w1, 0.05)
    chk(f"05:205 정책 {s} 잔차−추정", p["diff"]["RMR-WIND_sel"]["r50"][0], w2, 0.05)
    info(f"{s} 잔차−추정 구간 {[round(x, 1) for x in p['diff']['RMR-WIND_sel']['r50']]}")
info(f"이득 선택: WIND {M1['meta']['sel']['WIND']}, TRUEW {M1['meta']['sel']['TRUEW']}")
info(f"seed 2 추정 바람: 이득 0.75 cep50 {N['per_l0']['s2']['arm']['WIND_sel']['cep50'][0]:.3f} 대 0.5 {N['per_l0']['s2']['arm']['WIND_g0.5']['cep50'][0]:.3f}")
R2 = J("r2exp", "r2_stats.json")
F = R2["fitseed"]
info(f"적합 seed sd_across_fit {json.dumps(F['sd_across_fit'])[:300]}")
chk("05:197 SD", F["sd_across_fit"]["r50_sd"], 0.76, 0.005)
chk("05:197 범위 하", -F["sd_across_fit"]["r50_range"][1], 38.6, 0.05)
chk("05:197 범위 상", -F["sd_across_fit"]["r50_range"][0], 40.1, 0.05)
info(f"random_effects {json.dumps(F['random_effects'])[:500]}")

# ------------------------------------------------------------------ (B)
print("\n(B) 표 VI, 그림 4, 05:106·217-230 (pair five, e20 arm/diff; 동기 표본, 쌍)")
P = J("pair", "pair_stats.json")
E = J("e20", "e20_stats.json")
assert P["meta"]["B"] == 10000 and E["meta"]["B"] == 10000
FV = P["five"]
T6 = {  # 원고 표 VI: 시간, 배달률, 중앙값, P90, ≤0.5, Δ중앙값[점, 하, 상], Δ시간
    "SY_L0": (6.15, 98.2, 0.365, 0.94, 64.3, None, None), "SY_HAND": (6.16, 98.1, 0.224, 0.50, 88.1, None, None),
    "SY_T0": (8.09, 91.8, 0.484, 0.96, 48.3, (116.3, 106, 131), 1.93),
    "SY_T0fix_r0.3_v0.3": (9.56, 90.3, 0.366, 0.92, 59.2, (63.9, 51, 78), 3.40),
    "SY_T2v1.0": (8.64, 91.5, 0.388, 0.92, 58.7, (73.5, 61, 89), 2.48),
    "SY_T2v1.5": (7.26, 92.2, 0.396, 1.01, 56.5, (77.0, 65, 93), 1.11),
    "SY_T2v2.5": (6.22, 92.7, 0.741, 1.38, 25.3, (231.6, 214, 257), 0.06),
    "SY_WCv1.0": (8.64, 91.5, 0.215, 0.48, 83.8, (-3.8, -12, 5), 2.48),
    "SY_WCv1.5": (7.29, 92.3, 0.237, 0.59, 79.5, (6.0, -3, 15), 1.14),
    "SY_WCv2.5": (6.26, 92.8, 0.595, 1.22, 38.2, (166.1, 145, 188), 0.10),
    "SY_BDv1.0": (8.60, 91.5, 0.214, 0.47, 83.7, (-4.1, -16, 4), 2.44),
    "SY_HW": (8.03, 91.8, 0.448, 0.80, 54.5, (100.5, 89, 113), 1.87),
    "SY_HWfix_r0.5_v0.1": (10.37, 90.7, 0.285, 0.46, 84.5, (27.3, 17, 35), 4.22),
    "SY_NMPCv1.0": (8.62, 90.2, 0.381, 0.92, 57.5, (70.2, 57, 87), 2.47),
    "SY_NMPCv2.5": (6.29, 91.2, 0.570, 1.05, 38.5, (154.8, 138, 174), 0.14)}
for arm, (t, dl, c5, c9, s05, r, dt) in T6.items():
    a = FV[arm]
    chk(f"표 VI {arm} 시간", a["t"], t, 0.005); chk(f"표 VI {arm} 배달률", a["dl"], dl, 0.05)
    chk(f"표 VI {arm} 중앙값", a["cep50"], c5, 0.0005); chk(f"표 VI {arm} P90", a["cep90"], c9, 0.005 + 1e-6)
    chk(f"표 VI {arm} ≤0.5", a["s05"], s05, 0.05)
    if r:
        chk(f"표 VI {arm} Δ점", a["r50"][0], r[0], 0.05)
        chk(f"표 VI {arm} Δ하", a["r50"][1], r[1], 0.5 + 1e-6); chk(f"표 VI {arm} Δ상", a["r50"][2], r[2], 0.5 + 1e-6)
        chk(f"표 VI {arm} Δ시간", a["dt"][0], dt, 0.005)
for arm, (t, dl, c5, c9, s05, r, dt) in {
        "E20_T2v1.0@5.3": (8.68, 91.0, 0.373, 0.94, 58.3, (67.1, 54, 83), 2.52),
        "E20_T2v1.5@5.3": (7.26, 91.8, 0.386, 0.93, 58.7, (72.7, 58, 86), 1.10),
        "E20_T2v2.5@5.3": (6.24, 92.5, 0.433, 1.08, 52.2, (93.7, 74, 112), 0.08),
        "E20_WCv1.0@5.3": (8.80, 91.2, 0.103, 0.29, 87.8, (-53.8, -57, -49), 2.65),
        "E20_WCv1.5@5.3": (7.34, 91.7, 0.128, 0.31, 87.8, (-42.9, -48, -38), 1.19),
        "E20_WCv2.5@5.3": (6.28, 92.7, 0.200, 0.46, 84.7, (-10.7, -16, -3), 0.13)}.items():
    a, df = E["arm"][arm], E["diff"][f"{arm}-RMR"]
    chk(f"표 VI {arm} 시간", a["t"][0], t, 0.005); chk(f"표 VI {arm} 배달률", a["dl"][0], dl, 0.05)
    chk(f"표 VI {arm} 중앙값", a["cep50"][0], c5, 0.0005); chk(f"표 VI {arm} P90", a["cep90"][0], c9, 0.005 + 1e-6)
    chk(f"표 VI {arm} ≤0.5", a["s05"][0], s05, 0.05)
    chk(f"표 VI {arm} Δ점", df["r50"][0], r[0], 0.05)
    chk(f"표 VI {arm} Δ하", df["r50"][1], r[1], 0.5 + 1e-6); chk(f"표 VI {arm} Δ상", df["r50"][2], r[2], 0.5 + 1e-6)
    chk(f"표 VI {arm} Δ시간", df["dt"][0], dt, 0.005)
chk("그림 4·표 VI 학습 팔 같음(e20 RMR = pair HAND)", E["arm"]["RMR"]["cep50"][0], FV["SY_HAND"]["cep50"], 1e-9)
ci("05:106 동기 표본 잔차−기반", P["diff"]["RMR-L0"]["paired"], (-38.8, -42.3, -35.6))
info(f"동기 표본 학습 팔 낙하 고도 {FV['SY_L0']['alt']:.3f}/{FV['SY_HAND']['alt']:.3f}; 규칙 팔 "
     f"{min(FV[a]['alt'] for a in FV if a not in ('SY_L0', 'SY_HAND')):.2f}–{max(FV[a]['alt'] for a in FV if a not in ('SY_L0', 'SY_HAND')):.2f}")
w = E["diff"]["E20_WCv2.5@5.3-RMR"]
ci("05:217 2.5 m/s 횡 조향 r50", w["r50"], (-10.7, -15.8, -3.3))
ci("05:218 dt", w["dt"], (0.13, 0.07, 0.19), nd=2)
ci("05:218 r90", w["r90"], (-8.4, -19.7, 7.4))
ci("05:218 ds05(부호 반대)", [-w["ds05"][0], -w["ds05"][2], -w["ds05"][1]], (3.4, 0.1, 6.7))
chk("05:218 배달률", -w["ddl"][0], 5.4, 0.05)
ci("05:217 1.0 m/s", E["diff"]["E20_WCv1.0@5.3-RMR"]["r50"], (-53.8, -56.6, -49.3))
chk("05:217 1.5 m/s", E["diff"]["E20_WCv1.5@5.3-RMR"]["r50"][0], -42.9, 0.05)
w = E["diff"]["E20_WCv2.5@6.1-RMR"]
ci("05:219 6.1 m r50", w["r50"], (3.8, -6.4, 14.1)); ci("05:219 6.1 m r90", w["r90"], (46.1, 12.0, 76.3))
sm = E["vs_k0"]["E20_WCv1.0@5.3"]["signed_abs_median"]
chk("05:220 왼쪽 |중앙| k=0", sm["miss_left_k0"], 0.192, 0.0005); chk("05:220 왼쪽 |중앙| k", sm["miss_left_k"], 0.083, 0.0005)
for k, wv in (("E20_T2v1.0@5.3", (-3.7, -10.2, 2.8)), ("E20_T2v1.5@5.3", (-2.4, -9.7, 3.0))):
    ci(f"05:220 {k} − k=0", E["vs_k0"][k]["r50"], wv)
for k in ("E20_WCv1.5@5.3", "E20_WCv2.5@5.3", "E20_T2v1.0@5.3", "E20_T2v2.5@5.3"):
    sm = E["vs_k0"][k]["signed_abs_median"]
    info(f"{k} 왼쪽 |중앙| {sm['miss_left_k0']:.3f} → {sm['miss_left_k']:.3f} (비 {sm['miss_left_k'] / sm['miss_left_k0']:.2f})")
w = P["diff"]["WCv1.0-RMR"]["paired_all"]
ci("05:223 WC1.0 dt", w["dt"], (2.48, 2.37, 2.59), nd=2); ci("05:223 WC1.0 ddl", w["ddl"], (-6.6, -8.8, -4.5))
chk("05:223 BD1.0 dt", P["diff"]["BDv1.0-RMR"]["paired_all"]["dt"][0], 2.44, 0.005)
ci("05:223 WC1.0 잔차가 더 작은 시나리오 %", P["diff"]["WCv1.0-RMR"]["share_rule_worse"], (46.4, 43.0, 49.8))
ci("05:223 BD1.0 잔차가 더 작은 시나리오 %", P["diff"]["BDv1.0-RMR"]["share_rule_worse"], (46.0, 42.7, 49.5))
chk("05:224 WC1.5 쌍 구간 하(0 포함)", P["diff"]["WCv1.5-RMR"]["paired"][1], -3.2, 0.05)
ci("05:224 WC1.5 비쌍(E2)", M1["E2"]["new"]["diff"]["WCv1.5-RMR"]["r50"], (14.0, 2.2, 25.5))
chk("05:224 WC2.5 배수", 1 + P["diff"]["WCv2.5-RMR"]["pt"] / 100, 2.7, 0.05)
ci("05:225 WC1.0 @6.1 쌍", E["diff"]["WCv1.0@6.1-RMR"]["r50"], (10.8, -0.7, 22.1))
ci("05:225 WC1.0 @6.1 비쌍(E4)", M1["E4"]["diff"]["WCv1.0_alt6.1-RMR"]["r50"], (14.4, 0.8, 23.9))
ci("05:226 정지 후 r90", P["diff"]["HWfix_r0.5_v0.1-RMR"]["paired_all"]["r90"], (-9.0, -14.6, -1.0))
chk("05:226 정지 후 dt", P["diff"]["HWfix_r0.5_v0.1-RMR"]["paired_all"]["dt"][0], 4.22, 0.005)
ci("05:227 관측판 WC1.0 − 잔차", P["e6"]["WCv1.0"]["obs-RMR"]["paired"], (27.4, 17.5, 38.6))
info("05:230 근접 저속 배달 시간 차 " + ", ".join(f"{a} {FV[a]['dt'][0]:.2f}" for a in ("SY_T0", "SY_T0fix_r0.3_v0.3")))

# ------------------------------------------------------------------ (C)
print("\n(C) D-5 공통 배달(05:222, 표 A4 캡션), 부록 C 관측 입력판(10:121)")
D5 = E["d5"]["rows"]
mv = []
for k, r in D5.items():
    mv.append(r["r50"][0] - r["r50_existing"][0])
    info(f"{k}: 기존 {r['r50_existing'][0]:+.1f} → 공통 {r['r50'][0]:+.1f} [{r['r50'][1]:+.1f}, {r['r50'][2]:+.1f}] (이동 {mv[-1]:+.2f}), 공통 {r['n_common']}")
chk("05:222 비교 수", len(D5), 10, 0); chk("05:222 이동 최소(1–3%p)", min(mv), 1.2, 0.25); chk("05:222 이동 최대", max(mv), 2.9, 0.1)
ci("05:222 2.5 m/s 횡 조향 공통", D5["E20_WCv2.5@5.3"]["r50"], (-8.7, -14.3, -1.3))
ci("표 A4 캡션 WC1.0@6.1 공통", D5["WCv1.0@6.1"]["r50"], (13.7, 1.7, 25.5))
ci("표 A4 캡션 BD1.0@6.1 공통", D5["BDv1.0@6.1"]["r50"], (10.9, 0.3, 22.5))
OT = {a: P["e6"][a]["obs-true"]["paired"][0] for a in P["e6"]}
for a, v in OT.items():
    info(f"관측 − 참 {a}: {v:+.1f}")
grp = {"근접 저속·정지 후(원고 −0.6–+4.7)": ("T0", "T0fix_r0.3_v0.3", "HWfix_r0.5_v0.1"),
       "바람 보정 근접 저속(원고 범위 밖)": ("HW",), "등속 1.0–1.5(원고 12–17)": ("T2v1.0", "T2v1.5"), "등속 2.5(원고 언급 없음)": ("T2v2.5",),
       "바람 추정 통과(원고 26–39)": ("WCv1.0", "WCv1.5", "WCv2.5", "BDv1.0")}
for g, arms in grp.items():
    vs = [OT[a] for a in arms]
    info(f"{g}: {min(vs):+.1f} – {max(vs):+.1f}")
chk("10:121 바람 추정 통과 팔 하한(WC 2.5 포함)", min(OT[a] for a in ("WCv1.0", "WCv1.5", "WCv2.5", "BDv1.0")), 26, 0.5)
chk("10:121 근접 저속·정지 후 상한(바람 보정 근접 저속 포함)", max(OT[a] for a in ("T0", "T0fix_r0.3_v0.3", "HWfix_r0.5_v0.1", "HW")), 4.7, 0.05)

# ------------------------------------------------------------------ (D)
print("\n(D) 표 A4 (e20 @6.1 m, alt61_vs_53; 근접 저속은 m1fresh E4)")
TA4 = {"T2v1.0": (22.2, (111.9, 94.7, 127.9), 127.9, 92.0, 2.42), "T2v1.5": (21.6, (115.3, 96.0, 139.4), 138.0, 92.3, 1.07),
       "T2v2.5": (13.8, (277.3, 257.5, 314.8), 218.2, 93.2, 0.08), "E20_T2v1.0": (25.5, (109.7, 93.5, 127.3), 122.4, 91.3, 2.47),
       "E20_T2v1.5": (23.8, (113.8, 93.6, 128.4), 121.1, 92.2, 1.08), "E20_T2v2.5": (22.1, (136.4, 116.0, 157.7), 155.7, 93.2, 0.09),
       "WCv1.0": (15.2, (10.8, -0.7, 22.1), 18.7, 91.8, 2.39), "WCv1.5": (11.3, (17.9, 9.3, 30.3), 41.0, 92.2, 1.08),
       "WCv2.5": (10.2, (193.1, 166.7, 232.5), 146.2, 93.0, 0.14), "E20_WCv1.0": (23.9, (-42.7, -47.7, -37.4), -10.0, 91.7, 2.56),
       "E20_WCv1.5": (21.0, (-30.9, -36.8, -23.2), -2.6, 91.8, 1.15), "E20_WCv2.5": (16.3, (3.8, -6.4, 14.1), 46.1, 93.0, 0.14),
       "BDv1.0": (12.9, (8.3, -1.8, 19.2), 23.2, 91.8, 2.33), "HWfix_r0.5_v0.1": (1.4, (29.1, 21.0, 38.1), -6.8, 90.8, 4.31),
       "NMPCv1.0": (22.1, (107.8, 91.9, 129.4), 114.3, 90.3, 2.49)}
STAR = {"T2v1.0", "T2v1.5", "T2v2.5", "E20_T2v1.0", "E20_T2v1.5", "E20_T2v2.5", "WCv1.0", "WCv1.5", "WCv2.5", "E20_WCv1.0",
        "E20_WCv1.5", "E20_WCv2.5", "BDv1.0", "NMPCv1.0"}  # 6.1/5.3 열 별표
STAR90 = {"T2v1.0", "T2v1.5", "T2v2.5", "E20_T2v1.0", "E20_T2v1.5", "E20_T2v2.5", "WCv1.0", "WCv1.5", "WCv2.5", "E20_WCv2.5", "BDv1.0", "NMPCv1.0"}
dls, dts = [], []
for arm, (r65, r, r90, dl, dt) in TA4.items():
    k = f"{arm}@6.1"
    av, df = E["alt61_vs_53"][k], E["diff"][f"{k}-RMR"]
    chk(f"표 A4 {arm} 6.1/5.3", av["r50"][0], r65, 0.05)
    sig = not (av["r50"][1] <= 0 <= av["r50"][2])
    if sig != (arm in STAR):
        BAD.append((f"표 A4 {arm} 6.1/5.3 별표", sig, arm in STAR)); print(f"  [XX] 표 A4 {arm} 6.1/5.3 별표")
    ci(f"표 A4 {arm} Δ중앙값", df["r50"], r)
    chk(f"표 A4 {arm} Δ90", df["r90"][0], r90, 0.05)
    sig = not (df["r90"][1] <= 0 <= df["r90"][2])
    if sig != (arm in STAR90):
        BAD.append((f"표 A4 {arm} Δ90 별표", sig, arm in STAR90)); print(f"  [XX] 표 A4 {arm} Δ90 별표")
    chk(f"표 A4 {arm} 배달률", E["arm"][k]["dl"][0], dl, 0.05)
    chk(f"표 A4 {arm} Δ시간", df["dt"][0], dt, 0.005)
    dls.append(av["ddl"][0]); dts.append(av["dt"][0])
info(f"같은 팔 6.1−5.3 배달률 차 {min(dls):+.2f}–{max(dls):+.2f} %p, 시간 차 {min(dts):+.3f}–{max(dts):+.3f} s (10:120: 1%p 미만, 0.12 s 이내)")
chk("10:120 배달률 차 최대 절대값 < 1", max(abs(x) for x in dls), 0.7, 0.05)
chk("10:120 시간 차 최대 절대값", max(abs(x) for x in dts), 0.12, 0.005)
chk("표 A4 캡션 잔차 낙하 고도", E["arm"]["RMR"]["alt"][0], 6.06, 0.005)
E4 = M1["E4"]
info(f"E4 diff 키: {list(E4['diff'].keys())[:20]}")
for k, wv in (("T0_alt6.1-T0", (6.1, 1.8, 11.6)), ("T0fix_r0.3_v0.3_alt6.1-T0fix_r0.3_v0.3", (19.6, 12.1, 26.1))):
    if k in E4["diff"]:
        ci(f"10:120 근접 저속 {k}", E4["diff"][k]["r50"], wv)

# ------------------------------------------------------------------ (E)
print("\n(E) 표 A3 (m1fresh sweep; 규칙 팔 비쌍) 와 05:351·368")
SW = M1["sweep"]
info(f"sweep 조건: {list(SW.keys())}; dr0 diff 키: {list(SW['dr0']['diff'].keys())}")
TA3 = {"dr0": (-19.3, 4.9, 28.8, 33.4), "dr0.5": (-22.8, -5.9, 19.2, 44.3), "dr1.5": (-22.3, -24.9, -1.4, 110.2),
       "dr2.0": (-17.3, -33.3, -0.4, 139.8), "dr2.5": (-16.6, -31.9, -4.4, 134.8), "steady": (-27.4, -24.2, -3.5, 98.1),
       "realA": (-23.6, -23.4, -3.9, 88.9), "realB": (-16.3, -20.2, -9.1, 53.1), "tau10": (-12.9, 2.7, -18.5, 6.9),
       "tau3": (-11.0, 12.7, -18.1, -14.9), "tau1": (-6.2, 15.1, -14.6, -29.1), "tau0.3": (-3.7, 11.5, -17.3, -23.3)}
STA3 = {"dr0": "1011", "dr0.5": "1111", "dr1.5": "1101", "dr2.0": "1101", "dr2.5": "1101", "steady": "1101", "realA": "1101",
        "realB": "1111", "tau10": "1010", "tau3": "1111", "tau1": "1111", "tau0.3": "0111"}
tgap = []
for c, w in TA3.items():
    df = SW[c]["diff"]
    keys = ("RMR-WIND_sel", "WIND_sel-L0", "WCv1.0-RMR", "T2v1.0-RMR")
    for i, (kk, ww) in enumerate(zip(keys, w)):
        v = df[kk]["r50"]
        chk(f"표 A3 {c} {kk}", v[0], ww, 0.05)
        sig = not (v[1] <= 0 <= v[2])
        if sig != (STA3[c][i] == "1"):
            BAD.append((f"표 A3 {c} {kk} 별표", sig)); print(f"  [XX] 표 A3 {c} {kk} 별표 자료 {sig}")
    tgap.append(SW[c]["arm"]["WCv1.0"]["t"][0] - SW[c]["arm"]["RMR"]["t"][0])
chk("표 A3 캡션 시간 차 최소", min(tgap), 2.22, 0.005); chk("표 A3 캡션 시간 차 최대", max(tgap), 2.50, 0.005)
tau = ("tau10", "tau3", "tau1", "tau0.3")
chk("05:351 WC 돌풍만 최소", min(-SW[c]["diff"]["WCv1.0-RMR"]["r50"][0] for c in tau), 14.6, 0.05)
chk("05:351 WC 돌풍만 최대", max(-SW[c]["diff"]["WCv1.0-RMR"]["r50"][0] for c in tau), 18.5, 0.05)
chk("05:351 T2 τ≤3 최소", min(-SW[c]["diff"]["T2v1.0-RMR"]["r50"][0] for c in tau[1:]), 14.9, 0.05)
chk("05:351 T2 τ≤3 최대", max(-SW[c]["diff"]["T2v1.0-RMR"]["r50"][0] for c in tau[1:]), 29.1, 0.05)
chk("05:351 강한 돌풍 BD", -SW["realB"]["diff"]["BDv1.0-RMR"]["r50"][0], 16.9, 0.05)
g = [SW[c]["arm"]["WCv1.0"]["t"][0] - SW[c]["arm"]["RMR"]["t"][0] for c in tau + ("realB",)]
info(f"05:351 '약 2.4 s': {min(g):.2f}–{max(g):.2f}")
chk("05:351 추정 바람 τ≤3 최소", min(SW[c]["diff"]["WIND_sel-L0"]["r50"][0] for c in tau[1:]), 11.5, 0.05)
chk("05:351 추정 바람 τ≤3 최대", max(SW[c]["diff"]["WIND_sel-L0"]["r50"][0] for c in tau[1:]), 15.1, 0.05)
for c in ("tau10", "tau3", "tau1", "tau0.3"):
    v = SW[c]["diff"].get("RMR-TRUEW_sel", {}).get("r50")
    if v:
        info(f"06:40 잔차 − 참 바람 참조 {c}: {v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]")
g = [SW[c]["arm"]["WCv1.0"]["t"][0] - SW[c]["arm"]["RMR"]["t"][0] for c in ("dr0", "dr0.5", "dr1.5", "dr2.0", "dr2.5")]
info(f"05:368 시간 차(외란 세기) {min(g):.2f}–{max(g):.2f}")

# ------------------------------------------------------------------ (F)
print("\n(F) 그림 5·V-D (r2exp/r2_stats.json) 와 추가 재계산")
F6 = R2["fig6"]
for c, w in (("dr0", -15.3), ("dr0.5", -27.4), ("dr1.0", -38.6), ("dr1.5", -41.6), ("dr2.0", -44.9), ("dr2.5", -43.2),
             ("steady", -44.9), ("realA", -41.5), ("realB", -33.2)):
    chk(f"05:345·359 {c}", F6[c]["RMR-L0"]["r50"][0], w, 0.05)
ci("05:346 τ10", F6["tau10"]["RMR-L0"]["r50"], (-10.5, -14.8, -5.9)); ci("05:346 τ3", F6["tau3"]["RMR-L0"]["r50"], (0.3, -3.7, 6.1))
ci("05:346 τ1", F6["tau1"]["RMR-L0"]["r50"], (8.0, 2.1, 13.8)); ci("05:346 τ0.3", F6["tau0.3"]["RMR-L0"]["r50"], (7.4, 2.4, 13.2))
ci("05:346 τ0.3 ds05", F6["tau0.3"]["RMR-L0"]["ds05"], (-3.9, -7.1, -0.8))
ci("05:347 τ1 2단계", F6["tau1"]["two_level"]["r50"], (8.0, -4.8, 21.9)); ci("05:347 τ0.3 2단계", F6["tau0.3"]["two_level"]["r50"], (7.4, -2.4, 19.6))
chk("05:347 τ1 seed 4", F6["tau1"]["per_policy"]["s4"]["RMR-L0"]["r50"][0], 19.6, 0.05)
chk("05:347 τ0.3 seed 4", F6["tau0.3"]["per_policy"]["s4"]["RMR-L0"]["r50"][0], 18.0, 0.05)
for c in ("tau1", "tau0.3"):
    o = F6[c]["old_server"]["RMR-L0"]["r50"]
    info(f"05:347 \\Esel {c}: {o[0]:+.1f} [{o[1]:+.1f}, {o[2]:+.1f}]")
ci("05:360 s=0.5 − s=1 (감소가 11.2%p 작음)", R2["fig6_trend"]["dr0.5-dr1.0"], (11.2, 6.6, 17.3))
for k, v in R2["fig6_trend"].items():
    info(f"추세 {k}: {v[0]:+.1f} [{v[1]:+.1f}, {v[2]:+.1f}]")
B = R2["fig6_bins"]
for b, w in (("<2", -21.5), ("2-4", -40.4), (">=4", -55.8)):
    chk(f"05:340 구간 {b}", B["dr1.0"][b]["RMR-L0"]["r50"][0], w, 0.05)
for b, w in (("<2", -25.4), ("2-4", -45.5), (">=4", -60.7)):
    chk(f"05:340 평균풍만 {b}", B["steady"][b]["RMR-L0"]["r50"][0], w, 0.05)
info("구간 시나리오 수 " + str({b: B["dr1.0"][b].get("scenarios") for b in ("<2", "2-4", ">=4")}))
for b, w in (("<2", 208), ("2-4", 205), (">=4", 187)):
    chk(f"05:340 구간 {b} 시나리오 수", B["dr1.0"][b]["scenarios"], w, 0)
ddl = [abs(F6[c]["RMR-L0"]["ddl"][0]) for c in F6]
chk("05:364 배달률 변화 최대 ≤ 0.2", max(ddl), 0.17, 0.03)
chk("05:364 s=2 잔차 배달률", F6["dr2.0"]["RMR"]["dl"][0], 92.7, 0.05); chk("05:364 s=2.5", F6["dr2.5"]["RMR"]["dl"][0], 79.9, 0.05)
BL = R2["fig6_baselines"]
rr = [BL[c][a]["RMR-arm"]["r50"][0] if "RMR-arm" in BL[c][a] else np.nan for c in BL for a in BL[c]]
info(f"05:365 잔차 − 규칙(T0, T2v1.0) 범위: {np.nanmin(rr):.1f}–{np.nanmax(rr):.1f}")
# 05:360 "s >= 1 사이의 차이는 모두 0과 구별되지 않았다": fig6_trend 에 dr2.0-dr1.0 이 없어 r2_agg.py 와 같은 방법으로 계산
try:
    sys.path.insert(0, os.path.join(PD, "r2exp"))
    import r2_agg as RA  # main() 은 __main__ 일 때만 돈다
    raw = {c: RA.learned(c, ("L0", "RMR"), RA.newpat)[0] for c in ("dr1.0", "dr2.0")}
    pt = {c: RA.rel(RA.SB.stats(raw[c]["RMR"]), RA.SB.stats(raw[c]["L0"]))[0] for c in raw}
    ia = np.random.default_rng(RA.RNG + 11).integers(0, 600, (RA.B, 600)); ib = np.random.default_rng(RA.RNG + 12).integers(0, 600, (RA.B, 600))
    ra = RA.rel(RA.SB.stats(raw["dr2.0"]["RMR"], ia), RA.SB.stats(raw["dr2.0"]["L0"], ia))
    rb = RA.rel(RA.SB.stats(raw["dr1.0"]["RMR"], ib), RA.SB.stats(raw["dr1.0"]["L0"], ib))
    v = RA.SB.ci(pt["dr2.0"] - pt["dr1.0"], ra - rb)
    info(f"재계산 dr2.0−dr1.0: {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}] → 0 포함 {v[1] <= 0 <= v[2]}")
except Exception as x:  # noqa: BLE001
    info(f"dr2.0−dr1.0 재계산 실패: {x}")

# ------------------------------------------------------------------ (G)
print("\n(G) 표 VII·V-C (r1_ext A.s1, pair e11, e15)")
R = J("r1_ext", "r1_ext_stats.json")["A"]
S1 = R["s1"]
T7 = {"L0": (0.347, 0.866), "RMR": (0.213, 0.475), "CONST": (0.354, 0.844), "DRIFT_g1": (0.348, 0.800),
      "DRIFT_g0.5": (0.274, 0.600), "TRUEW": (0.261, 0.574), "OBSPATH": (0.218, 0.481), "GATE": (0.334, 0.828),
      "OBS": (0.282, 0.637), "GRU": (0.237, 0.509), "N300": (0.272, 0.638), "N1000": (0.224, 0.496)}
for arm, (c5, c9) in T7.items():
    chk(f"표 VII {arm} 중앙값", S1["arm"][arm]["cep50"][0], c5, 0.0005); chk(f"표 VII {arm} P90", S1["arm"][arm]["cep90"][0], c9, 0.0005)
T7D = {"CONST-L0": (2.2, -2.2, 5.5), "DRIFT_g1-L0": (0.4, -6.6, 6.7), "DRIFT_g0.5-L0": (-20.9, -26.2, -17.4),
       "TRUEW-L0": (-24.6, -29.7, -20.9), "OBSPATH-L0": (-37.1, -41.4, -33.9), "GATE-L0": (-3.6, -7.6, -1.8),
       "OBS-L0": (-18.8, -23.5, -14.2), "GRU-L0": (-31.5, -36.2, -27.9), "N300-L0": (-21.5, -27.1, -17.6),
       "N1000-L0": (-35.3, -39.7, -31.8), "RMR-L0": (-38.6, -43.0, -35.5), "L0-RMR": (62.9, 55.1, 75.6),
       "CONST-RMR": (66.4, 57.7, 77.5), "DRIFT_g1-RMR": (63.5, 56.4, 73.8), "DRIFT_g0.5-RMR": (28.7, 22.7, 35.1),
       "TRUEW-RMR": (22.9, 17.3, 29.4), "OBSPATH-RMR": (2.5, -0.4, 6.1), "GATE-RMR": (57.0, 48.4, 66.8),
       "OBS-RMR": (32.3, 26.7, 40.6), "GRU-RMR": (11.5, 6.5, 17.2), "N300-RMR": (27.8, 21.8, 34.2), "N1000-RMR": (5.4, 1.2, 10.5)}
for k, wv in T7D.items():
    ci(f"표 VII {k}", S1["diff"][k]["r50"], wv)
info("표 VII 참 바람 행 = m1fresh TRUEW_sel: " + str([round(x, 1) for x in N["diff"]["TRUEW_sel-L0"]["r50"]]))
E11 = P["e11"]
for arm, (sa, sl, aa, al) in {"SY_L0": (0.13, 0.11, 0.226, 0.201), "SY_HAND": (0.02, 0.01, 0.130, 0.127),
                               "SY_OBSPATH": (0.03, 0.02, None, None), "SY_GATE": (0.12, 0.10, None, None), "SY_TRUEW": (0.01, 0.00, None, None)}.items():
    e = E11[arm]
    chk(f"05:310 {arm} 기울기 진행", e["slope_along"], sa, 0.005); chk(f"05:310 {arm} 기울기 왼쪽", e["slope_left"], sl, 0.005)
    if aa:
        chk(f"05:310 {arm} |중앙| 진행", e["miss_along"]["abs_med"], aa, 0.0005); chk(f"05:310 {arm} |중앙| 왼쪽", e["miss_left"]["abs_med"], al, 0.0005)
chk("05:310 참 바람 − 기반", P["e11_diff"]["SY_TRUEW-L0"]["paired"][0], -27.9, 0.05)
ci("05:296 s=0 잔차 − 기반(쌍)", P["e11_diff"]["SY0_HAND-L0"]["paired"], (-14.0, -18.0, -10.1))
e0, e1 = E11["SY0_L0"], E11["SY0_HAND"]
ci("05:296 s=0 기반 왼쪽 평균 [cm]", [100 * e0["miss_left"]["mean"]] + [100 * x for x in e0["miss_left"]["ci"]], (-3.7, -4.5, -2.8))
chk("05:296 잔차 왼쪽 평균 [cm]", 100 * e1["miss_left"]["mean"], 0.8, 0.05)
chk("05:296 진행 평균 기반 [cm]", 100 * e0["miss_along"]["mean"], 0.7, 0.05); chk("05:296 진행 평균 잔차 [cm]", 100 * e1["miss_along"]["mean"], 3.2, 0.05)
for k, w0, w1 in (("miss_along", 0.105, 0.096), ("miss_left", 0.117, 0.098)):
    chk(f"05:296 {k} |중앙| 기반", e0[k]["abs_med"], w0, 0.0005); chk(f"05:296 {k} |중앙| 잔차", e1[k]["abs_med"], w1, 0.0005)
E15 = J("e15", "e15_stats.json")
ci("05:291 s=0 벡터 − 기반", E15["diff"]["CONST0V-L0"]["r50"], (-2.7, -8.0, 2.3))
ci("05:291 잔차 − s=0 벡터", E15["diff"]["RMR-CONST0V"]["r50"], (-13.0, -17.2, -8.1))
mags = [float(np.hypot(*v["track_mean"])) for v in E15["vec"].values()]
info(f"05:291 s=0 벡터 크기(진행 좌표) {[round(m, 3) for m in mags]}; 세계 좌표 평균 크기 {[round(float(np.hypot(*v['world_mean'])), 3) for v in E15['vec'].values()]}")
chk("05:291 크기 하", min(mags), 0.02, 0.005); chk("05:291 크기 상", max(mags), 0.05, 0.005)
S0 = R["s0"]
ci("05:290·291 s=0 잔차(r1_ext A2)", S0["diff"]["RMR-L0"]["r50"], (-15.3, -19.5, -10.9))
ci("05:291 s=1 벡터 @ s=0", S0["diff"]["CONST-L0"]["r50"], (0.8, -4.2, 5.3))

# ------------------------------------------------------------------ (H)
print("\n(H) V-F 동기 표본 미배달 (pair undelivered)")
U = P["undelivered"]
rule = {a: v for a, v in U["arm"].items() if a not in ("SY_L0", "SY_HAND")}
chk("05:472 규칙 팔 수", len(rule), 13, 0)
chk("05:472 미배달 최소", min(v["undelivered"] for v in rule.values()), 43, 0)
chk("05:472 미배달 최대", max(v["undelivered"] for v in rule.values()), 59, 0)
info(f"공통: {json.dumps(U['common'])[:600]}")

# ------------------------------------------------------------------ (I)
print("\n(I) 부록 B")
K = J("e20", "k_selected.json")
for arm, sel in (("T2v1.0", "0.5"), ("T2v2.5", "0.5"), ("WCv1.0", "1"), ("WCv2.5", "0.5")):
    rows = {k.split("_k")[1]: v for k, v in K["rows"].items() if k.startswith(arm + "_k")}
    dl0 = rows["0"][0]
    ok = {kk: v for kk, v in rows.items() if kk != "0" and v[0] >= dl0 - 2.0}
    best = min(ok, key=lambda kk: ok[kk][1])
    print(f"  [{'OK' if best == sel else 'XX'}] 10:106 {arm} k 선택 재적용 {best} (원고 {sel}); 에피소드 {rows['0'][4]}/200 배달")
    if best != sel:
        BAD.append((f"k {arm}", best, sel))
info("10:102 RMSE(E2.new): WC/BD/HW 0.237–0.264 (agg_m1.md E2 끝 줄) → 0.24–0.26")
for v in ("1.0", "2.5"):
    c = json.load(open(os.path.join(PD, "r1_ext", "nmpc", "val", f"nmpc_v{v}.diag.json")))["controller"]
    info(f"10:108 NMPC {v}: 평균 {c['solve_ms']['mean']:.1f} ms, 일괄 환경 {c['solve_ms']['batch_mean']:.1f}, 모형 {c['params']['kp_xy']}/{c['params']['kp_z']}/"
         f"{c['params']['tau_f_xy']}/{c['params']['tau_f_z']}, 가속 {c['params']['a_max_xy']:.2f}, 구간 {c['params']['horizon']}, ADMM {c['params']['qp_iters']}")
o = P["scenario_check"]["obs0_rounding"]["SY_T0.obs0"]
chk("10:81 첫 관측 반올림", o[1] * 1e8, 8.9, 0.05)
info(f"10:81 시나리오 불일치 {P['scenario_check']['mismatch']}, 3 s 바람 {P['wind_check']}")

# ------------------------------------------------------------------ (J)
print("\n(J) 재표집 횟수 (meta)")
for nm, path in (("m1fresh", ("m1fresh", "m1_stats.json")), ("pair", ("pair", "pair_stats.json")), ("e20", ("e20", "e20_stats.json")),
                 ("r2exp", ("r2exp", "r2_stats.json")), ("e15", ("e15", "e15_stats.json")), ("r1_ext", ("r1_ext", "r1_ext_stats.json")),
                 ("abl_ci", ("abl_ci", "ablation_ci.json")), ("xfer(표 VIII 아래)", ("xfer", "xfer_ci.json")),
                 ("stat10(표 VIII 3×3, 26–30 m)", ("stat10", "stats.json")), ("m4_fresh(정책·평가 seed별, 로컬 대 서버)", ("m4_fresh", "m4_stats.json"))):
    m = J(*path).get("meta", {})
    info(f"{nm}: B = {m.get('B')}")

print(f"\n허용 폭 밖 {len(BAD)}개")
for b in BAD:
    print("  ", b)
