"""그림 4(배달 시간 대 착지 오차 중앙값)와 그림 5(언제 통하는가, 세 칸) — 개정 r1.

실행 (CPU, 수 초):
  ~/yoonho_ws/env_isaaclab/bin/python paper/figures/make_figs_r1.py
입력: paper/data/stat10/stats.json (isaac_lab/_stat10_boot.py 출력, 평가 seed 3000·4000·5000, 서버 값)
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
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, '..', 'data', 'stat10', 'stats.json')))
M4 = json.load(open(os.path.join(HERE, '..', 'data', 'm4_fresh', 'm4_stats.json')))
R1 = json.load(open(os.path.join(HERE, '..', 'data', 'r1_ext', 'r1_ext_stats.json')))
assert M4["new_local"]["eval_seeds"] == [6000, 7000, 8000]
DR = ["dr0", "dr0.5", "dr1.0", "dr1.5", "dr2.0", "dr2.5"]
WIND = ["steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
COL = {"RMR": "#2a78d6", "L0": "#1baf7a", "T0": "#e87ba4", "T0fix_r0.3_v0.3": "#e87ba4", "T2v1.0": "#eb6834", "T2v1.5": "#eb6834", "T2v2.5": "#eb6834"}
LAB = {"T0": "Near-target slow drop\n(0.8 m, 0.6 m/s)", "T0fix_r0.3_v0.3": "Near-target slow drop\n(0.3 m, 0.3 m/s)", "T2v1.0": "Constant-speed fly-by,\n1.0 m/s", "T2v1.5": "Constant-speed fly-by, 1.5 m/s",
       "T2v2.5": "Constant-speed fly-by, 2.5 m/s", "L0": "Base policy", "RMR": "Base policy + residual (ours)"}
LAB_BAR = {"L0": "Base policy", "RMR": "+ residual (ours)"}
MK = {"T0": "s", "T0fix_r0.3_v0.3": "P", "T2v1.0": "^", "T2v1.5": "v", "T2v2.5": "D", "L0": "o", "RMR": "o"}
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.5,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
YL = "Median landing error [m]"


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


# ---- 그림 4: 배달 시간 대 착지 오차 중앙값, s=1 ----
fig, ax = plt.subplots(figsize=(3.4, 2.1))
B = R1["A"]["base_new"]
assert B["shared_with_learned"] == 0 and B["aligned_among"]
A = {k: B["arm"][k] for k in ("T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5")}   # 기준선: 새 seed, 로컬
A.update({k: M4["new_local"]["arm"][k] for k in ("L0", "RMR")})   # 학습 팔: 표 II와 같은 새 seed, 로컬
OFF = {"T0": (0, 13, "center"), "T0fix_r0.3_v0.3": (6, 0, "left"), "T2v1.0": (0, -14, "center"), "T2v1.5": (4, 10, "right"),
       "T2v2.5": (7, 0, "left"), "L0": (-7, 0, "right"), "RMR": (7, -2, "left")}
for arm in ("T0", "T0fix_r0.3_v0.3", "T2v1.0", "T2v1.5", "T2v2.5", "L0", "RMR"):
    t, c = A[arm]["t"], A[arm]["cep50"]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt=MK[arm], ms=4.5, color=COL[arm], mec="white", mew=0.5,
                ecolor=COL[arm], elinewidth=0.8, capsize=1.3)
    dx, dy, ha = OFF[arm]
    ax.annotate(LAB[arm], (t[0], c[0]), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=6.3,
                color=TXT, fontweight="bold" if arm == "RMR" else "normal")
ax.set_xlabel("Delivery time [s]"); ax.set_ylabel(YL)
ax.set_xlim(3.4, 11.6); ax.set_ylim(0, 0.85); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
fig.savefig(os.path.join(HERE, "r1_fig_time.png")); plt.close(fig)

# ---- 그림 5: (a) 풍속 구간 (b) 바람의 시간 구조 (c) 외란 세기 ----
fig, axs = plt.subplots(1, 3, figsize=(7.1, 1.85), gridspec_kw=dict(width_ratios=[0.75, 1.6, 1.25], wspace=0.28))
ax = axs[0]
bars(ax, ["<2", "2-4", ">=4"], lambda b: S["bins"]["dr1.0"][b], ["< 2", "2–4", "≥ 4"])
ax.set_xlabel("Wind speed [m/s]"); ax.set_ylabel(YL); ax.set_ylim(0, 0.8); ax.tick_params(axis="x", length=0)
ax.set_title("(a) wind-speed bins, s = 1", fontsize=7, loc="left")

ax = axs[1]
bars(ax, ["dr1.0"] + WIND, lambda c: S["arm"][c], ["default", "mean\nonly", "mild\ngusts", "strong\ngusts", "10 s", "3 s", "1 s", "0.3 s"])
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88), handlelength=1.0)
ax.axvline(3.5, color=TXT2, lw=0.6, ls="--")
ax.text(5.6, 0.70, "zero-mean gusts only, τ =", ha="center", fontsize=5.6, color=TXT2)
ax.text(1.5, 0.76, "mean wind (+ gusts)", ha="center", fontsize=5.6, color=TXT2)
ax.set_ylim(0, 0.8); ax.tick_params(axis="x", labelsize=5.2, length=0)
ax.set_title("(b) temporal structure of wind, s = 1", fontsize=7, loc="left")

ax = axs[2]
x = np.array([float(d[2:]) for d in DR])
for k, arm in enumerate(("T0", "T2v1.0", "L0", "RMR")):
    v = np.array([S["arm"][d][arm]["cep50"] for d in DR])
    lab = {"T0": "Near-target slow drop", "T2v1.0": "Fly-by 1.0 m/s", "L0": "Base policy", "RMR": "+ residual (ours)"}[arm]
    ax.errorbar(x + (k - 1.5) * 0.015, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=MK[arm], ls="-",
                color=COL[arm], lw=1.0, ms=3.0, mec="white", mew=0.4, elinewidth=0.6, capsize=1.0, label=lab)
ax.axvspan(1.25, 2.65, color="#f3f2ee", zorder=0)
ax.text(2.6, 0.03, "outside training range", ha="right", fontsize=5.8, color=TXT2)
ax.set_xlabel("Disturbance level $s$ (training: 1)"); ax.set_xticks(x); ax.set_xlim(-0.1, 2.65); ax.set_ylim(0, 1.25)
ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(loc="upper left", fontsize=5.8, handlelength=1.5)
ax.set_title("(c) disturbance level", fontsize=7, loc="left")
fig.savefig(os.path.join(HERE, "r1_fig_when.png")); plt.close(fig)
print("written r1_fig_time.png, r1_fig_when.png")
