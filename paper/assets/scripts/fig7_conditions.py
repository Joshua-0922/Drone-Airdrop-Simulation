"""Figure 7: payload mass, observation noise, target distance (exp_086; paper/data/g3/g3_stats.json)."""
import json, os; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(f"{H}/../../data/g3/g3_stats.json"))
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#555"})
P = [("(a) 페이로드 질량", "페이로드 질량 [kg] (학습: 0.1)", ["m0.05", "m0.075", "base", "m0.15", "m0.2"], ["0.05", "0.075", "0.1", "0.15", "0.2"], 2),
     ("(b) 관측 잡음", "학습 때 잡음의 배수", ["n0", "base", "n2", "n4"], ["0", "1", "2", "4"], 1),
     ("(c) 목표 거리", "목표 지점까지의 거리 [m] (학습: 18–22)", ["d14-18", "base", "d22-26", "d26-30"], ["14–18", "18–22", "22–26", "26–30"], 1)]
fig, ax = plt.subplots(1, 3, figsize=(7.1, 2.05), sharey=True, width_ratios=[5, 4, 4])
for a, (t, xl, K, X, tr) in zip(ax, P):
    a.axvspan(tr - 0.45, tr + 0.45, color="#f0efe9", lw=0)
    for k, c, m, n in (("L0", "#1baf7a", "s", "기반 정책"), ("R", "#2a78d6", "o", "착지점 잔차(제안)")):
        v = [d[i][k]["cep50"] for i in K]; x = range(len(K))
        a.errorbar(x, [q[0] for q in v], [[q[0] - q[1] for q in v], [q[2] - q[0] for q in v]], color=c, marker=m, ms=4.5, mec="k", mew=0.5, lw=1.4, capsize=2, label=n)
    a.set_xticks(range(len(K)), X); a.set_xlim(-0.5, len(K) - 0.5); a.set_title(t, loc="left", fontsize=8); a.set_xlabel(xl); a.grid(axis="y", color="#e6e5e0", lw=0.6); a.set_axisbelow(True)
ax[0].set_ylim(0, 0.8); ax[0].set_ylabel("착지 오차 중앙값 [m]"); ax[0].legend(frameon=False, fontsize=7, loc="upper right")
fig.tight_layout(pad=0.4, w_pad=1.2); fig.savefig(f"{H}/../figures/fig7_conditions.png", dpi=300)
