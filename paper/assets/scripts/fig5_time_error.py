"""Figure 5: delivery time against median landing error (matched scenarios; learned arms paper/data/pair/pair_stats.json, model-based arms exp_090 paper/data/e90/e90_stats_main.json).
Copied from paper/figures/make_figs_r1.py; only the method names changed (r7, 2026-12-17)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "data")
PAIR = json.load(open(os.path.join(DATA, "pair", "pair_stats.json"))); E90 = json.load(open(os.path.join(DATA, "e90", "e90_stats_main.json")))["arm"]
COL = {"RMR": "#2a78d6", "L0": "#1baf7a"}
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.5,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
YL = "착지 오차 중앙값 [m]"


def err(v):
    return [[v[0] - v[1]], [v[2] - v[0]]]


# ---- 그림 5(r3): 배달 시간 대 착지 오차 중앙값, s=1, 동기 표본(모두 쌍) ----
PA = {**PAIR["arm"], **{k: v for k, v in E90.items() if k.startswith("E90_")}}
assert abs(PA["SY_HAND"]["cep50"][0] - PAIR["five"]["SY_HAND"]["cep50"]) < 1e-12   # 표 tab:rules와 같은 값
# (키, 계열). 표식은 절제 그림(fig8)과 같은 방식: 채운 도형에 검은 테두리. 그림 안에는 글자를 넣지 않고 통과 속도는 범례에 적는다(r7, 2026-12-17).
PTS = [(f"E90_{m}v{v}", f) for m, f in (("CC", "cv"), ("WC", "wc"), ("NM", "mpc")) for v in ("2.5", "1.5", "1.0")] + [("E90_HW", "hw")]
FAM = {"cv": ("^", 5.6, "#ee7d22", "CCIP (2.5, 1.5, 1.0 m/s)"), "wc": ("D", 4.5, "#c2410c", "바람 보정 CCIP (2.5, 1.5, 1.0 m/s)"),
       "mpc": ("v", 5.6, "#7a5cc7", "NMPC (2.5, 1.5, 1.0 m/s)"), "hw": ("p", 6.0, "#b0306b", "정지 후 낙하")}
JIT = {}
fig, ax = plt.subplots(figsize=(3.4, 2.0))
tl = 0.5 * (PA["SY_L0"]["t"][0] + PA["SY_HAND"]["t"][0])
ax.axvline(tl, color=TXT2, lw=0.6, ls=":")
def point(k, mk, ms, col, lab, z):
    t, c = [v + JIT.get(k, 0.0) for v in PA[k]["t"]], PA[k]["cep50"]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt="none", ecolor=col, elinewidth=0.7, capsize=1.2, zorder=z)
    ax.plot(t[0], c[0], ls="none", marker=mk, ms=ms, mfc=col, mec="k", mew=0.5, label=lab, zorder=z + 0.5)


for f, (mk, ms, col, lab) in FAM.items():
    ks = [k for k, g in PTS if g == f]
    ax.plot([PA[k]["t"][0] + JIT.get(k, 0.0) for k in ks], [PA[k]["cep50"][0] for k in ks], color=col, lw=0.7, alpha=0.45, zorder=1)
    for n, k in enumerate(ks):
        point(k, mk, ms, col, lab if n == 0 else None, 3)
point("SY_L0", "s", 4.8, COL["L0"], "기반 정책", 4)
point("SY_HAND", "*", 11, COL["RMR"], "착지점 잔차(제안)", 5)
ax.set_xlabel("배달 시간 [s]"); ax.set_ylabel(YL)
ax.set_xlim(5.6, 11.0); ax.set_ylim(0, 0.95); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
h, l = ax.get_legend_handles_labels(); o = [5, 4, 3, 0, 1, 2]
ax.legend([h[i] for i in o], [l[i] for i in o], loc="upper center", bbox_to_anchor=(0.45, -0.2), fontsize=5.8, handlelength=1.2, labelspacing=0.35, columnspacing=1.2, ncol=2)
fig.savefig(os.path.join(HERE, "..", "figures", "fig5_time_error.png")); plt.close(fig)
