"""r2 1부 그림: 그림 4(기반 정책 학습 곡선)와 그림 7(쌍 차이 분포). CPU, 수 초.

  ~/yoonho_ws/env_isaaclab/bin/python paper/figures/make_figs_r2.py
입력: paper/data/train_curves/train_curves.json (extract_train_curves.py 출력; 학습 로그와 검증 JSON, 서버 L4)
      paper/data/fail/paired_rows.npz, fail_paired.json (fail_paired.py 출력; 평가 seed 6000-8000, 로컬)
출력: paper/figures/r2_fig_train.png, paper/figures/r2_fig_paired.png
r3(15번 7.2절 4, 권고 R-3; 31번 경미 6): 그림 7은 (b)만 남기고(반 폭), 그림 4·7의 글자를 한국어로(NotoSansCJK-Regular.ttc; matplotlib은 이 파일을 "Noto Sans CJK JP"로 등록하며 한글 글리프를 포함).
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
SL = {"s1": "정책 seed 1", "s2": "정책 seed 2", "s4": "정책 seed 4", "s3": "seed 3(제외)"}
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.2,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})

# ---- 그림 4: 학습 곡선 ----
T = json.load(open(os.path.join(D, "train_curves", "train_curves.json")))
fig, (a, b) = plt.subplots(1, 2, figsize=(3.45, 1.55), gridspec_kw=dict(wspace=0.55))
for s in ("s3", "s1", "s2", "s4"):
    t = T["train"][s]
    it, r = np.asarray(t["iterations"]), np.asarray(t["reward"], float)
    k = 25
    rs = np.convolve(r, np.ones(k) / k, mode="valid")
    a.plot(it[k - 1:], rs, color=SC[s], lw=1.0 if s != "s3" else 0.9, ls="--" if s == "s3" else "-", label=SL[s])
a.axvline(1000, color=TXT2, lw=0.6, ls=":")
a.set_xlabel("PPO 반복"); a.set_ylabel("평균 학습 보상 (×0.1)")
a.set_xlim(0, 2000); a.grid(axis="y", color=GRID, lw=0.6); a.set_axisbelow(True)
a.set_title("(a) 학습 보상", fontsize=7, loc="left")
for s in ("s1", "s2", "s4"):
    v = T["val"][s]
    b.plot([x["it"] for x in v], [x["median_m"] for x in v], color=SC[s], lw=1.0, marker="o", ms=2.6, label=SL[s])
b.axvline(1000, color=TXT2, lw=0.6, ls=":")
b.text(1030, 0.285, "사용: 1000", fontsize=6, color=TXT2, va="bottom")
b.set_xlabel("PPO 반복"); b.set_ylabel("착지 오차 중앙값 [m]")
b.set_xlim(0, 2100); b.set_xticks([0, 500, 1000, 1500, 2000]); b.grid(axis="y", color=GRID, lw=0.6); b.set_axisbelow(True)
b.set_title("(b) 모델 선택용 seed 1000", fontsize=7, loc="left")
h, l = a.get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.24), handlelength=1.6, columnspacing=0.9)
fig.savefig(os.path.join(HERE, "r2_fig_train.png")); plt.close(fig)

# ---- 그림 7: 쌍 차이 분포 ----
R = np.load(os.path.join(D, "fail", "paired_rows.npz"))
J = json.load(open(os.path.join(D, "fail", "fail_paired.json")))["paired"]
dlt = R["delta"]
# r3: (a) 분포 패널 삭제(수치 23.5, 8.6, 1.7%와 백분위는 본문 V-F에 있음). (b)만 그린다.
assert len(dlt) == J["n_pairs"]
fig, b = plt.subplots(figsize=(1.75, 1.25))
bins = ["<2", "2-4", ">=4"]
fr = [J["by_wind_bin"][k]["frac_increased_pct"] for k in bins]
b.bar(range(3), fr, width=0.6, color="#f47230", lw=0)
for i, (f, k) in enumerate(zip(fr, bins)):
    b.text(i, f + 1, f"{f:.0f}", ha="center", fontsize=6, color=TXT)
b.set_xticks(range(3)); b.set_xticklabels(["<2", "2-4", "≥4"])
b.set_xlabel("종료 시점 바람 [m/s]"); b.set_ylabel("잔차가 오차를 키운 비율 [%]", fontsize=6.0)
b.set_ylim(0, 45); b.grid(axis="y", color=GRID, lw=0.6); b.set_axisbelow(True)
fig.savefig(os.path.join(HERE, "r2_fig_paired.png")); plt.close(fig)
print("ok")
