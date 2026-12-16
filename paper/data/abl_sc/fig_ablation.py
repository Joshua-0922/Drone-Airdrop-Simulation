"""exp_088: ablation landing figure in the form of Fig. 6 of Zhai et al. 2026 (opaque markers, 5 points per ablation, black = ours).
Points are picked by one rule for every arm, never by eye: deliveries with mean wind >= LO are sorted by downwind offset,
cut into N equal groups, and the middle delivery of each group is drawn (N = 5; 30 for the full method).
usage: python fig_ablation.py -> fig_ablation{,_mean}.png"""
import contextlib, io, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
src = open(f"{H}/abl_sc_agg.py").read().split("plt.rcParams")[0]
for f in ("agg_abl_sc.md", "abl_sc_stats.json"): src = src.replace('open(f"{H}/%s", "w")' % f, "open(os.devnull, 'w')")
with contextlib.redirect_stdout(io.StringIO()): exec(src)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 8})
wind = np.linalg.norm(ref[:, 2:4], axis=1)
STY = [("전체(제안)", "제안 방법", "o", "#111111", 30), ("잔차 없음(기반 정책)", "잔차 없음", "s", "#2f74b5", 5),
       ("누적 평균 없음", "누적 평균 없음", "^", "#ee7d22", 5), ("정답: 예측기의 오차", "예측기 오차로 학습", "D", "#2a9d5c", 5)]
def draw(name, mean, lo, X=(-1.2, 2.0), Y=(-1.9, 1.3), rings=(0.25, 0.5, 0.75, 1.0)):
    fig, ax = plt.subplots(figsize=(3.45, 3.45))
    for q in rings:
        ax.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.8, ls=":", color="#999", zorder=1))
        ax.text(0, -q, f"{q:g}", ha="center", va="center", fontsize=6, color="#777", zorder=1.5, bbox=dict(fc="w", ec="none", pad=0.4))
    ax.axhline(0, lw=0.7, color="#d5d5d5", zorder=0)
    for key, lab, mk, c, N in STY:
        x = data[key][:, wind >= lo].reshape(-1, 2); x = x[np.isfinite(x[:, 0])]; x = x[np.argsort(x[:, 0], kind="stable")]
        s = x[[len(x) * (2 * j + 1) // (2 * N) for j in range(N)]]; m = x.mean(0)
        out = int(((s[:, 0] < X[0]) | (s[:, 0] > X[1]) | (s[:, 1] < Y[0]) | (s[:, 1] > Y[1])).sum()); assert out == 0
        ax.scatter(s[:, 0], s[:, 1], marker=mk, s=30 if mk != "D" else 26, color=c, edgecolor="k", lw=0.6, zorder=3 if N > 5 else 4, label=lab)
        if mean: ax.plot([m[0]] * 2, [Y[1] - 0.16, Y[1]], color=c, lw=3, solid_capstyle="butt", zorder=5)
        e = lambda q: np.median(np.linalg.norm(q, axis=1))
        print(f"{name} {lab}: n={len(x)} out={out} | shown mean {s[:,0].mean():+.2f}/{s[:,1].mean():+.2f} med {e(s):.2f} | all mean {m[0]:+.2f}/{m[1]:+.2f} med {e(x):.2f}")
    ax.plot(0, 0, "*", ms=13, color="#ffd400", mec="k", mew=0.7, zorder=7, label="목표", ls="none")
    ax.set(xlim=X, ylim=Y, aspect="equal", xlabel="바람이 부는 방향 [m]", ylabel="바람의 옆 방향 [m]")
    ax.set_xticks(np.arange(-1.0, 2.1, 0.5)); ax.set_yticks(np.arange(-1.5, 1.1, 0.5)); ax.minorticks_on()
    ax.annotate("", (-0.5, -1.65), (-1.1, -1.65), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#444")); ax.text(-0.8, -1.61, "바람 방향", fontsize=7, color="#333", ha="center", va="bottom")
    if mean: ax.text(0.78, Y[1] - 0.09, "◀ 조건별 평균", fontsize=6.5, color="#333", va="center")
    ax.legend(loc="lower right", fontsize=6.5, framealpha=1, facecolor="#f7f7f7", edgecolor="#bbb", handletextpad=0.3, borderpad=0.4, labelspacing=0.55)
    ax.tick_params(which="both", direction="in", top=True, right=True, labelsize=7); fig.savefig(f"{H}/{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
draw("fig_ablation", False, 4.0); draw("fig_ablation_mean", True, 4.0)
