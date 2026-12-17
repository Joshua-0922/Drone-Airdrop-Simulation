#!/usr/bin/env python3
"""Why does the residual help more on the plant with rotor drag? Decomposition of the second-simulator landing
errors (exp_074 flights, policy A) -- no new flights. numpy only.
  python3 cause_sitl.py [RUNS_DIR=paper/data/sitl/runs] [--md out.md] [--json out.json]
Per flight the miss vector m = impact - target is expressed along the approach heading (x forward, y left), as is
the wind. Per arm m = b + G w + e (least squares): b constant offset, G w wind-proportional part, e remainder.
Mean square miss = |mean m|^2 + wind-explained variance + remainder variance (exact split, wind centred).
"""
import argparse, glob, gzip, importlib.util, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.dirname(os.path.dirname(DATA))
spec = importlib.util.spec_from_file_location("pc", f"{REPO}/ros2_ws/src/drop_policy/drop_policy/policy_core.py")
pc = importlib.util.module_from_spec(spec); sys.modules["pc"] = pc; spec.loader.exec_module(pc)
B = 5000


def load(d):
    out = {}
    for f in sorted(glob.glob(f"{d}/*.json") + glob.glob(f"{d}/*.json.gz")):
        r = json.load((gzip.open if f.endswith("gz") else open)(f, "rt"))
        if r.get("impact_w") and "scenario" in r:
            out[(r["scenario"], r.get("rep", 0))] = r
    return out


def rec(r):
    h = math.radians(r["heading_deg"]); R = np.array([[math.cos(h), math.sin(h)], [-math.sin(h), math.cos(h)]])
    rl = r["release"]; v = np.array(rl["vel"]); p = np.array(rl["pos"]); sp = np.array(r["spawn_w"]); tg = np.array(r["target_w"])
    nom = pc.nominal_impact(p[:2], v[:2], v[2], p[2]) + sp
    T = r["trace"]; att = [x for x in T if x["obs"][19] > 0.5]
    o = np.array([x["obs"] for x in att])
    roll, pitch, yaw = o[:, 9] * math.pi, o[:, 10] * math.pi, np.arctan2(o[:, 11], o[:, 12])
    # horizontal thrust direction (world) / vertical = tan(tilt); ZYX attitude, body z axis in world
    zx = np.cos(yaw) * np.sin(pitch) * np.cos(roll) + np.sin(yaw) * np.sin(roll)
    zy = np.sin(yaw) * np.sin(pitch) * np.cos(roll) - np.cos(yaw) * np.sin(roll); zz = np.cos(pitch) * np.cos(roll)
    tilt = np.degrees(np.arctan(np.stack([zx / zz, zy / zz], 1)))         # forward / left lean, deg (world)
    vel = np.array([x["vel"] for x in att])
    res = np.array(att[-1]["residual"])
    return dict(m=R @ (np.array(r["impact_w"]) - tg), w=R @ np.array(r["wind_enu"]), aim=R @ (nom - tg),
                pred=R @ (np.array(r["impact_w"]) - nom), tilt=R @ tilt.mean(0), vbar=R @ vel[:, :2].mean(0),
                vrel=R @ v[:2], vz=v[2], alt=p[2], trel=rl["t"], res=R @ res, speed=r["cruise_speed"],
                err=r["impact_err"], R=R, obs=o)


def arr(E, k):
    return np.array([e[k] for e in E])


def split(m, w):
    n = len(m); b = m.mean(0); X = np.c_[np.ones(n), w - w.mean(0)]
    c, *_ = np.linalg.lstsq(X, m, rcond=None); fit = X @ c; e = m - fit
    ms = (m ** 2).sum(1).mean(); wv = ((fit - b) ** 2).sum(1).mean(); ev = (e ** 2).sum(1).mean()
    return dict(ms=ms, bias2=float(b @ b), wind=wv, rem=ev, b=b, G=c[1:].T, rms_rem=math.sqrt(ev))


