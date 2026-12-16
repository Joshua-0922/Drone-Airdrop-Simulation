"""exp_088: landing points rotated into each flight's mean-wind direction, per ablation arm.
usage: python abl_sc_agg.py   (needs numpy, matplotlib) -> agg_abl_sc.md, abl_sc_stats.json, abl_sc_draft.png"""
import glob, json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); D = os.path.dirname(H)
P3 = ("s1", "s2", "s4"); SEEDS = (6000, 7000, 8000)
ARMS = {  # name: (file pattern, policies)
    "잔차 없음(기반 정책)": ("e0/eval/L0_{p}_s{s}.json", P3),
    "낙하 판정 경로만": ("e0/eval/GATE_{p}_s{s}.json", P3),
    "관측 경로만": ("e0/eval/OBS_{p}_s{s}.json", P3),
    "누적 평균 없음": ("abl_sc/eval/NOMEAN_{p}_s{s}.json", P3),
    "GRU": ("abl_sc/eval/GRU_{p}_s{s}.json", P3),
    "기록 300개": ("abl_sc/eval/N300_{p}_s{s}.json", P3),
    "기록 1000개": ("abl_sc/eval/N1000_{p}_s{s}.json", P3),
    "정답: 예측기의 오차": ("e0/eval/A1_{p}_s{s}.json", P3),
    "미세조정": ("ec/eval/FT_{p}_s{s}.json", P3),
    "강화학습 잔차": ("abl_sc/eval/RL_{p}_s{s}.json", P3),
    "전체(제안)": ("e0/eval/HAND_{p}_s{s}.json", P3),
    **{f"{n}, {r}": ("abl_sc/eval/%s_{p}_s{s}.json" % a, (v,))
       for n, v in (("지연 없음", "B3_s1"), ("모터 모형 없음", "B2_s1"), ("바람 없음", "B4b_s1"))
       for r, a in (("잔차 없음", "L0"), ("잔차", "R"))},
}
SCN = ("scn_target_x", "scn_target_y", "scn_wind_x", "scn_wind_y", "scn_bc", "scn_delay")

def load(pat, pols):
    """(policy, scenario, 2) landing offsets [downwind, crosswind]; NaN where not delivered."""
    out, key = [], []
    for p in pols:
        rows, k = [], []
        for s in SEEDS:
            e = json.load(open(os.path.join(D, pat.format(p=p, s=s))))["episodes"]
            g = lambda n: np.array([np.nan if v is None else v for v in e[n]], float)
            w = np.stack([g("scn_wind_x"), g("scn_wind_y")], -1); u = w / np.linalg.norm(w, axis=-1, keepdims=True)
            m = np.stack([g("miss_x"), g("miss_y")], -1); m[~np.array(e["landed"], bool)] = np.nan
            o = np.argsort(e["slot"], kind="stable")   # episodes are stored in finishing order
            rows.append(np.stack([(m * u).sum(-1), m[:, 1] * u[:, 0] - m[:, 0] * u[:, 1]], -1)[o])
            k.append(np.stack([g(n) for n in SCN], -1)[o])
        out.append(np.concatenate(rows)); key.append(np.concatenate(k))
    return np.stack(out), np.stack(key)

data, ref, stats = {}, None, {}
for n, (pat, pols) in ARMS.items():
    x, k = load(pat, pols)
    ref = k[0] if ref is None else ref
    assert all(np.allclose(q, ref, atol=1e-5) for q in k), f"scenario mismatch: {n} {[np.abs(q - ref).max(0).round(4).tolist() for q in k]}"
    data[n] = x
rng = np.random.default_rng(20261217); IDX = rng.integers(0, 600, (10000, 600))
base = {3: "잔차 없음(기반 정책)"}
def boot(f, x):
    b = np.array([f(x[:, i]) for i in IDX[:2000]]); return np.percentile(b, [2.5, 97.5])
med = lambda x: np.nanmedian(np.linalg.norm(x, axis=-1)); mean = lambda x: np.nanmean(x[..., 0])
L = ["| 조건 | 정책 수 | 착지 수 | 중앙값 m | 바람 방향 평균 m | 바람 방향 SD | 옆 평균 | 옆 SD |", "|---|---|---|---|---|---|---|---|"]
for n, x in data.items():
    cm, cw = boot(med, x), boot(mean, x); r = dict(n=int(np.isfinite(x[..., 0]).sum()), pol=len(x), med=float(med(x)), med_ci=cm.tolist(),
        down=float(mean(x)), down_ci=cw.tolist(), down_sd=float(np.nanstd(x[..., 0])), cross=float(np.nanmean(x[..., 1])), cross_sd=float(np.nanstd(x[..., 1])))
    stats[n] = r
    L.append(f"| {n} | {r['pol']} | {r['n']} | {r['med']:.3f} [{cm[0]:.3f}, {cm[1]:.3f}] | {r['down']:+.3f} [{cw[0]:+.3f}, {cw[1]:+.3f}] | {r['down_sd']:.3f} | {r['cross']:+.3f} | {r['cross_sd']:.3f} |")
open(f"{H}/agg_abl_sc.md", "w").write("# exp_088 집계 (맞춤 표본, 바람 방향 정렬, 95% 시나리오 재표집 2000회)\n\n" + "\n".join(L) + "\n")
json.dump(stats, open(f"{H}/abl_sc_stats.json", "w"), ensure_ascii=False, indent=1); print("\n".join(L))

plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 7})
show = ["잔차 없음(기반 정책)", "낙하 판정 경로만", "누적 평균 없음", "정답: 예측기의 오차", "전체(제안)"]
fig, ax = plt.subplots(1, 5, figsize=(7.16, 1.85), sharex=True, sharey=True); R = 1.5
for a, n in zip(ax, show):
    x = data[n].reshape(-1, 2); x = x[np.isfinite(x[:, 0])]; out = int((np.abs(x) > R).any(-1).sum()); c = "#1f5fa8" if n == show[-1] else "#5a6270"
    a.scatter(x[:, 0], x[:, 1], s=1.6, lw=0, alpha=0.35, color=c, rasterized=True)
    for q in (0.5, 1.0): a.add_patch(plt.Circle((0, 0), q, fill=False, lw=0.5, ls="--", color="#999"))
    a.axhline(0, lw=0.3, color="#bbb", zorder=0); a.axvline(0, lw=0.3, color="#bbb", zorder=0)
    a.plot(x[:, 0].mean(), x[:, 1].mean(), "P", ms=5, color="#d6402b", mec="w", mew=0.5)
    a.set(xlim=(-R, R), ylim=(-R, R), aspect="equal", xticks=(-1, 0, 1), yticks=(-1, 0, 1)); a.set_title(n, fontsize=7)
    a.text(0.03, 0.03, f"중앙값 {stats[n]['med']:.3f} m\n치우침 {stats[n]['down']:+.2f} m", transform=a.transAxes, fontsize=5.6, va="bottom")
    a.text(0.97, 0.97, f"밖 {out}", transform=a.transAxes, fontsize=5, ha="right", va="top", color="#777"); a.tick_params(length=2, labelsize=6)
ax[0].set_ylabel("바람의 옆 방향 [m]"); ax[2].set_xlabel("바람이 부는 방향 [m]")
fig.tight_layout(pad=0.3, w_pad=0.4); fig.savefig(f"{H}/abl_sc_draft.png", dpi=300)
