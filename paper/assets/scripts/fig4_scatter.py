"""Figure 4: landing points of every delivered flight of the basic sample, target-centred, world axes (paper/data/fig4/eval)."""
import json, os; import numpy as np; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); D = f"{H}/../../data/fig4/eval"; M = json.load(open(f"{H}/../../data/g3/g3_stats.json"))["base"]
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 7.5, "axes.unicode_minus": False, "axes.edgecolor": "#555"})
fig, ax = plt.subplots(1, 2, figsize=(3.45, 2.15), sharey=True); R = 1.6
for a, (k, g, c, t) in zip(ax, (("L0", "L0", "#1baf7a", "기반 정책"), ("HAND", "R", "#2a78d6", "착지점 잔차(제안)"))):
    p = []
    for s in (6000, 7000, 8000):
        for q in ("s1", "s2", "s4"):
            e = json.load(open(f"{D}/{k}_{q}_s{s}.json"))["episodes"]; assert len(e["landed"]) == 200
            p += [(x, y) for x, y, l in zip(e["miss_x"], e["miss_y"], e["landed"]) if l]
    p = np.array(p, float); e = np.hypot(*p.T); m, p90 = np.median(e), np.percentile(e, 90); out = int((np.abs(p).max(1) > R).sum())
    print(k, len(p), "median %.4f p90 %.4f" % (m, p90), "published", M[g]["cep50"][0], M[g]["cep90"][0], "outside", out); assert abs(m - M[g]["cep50"][0]) < 1e-3
    a.scatter(*p.T, s=2.2, color=c, lw=0, alpha=0.55)
    a.add_patch(plt.Circle((0, 0), m, fill=False, ec="k", lw=1.0)); a.add_patch(plt.Circle((0, 0), p90, fill=False, ec="k", lw=0.8, ls="--")); a.plot(0, 0, "+", color="k", ms=5, mew=0.9)
    a.set(xlim=(-R, R), ylim=(-R, R), aspect="equal", xticks=(-1, 0, 1), yticks=(-1, 0, 1), xlabel="x [m]"); a.set_title(t, fontsize=8, pad=3)
    a.text(0.03, 0.03, f"CEP50 {m:.3f} m", transform=a.transAxes, fontsize=6.5, bbox=dict(fc="w", ec="none", pad=1, alpha=0.85))
ax[0].set_ylabel("y [m]", labelpad=0); fig.tight_layout(pad=0.3, w_pad=0.6); fig.savefig(f"{H}/../figures/fig4_scatter.png", dpi=300)
