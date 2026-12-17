"""기반 정책의 학습 곡선 (a) 에피소드 보상 (b) 1 m 이내 착지 비율. 자료 paper/data/train_curves/train_curves.json"""
import json, os
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "..", "data", "train_curves", "train_curves.json")
T = json.load(open(R))["train"]
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
ARMS = [("s1", "정책 A", "#4a3aa7", "-"), ("s2", "정책 B", "#eb6834", "--"), ("s4", "정책 C", "#0b7f8a", "-.")]  # 주석(12-18): 낙하를 배우지 못한 시드 s3은 그리지 않는다
W, NMAX = 25, 1000
def ma(y):  # 뒤쪽 25회 이동 평균(앞부분은 있는 만큼만)
    c = np.cumsum(np.insert(np.asarray(y, float), 0, 0.0)); i = np.arange(1, len(y) + 1); j = np.maximum(i - W, 0)
    return (c[i] - c[j]) / (i - j)
fig, axs = plt.subplots(1, 2, figsize=(3.5, 1.5), gridspec_kw=dict(wspace=0.42))
for k, lab, c, ls in ARMS:
    x = np.asarray(T[k]["iterations"]); m = x < NMAX
    for ax, key, f in ((axs[0], "reward", 1.0), (axs[1], "success", 100.0)):
        y = ma(np.asarray(T[k][key], float) * f)
        ax.plot(x[m], y[m], color=c, ls=ls, lw=1.1, label=lab)
        print(k, key, {n: round(float(y[n - 1]), 2) for n in (100, 250, 500, 750, 1000)}, "raw max", round(float(np.max(np.asarray(T[k][key])[m]) * f), 2))
for ax, yl, t in ((axs[0], "에피소드 보상", "(a) 보상"), (axs[1], "1 m 이내 착지 비율 [%]", "(b) 착지 성공")):
    ax.set_xlabel("학습 반복"); ax.set_ylabel(yl); ax.set_xlim(0, NMAX); ax.set_xticks([0, 500, 1000])
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True); ax.set_title(t, fontsize=7, loc="left")
axs[1].set_ylim(-3, 100)
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=3, handlelength=2.2, columnspacing=1.0)
fig.savefig(os.path.join(H, "..", "figures", "fig_train.png"))
