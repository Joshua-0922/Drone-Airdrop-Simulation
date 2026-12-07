"""그림 4(배달 시간 대 착지 오차 중앙값)와 그림 5(언제 통하는가, 세 칸) — 개정 r1.

실행 (CPU, 수 초):
  ~/yoonho_ws/env_isaaclab/bin/python paper/figures/make_figs_r1.py
입력: paper/data/r2exp/r2_stats.json (exp_068, 평가 seed 6000·7000·8000, 로컬 값; 그림 5 세 칸, r2.3)
      (r2.2까지 그림 5에 쓰던 paper/data/stat10/stats.json(평가 seed 3000-5000, 서버)은 r2.3부터 읽지 않는다)
      paper/data/m4_fresh/m4_stats.json (exp_065, 평가 seed 6000·7000·8000, 로컬 값; 그림 4의 학습 팔 두 점)
출력: paper/figures/r1_fig_time.png, paper/figures/r1_fig_when.png

isaac_lab/_fig_final_v7.py의 (a)(b)(c)(e)를 옮기고 다음만 바꿨다.
  - 범례·축 이름을 개정 원고의 용어표(22_student_revision_plan_r1.md 8절)에 맞춤: CEP50 -> median landing error,
    Hover-drop -> near-target slow drop(정지하지 않는 규칙, 11번 2.2 C3), Model-based -> constant-speed fly-by,
    real A/B -> mild/strong gusts, model-error strength -> disturbance level.
  - GRU 잔차는 표 III에만 두므로(11번 3.7절) 두 그림에서 뺐다.
  - 그림 5는 풍속 구간(a), 바람의 시간 구조(b), 외란 세기(c)를 한 장의 2단 폭 그림으로 합쳤다.
r1.1(12번 V-B-3, 25번 X4): 그림 4는 표 II와 같은 값을 그린다. 기준선 4점 = stat10(평가 seed 3000-5000, 서버),
  학습 팔 2점 = m4_fresh new_local(평가 seed 6000-8000, 로컬). 표 II처럼 두 묶음이 섞여 있으며 캡션이 이를 밝힌다.
  그림 5(b)의 첫 막대 "default"는 캡션에서 "기본(default, 학습 분포)"으로 정의한다(12번 V-D-1; 긴 이름은 옆 막대 이름과 겹침).
r2.11([M4-rest][M2] 채움): 그림 4 전체를 새 평가 seed 6000-8000(로컬)에서 다시 그린다. 기준선 다섯 점 =
  paper/data/r1_ext/r1_ext_stats.json A.base_new.arm(exp_066; 근접 저속 낙하 두 문턱 T0, T0fix_r0.3_v0.3과 등속 통과 셋),
  학습 팔 두 점 = m4_fresh new_local. 서버 값과 섞지 않는다(11번 3.7절). 그림 5는 그대로(stat10, 구 seed 서버).
r2.3(exp_068, 30번 M7-② 재심 조건): 그림 5(PDF 번호 그림 6) 세 칸을 모두 확인용 평가 seed 6000-8000(로컬)으로 다시 그린다.
  입력 paper/data/r2exp/r2_stats.json(r2_agg.py, 시나리오 군집 부트스트랩 10,000회, rng 20261207):
  (a) fig6_bins["dr1.0"], (b) fig6[dr1.0 + WIND], (c) fig6[DR](L0, RMR) + fig6_baselines[DR](T0, T2v1.0; 낙하 고도 5.3 m, 비쌍).
  s=1의 학습 팔 점은 표 V와 같은 값(m4_fresh JSON 재사용). stat10(구 seed 서버)은 이 그림에 더 이상 쓰지 않는다.
r3(15번 나-9, 다-5, 권고 R-4; 31번 경미 6): 그림 5(r1_fig_time.png)를 동기 표본(paper/data/pair/pair_stats.json arm, exp_070)의
  학습 팔 2점 + 규칙 팔 13점으로 다시 그린다. 바람을 추정하는 규칙 팔은 채운 표식, 추정하지 않는 팔(모델 예측 제어 포함)은 빈 표식,
  학습 팔 배달 시간에 세로 점선. 그림 6(b)(c)에 바람 인지 등속 통과 1.0 m/s(paper/data/m1fresh/m1_stats.json sweep, E2.new; 고도 5.3 m, 참 상태,
  학습 팔과 비쌍)를 더한다. 모든 글자를 한국어로(NotoSansCJK-Regular.ttc, matplotlib 등록명 "Noto Sans CJK JP").
  30번 6절 8: (b)의 "zero-mean gusts only" 표지를 점선 오른쪽 안쪽으로 옮겨 겹침·잘림을 없애고, (c) 범례에 근접 저속 낙하의 문턱을 적는다.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
M4 = json.load(open(os.path.join(HERE, '..', 'data', 'm4_fresh', 'm4_stats.json')))
R1 = json.load(open(os.path.join(HERE, '..', 'data', 'r1_ext', 'r1_ext_stats.json')))
R2 = json.load(open(os.path.join(HERE, '..', 'data', 'r2exp', 'r2_stats.json')))   # 그림 5(PDF 그림 6), r2.3
PAIR = json.load(open(os.path.join(HERE, '..', 'data', 'pair', 'pair_stats.json')))   # r3 그림 5(동기 표본)
M1 = json.load(open(os.path.join(HERE, '..', 'data', 'm1fresh', 'm1_stats.json')))     # r3 그림 6의 바람 인지 등속 통과
E20 = json.load(open(os.path.join(HERE, '..', 'data', 'e20', 'e20_stats.json')))      # r3.1 그림 5의 횡 조향 바람 인지 팔(exp_071)
assert R2["meta"]["eval_seeds"] == [6000, 7000, 8000]
assert M4["new_local"]["eval_seeds"] == [6000, 7000, 8000]
DR = ["dr0", "dr0.5", "dr1.0", "dr1.5", "dr2.0", "dr2.5"]
WIND = ["steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
COL = {"RMR": "#2a78d6", "L0": "#1baf7a", "T0": "#e87ba4", "T0fix_r0.3_v0.3": "#e87ba4", "T2v1.0": "#eb6834", "T2v1.5": "#eb6834", "T2v2.5": "#eb6834"}
LAB = {"T0": "Near-target slow drop\n(0.8 m, 0.6 m/s)", "T0fix_r0.3_v0.3": "Near-target slow drop\n(0.3 m, 0.3 m/s)", "T2v1.0": "Constant-speed fly-by,\n1.0 m/s", "T2v1.5": "Constant-speed fly-by, 1.5 m/s",
       "T2v2.5": "Constant-speed fly-by, 2.5 m/s", "L0": "Base policy", "RMR": "Base policy + residual (ours)"}
LAB_BAR = {"L0": "기반 정책", "RMR": "+ 잔차(제안)"}
MK = {"T0": "s", "T0fix_r0.3_v0.3": "P", "T2v1.0": "^", "T2v1.5": "v", "T2v2.5": "D", "L0": "o", "RMR": "o"}
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.5,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
YL = "착지 오차 중앙값 [m]"


def err(v):
    return [[v[0] - v[1]], [v[2] - v[0]]]


def bars(ax, groups, get, ticklabels):
    xs, w = np.arange(len(groups)), 0.38
    for i, arm in enumerate(("L0", "RMR")):
        v = np.array([get(g)[arm]["cep50"] for g in groups])
        ax.bar(xs + (i - 0.5) * w, v[:, 0], w * 0.92, color=COL[arm], label=LAB_BAR[arm],
               yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], error_kw=dict(ecolor=TXT, lw=0.6, capsize=1.0))
    ax.set_xticks(xs); ax.set_xticklabels(ticklabels)
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)


# ---- 그림 5(r3): 배달 시간 대 착지 오차 중앙값, s=1, 동기 표본(모두 쌍) ----
PA = PAIR["arm"]
assert abs(PA["SY_HAND"]["cep50"][0] - PAIR["five"]["SY_HAND"]["cep50"]) < 1e-12   # 표 tab:rules와 같은 값
# (키, 계열, 표지 글) — 계열: 표식 모양과 채움(바람 추정 = 채움)
PTS = [("SY_T0", "slow", "0.8/0.6"), ("SY_T0fix_r0.3_v0.3", "slow", "0.3/0.3"),
       ("SY_T2v1.0", "cv", "1.0"), ("SY_T2v1.5", "cv", "1.5"), ("SY_T2v2.5", "cv", "2.5"),
       ("SY_NMPCv1.0", "mpc", "1.0"), ("SY_NMPCv2.5", "mpc", "2.5"),
       ("SY_WCv1.0", "wc", "1.0"), ("SY_WCv1.5", "wc", "1.5"), ("SY_WCv2.5", "wc", "2.5"),
       ("SY_BDv1.0", "bd", "1.0"), ("SY_HW", "hw", "0.8/0.6"), ("SY_HWfix_r0.5_v0.1", "hw", "0.5/0.1")]
FAM = {"slow": ("s", False, "#e87ba4", "근접 저속 낙하(문턱 m, m/s)"), "cv": ("^", False, "#eb6834", "등속 통과(m/s)"),
       "mpc": ("p", False, "#7a5cc7", "모델 예측 제어 통과(m/s)"), "wc": ("^", True, "#c2410c", "바람 인지 등속 통과(m/s)"),
       "bd": ("D", True, "#8a5a00", "PX4 낙하 기능의 재현(m/s)"), "hw": ("s", True, "#b0306b", "바람 보정 근접 저속·정지 후 낙하"),
       "wcl": ("*", True, "#111111", "바람 인지 + 횡 조향(m/s)")}   # r3.4(32번 경미 4): 암적색 → 검정(자홍 hw와 구별)
OFF = {"SY_T0": (5, 3), "SY_T0fix_r0.3_v0.3": (5, -1), "SY_T2v1.0": (-9, 9), "SY_T2v1.5": (5, 3), "SY_T2v2.5": (5, 2),
       "SY_NMPCv1.0": (9, -9), "SY_NMPCv2.5": (5, -4), "SY_WCv1.0": (-9, 9), "SY_WCv1.5": (5, 3), "SY_WCv2.5": (5, 2),
       "SY_BDv1.0": (9, -9), "SY_HW": (-6, 0), "SY_HWfix_r0.5_v0.1": (5, 7),
       "E20_WCv1.0@5.3": (5, -4), "E20_WCv1.5@5.3": (5, -4), "E20_WCv2.5@5.3": (5, -5)}
# r3.1(16번 5절 E20-7): 횡 조향 바람 인지 팔 3점(고도 5.3 m, 동기 표본; e20_stats.json arm, 같은 학습 팔 값임을 확인)
assert abs(E20["arm"]["RMR"]["cep50"][0] - PA["SY_HAND"]["cep50"][0]) < 1e-12
for k in ("E20_WCv1.0@5.3", "E20_WCv1.5@5.3", "E20_WCv2.5@5.3"):
    PA[k] = E20["arm"][k]
PTS += [("E20_WCv1.0@5.3", "wcl", "1.0"), ("E20_WCv1.5@5.3", "wcl", "1.5"), ("E20_WCv2.5@5.3", "wcl", "2.5")]
# r3.4(16번 11.6, 32번 경미 4): 겹쳐 가려지던 두 쌍(등속 1.0 대 모델 예측 제어 1.0, 바람 인지 1.0 대 PX4 재현 1.0)은
#   그리는 위치만 배달 시간 축으로 ±0.03 s 벌리고(값과 구간은 그대로, 캡션에 밝힘), 빈 표식은 속을 비워 겹쳐도 테두리가 보이게, 네 표지는 지시선으로.
JIT = {"SY_T2v1.0": +0.03, "SY_NMPCv1.0": -0.03, "SY_WCv1.0": +0.03, "SY_BDv1.0": -0.03}
LEAD = set(JIT)
fig, ax = plt.subplots(figsize=(3.4, 2.0))
tl = 0.5 * (PA["SY_L0"]["t"][0] + PA["SY_HAND"]["t"][0])
ax.axvline(tl, color=TXT2, lw=0.6, ls=":")
seen = set()
for k, fam, txt in PTS:
    t, c = PA[k]["t"], PA[k]["cep50"]
    mk, fill, col, lab = FAM[fam]
    j = JIT.get(k, 0.0)
    t = [t[0] + j, t[1] + j, t[2] + j]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt=mk, ms=5.5 if fam == "wcl" else 4.0, mfc=col if fill else "none", mec=col, mew=0.9,
                ecolor=col, elinewidth=0.6, capsize=1.0, label=None if fam in seen else lab)
    seen.add(fam)
    dx, dy = OFF[k]
    ax.annotate(txt, (t[0], c[0]), xytext=(dx, dy), textcoords="offset points", ha="left" if dx > 0 else "right", va="center",
                fontsize=5.2, color=col, arrowprops=dict(arrowstyle="-", lw=0.35, color=col, shrinkA=0, shrinkB=2) if k in LEAD else None)
for k, lab, col in (("SY_L0", "기반 정책", COL["L0"]), ("SY_HAND", "+ 잔차(제안)", COL["RMR"])):
    t, c = PA[k]["t"], PA[k]["cep50"]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt="o", ms=4.5, color=col, mec="white", mew=0.5, ecolor=col,
                elinewidth=0.7, capsize=1.0, label=lab)
ax.set_xlabel("배달 시간 [s]"); ax.set_ylabel(YL)
ax.set_xlim(5.6, 11.0); ax.set_ylim(0, 0.82); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), fontsize=5.2, handlelength=1.2, labelspacing=0.25, columnspacing=0.8, ncol=3)
fig.savefig(os.path.join(HERE, "r1_fig_time.png")); plt.close(fig)

# ---- 그림 5(PDF 그림 6): (a) 풍속 구간 (b) 바람의 시간 구조 (c) 외란 세기 — 확인용 seed 6000-8000(r2.3) ----
F6, F6B, F6BL = R2["fig6"], R2["fig6_bins"]["dr1.0"], R2["fig6_baselines"]
assert abs(F6["dr1.0"]["RMR"]["cep50"][0] - M4["new_local"]["arm"]["RMR"]["cep50"][0]) < 1e-9   # s=1 점 = 표 V
fig, axs = plt.subplots(1, 3, figsize=(7.1, 1.57),  # r3.2(16번 10.1절 N3): 높이 1.85 → 1.57(−15%)
                         gridspec_kw=dict(width_ratios=[0.75, 1.6, 1.25], wspace=0.28))
ax = axs[0]
bars(ax, ["<2", "2-4", ">=4"], lambda b: F6B[b], ["< 2", "2–4", "≥ 4"])
ax.set_xlabel("평균풍 [m/s]"); ax.set_ylabel(YL); ax.set_ylim(0, 0.85); ax.tick_params(axis="x", length=0)
ax.set_title("(a) 평균풍 구간, s = 1", fontsize=7, loc="left")

ax = axs[1]
bars(ax, ["dr1.0"] + WIND, lambda c: F6[c], ["기본", "평균풍\n만", "약한\n돌풍", "강한\n돌풍", "10 s", "3 s", "1 s", "0.3 s"])
# r3: 바람 인지 등속 통과 1.0 m/s(고도 5.3 m, 참 상태, 비쌍). 기본(s=1) = E2.new, 나머지 = sweep
WCB = [M1["E2"]["new"]["arm"]["WCv1.0"]["cep50"]] + [M1["sweep"][c]["arm"]["WCv1.0"]["cep50"] for c in WIND]
WCB = np.array(WCB)
ax.errorbar(np.arange(len(WCB)) + 0.19, WCB[:, 0], yerr=[WCB[:, 0] - WCB[:, 1], WCB[:, 2] - WCB[:, 0]], fmt="^", ms=3.2,
            color="#c2410c", mec="#c2410c", ls="none", elinewidth=0.6, capsize=1.0, label="바람 인지 등속\n통과 1.0 m/s")  # r3.2: 높이를 줄인 뒤 점선과 겹쳐 두 줄로
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.86), handlelength=1.0, fontsize=5.4, labelspacing=0.25)
ax.axvline(3.5, color=TXT2, lw=0.6, ls="--")
ax.text(5.55, 0.835, "평균이 0인 돌풍만,\n상관 시간 τ =", ha="center", va="top", fontsize=5.4, linespacing=1.1, color=TXT2)
ax.text(1.5, 0.835, "평균풍(+ 돌풍)", ha="center", va="top", fontsize=5.6, color=TXT2)
ax.set_ylim(0, 0.85); ax.tick_params(axis="x", labelsize=5.2, length=0)
ax.set_title("(b) 바람의 시간 구조, s = 1", fontsize=7, loc="left")

ax = axs[2]
x = np.array([float(d[2:]) for d in DR])
for k, arm in enumerate(("T0", "T2v1.0", "L0", "RMR")):
    src = F6BL if arm in ("T0", "T2v1.0") else F6
    v = np.array([src[d][arm]["cep50"] for d in DR])
    lab = {"T0": "근접 저속 낙하(0.8 m, 0.6 m/s)", "T2v1.0": "등속 통과 1.0 m/s", "L0": "기반 정책", "RMR": "+ 잔차(제안)"}[arm]
    ax.errorbar(x + (k - 1.5) * 0.015, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=MK[arm], ls="-",
                color=COL[arm], lw=1.0, ms=3.0, mec="white", mew=0.4, elinewidth=0.6, capsize=1.0, label=lab)
WCD = np.array([(M1["E2"]["new"]["arm"]["WCv1.0"] if d == "dr1.0" else M1["sweep"][d]["arm"]["WCv1.0"])["cep50"] for d in DR])
ax.errorbar(x + 0.03, WCD[:, 0], yerr=[WCD[:, 0] - WCD[:, 1], WCD[:, 2] - WCD[:, 0]], fmt="^", ls="--", color="#c2410c", lw=0.9, ms=3.0,
            elinewidth=0.6, capsize=1.0, label="바람 인지 등속 통과 1.0 m/s")
ax.axvspan(1.25, 2.65, color="#f3f2ee", zorder=0)
ax.text(2.6, 0.03, "학습 범위 밖", ha="right", fontsize=5.8, color=TXT2)
ax.set_xlabel("외란 세기 $s$ (학습: 1)"); ax.set_xticks(x); ax.set_xlim(-0.1, 2.65); ax.set_ylim(0, 1.75)  # r3.2: 높이를 줄인 뒤 범례가 곡선과 겹쳐 위로 여유
ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(loc="upper left", fontsize=5.4, handlelength=1.5, labelspacing=0.2)
ax.set_title("(c) 외란 세기", fontsize=7, loc="left")
fig.savefig(os.path.join(HERE, "r1_fig_when.png")); plt.close(fig)
print("written r1_fig_time.png, r1_fig_when.png")
