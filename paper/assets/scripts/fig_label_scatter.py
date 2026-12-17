"""Label scatter: error left by the base policy (label) against the predictor error, both along the scenario mean wind.
Data: paper/data/e0/eval L0 (policies s1, s2, s4 x seeds 6000-8000 x 200 = 1800 flights, 1767 landed), exp_080.
One point per flight, 1:1 line, least-squares line, means of three mean-wind bins (<2, 2-4, >=4 m/s).
Usage: python3 fig_label_scatter.py              -> ../figures/fig_label_scatter.png (recommended)
       python3 fig_label_scatter.py wind DIR     -> DIR/cand2_wind_axis.png (both distances against mean wind)
       python3 fig_label_scatter.py nowind DIR   -> DIR/cand3_trained_without_wind.png (upwind offset of the predicted point at
                                                    release: base policies vs one policy trained without wind, abl_sc L0_B4b)"""
import glob, json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "..", "data")
G, B, O, GR = "#1baf7a", "#2a78d6", "#ee7d22", "#52514e"
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 7.5, "axes.unicode_minus": False, "axes.edgecolor": "#555",
                     "legend.fontsize": 6.8, "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


def load(pat, n):
    """rows: mean wind speed, e (landing - target), a (predicted - target at release), both along the mean wind; landed flights."""
    out, f = [], sorted(glob.glob(os.path.join(D, pat))); assert len(f) == n, (pat, len(f))
    for p in f:
        ep = json.load(open(p))["episodes"]; g = lambda k: np.array([np.nan if v is None else v for v in ep[k]], float)
        wx, wy = g("scn_wind_x"), g("scn_wind_y"); w = np.hypot(wx, wy); ux, uy = wx / w, wy / w
        e, a = g("miss_x") * ux + g("miss_y") * uy, g("pred_nom_x") * ux + g("pred_nom_y") * uy
        k = (g("landed") > 0.5) & np.isfinite(e) & np.isfinite(a); out.append(np.stack([w, e, a], 1)[k])
    return np.concatenate(out)


def bins(w, y, edges=(0, 1, 2, 3, 4, 5, 9)):
    k = [(w >= lo) & (w < hi) for lo, hi in zip(edges[:-1], edges[1:])]
    return np.array([[w[i].mean(), y[i].mean(), 1.96 * y[i].std(ddof=1) / np.sqrt(i.sum())] for i in k]).T


W, E, A = load("e0/eval/L0_s*.json", 9).T; M = E - A
assert len(E) == 1767 and abs(E.mean() - 0.354) < 1e-3 and abs(M.mean() - 0.542) < 1e-3 and abs(A.mean() + 0.189) < 1e-3
s, c = np.polyfit(M, E, 1)
LO, HI = -0.6, 2.0; out = int(((M < LO) | (M > HI) | (E < LO) | (E > HI)).sum())
print(f"n {len(E)}  slope {s:.3f}  intercept {c:+.3f}  below 1:1 {100 * (E < M).mean():.1f}%  outside axes {out}")


def panel_scatter(ax):
    ax.axhline(0, color="#cfcdc8", lw=0.6, zorder=0); ax.axvline(0, color="#cfcdc8", lw=0.6, zorder=0)
    ax.scatter(M, E, s=3.2, color=G, lw=0, alpha=0.5, label="비행 한 번")
    x = np.array([LO, HI])
    ax.plot(x, x, "--", color="k", lw=1.0, label="두 값이 같은 선")
    ax.plot(x, s * x + c, "-", color="k", lw=1.5, label="회귀선")
    P = []
    for lo, hi in ((0, 2), (2, 4), (4, 9)):
        k = (W >= lo) & (W < hi); P.append((M[k].mean(), E[k].mean())); print(f"  wind {lo}-{hi}: n {k.sum()}  predictor {P[-1][0]:.3f}  label {P[-1][1]:.3f}")
    ax.plot(*np.array(P).T, "s", color=O, mec="k", mew=0.8, ms=6, ls="none", label="평균풍 구간별 평균", zorder=5)
    ax.set(xlim=(LO, HI), ylim=(LO, HI), aspect="equal", xticks=(-0.5, 0, 0.5, 1, 1.5, 2), yticks=(-0.5, 0, 0.5, 1, 1.5, 2))
    ax.set_xlabel("예측기의 오차 [m]"); ax.set_ylabel("남은 착지 오차(잔차의 정답) [m]", labelpad=1)


mode = sys.argv[1] if len(sys.argv) > 1 else "main"
if mode == "main":
    fig, ax = plt.subplots(figsize=(3.35, 3.2)); panel_scatter(ax)
    ax.legend(loc="upper left", handlelength=1.8, labelspacing=0.25, borderpad=0.35, framealpha=0.8, edgecolor="#bbb", fancybox=False)
    fig.savefig(os.path.join(H, "..", "figures", "fig_label_scatter.png"))
elif mode == "wind":
    fig, ax = plt.subplots(figsize=(3.35, 2.5)); ax.axhline(0, color="#cfcdc8", lw=0.6, zorder=0)
    for y, col, mk, t in ((M, O, "^", "예측기의 오차"), (E, G, "s", "남은 착지 오차(잔차의 정답)")):
        ax.scatter(W, y, s=2.2, color=col, lw=0, alpha=0.3)
        x, m, h = bins(W, y); ax.errorbar(x, m, yerr=h, fmt=mk + "-", color=col, mec="k", mew=0.7, ms=5, lw=1.4, elinewidth=0.7, ecolor="k", label=t, zorder=5)
    ax.set(xlim=(0, 6.3), ylim=(-0.6, 2.0), xlabel="평균풍 [m/s]"); ax.set_ylabel("바람이 부는 쪽으로 잰 거리 [m]", labelpad=1)
    ax.legend(loc="upper left", handlelength=1.8, labelspacing=0.25, framealpha=0.92, edgecolor="#bbb", fancybox=False)
    fig.savefig(os.path.join(sys.argv[2], "cand2_wind_axis.png"))
elif mode == "nowind":
    Wn, En, An = load("abl_sc/eval/L0_B4b_s*.json", 3).T; assert abs(An.mean() + 0.079) < 1e-3
    fig, ax = plt.subplots(figsize=(3.35, 2.3)); ax.axhline(0, color="#cfcdc8", lw=0.6, zorder=0)
    for w, a, col, mk, t in ((W, A, G, "s", "기반 정책(바람 속에서 학습)"), (Wn, An, "#8a8a86", "o", "바람 없이 학습한 정책")):
        ax.scatter(w, -a, s=2.2, color=col, lw=0, alpha=0.35)
        x, m, h = bins(w, -a); ax.errorbar(x, m, yerr=h, fmt=mk + "-", color=col, mec="k", mew=0.7, ms=5, lw=1.4, elinewidth=0.7, ecolor="k", label=t, zorder=5)
    ax.set(xlim=(0, 6.3), ylim=(-0.5, 1.2), xlabel="평균풍 [m/s]"); ax.set_ylabel("예측 착지점이 바람 반대쪽으로\n벗어난 거리 [m]", labelpad=1)
    ax.legend(loc="upper left", handlelength=1.8, labelspacing=0.25, framealpha=0.92, edgecolor="#bbb", fancybox=False)
    fig.savefig(os.path.join(sys.argv[2], "cand3_trained_without_wind.png"))
