"""exp_091 draft figures: landing points of the ablation table's own flights, rotated into each flight's mean-wind direction.
Style of paper/assets/scripts/fig8_ablation.py (filled markers with a black edge, Korean labels only in the legend below the axes).

  python3 paper/data/abl_xy/fig_abl_xy.py   ->  fig_xy_a_all.png, fig_xy_a_all_mean.png, fig_xy_b_first30.png, fig_xy_c_rows.png

a  all landed flights of four conditions (3 policies x 3 eval seeds x 200), one axes
a_mean  the same with every condition's mean landing point drawn large
b  the first N = 30 landed flights of each condition in slot order, policy s1, eval seed 6000 (the rule of the fixed-wind figure)
c  one panel per table row, all landed flights, with the CEP50 circle
"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from abl_xy_agg import ROWS, load_row  # noqa: E402

plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 8})
STY = [("L0", "잔차 없음", "s", "#2f74b5", 22), ("OBS", "누적 평균 없음", "^", "#ee7d22", 27),
       ("A1", "예측기의 오차로 학습", "D", "#2a9d5c", 20), ("R", "착지점 잔차(제안)", "o", "#111111", 22)]
ORDER = ["착지점 잔차(제안)", "잔차 없음", "누적 평균 없음", "예측기의 오차로 학습", "목표 지점"]
X = Y = (-1.5, 1.5)


def pts(d):
    ok = d["landed"]
    return np.stack([d["down"], d["cross"]], -1)[ok]


def base(ax, lim=X, rings=(0.5, 1.0), ring_labels=True):
    for q in rings:
        ax.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.8, ls=":", color="#888", zorder=1))
        if ring_labels:
            ax.text(-q * .766, q * .643, f"{q:g}", ha="center", va="center", fontsize=6, color="#666", zorder=1.5, bbox=dict(fc="w", ec="none", pad=0.4))
    ax.axhline(0, lw=0.7, color="#d5d5d5", zorder=0); ax.axvline(0, lw=0.7, color="#d5d5d5", zorder=0)
    ax.set(xlim=lim, ylim=lim, aspect="equal")
    ax.set_xticks(np.arange(lim[0], lim[1] + 0.01, 0.5)); ax.set_yticks(np.arange(lim[0], lim[1] + 0.01, 0.5))
    ax.tick_params(which="both", direction="in", top=True, right=True, labelsize=7)


def outside(s):
    return int(((s[:, 0] < X[0]) | (s[:, 0] > X[1]) | (s[:, 1] < Y[0]) | (s[:, 1] > Y[1])).sum())


def overlay(name, data, n_first=None, ms_scale=1.0, alpha=1.0, lw=0.5, mean=False):
    fig, ax = plt.subplots(figsize=(3.45, 3.95)); base(ax); hd = {}
    for z, (key, lab, mk, c, ms) in enumerate(STY):
        x = pts(data[key]); s = x if n_first is None else x[:n_first]
        print(f"{name} {lab}: shown {len(s)} of {len(x)} landed, outside the axes {outside(s)}, shown mean {s.mean(0).round(3).tolist()}, "
              f"shown median error {np.median(np.linalg.norm(s, axis=1)):.3f}, all mean {x.mean(0).round(3).tolist()}")
        ax.scatter(s[:, 0], s[:, 1], s=ms * ms_scale, marker=mk, color=c, ec="k", lw=lw, alpha=alpha, zorder=4 if key == "R" else 3, rasterized=n_first is None)
        hd[lab] = ax.scatter([], [], s=ms, marker=mk, color=c, ec="k", lw=0.5)   # legend handle at the figure-8 size, opaque
        if mean:
            m = x.mean(0); ax.scatter(m[0], m[1], s=ms * 3.2, marker=mk, color=c, ec="w", lw=1.4, zorder=6); ax.scatter(m[0], m[1], s=ms * 3.2, marker=mk, color="none", ec="k", lw=0.6, zorder=6.1)
    hd["목표 지점"] = ax.scatter(0, 0, s=110, marker="*", color="#ffd400", ec="k", lw=0.7, zorder=7)
    ax.set(xlabel="바람이 부는 방향 [m]", ylabel="바람의 옆 방향 [m]")
    ax.annotate("", (-0.92, 1.33), (-1.38, 1.33), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#444")); ax.text(-1.15, 1.16, "바람", fontsize=7, ha="center", va="center", color="#333")
    fig.legend([hd[i] for i in ORDER], ORDER, loc="lower center", ncol=3, fontsize=6.5, frameon=False, handletextpad=0.2, columnspacing=1.0)
    fig.tight_layout(pad=0.3, rect=(0, 0.085, 1, 1)); fig.savefig(f"{H}/{name}.png", dpi=300); plt.close(fig)


allrows = {key: load_row(key) for _, key, *_ in ROWS}
overlay("fig_xy_a_all", allrows, ms_scale=0.12, alpha=0.45, lw=0.15)
overlay("fig_xy_a_all_mean", allrows, ms_scale=0.12, alpha=0.30, lw=0.15, mean=True)
s1 = {key: load_row(key, pols=("s1",), seeds=(6000,)) for key, *_ in STY}
overlay("fig_xy_b_first30", s1, n_first=30)
ok = np.stack([s1[k]["landed"] for k, *_ in STY]); first = [np.flatnonzero(o)[:30] for o in ok]
print("b: slots shown per condition identical:", all(np.array_equal(first[0], f) for f in first), "| last slot shown:", [int(f[-1]) for f in first])

# c: one panel per table row
fig, axs = plt.subplots(3, 3, figsize=(7.16, 7.4), sharex=True, sharey=True)
col = {"L0": "#2f74b5", "R": "#111111", "OBS": "#ee7d22", "A1": "#2a9d5c"}
for ax, (lab, key, *_r) in zip(axs.ravel(), ROWS):
    d = allrows[key]; x = pts(d); cep = float(np.median(d["release_impact_err"][d["landed"]])); m = x.mean(0)
    base(ax, ring_labels=False)
    ax.scatter(x[:, 0], x[:, 1], s=3.2, marker="o", color=col.get(key, "#7a7f87"), ec="k", lw=0.12, alpha=0.5, zorder=3, rasterized=True)
    ax.add_patch(plt.Circle((0, 0), cep, fill=False, lw=1.3, color="#d62728", zorder=5))
    ax.scatter(0, 0, s=70, marker="*", color="#ffd400", ec="k", lw=0.6, zorder=6)
    ax.plot(m[0], m[1], "+", ms=9, mew=1.6, color="w", zorder=6.5); ax.plot(m[0], m[1], "+", ms=8, mew=1.0, color="#d62728", zorder=7)
    ax.set_title(f"{lab}", fontsize=8, pad=3)
    ax.text(0.03, 0.03, f"CEP50 {cep:.3f} m\n평균 ({m[0]:+.2f}, {m[1]:+.2f}) m\n착지 {len(x)}회, 범위 밖 {outside(x)}회", transform=ax.transAxes, fontsize=6.2, va="bottom",
            bbox=dict(fc="w", ec="none", alpha=0.8, pad=1.0), zorder=8)
    print(f"c {lab}: n {len(x)}, CEP50 {cep:.3f}, mean {m.round(3).tolist()}, outside {outside(x)}")
for ax in axs[-1]: ax.set_xlabel("바람이 부는 방향 [m]")
for ax in axs[:, 0]: ax.set_ylabel("바람의 옆 방향 [m]")
hs = [plt.Line2D([], [], color="#d62728", lw=1.3), plt.Line2D([], [], color="#888", lw=0.8, ls=":"), plt.Line2D([], [], color="#d62728", marker="+", ls="none", ms=8, mew=1.0),
      plt.scatter([], [], s=70, marker="*", color="#ffd400", ec="k", lw=0.6)]
fig.legend(hs, ["CEP50 원", "0.5 m, 1.0 m 원", "평균 착지점", "목표 지점"], loc="lower center", ncol=4, fontsize=7, frameon=False)
fig.tight_layout(pad=0.4, rect=(0, 0.03, 1, 1)); fig.savefig(f"{H}/fig_xy_c_rows.png", dpi=250); plt.close(fig)
