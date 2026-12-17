"""Figure 5: delivery time against median landing error (matched scenarios, paper/data/pair/pair_stats.json).
Copied from paper/figures/make_figs_r1.py; only the method names changed (r7, 2026-12-17)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "data")
PAIR = json.load(open(os.path.join(DATA, "pair", "pair_stats.json"))); E20 = json.load(open(os.path.join(DATA, "e20", "e20_stats.json")))
COL = {"RMR": "#2a78d6", "L0": "#1baf7a"}
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 6.5,
                     "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
YL = "착지 오차 중앙값 [m]"


def err(v):
    return [[v[0] - v[1]], [v[2] - v[0]]]


# ---- 그림 5(r3): 배달 시간 대 착지 오차 중앙값, s=1, 동기 표본(모두 쌍) ----
PA = PAIR["arm"]
assert abs(PA["SY_HAND"]["cep50"][0] - PAIR["five"]["SY_HAND"]["cep50"]) < 1e-12   # 표 tab:rules와 같은 값
# (키, 계열, 표지 글) — 계열: 표식 모양과 채움(바람 추정 = 채움)
PTS = [("SY_T2v1.0", "cv", "1.0"), ("SY_T2v1.5", "cv", "1.5"), ("SY_T2v2.5", "cv", "2.5"),
       ("SY_NMPCv1.0", "mpc", "1.0"), ("SY_NMPCv2.5", "mpc", "2.5"),
       ("SY_WCv1.0", "wc", "1.0"), ("SY_WCv1.5", "wc", "1.5"), ("SY_WCv2.5", "wc", "2.5"),
       ("SY_HWfix_r0.5_v0.1", "hw", "")]
FAM = {"cv": ("^", False, "#eb6834", "CCIP"),
       "mpc": ("p", False, "#7a5cc7", "NMPC"), "wc": ("^", True, "#c2410c", "바람 보정 CCIP"),
       "hw": ("s", True, "#b0306b", "정지 후 낙하")}
OFF = {"SY_T0": (5, 3), "SY_T0fix_r0.3_v0.3": (5, -1), "SY_T2v1.0": (-9, 9), "SY_T2v1.5": (5, 3), "SY_T2v2.5": (5, 2),
       "SY_NMPCv1.0": (9, -9), "SY_NMPCv2.5": (5, -4), "SY_WCv1.0": (5, 5), "SY_WCv1.5": (5, 3), "SY_WCv2.5": (5, 2),
       "SY_HW": (-6, 0), "SY_HWfix_r0.5_v0.1": (5, 7),
       "E20_WCv1.0@5.3": (5, -4), "E20_WCv1.5@5.3": (5, -4), "E20_WCv2.5@5.3": (5, -5)}
# r3.1(16번 5절 E20-7): 횡 조향 바람 인지 팔 3점(고도 5.3 m, 동기 표본; e20_stats.json arm, 같은 학습 팔 값임을 확인)
assert abs(E20["arm"]["RMR"]["cep50"][0] - PA["SY_HAND"]["cep50"][0]) < 1e-12
# r5.2(44번): 횡 조향 세 점은 더 그리지 않는다(위 단언은 학습 팔 값이 같은지 확인하는 용도로 남김).
# r3.4(16번 11.6, 32번 경미 4): 겹쳐 가려지던 두 쌍(등속 1.0 대 모델 예측 제어 1.0, 바람 인지 1.0 대 PX4 재현 1.0)은
#   그리는 위치만 배달 시간 축으로 ±0.03 s 벌리고(값과 구간은 그대로, 캡션에 밝힘), 빈 표식은 속을 비워 겹쳐도 테두리가 보이게, 네 표지는 지시선으로.
JIT = {"SY_T2v1.0": +0.03, "SY_NMPCv1.0": -0.03}
LEAD = set(JIT)
fig, ax = plt.subplots(figsize=(3.4, 2.0))
tl = 0.5 * (PA["SY_L0"]["t"][0] + PA["SY_HAND"]["t"][0])
ax.axvline(tl, color=TXT2, lw=0.6, ls=":")
seen = set()
# r7(2026-12-17): 통과 속도를 바꾼 같은 방법의 점을 선으로 이어 속도와 정확도의 관계를 보이고, 제안하는 방법은 큰 별과 이름으로 강조한다. 값은 그대로이다.
for f in ("cv", "mpc", "wc"):
    q = [(PA[k]["t"][0] + JIT.get(k, 0.0), PA[k]["cep50"][0]) for k, g, _ in PTS if g == f]
    ax.plot(*zip(*q), color=FAM[f][2], lw=0.7, alpha=0.45, zorder=1)
for k, fam, txt in PTS:
    t, c = PA[k]["t"], PA[k]["cep50"]
    mk, fill, col, lab = FAM[fam]
    j = JIT.get(k, 0.0)
    t = [t[0] + j, t[1] + j, t[2] + j]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt=mk, ms=5.5 if fam == "wcl" else 4.0, mfc=col if fill else "none", mec=col, mew=0.9,
                ecolor=col, elinewidth=0.6, capsize=1.0, label=None if fam in seen else lab)
    seen.add(fam)
    dx, dy = OFF[k]
    ax.annotate(txt, (t[0], c[0]), xytext=(dx, dy), textcoords="offset points", ha="left" if dx > 0 else "right", va="center",
                fontsize=5.2, color=col, arrowprops=dict(arrowstyle="-", lw=0.35, color=col, shrinkA=0, shrinkB=2) if k in LEAD else None)
for k, lab, col, mk, ms in (("SY_L0", "기반 정책", COL["L0"], "o", 4.5), ("SY_HAND", "착지점 잔차(제안)", COL["RMR"], "*", 11)):
    t, c = PA[k]["t"], PA[k]["cep50"]
    ax.errorbar(t[0], c[0], xerr=err(t), yerr=err(c), fmt=mk, ms=ms, color=col, mec="white", mew=0.5, ecolor=col,
                elinewidth=0.7, capsize=1.0, label=lab, zorder=5)
t, c = PA["SY_HAND"]["t"][0], PA["SY_HAND"]["cep50"][0]
ax.annotate(f"착지점 잔차(제안)\n{t:.2f} s, {c:.3f} m", (t, c), xytext=(6, -13), textcoords="offset points", ha="left", va="center",
            fontsize=6.2, fontweight="bold", color=COL["RMR"], linespacing=1.15)
ax.set_xlabel("배달 시간 [s]"); ax.set_ylabel(YL)
ax.set_xlim(5.6, 11.0); ax.set_ylim(0, 0.82); ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), fontsize=5.2, handlelength=1.2, labelspacing=0.25, columnspacing=0.8, ncol=3)
fig.savefig(os.path.join(HERE, "..", "figures", "fig5_time_error.png")); plt.close(fig)
