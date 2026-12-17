"""exp_089: repeated drops under one fixed condition (5 m/s crosswind, same start, same target).
usage: python abl_fix_agg.py -> agg_abl_fix.md, abl_fix_stats.json, fig_fixed_{A,B,C}.png (paper draft = A; fig_fixed_A_3arms.png = variant without NOMEAN, added after the results)
x = flight direction, y = direction the wind blows to. Picking rule: first landed flights in slot order (5; 30 for the full method)."""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
POL = {"A": "s1", "B": "s2", "C": "s4"}
COND = {"XL": "옆바람(왼쪽)", "XR": "옆바람(오른쪽)", "T": "뒷바람", "H": "앞바람"}; WDIR = {"XL": (0, 1), "XR": (0, -1), "T": (1, 0), "H": (-1, 0)}
ARM = {"HAND": "전체(제안)", "L0": "잔차 없음", "GATE": "낙하 판정 경로만", "NOMEAN": "누적 평균 없음", "A1": "정답: 예측기의 오차"}
SIM = {"B3_s1": "학습에서 지연 없음 + 잔차", "B2_s1": "학습에서 모터 모형 없음 + 잔차", "B4b_s1": "학습에서 바람 없음 + 잔차"}

def load(c, a, p, seed=6000):
    """landed flights in slot order: (n, 2) landing offset [flight direction, left], plus the number flown"""
    e = json.load(open(f"{H}/eval/{c}_{a}_{p}_s{seed}.json"))["episodes"]; o = np.argsort(e["slot"], kind="stable")
    w = np.stack([e["scn_wind_x"], e["scn_wind_y"]], -1); assert np.allclose(w, 5 * np.array(WDIR[c]), atol=1e-5)
    assert np.allclose(e["scn_target_x"], 20) and np.ptp(e["scn_cruise_yaw"]) == 0
    ok = np.array(e["landed"], bool)[o]
    m = np.array([[np.nan if v is None else v for v in e[k]] for k in ("miss_x", "miss_y")], float).T[o]
    return m[ok], len(ok)
def desc(x):
    r = np.linalg.norm(x, axis=1)
    return dict(n=len(x), med=float(np.median(r)), mx=float(x[:, 0].mean()), sx=float(x[:, 0].std()), my=float(x[:, 1].mean()), sy=float(x[:, 1].std()))
row = lambda d: f"{d['n']} | {d['med']:.3f} | {d['mx']:+.3f} | {d['sx']:.3f} | {d['my']:+.3f} | {d['sy']:.3f}"
HEAD = "중앙값 m | 진행 평균 | 진행 SD | 왼쪽 평균 | 왼쪽 SD |"
S, L = {}, ["# exp_089 집계 (조건 고정 반복 낙하, seed 6000, 팔·정책마다 200회)", "", "## 주 조건 XL(5 m/s, 왼쪽으로 부는 옆바람): 전체 비행과 뽑은 점", "",
            "| 팔 | 정책 | 구분 | 착지 수 | " + HEAD, "|---|---|---|---|---|---|---|---|---|"]
for a, n in ARM.items():
    allx = []
    for P, p in POL.items():
        x, N = load("XL", a, p); allx.append(x); k = 30 if a == "HAND" else 5; s = x[:k]; D, d = desc(x), desc(s)
        S[f"XL/{a}/{P}"] = dict(all=D, shown=d, flown=N)
        L += [f"| {n} | {P} | 전체 | {row(D)} |", f"| | | 뽑은 {k} | {row(d)} |"]
    D = desc(np.concatenate(allx)); S[f"XL/{a}/ABC"] = dict(all=D); L.append(f"| {n} | 세 정책 | 전체 | {row(D)} |")
for p, n in SIM.items():
    x, N = load("XL", "R", p); D = desc(x); S[f"XL/R/{p}"] = dict(all=D, flown=N); L.append(f"| {n} | 1개 | 전체({N}회) | {row(D)} |")
L += ["", "## 다른 바람 방향(보조, 5 m/s)", "", "| 바람 | 팔 | 정책 | 착지 수 | " + HEAD, "|---|---|---|---|---|---|---|---|---|"]
for c in ("XR", "T", "H"):
    for a in ("HAND", "L0", "NOMEAN", "A1"):
        xs = {P: load(c, a, p)[0] for P, p in POL.items()}; xs["세 정책"] = np.concatenate(list(xs.values()))
        for P, x in xs.items(): S[f"{c}/{a}/{P}"] = dict(all=desc(x)); L.append(f"| {COND[c]} | {ARM[a]} | {P} | {row(desc(x))} |")
