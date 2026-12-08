"""r4.3 감사: 표 sitl·V-E·부록 A의 두 번째 시뮬레이터 수치를 paper/data/sitl 원자료에서 독립 재계산.
agg_sitl.py를 import하지 않는다. 구간은 다른 난수(seed 43)로 5000회 짝 재표집 → sitl_stats.json(5000회)과 1 %p 안팎 일치를 본다.
  python3 audit_r43_sitl.py [REPO]"""
import gzip, glob, json, math, os, sys
import numpy as np
REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
D = os.path.join(REPO, "paper/data/sitl"); R = os.path.join(D, "runs")
ld = lambda f: json.load(gzip.open(f, "rt"))  # noqa: E731
def eps(d, key=lambda r: (r["scenario"], r.get("rep", 0))):
    return {key(r): r for r in map(ld, glob.glob(os.path.join(d, "*.json.gz")))}
J = json.load(open(os.path.join(D, "sitl_stats.json")))
rng = np.random.default_rng(43); B = 5000
def boot(a, b):
    idx = rng.integers(0, len(a), (B, len(a)))
    c = 100 * (np.median(a[idx], 1) / np.median(b[idx], 1) - 1)
    return 100 * (np.median(a) / np.median(b) - 1), np.percentile(c, 2.5), np.percentile(c, 97.5)
print("## 표 sitl (원고 값 = 소수 셋째 자리, 변화율 첫째 자리)")
allland = 0; nfl = 0
for plant, pre, arms in (("match", "gz", ("L0", "RMR", "ft20", "ft100")), ("drag", "gzd", ("L0", "RMR", "ft20", "ft50", "ft100"))):
    E = {a: eps(os.path.join(R, f"{pre}_rand_{a}")) for a in arms}
    sc = sorted(set.intersection(*[set(E[a]) for a in arms]))
    assert len(sc) == 50 and all(len(E[a]) == 50 for a in arms)
    e = {a: np.array([E[a][k]["impact_err"] for k in sc]) for a in arms}
    for a in arms:
        nfl += 50; allland += sum(E[a][k]["outcome"] == "landed" for k in sc)
        s = f"{plant:5s} {a:5s} med {np.median(e[a]):.3f} p90 {np.percentile(e[a], 90):.3f}"
        if a != "L0":
            c = boot(e[a], e["L0"]); s += f" chg {c[0]:+.1f} [{c[1]:+.1f}, {c[2]:+.1f}] wins {(e[a] < e['L0']).sum()}"
            t = J["tab_sitl"][plant][a]["vs_L0"]
            s += f" | json {t['chg'][0]:+.1f} [{t['chg'][1]:+.1f}, {t['chg'][2]:+.1f}] wins {t['wins']}"
        if a.startswith("ft"):
            c = boot(e[a], e["RMR"]); v = J["vs_rmr"][f"{plant}_{a}"]["chg"]
            s += f" | −잔차 {c[0]:+.1f} [{c[1]:+.1f}, {c[2]:+.1f}] json [{v[1]:+.1f}, {v[2]:+.1f}]"
        print(s)
print(f"무작위 시나리오 비행 {nfl}회 중 착지 {allland}")
print("## 고정 시나리오(J5)")
fx = {}
for r in map(ld, glob.glob(os.path.join(R, "gz_eval_exp063b", "*.json.gz"))):
    fx.setdefault(r["arm"], []).append(r["impact_err"])
print({a: (len(v), round(float(np.median(v)), 3)) for a, v in sorted(fx.items())})
print("## 부록 A: 미세조정 기록(seed 7) 기반 정책 평균 편차·RMS (결정계수는 finetune.log)")
for plant, sub, lg in (("match", "gz_ft_data", "gz_ft"), ("drag", "gzd_data", "gzd_ft")):
    rs = list(eps(os.path.join(R, sub)).values())
    m = np.array([np.subtract(r["impact_w"][:2], r["target_w"][:2]) for r in rs])
    print(plant, len(rs), "mean", m.mean(0).round(3), "rms", round(float(np.sqrt((m ** 2).sum(1).mean())), 3), "|",
          open(os.path.join(R, lg, "finetune.log")).read().splitlines()[1].strip())
print("pitch (sitl_stats.json; ULog는 저장소에 없음):", {k: round(v, 2) for k, v in J["pitch"].items()})
print("## 이전 실행(PX4 v1.15.4) 대 이번: 같은 seed 7 시나리오 기반 정책 착지점 차")
for sub in ("gz_ft_data", "gzd_data"):
    a = eps(os.path.join(D, "prev_px4_1154", sub), key=lambda r: r["scenario"]); b = eps(os.path.join(R, sub), key=lambda r: r["scenario"])
    sc = sorted(set(a) & set(b)); H = []
    for k in sc:
        assert a[k]["wind_enu"] == b[k]["wind_enu"] and abs(a[k]["heading_deg"] - b[k]["heading_deg"]) < 1e-9
        d = np.subtract(b[k]["impact_w"][:2], b[k]["target_w"][:2]) - np.subtract(a[k]["impact_w"][:2], a[k]["target_w"][:2])
        h = math.radians(a[k]["heading_deg"]); H.append((d[0] * math.cos(h) + d[1] * math.sin(h), -d[0] * math.sin(h) + d[1] * math.cos(h)))
    H = np.array(H)
    print(sub, len(sc), "along/lateral mean", H.mean(0).round(3), "sd", H.std(0).round(3),
          "median err prev/new", round(float(np.median([a[k]["impact_err"] for k in sc])), 3), round(float(np.median([b[k]["impact_err"] for k in sc])), 3))
print("verdicts", {k: v["holds"] for k, v in J["verdicts"].items()})
