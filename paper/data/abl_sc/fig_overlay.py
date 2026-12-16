"""exp_088: one-panel overlay of a few landing points per ablation arm (form of Fig. 6 in Zhai et al. 2026).
Flights are picked by a rule, never by looking at landings: the 600 matched scenarios are sorted by mean wind speed,
cut into N equal groups, and the middle scenario of each group is drawn; the policy cycles 1, 2, 4.
Every arm shows the same N flights. usage: python fig_overlay.py -> fig_overlay_{a,b,c}.png (c: mean wind >= 4 m/s, recommended)"""
import contextlib, io, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
src = open(f"{H}/abl_sc_agg.py").read().split("plt.rcParams")[0].replace("open(f\"{H}/agg_abl_sc.md\", \"w\")", "open(os.devnull, 'w')").replace("open(f\"{H}/abl_sc_stats.json\", \"w\")", "open(os.devnull, 'w')")
with contextlib.redirect_stdout(io.StringIO()): exec(src)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7})
wind = np.linalg.norm(ref[:, 2:4], axis=1); order = np.argsort(wind, kind="stable")
def pick(N, lo=0.0):
    o = order[wind[order] >= lo]; return np.array([g[len(g) // 2] for g in np.array_split(o, N)]), np.arange(N) % 3
STY = [("전체(제안)", "전체(제안)", "o", "#111111"), ("잔차 없음(기반 정책)", "잔차 없음", "s", "#2a78d6"),
       ("누적 평균 없음", "누적 평균 없음", "^", "#e07b1f"), ("정답: 예측기의 오차", "정답을 예측기의 오차로", "D", "#1a8f5a"),
       ("낙하 판정 경로만", "낙하 판정에만 보정", "v", "#8a4fc0")]
def draw(name, N, summary, lo=0.0, R=1.0, sty=STY, rings=(0.25, 0.5, 0.75, 1.0)):
    i, p = pick(N, lo); sel = wind >= lo
    fig, ax = plt.subplots(figsize=(3.45, 3.3))
    for q in rings:
        ax.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.6, ls=":", color="#999", zorder=1))
        ax.text(0, -q + 0.015, f"{q:g}", ha="center", va="bottom", fontsize=5.5, color="#777", zorder=1)
    ax.axhline(0, lw=0.5, color="#ccc", zorder=0)
    print(f"-- {name} N={N} wind {wind[i].min():.2f}..{wind[i].max():.2f}")
    for k, (key, lab, mk, c) in enumerate(sty):
        x = data[key][p, i]; ok = np.isfinite(x[:, 0]); out = int((np.abs(x[ok]) > R).any(1).sum())
        ax.scatter(x[ok, 0], x[ok, 1], marker=mk, s=15 if not summary else 12, color=c, edgecolor="k" if not summary else "none", lw=0.4, alpha=0.85 if not summary else 0.45, zorder=3, label=lab if not summary else None)
        m = np.nanmean(data[key][:, sel].reshape(-1, 2), 0)
        if summary: ax.scatter(*m, marker=mk, s=62, color=c, edgecolor="w", lw=0.9, zorder=6, label=lab)
        print(f"{lab}: shown {ok.sum()} out {out} | shown mean {np.nanmean(x[:,0]):+.2f} med {np.nanmedian(np.linalg.norm(x,axis=1)):.2f} | all mean {m[0]:+.2f} med {med(data[key][:, sel]):.2f} n {int(np.isfinite(data[key][:, sel, 0]).sum())}")
    ax.plot(0, 0, "*", ms=10, color="#ffd400", mec="k", mew=0.5, zorder=7, label="목표")
    ax.set(xlim=(-R, R), ylim=(-R, R), aspect="equal", xlabel="바람이 부는 방향 [m]", ylabel="바람의 옆 방향 [m]")
    ax.annotate("", (-0.55 * R, -0.9 * R), (-0.95 * R, -0.9 * R), arrowprops=dict(arrowstyle="-|>", lw=0.9, color="#444")); ax.text(-0.95 * R, -0.87 * R, "바람", fontsize=6.5, color="#444", va="bottom")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.19), ncol=3, labelspacing=0.9, fontsize=6, frameon=False, columnspacing=1, handletextpad=0.3)
    ax.tick_params(direction="in", length=2.5, labelsize=6); fig.savefig(f"{H}/{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
draw("fig_overlay_a", 12, False); draw("fig_overlay_b", 30, True)
draw("fig_overlay_c", 20, True, lo=4.0, R=1.5, sty=STY[:4], rings=(0.5, 1.0, 1.5))
