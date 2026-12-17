"""Figure 6: landing error by mean wind, wind structure and disturbance level (policies: paper/data/r2exp; model-based methods: paper/data/e90).
Copied from paper/figures/make_figs_r1.py; only the method names changed (r7, 2026-12-17)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "data")
R2 = json.load(open(os.path.join(DATA, "r2exp", "r2_stats.json"))); E90 = json.load(open(os.path.join(DATA, "e90", "fig7_stats.json")))
M4 = json.load(open(os.path.join(DATA, "m4_fresh", "m4_stats.json")))
DR = ["dr0", "dr0.5", "dr1.0", "dr1.5", "dr2.0", "dr2.5"]
WIND = ["steady", "realA", "realB", "tau10", "tau3", "tau1", "tau0.3"]
RCOL = {"CCv1.0": "#ee7d22", "WCv1.0": "#c2410c"}; RMK = {"CCv1.0": "^", "WCv1.0": "D"}
RLAB = {"CCv1.0": "CCIP 1.0 m/s", "WCv1.0": "바람 보정 CCIP 1.0 m/s"}
COL = {"RMR": "#2a78d6", "L0": "#1baf7a"}
LAB_BAR = {"L0": "기반 정책", "RMR": "착지점 잔차(제안)"}
MK = {"L0": "s", "RMR": "o"}   # 시간-오차 그림과 같은 도형, 검은 테두리(r7)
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



# ---- 그림 5(PDF 그림 6): (a) 풍속 구간 (b) 바람의 시간 구조 (c) 외란 세기 — 확인용 seed 6000-8000(r2.3) ----
F6, F6B = R2["fig6"], R2["fig6_bins"]["dr1.0"]
assert abs(F6["dr1.0"]["RMR"]["cep50"][0] - M4["new_local"]["arm"]["RMR"]["cep50"][0]) < 1e-9   # s=1 점 = 표 V
fig, axs = plt.subplots(1, 3, figsize=(7.1, 1.57),  # r3.2(16번 10.1절 N3): 높이 1.85 → 1.57(−15%)
                         gridspec_kw=dict(width_ratios=[0.75, 1.6, 1.25], wspace=0.28))
ax = axs[0]
bars(ax, ["<2", "2-4", ">=4"], lambda b: F6B[b], ["< 2", "2–4", "≥ 4"])
ax.set_xlabel("평균풍 [m/s]"); ax.set_ylabel(YL); ax.set_ylim(0, 0.85); ax.tick_params(axis="x", length=0)
ax.set_title("(a) 평균풍 구간, s = 1", fontsize=7, loc="left")

ax = axs[1]
bars(ax, ["dr1.0"] + WIND, lambda c: F6[c], ["기본", "평균풍\n만", "약한\n돌풍", "강한\n돌풍", "10 s", "3 s", "1 s", "0.3 s"])
# 모델 기반 방법(1.0 m/s, 고도 6.1 m, 정책과 같은 잡음 관측): exp_090, 조건마다 600회
for m, dx in (("CCv1.0", -0.19), ("WCv1.0", 0.19)):
    v = np.array([E90["base"]["arm"][m]["cep50"]] + [E90["wind"][c]["arm"][m]["cep50"] for c in WIND])
    ax.errorbar(np.arange(len(v)) + dx, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=RMK[m], ms=3.2,
                color=RCOL[m], mec="k", mew=0.4, ls="none", elinewidth=0.6, capsize=1.0, label=RLAB[m])
ax.axvline(3.5, color=TXT2, lw=0.6, ls="--")
ax.text(5.55, 0.835, "평균이 0인 돌풍만,\n상관 시간 τ =", ha="center", va="top", fontsize=5.4, linespacing=1.1, color=TXT2)
ax.text(1.5, 0.835, "평균풍(+ 돌풍)", ha="center", va="top", fontsize=5.6, color=TXT2)
ax.set_ylim(0, 0.85); ax.tick_params(axis="x", labelsize=5.2, length=0)
ax.set_title("(b) 바람의 시간 구조, s = 1", fontsize=7, loc="left")

ax = axs[2]
x = np.array([float(d[2:]) for d in DR])
for k, arm in enumerate(("L0", "RMR")):
    v = np.array([F6[d][arm]["cep50"] for d in DR])
    ax.errorbar(x + k * 0.015, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=MK[arm], ls="-",
                color=COL[arm], lw=1.0, ms=3.4, mec="k", mew=0.4, elinewidth=0.6, capsize=1.0, label=LAB_BAR[arm])
for m, ls, dx in (("CCv1.0", "-", -0.015), ("WCv1.0", "--", 0.03)):
    v = np.array([(E90["base"] if d == "dr1.0" else E90["dr"][d[2:]])["arm"][m]["cep50"] for d in DR])
    ax.errorbar(x + dx, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=RMK[m], ls=ls, color=RCOL[m], lw=0.9, ms=3.2,
                mec="k", mew=0.4, elinewidth=0.6, capsize=1.0, label=RLAB[m])
ax.axvspan(1.25, 2.65, color="#f3f2ee", zorder=0)
ax.text(2.6, 0.03, "학습 범위 밖", ha="right", fontsize=5.8, color=TXT2)
ax.set_xlabel("외란 세기 $s$ (학습: 1)"); ax.set_xticks(x); ax.set_xlim(-0.1, 2.65); ax.set_ylim(0, 1.75)  # r3.2: 높이를 줄인 뒤 범례가 곡선과 겹쳐 위로 여유
ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
H, L = ax.get_legend_handles_labels()
fig.legend(H, L, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=6.5, handlelength=1.8, columnspacing=2.0)  # 세 그림 공통
ax.set_title("(c) 외란 세기", fontsize=7, loc="left")
fig.savefig(os.path.join(HERE, "..", "figures", "fig6_wind.png")); plt.close(fig)
