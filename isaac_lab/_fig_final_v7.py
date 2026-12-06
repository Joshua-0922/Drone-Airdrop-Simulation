"""Paper figures v7 (new plant, main method = L0 + RMR). Deterministic: reads /tmp/stat10/stats.json
(written by _stat10_boot.py; point estimates + 95% bootstrap CIs) and the raw eval JSONs for the CDF.

  docker exec isaac-verify /workspace/isaaclab/_isaac_sim/python.sh /tmp/rebuild/_fig_final_v7.py --out /tmp/stat10/figs
Figures (single-column width, 3.5 in):
  v7_fig_time_accuracy.png   delivery time vs CEP50, all arms, DR 1.0, CI bars
  v7_fig_dr_sweep.png        CEP50 vs DR strength, all arms, CI bars
  v7_fig_wind.png            CEP50 per wind condition, L0 / GRU / RMR, CI bars
  v7_fig_cdf.png             landing-error CDF at DR 1.0 (over all episodes; plateau = delivery rate)
  v7_fig_wind_bins.png       CEP50 per mean-wind bin at DR 1.0, L0 / GRU / RMR, CI bars
Colours: same palette as _fig_final.py, fixed per arm (RMR takes the old 'ours' blue, GRU the purple).
"""
import argparse, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from _stat10_boot import load, pattern, L0S, DR, WIND, LEARNED, BINS, OUT

p = argparse.ArgumentParser(); p.add_argument("--out", default=f"{OUT}/figs"); a = p.parse_args()
os.makedirs(a.out, exist_ok=True)
S = json.load(open(f"{OUT}/stats.json"))
COL = {"RMR": "#2a78d6", "GRU": "#4a3aa7", "L0": "#1baf7a", "T0": "#e87ba4", "T2v1.0": "#eb6834", "T2v1.5": "#eb6834", "T2v2.5": "#eb6834"}
# Legend names follow the paper text (paper/sections/04_experiments.tex): no internal arm codes (T0, T2, L0).
LAB = {"T0": "Hover-drop", "T2v1.0": "Model-based, 1.0 m/s", "T2v1.5": "Model-based, 1.5 m/s", "T2v2.5": "Model-based, 2.5 m/s",
       "L0": "Base policy", "GRU": "Base policy + GRU", "RMR": "Base policy + RMR (ours)"}
LAB_BAR = {"L0": "Base policy", "GRU": "+ GRU", "RMR": "+ RMR (ours)"}  # bar charts: short form, the base is common
MK = {"T0": "s", "T2v1.0": "^", "T2v1.5": "v", "T2v2.5": "D", "L0": "o", "GRU": "o", "RMR": "o"}
LS = {"T2v1.5": "--"}
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 7,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
W = 3.5


def err(v):  # [pt, lo, hi] -> asymmetric error bar
    return [[v[0] - v[1]], [v[2] - v[0]]]


def bars(ax, groups, get, ticklabels):
    xs, w = np.arange(len(groups)), 0.27
    for i, arm in enumerate(LEARNED):
        v = np.array([get(g)[arm]["cep50"] for g in groups])
        ax.bar(xs + (i - 1) * w, v[:, 0], w * 0.9, color=COL[arm], label=LAB_BAR[arm],
               yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], error_kw=dict(ecolor=TXT, lw=0.7, capsize=1.2))
    ax.set_xticks(xs); ax.set_xticklabels(ticklabels)
    ax.set_ylabel("CEP50 [m]"); ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)


# ---- (a) time-accuracy plane, DR 1.0 ----
fig, ax = plt.subplots(figsize=(W, 2.6))
A = S["arm"]["dr1.0"]
OFF = {"T0": (0, 10, "center"), "T2v1.0": (0, -11, "center"), "T2v1.5": (4, 11, "right"), "T2v2.5": (7, 0, "left"),
       "L0": (-7, 2, "right"), "GRU": (7, 2, "left"), "RMR": (7, -3, "left")}
for arm in ("T0", "T2v1.0", "T2v1.5", "T2v2.5", "L0", "GRU", "RMR"):
    t, c = A[arm]["t"], A[arm]["cep50"]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt=MK[arm], ms=5, color=COL[arm], mec="white", mew=0.6,
                ecolor=COL[arm], elinewidth=0.9, capsize=1.5)
    dx, dy, ha = OFF[arm]
    ax.annotate(LAB[arm], (t[0], c[0]), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=7,
                color=TXT, fontweight="bold" if arm == "RMR" else "normal")
