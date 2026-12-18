"""exp_091 draft (e): the ablation table's own flights in the format of paper/assets/scripts/fig8_ablation.py.
Policy A (s1), eval seed 6000, the first 30 landed flights of every condition in slot order (the same 30 scenarios for all four),
one axes, wind drawn upwards as in the fixed-wind figure.   python3 paper/data/abl_xy/fig_xy_e_first30_up.py -> fig_xy_e_first30_up.png"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from abl_xy_agg import load_row  # noqa: E402
N, X, Y = 30, (-1.5, 1.5), (-1.5, 1.5)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 8})
STY = [("L0", "잔차 없음", "s", "#2f74b5", 22), ("OBS", "누적 평균 없음", "^", "#ee7d22", 27),
       ("A1", "예측기의 오차로 학습", "D", "#2a9d5c", 20), ("R", "착지점 잔차(제안)", "o", "#111111", 22)]
fig, ax = plt.subplots(figsize=(3.45, 3.95))
for q in (0.5, 1.0):
    ax.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.8, ls=":", color="#888", zorder=1))
    ax.text(-q * .766, q * .643, f"{q:g}", ha="center", va="center", fontsize=6, color="#666", zorder=1.5, bbox=dict(fc="w", ec="none", pad=0.4))
ax.axhline(0, lw=0.7, color="#d5d5d5", zorder=0); ax.axvline(0, lw=0.7, color="#d5d5d5", zorder=0)
Hd, slots = {}, []
for a, lab, mk, c, ms in STY:
    d = load_row(a, pols=("s1",), seeds=(6000,)); ok = d["landed"]; slots.append(np.flatnonzero(ok)[:N])
    x = np.stack([-d["cross"], d["down"]], -1)[ok]; s = x[:N]      # wind upwards: x = to the right of the wind, y = downwind
    out = (s[:, 0] < X[0]) | (s[:, 0] > X[1]) | (s[:, 1] < Y[0]) | (s[:, 1] > Y[1])
    print(a, "landed", len(x), "| shown mean (right, downwind)", s.mean(0).round(3), "median error shown", np.median(np.linalg.norm(s, axis=1)).round(3), "| outside", int(out.sum()))
    Hd[lab] = ax.scatter(s[:, 0], s[:, 1], s=ms, marker=mk, color=c, ec="k", lw=0.5, zorder=4 if a == "R" else 3, label=lab)
print("same slots for all four:", all(np.array_equal(slots[0], s) for s in slots), "last slot", [int(s[-1]) for s in slots])
Hd["목표 지점"] = ax.scatter(0, 0, s=110, marker="*", color="#ffd400", ec="k", lw=0.7, zorder=5)
ax.set(xlim=X, ylim=Y, aspect="equal", xlabel="바람의 옆 방향 [m]", ylabel="바람이 불어 가는 방향 [m]")
ax.set_xticks(np.arange(-1.5, 1.51, 0.5)); ax.set_yticks(np.arange(-1.5, 1.51, 0.5))
ax.tick_params(which="both", direction="in", top=True, right=True, labelsize=7)
ax.annotate("", (-1.32, 1.38), (-1.32, 0.98), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#444")); ax.text(-1.24, 1.18, "바람", fontsize=7, va="center", color="#333")
k = ["착지점 잔차(제안)", "잔차 없음", "누적 평균 없음", "예측기의 오차로 학습", "목표 지점"]
fig.legend([Hd[i] for i in k], k, loc="lower center", ncol=3, fontsize=6.5, frameon=False, handletextpad=0.2, columnspacing=1.0)
fig.tight_layout(pad=0.3, rect=(0, 0.085, 1, 1)); fig.savefig(f"{H}/fig_xy_e_first30_up.png", dpi=300)
