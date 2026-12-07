"""r2 1부 그림: 그림 4(기반 정책 학습 곡선)와 그림 7(쌍 차이 분포). CPU, 수 초.

  ~/yoonho_ws/env_isaaclab/bin/python paper/figures/make_figs_r2.py
입력: paper/data/train_curves/train_curves.json (extract_train_curves.py 출력; 학습 로그와 검증 JSON, 서버 L4)
      paper/data/fail/paired_rows.npz, fail_paired.json (fail_paired.py 출력; 평가 seed 6000-8000, 로컬)
출력: paper/figures/r2_fig_train.png, paper/figures/r2_fig_paired.png
색: 정책 seed는 범주(고정 순서 blue/orange/aqua, dataviz 기본 팔레트 1-3번), 제외한 seed 3은 회색 점선.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data")
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
SC = {"s1": "#257de0", "s2": "#f47230", "s4": "#00b894", "s3": "#9c9c9c"}
SL = {"s1": "Policy seed 1", "s2": "Policy seed 2", "s4": "Policy seed 4", "s3": "Seed 3 (excluded)"}
plt.rcParams.update({"font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.2,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})

# ---- 그림 4: 학습 곡선 ----
T = json.load(open(os.path.join(D, "train_curves", "train_curves.json")))
fig, (a, b) = plt.subplots(1, 2, figsize=(3.45, 1.55), gridspec_kw=dict(wspace=0.42))
for s in ("s3", "s1", "s2", "s4"):
    t = T["train"][s]
    it, r = np.asarray(t["iterations"]), np.asarray(t["reward"], float)
    k = 25
    rs = np.convolve(r, np.ones(k) / k, mode="valid")
    a.plot(it[k - 1:], rs, color=SC[s], lw=1.0 if s != "s3" else 0.9, ls="--" if s == "s3" else "-", label=SL[s])
a.axvline(1000, color=TXT2, lw=0.6, ls=":")
a.set_xlabel("PPO iteration"); a.set_ylabel("Mean training reward (x0.1)")
a.set_xlim(0, 2000); a.grid(axis="y", color=GRID, lw=0.6); a.set_axisbelow(True)
a.set_title("(a) Training reward", fontsize=7, loc="left")
for s in ("s1", "s2", "s4"):
    v = T["val"][s]
    b.plot([x["it"] for x in v], [x["median_m"] for x in v], color=SC[s], lw=1.0, marker="o", ms=2.6, label=SL[s])
b.axvline(1000, color=TXT2, lw=0.6, ls=":")
b.text(1030, 0.285, "used: 1000", fontsize=6, color=TXT2, va="bottom")
b.set_xlabel("PPO iteration"); b.set_ylabel("Median landing error [m]")
b.set_xlim(0, 2100); b.set_xticks([0, 500, 1000, 1500, 2000]); b.grid(axis="y", color=GRID, lw=0.6); b.set_axisbelow(True)
b.set_title("(b) Model-selection seed 1000", fontsize=7, loc="left")
h, l = a.get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.24), handlelength=1.6, columnspacing=0.9)
fig.savefig(os.path.join(HERE, "r2_fig_train.png")); plt.close(fig)

# ---- 그림 7: 쌍 차이 분포 ----
R = np.load(os.path.join(D, "fail", "paired_rows.npz"))
J = json.load(open(os.path.join(D, "fail", "fail_paired.json")))["paired"]
dlt = R["delta"]
fig, (a, b) = plt.subplots(1, 2, figsize=(3.45, 1.45), gridspec_kw=dict(width_ratios=[1.7, 1], wspace=0.45))
# r2.1(25b E48): 칸 끝을 0.65 m까지 두고, 범위 밖 값은 양 끝 칸에 넣는다(캡션 "−1.6 m 아래와 0.65 m 위는 양 끝 칸").
edges = np.arange(-1.6, 0.651, 0.05)
cnt, _ = np.histogram(np.clip(dlt, edges[0], edges[-1] - 1e-9), edges)
assert cnt.sum() == len(dlt), (cnt.sum(), len(dlt))
cen = 0.5 * (edges[1:] + edges[:-1])
a.bar(cen, cnt, width=0.046, color=np.where(cen > 0, "#f47230", "#257de0"), lw=0)
a.axvline(0, color=TXT, lw=0.6)
a.text(-1.55, cnt.max() * 0.95, f"larger with residual:\n{J['frac_increased_pct']:.1f}% of {J['n_pairs']} pairs", fontsize=6, color=TXT, va="top")
a.set_xlabel("Paired difference: residual - base [m]"); a.set_ylabel("Scenarios")
a.set_xlim(-1.6, 0.65); a.grid(axis="y", color=GRID, lw=0.6); a.set_axisbelow(True)
a.set_title("(a)", fontsize=7, loc="left")
bins = ["<2", "2-4", ">=4"]
fr = [J["by_wind_bin"][k]["frac_increased_pct"] for k in bins]
b.bar(range(3), fr, width=0.6, color="#f47230", lw=0)
for i, (f, k) in enumerate(zip(fr, bins)):
    b.text(i, f + 1, f"{f:.0f}", ha="center", fontsize=6, color=TXT)
b.set_xticks(range(3)); b.set_xticklabels(["<2", "2-4", "≥4"])
b.set_xlabel("End wind [m/s]"); b.set_ylabel("Larger with residual [%]", fontsize=6.3)
b.set_ylim(0, 45); b.grid(axis="y", color=GRID, lw=0.6); b.set_axisbelow(True)
b.set_title("(b)", fontsize=7, loc="left")
fig.savefig(os.path.join(HERE, "r2_fig_paired.png")); plt.close(fig)
print("ok")