# paired comparison with the full method (same flight number = same gust and noise), and how typical the plotted block of five is
rng = np.random.default_rng(20261217); IDX = rng.integers(0, 200, (10000, 200)); err = lambda x: np.linalg.norm(x, axis=1)
L += ["", "## XL: 전체(제안) 대비 (같은 번호의 비행을 짝지어 재표집 10,000회, 95%)", "", "| 팔 | 정책 | 중앙값 변화 % | 왼쪽 평균의 차 m |", "|---|---|---|---|"]
for a in ("L0", "GATE", "NOMEAN", "A1"):
    for P, p in list(POL.items()) + [("세 정책", None)]:
        q = [p] if p else list(POL.values()); x = np.stack([load("XL", a, i)[0] for i in q]); y = np.stack([load("XL", "HAND", i)[0] for i in q]); assert x.shape[1] == y.shape[1] == 200
        ex, ey = np.linalg.norm(x, axis=-1), np.linalg.norm(y, axis=-1); f = lambda u, v: 100 * (np.median(u) / np.median(v) - 1)
        b = 100 * (np.median(ex[:, IDX], axis=(0, 2)) / np.median(ey[:, IDX], axis=(0, 2)) - 1); d = (x - y)[..., 1].mean(0); c, e = np.percentile(b, [2.5, 97.5]), np.percentile(d[IDX].mean(1), [2.5, 97.5])
        S[f"XL/{a}/{P}/vs_full"] = dict(med_pct=float(f(ex, ey)), med_ci=c.tolist(), dleft=float(d.mean()), dleft_ci=e.tolist())
        L.append(f"| {ARM[a]} | {P} | {f(ex, ey):+.1f} [{c[0]:+.1f}, {c[1]:+.1f}] | {d.mean():+.3f} [{e[0]:+.3f}, {e[1]:+.3f}] |")
L += ["", "## XL: 5개씩 끊은 40묶음의 왼쪽 평균(그림의 5개가 특별한 묶음인지 확인)", "", "| 정책 | 잔차 없음 > 0 | 누적 평균 없음 > 0 | 예측기의 오차 < 0 | 잔차 없음 > 전체(같은 5회) | 누적 평균 없음 > 전체 | 예측기의 오차 < 전체 | 잔차 없음 > 누적 평균 없음 |", "|---|---|---|---|---|---|---|---|"]
for P, p in POL.items():
    g = {a: load("XL", a, p)[0][:, 1].reshape(40, 5).mean(1) for a in ARM}; c = [g["L0"] > 0, g["NOMEAN"] > 0, g["A1"] < 0, g["L0"] > g["HAND"], g["NOMEAN"] > g["HAND"], g["A1"] < g["HAND"], g["L0"] > g["NOMEAN"]]
    S[f"XL/blocks/{P}"] = [int(i.sum()) for i in c]; L.append(f"| {P} | " + " | ".join(f"{int(i.sum())}/40" for i in c) + " |")
open(f"{H}/agg_abl_fix.md", "w").write("\n".join(L) + "\n"); json.dump(S, open(f"{H}/abl_fix_stats.json", "w"), ensure_ascii=False, indent=1); print("\n".join(L))

plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 8})
STY = [("HAND", "착지점 잔차(제안)", "o", "#111111", 30, 24), ("L0", "잔차 없음", "s", "#2f74b5", 5, 36),
       ("NOMEAN", "누적 평균 없음", "^", "#ee7d22", 5, 44), ("A1", "예측기의 오차로 학습", "D", "#2a9d5c", 5, 33)]
def draw(P, cond="XL", X=(-1.3, 1.3), Y=(-1.15, 1.45), rings=(0.25, 0.5, 0.75, 1.0), skip=()):
    fig, ax = plt.subplots(figsize=(3.45, 3.45))
    for q in rings:
        ax.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.8, ls=":", color="#999", zorder=1))
        ax.text(-q * .766, q * .643, f"{q:g}", ha="center", va="center", fontsize=6, color="#777", zorder=1.5, bbox=dict(fc="w", ec="none", pad=0.4))
    ax.axhline(0, lw=0.7, color="#d5d5d5", zorder=0); ax.axvline(0, lw=0.7, color="#d5d5d5", zorder=0)
    for a, lab, mk, c, N, ms in STY:
        if a in skip: continue
        s = load(cond, a, POL[P])[0][:N]; out = (s[:, 0] < X[0]) | (s[:, 0] > X[1]) | (s[:, 1] < Y[0]) | (s[:, 1] > Y[1])
        if out.any(): print("OUTSIDE", P, cond, a, s[out].round(2).tolist())
        ax.scatter(s[:, 0], s[:, 1], s=ms, marker=mk, color=c, ec="k", lw=0.6, zorder=3 if a == "HAND" else 4, label=lab)
    ax.scatter(0, 0, s=110, marker="*", color="#ffd400", ec="k", lw=0.7, zorder=5, label="목표 지점")
    ax.set(xlim=X, ylim=Y, aspect="equal", xlabel="비행 방향 [m]", ylabel="비행의 옆 방향 [m]")
    ax.set_xticks(np.arange(-1, 1.01, 0.5)); ax.set_yticks(np.arange(-1, 1.01, 0.5)); ax.minorticks_on()
    ax.tick_params(which="both", direction="in", top=True, right=True, labelsize=7)
    return fig, ax
def finish(P, name, skip=()):
    fig, ax = draw(P, skip=skip)
    ax.annotate("", (-1.12, 1.32), (-1.12, 0.92), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#444")); ax.text(-1.04, 1.12, "바람\n5 m/s", fontsize=7, va="center", color="#333")
    ax.legend(loc="lower right", fontsize=6.5, framealpha=1, edgecolor="#bbb", handletextpad=0.3, borderpad=0.4, labelspacing=0.35)
    fig.tight_layout(pad=0.3); fig.savefig(f"{H}/{name}.png", dpi=300); plt.close(fig)
for P in POL: finish(P, f"fig_fixed_{P}")
finish("A", "fig_fixed_A_3arms", skip=("NOMEAN",))
