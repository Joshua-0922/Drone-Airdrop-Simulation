"""Figure: repeated drops under one fixed 5 m/s crosswind, policy A. First 30 landed flights of the proposed method, first 10 of the other conditions.
Data: paper/data/abl_fix/eval (exp_089). Drawing style of data/abl_fix/abl_fix_agg.py."""
import json, pathlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
P = pathlib.Path(__file__).resolve().parents[2]
N, NO, X, Y = 30, 10, (-1.5, 1.5), (-1.5, 1.5)   # points shown: proposed N, other conditions NO
def load(arm):
    e = json.load(open(P / f"data/abl_fix/eval/XL_{arm}_s1_s6000.json"))["episodes"]; o = np.argsort(e["slot"], kind="stable")
    ok = np.array(e["landed"], bool)[o]
    m = np.array([[np.nan if v is None else v for v in e[k]] for k in ("miss_x", "miss_y")], float).T[o]
    return m[ok]
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 8})
STY = [("L0", "잔차 없음", "s", "#2f74b5", 22), ("NOMEAN", "누적 평균 없음", "^", "#ee7d22", 27),
       ("A1", "예측기의 오차로 학습", "D", "#2a9d5c", 20), ("HAND", "착지점 잔차(제안)", "o", "#111111", 22)]
fig, ax = plt.subplots(figsize=(3.45, 3.95))
for q in (0.5, 1.0):
    ax.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.8, ls=":", color="#888", zorder=1))
    ax.text(-q * .766, q * .643, f"{q:g}", ha="center", va="center", fontsize=6, color="#666", zorder=1.5, bbox=dict(fc="w", ec="none", pad=0.4))
ax.axhline(0, lw=0.7, color="#d5d5d5", zorder=0); ax.axvline(0, lw=0.7, color="#d5d5d5", zorder=0)
H = {}
for a, lab, mk, c, ms in STY:
    x = load(a); s = x[:N if a == "HAND" else NO]; out = (s[:, 0] < X[0]) | (s[:, 0] > X[1]) | (s[:, 1] < Y[0]) | (s[:, 1] > Y[1])
    print(a, "n", len(x), "mean all", x.mean(0).round(3), "mean shown", s.mean(0).round(3), "outside", s[out].round(2).tolist())
    H[lab] = ax.scatter(s[:, 0], s[:, 1], s=ms, marker=mk, color=c, ec="k", lw=0.5, zorder=4 if a == "HAND" else 3, label=lab)
H["목표 지점"] = ax.scatter(0, 0, s=110, marker="*", color="#ffd400", ec="k", lw=0.7, zorder=5)
ax.set(xlim=X, ylim=Y, aspect="equal", xlabel="비행 방향 [m]", ylabel="비행의 옆 방향 [m]")
ax.set_xticks(np.arange(-1.5, 1.51, 0.5)); ax.set_yticks(np.arange(-1.5, 1.51, 0.5))
ax.tick_params(which="both", direction="in", top=True, right=True, labelsize=7)
ax.annotate("", (-1.32, 1.38), (-1.32, 0.98), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#444")); ax.text(-1.24, 1.18, "바람\n5 m/s", fontsize=7, va="center", color="#333")
k = ["착지점 잔차(제안)", "잔차 없음", "누적 평균 없음", "예측기의 오차로 학습", "목표 지점"]
fig.legend([H[i] for i in k], k, loc="lower center", ncol=3, fontsize=6.5, frameon=False, handletextpad=0.2, columnspacing=1.0)
fig.tight_layout(pad=0.3, rect=(0, 0.085, 1, 1)); fig.savefig(P / "assets/figures/fig8_ablation.png", dpi=300)