def boot(f, n, rng, *a):
    s = np.array([f(*[x[i] for x in a]) for i in rng.integers(0, n, (1000, n))])
    return np.percentile(s, [2.5, 97.5], axis=0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="?", default=f"{DATA}/sitl/runs")
    ap.add_argument("--md"); ap.add_argument("--json"); a = ap.parse_args()
    rng = np.random.default_rng(20261217); L = []; P = L.append; J = {}
    D = {p: {arm: [rec(r) for _, r in sorted(load(f"{a.runs}/{pre}_{arm}").items())] for arm in arms} for p, pre, arms in
         (("match", "gz", ("ft_data", "rand_L0", "rand_RMR", "rand_ft20", "rand_ft100")),
          ("drag", "gzd", ("data", "rand_L0", "rand_RMR", "rand_ft20", "rand_ft50", "rand_ft100")))}
    for p, d in D.items():
        d["L0_150"] = d["ft_data" if p == "match" else "data"] + d["rand_L0"]
    P("### 1. 착지 오차의 분해 (진행·왼쪽 좌표, 제곱평균 m²; 비율은 제곱평균 중)\n")
    P("| 모델 | 팔 | 비행 | 제곱평균 | 일정한 치우침² | 바람 비례 | 나머지 | 치우침 (진행, 왼쪽) m | 바람 기울기 진행·왼쪽 m/(m/s) | 나머지 RMS m |")
    P("|---|---|---|---|---|---|---|---|---|---|")
    for p, d in D.items():
        for arm, E in d.items():
            s = split(arr(E, "m"), arr(E, "w")); J[f"{p}/{arm}"] = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in s.items()}
            P(f"| {p} | {arm} | {len(E)} | {s['ms']:.3f} | {s['bias2']:.3f} ({100*s['bias2']/s['ms']:.0f}%) | {s['wind']:.3f} ({100*s['wind']/s['ms']:.0f}%)"
              f" | {s['rem']:.3f} ({100*s['rem']/s['ms']:.0f}%) | {s['b'][0]:+.2f}, {s['b'][1]:+.2f} | {s['G'][0,0]:+.3f}, {s['G'][1,1]:+.3f} | {s['rms_rem']:.3f} |")
    P("\n쌍 차이(방법 − 기반 정책, seed 8 시나리오 50개, 재표집 95% 구간, m²)\n")
    P("| 모델 | 팔 | 제곱평균 | 일정한 치우침² | 바람 비례 | 나머지 |\n|---|---|---|---|---|---|")
    for p, d in D.items():
        E0 = d["rand_L0"]; m0, w0 = arr(E0, "m"), arr(E0, "w")
        for arm in [x for x in d if x.startswith("rand_") and x != "rand_L0"]:
            m1 = arr(d[arm], "m"); assert np.allclose(arr(d[arm], "w"), w0)
            f = lambda a0, a1, w: np.array([split(a1, w)[k] - split(a0, w)[k] for k in ("ms", "bias2", "wind", "rem")])  # noqa: E731
            c = f(m0, m1, w0); lo, hi = boot(f, len(m0), rng, m0, m1, w0)
            P(f"| {p} | {arm} | " + " | ".join(f"{x:+.3f} [{l:+.3f}, {h:+.3f}]" for x, l, h in zip(c, lo, hi)) + " |")
    P("\n### 2. 기반 정책 비행의 상태 (기록 100 + 평가 50 = 모델마다 150회)\n")
    P("| 양 | 항력 없음 | 항력 있음 | 차(같은 시나리오 쌍) [95% 구간] |\n|---|---|---|---|")
    A, C = D["match"]["L0_150"], D["drag"]["L0_150"]
    assert np.allclose(arr(A, "w"), arr(C, "w"))
    q = {"평균 기울기 진행 [deg]": lambda e: e["tilt"][0], "평균 기울기 왼쪽 [deg]": lambda e: e["tilt"][1],
         "평균 기울기 크기 [deg]": lambda e: np.linalg.norm(e["tilt"]),
         "평균 속도 진행 [m/s]": lambda e: e["vbar"][0], "낙하 판정 속도 진행 [m/s]": lambda e: e["vrel"][0], "낙하 판정 속도 왼쪽 [m/s]": lambda e: e["vrel"][1],
         "낙하 판정 수평 속력 [m/s]": lambda e: np.linalg.norm(e["vrel"]), "낙하 판정 수직 속도 [m/s]": lambda e: e["vz"],
         "낙하 판정 고도 [m]": lambda e: e["alt"], "낙하 판정 시각 [s]": lambda e: e["trel"],
         "예측 착지점 − 목표, 진행 [m]": lambda e: e["aim"][0], "예측 착지점 − 목표, 왼쪽 [m]": lambda e: e["aim"][1],
         "실제 − 예측 착지점, 진행 [m]": lambda e: e["pred"][0], "실제 − 예측 착지점, 왼쪽 [m]": lambda e: e["pred"][1],
         "실제 − 예측 착지점, 크기 [m]": lambda e: np.linalg.norm(e["pred"]), "착지 오차 [m]": lambda e: e["err"]}
    for k, f in q.items():
        x, y = np.array([f(e) for e in A]), np.array([f(e) for e in C]); dd = y - x
        lo, hi = boot(lambda z: z.mean(), len(dd), rng, dd)
        P(f"| {k} | {x.mean():+.3f} ± {x.std():.3f} | {y.mean():+.3f} ± {y.std():.3f} | {dd.mean():+.3f} [{lo:+.3f}, {hi:+.3f}] |")
    P("\n기울기(비행 동안의 평균) = 상수 + a·평균 속도 + b·바람 (150회 최소제곱, 진행·왼쪽 축을 합쳐 추정)\n")
    P("| 모델 | 상수 진행·왼쪽 [deg] | a 속도 [deg/(m/s)] | b 바람 [deg/(m/s)] | 결정계수 | 바람만의 기울기로 읽은 바람의 오차: 상수에 해당하는 바람 [m/s] |\n|---|---|---|---|---|---|")
    for p, E in (("match", A), ("drag", C)):
        t, v, w = arr(E, "tilt"), arr(E, "vbar"), arr(E, "w"); n = len(E)
        X = np.r_[np.c_[np.ones(n), np.zeros(n), v[:, 0], w[:, 0]], np.c_[np.zeros(n), np.ones(n), v[:, 1], w[:, 1]]]
        y = np.r_[t[:, 0], t[:, 1]]; c, *_ = np.linalg.lstsq(X, y, rcond=None); r2 = 1 - ((y - X @ c) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        P(f"| {p} | {c[0]:+.2f}, {c[1]:+.2f} | {c[2]:+.2f} | {c[3]:+.2f} | {r2:.2f} | {abs(t.mean(0)[0] / c[3]):.1f} |")
        J[f"tilt/{p}"] = dict(c=c.tolist(), r2=r2)
    P("\n예측기 오차(실제 − 예측 착지점)와 조준 오차(예측 착지점 − 목표)의 분해, 기반 정책 150회\n")
    P("| 모델 | 성분 | 제곱평균 m² | 치우침² | 바람 비례 | 나머지 | 치우침 (진행, 왼쪽) | 바람 기울기 진행, 왼쪽 |\n|---|---|---|---|---|---|---|---|")
    for p, E in (("match", A), ("drag", C)):
        for k, nm in (("aim", "조준"), ("pred", "예측기")):
            s = split(arr(E, k), arr(E, "w"))
            P(f"| {p} | {nm} | {s['ms']:.3f} | {s['bias2']:.3f} | {s['wind']:.3f} | {s['rem']:.3f} | {s['b'][0]:+.3f}, {s['b'][1]:+.3f} | {s['G'][0,0]:+.3f}, {s['G'][1,1]:+.3f} |")
    P("\n### 3. 잔차의 출력 대 필요한 보정 (비행 중 실제 출력, 낙하 직전; 방법을 적용한 비행)\n")
    P("| 모델 | 팔 | 잔차 평균 (진행, 왼쪽) m | 잔차의 바람 기울기 진행, 왼쪽 | 남은 오차 치우침 (진행, 왼쪽) m |\n|---|---|---|---|---|")
    for p, d in D.items():
        for arm in [x for x in d if x.startswith("rand_") and x != "rand_L0"]:
            E = d[arm]; s = split(arr(E, "res"), arr(E, "w")); m = arr(E, "m").mean(0)
            P(f"| {p} | {arm} | {s['b'][0]:+.2f}, {s['b'][1]:+.2f} | {s['G'][0,0]:+.3f}, {s['G'][1,1]:+.3f} | {m[0]:+.2f}, {m[1]:+.2f} |")
    P("\n### 4. 같은 시나리오 반복 비행의 변동 (항력 없음, 고정 시나리오 6개 × 5회)\n")
    fx = {}
    for (s, k), r in load(f"{a.runs}/gz_eval_exp063b").items():
        pass
    for f in sorted(glob.glob(f"{a.runs}/gz_eval_exp063b/*.json*")):
        r = json.load((gzip.open if f.endswith("gz") else open)(f, "rt"))
        if r.get("impact_w"): fx.setdefault(r["arm"], {}).setdefault(r["scenario"], []).append(rec(r)["m"])
    for arm in ("L0", "RMR"):
        S = [np.array(v) for v in fx[arm].values()]; within = np.mean([((x - x.mean(0)) ** 2).sum(1).sum() / (len(x) - 1) for x in S])
        ms = np.mean([(x ** 2).sum(1).mean() for x in S]); P(f"- {arm}: 같은 시나리오 안의 분산 {within:.3f} m² (표준편차 {math.sqrt(within):.2f} m), 제곱평균 {ms:.3f} m²")
        J[f"repeat/{arm}"] = within
    P("\n### 5. 표본 수 (기존 50개를 복원 추출, 중앙값 변화의 95% 구간 상한 < 0이 될 확률)\n")
    P("| 모델 | 팔 | n=50 | 100 | 150 | 200 | 250 | 300 | 400 |\n|---|---|---|---|---|---|---|---|---|")
    for p, d in D.items():
        e0 = arr(d["rand_L0"], "err")
        for arm in [x for x in d if x.startswith("rand_") and x != "rand_L0"]:
            e1 = arr(d[arm], "err"); row = []
            for n in (50, 100, 150, 200, 250, 300, 400):
                hit = 0; R = 300
                for _ in range(R):
                    i = rng.integers(0, len(e0), n); x, y = e1[i], e0[i]; j = rng.integers(0, n, (400, n))
                    hit += np.percentile(np.median(x[j], 1) / np.median(y[j], 1), 97.5) < 1
                row.append(hit / R)
            P(f"| {p} | {arm} | " + " | ".join(f"{x:.2f}" for x in row) + " |"); J[f"power/{p}/{arm}"] = row
    P("\n### 6. 기울기를 바꾼 가상 입력에 대한 잔차 출력 (기록된 관측을 다시 넣어 계산; 비행 아님)\n")
    mp = f"{os.environ.get('SITL_RUNS', os.path.expanduser('~/yoonho_ws/isaac_verify_restore/out/sitl/runs'))}/models/models_base.npz"
    if os.path.exists(mp):
        M = dict(np.load(mp))

        def replay(e, dpitch=0.0):      # residual output at the last attached step; dpitch [deg] added to the body pitch channel
            net = pc.RMRResidual(M); d = None
            for o in e["obs"]:
                o = o.copy(); o[10] += math.radians(dpitch) / math.pi; d = net(o)
            return e["R"] @ d
        dt = np.mean([c["tilt"][0] - x["tilt"][0] for x, c in zip(A, C)])
        cases = (("항력 없음, 기록 그대로", A, 0.0), ("항력 있음, 기록 그대로", C, 0.0),
                 (f"항력 있음, 기수 내림을 {dt:.2f}도 줄임", C, -dt), (f"항력 없음, 기수 내림을 {dt:.2f}도 늘림", A, dt))
        P("| 입력 | 잔차 평균 진행 m | 잔차 평균 왼쪽 m | 필요한 보정 평균 진행 m |\n|---|---|---|---|")
        for nm, E, dp in cases:
            x = np.array([replay(e, dp) for e in E]); P(f"| {nm} | {x[:, 0].mean():+.3f} | {x[:, 1].mean():+.3f} | {arr(E, 'm')[:, 0].mean():+.3f} |")
            J[f"replay/{nm}"] = x.mean(0).tolist()
    t = "\n".join(L); print(t)
    if a.md: open(a.md, "w").write(t + "\n")
    if a.json: json.dump(J, open(a.json, "w"), indent=1)


main()