ax.set_xlabel("Delivery time [s]"); ax.set_ylabel("CEP50 [m]")
ax.set_xlim(3.6, 9.4); ax.set_ylim(0, 0.85); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
fig.savefig(f"{a.out}/v7_fig_time_accuracy.png"); plt.close(fig)

# ---- (b) CEP50 vs DR strength ----
fig, ax = plt.subplots(figsize=(W, 2.6))
x = np.array([float(d[2:]) for d in DR])
for k, arm in enumerate(("T0", "T2v1.0", "T2v1.5", "L0", "GRU", "RMR")):
    v = np.array([S["arm"][d][arm]["cep50"] for d in DR])
    ax.errorbar(x + (k - 2.5) * 0.012, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=MK[arm], ls=LS.get(arm, "-"),
                color=COL[arm], lw=1.2, ms=3.5, mec="white", mew=0.4, elinewidth=0.7, capsize=1.2, label=LAB[arm])
ax.axvspan(1.25, 2.6, color="#f3f2ee", zorder=0); ax.text(2.58, 0.02, "not seen in training", ha="right", fontsize=6.5, color=TXT2)
ax.set_xlabel("Model-error strength $s$ (1.0 = training)"); ax.set_ylabel("CEP50 [m]")
ax.set_xticks(x); ax.set_xlim(-0.1, 2.6); ax.set_ylim(0, 1.7); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(loc="upper left", ncol=2, columnspacing=1.0, handlelength=1.8)
fig.savefig(f"{a.out}/v7_fig_dr_sweep.png"); plt.close(fig)

# ---- (c) wind conditions ----
fig, ax = plt.subplots(figsize=(W, 2.4))
conds = ["dr1.0"] + WIND
bars(ax, conds, lambda c: S["arm"][c], ["default", "steady", "real A", "real B", "10 s", "3 s", "1 s", "0.3 s"])
ax.axvline(3.5, color=TXT2, lw=0.6, ls="--")
ax.text(5.5, 0.84, "gust only (stress), τ =", ha="center", fontsize=6.5, color=TXT2)
ax.text(1.5, 0.84, "mean wind (+ gust)", ha="center", fontsize=6.5, color=TXT2)
ax.set_ylim(0, 0.9); ax.tick_params(axis="x", labelsize=6, length=0)
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.9), handlelength=1.0)
fig.savefig(f"{a.out}/v7_fig_wind.png"); plt.close(fig)

# ---- (d) landing-error CDF at DR 1.0 (undelivered episodes never enter -> plateau at delivery rate) ----
fig, ax = plt.subplots(figsize=(W, 2.5))
for arm in ("T0", "T2v1.0", "L0", "RMR"):
    cells = [load(pattern(arm, "dr1.0", l0))[0] for l0 in (L0S if arm in LEARNED else (None,))]
    land = np.concatenate([c["landed"] for c in cells]); e = np.sort(np.concatenate([c["release_impact_err"] for c in cells])[land])
    ax.step(np.r_[0, e, 2.0], 100 * np.r_[0, np.arange(1, len(e) + 1), len(e)] / len(land), where="post",
            color=COL[arm], lw=1.3, label=LAB[arm])
ax.axvline(0.5, color=TXT2, lw=0.6, ls="--"); ax.text(0.52, 3, "0.5 m", fontsize=6.5, color=TXT2)
ax.set_xlabel("Landing error [m]"); ax.set_ylabel("Episodes within error [%]")
ax.set_xlim(0, 1.5); ax.set_ylim(0, 100); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(loc="lower right")
fig.savefig(f"{a.out}/v7_fig_cdf.png"); plt.close(fig)

# ---- (e) wind-speed bins at DR 1.0 ----
fig, ax = plt.subplots(figsize=(W, 2.3))
bars(ax, [b[0] for b in BINS], lambda b: S["bins"]["dr1.0"][b], ["< 2", "2–4", "≥ 4"])
ax.set_xlabel("Wind speed [m/s]"); ax.set_ylim(0, None); ax.tick_params(axis="x", length=0)
ax.legend(loc="upper left", handlelength=1.0)
fig.savefig(f"{a.out}/v7_fig_wind_bins.png"); plt.close(fig)
print("figures written to", a.out)
