"""exp_091 draft (d): four ablation-table rows side by side, all landed flights of the table itself (3 policies x 3 eval seeds x 200),
rotated so that each flight's mean wind points along +x. Two-column width.   python3 paper/data/abl_xy/fig_xy_d_row4.py -> fig_xy_d_row4.png"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from abl_xy_agg import load_row  # noqa: E402
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 8})
STY = [("L0", "기반 정책(잔차 없음)", "#2f74b5"), ("OBS", "누적 평균 없음", "#ee7d22"), ("A1", "정답: 예측기의 오차", "#2a9d5c"), ("R", "착지점 잔차(제안)", "#111111")]
L = 1.25
fig, axs = plt.subplots(1, 4, figsize=(7.16, 2.5), sharex=True, sharey=True)
for ax, (key, lab, c) in zip(axs, STY):
    d = load_row(key); ok = d["landed"]; x = np.stack([d["down"], d["cross"]], -1)[ok]; cep = float(np.median(d["release_impact_err"][ok])); m = x.mean(0)
    out = int((np.abs(x) > L).any(1).sum()); print(f"{lab}: n {len(x)}, CEP50 {cep:.3f}, mean {m.round(3).tolist()}, outside {out}")
    ax.axhline(0, lw=0.6, color="#d5d5d5", zorder=0); ax.axvline(0, lw=0.6, color="#d5d5d5", zorder=0)
    ax.scatter(x[:, 0], x[:, 1], s=3.0, marker="o", color=c, ec="k", lw=0.1, alpha=0.45, zorder=3, rasterized=True)
    ax.add_patch(plt.Circle((0, 0), cep, fill=False, lw=1.2, color="#d62728", zorder=5))
    ax.scatter(0, 0, s=60, marker="*", color="#ffd400", ec="k", lw=0.6, zorder=6)
    ax.plot(m[0], m[1], "+", ms=9, mew=2.0, color="w", zorder=6.5); ax.plot(m[0], m[1], "+", ms=8, mew=1.1, color="#d62728", zorder=7)
    ax.set(xlim=(-L, L), ylim=(-L, L), aspect="equal"); ax.set_title(lab, fontsize=8, pad=3)
    ax.set_xticks(np.arange(-1, 1.01, 0.5)); ax.set_yticks(np.arange(-1, 1.01, 0.5)); ax.tick_params(direction="in", top=True, right=True, labelsize=7)
    ax.set_xlabel("바람이 불어 가는 방향 [m]", fontsize=7.5)
axs[0].set_ylabel("바람의 옆 방향 [m]", fontsize=7.5)
hs = [plt.Line2D([], [], color="#d62728", lw=1.2), plt.Line2D([], [], color="#d62728", marker="+", ls="none", ms=8, mew=1.1), plt.scatter([], [], s=60, marker="*", color="#ffd400", ec="k", lw=0.6)]
fig.legend(hs, ["CEP50 원", "평균 착지점", "목표 지점"], loc="lower center", ncol=3, fontsize=7, frameon=False)
fig.tight_layout(pad=0.3, w_pad=0.6, rect=(0, 0.09, 1, 1)); fig.savefig(f"{H}/fig_xy_d_row4.png", dpi=300)
