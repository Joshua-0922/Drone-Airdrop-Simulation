"""exp_091: the flights of the ablation table (tab:ablation) with landing coordinates.

  ~/yoonho_ws/env_isaaclab/bin/python paper/data/abl_xy/abl_xy_agg.py     (numpy only; writes agg_abl_xy.md, abl_xy_stats.json)

1. Acceptance: every re-run file (paper/data/abl_xy/eval, play.py --log_xy) against the stored file the table was computed from.
2. Per table row (3 policies x eval seeds 6000/7000/8000 x 200 = 1800 flights): landed count, CEP50 / CEP90, and mean / SD of the
   landing offset in the wind-aligned frame and in the track frame.

Frames (landing point minus target, landed flights only)
  world        miss_x, miss_y (the simulator's x, y)
  wind-aligned downwind = offset along the flight's MEAN wind vector (scn_wind_x, scn_wind_y: the per-episode mean wind drawn at
               the reset, gusts not included), crosswind = to the left of that vector. Every flight is rotated: the mean wind is never
               exactly zero. Flights with a weak mean wind (< 0.5 m/s) have a direction that carries little meaning; they are kept
               and counted, and the table is repeated without them as a sensitivity check.
  track        miss_along, miss_left = along / to the left of the horizontal velocity at the release command (eval_harness.signed_fields)
SD = population SD (ddof 0), as in abl_sc_agg.py.
"""
import json, os
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)); D = os.path.dirname(H)
POL, SEEDS = ("s1", "s2", "s4"), (6000, 7000, 8000)
ROWS = [  # table label, key, stored pattern (under paper/data), re-run pattern (under abl_xy/eval), table CEP50
    ("기반 정책(잔차 없음)", "L0", "ea/eval/L0_{p}_s{s}.json", "L0_{p}_s{s}.json", 0.347),
    ("착지점 잔차(제안)", "R", "ea/eval/R_{p}_s{s}.json", "R_{p}_s{s}.json", 0.213),
    ("관측 경로만", "OBSPATH", "r1_ext/r1exp/eval/OBSPATH_{p}_dr1.0_s{s}.json", "OBSPATH_{p}_dr1.0_s{s}.json", 0.218),
    ("낙하 판정 경로만", "GATE", "r1_ext/r1exp/eval/GATE_{p}_dr1.0_s{s}.json", "GATE_{p}_dr1.0_s{s}.json", 0.334),
    ("누적 평균 없음", "OBS", "r1_ext/r1exp/eval/OBS_{p}_dr1.0_s{s}.json", "OBS_{p}_dr1.0_s{s}.json", 0.282),
    ("GRU", "GRU", "m4_fresh/eval/GRU_{p}_dr1.0_s{s}.json", "GRU_{p}_dr1.0_s{s}.json", 0.237),
    ("학습 기록 300회", "N300", "r1_ext/r1exp/eval/N300_{p}_dr1.0_s{s}.json", "N300_{p}_dr1.0_s{s}.json", 0.272),
    ("학습 기록 1000회", "N1000", "r1_ext/r1exp/eval/N1000_{p}_dr1.0_s{s}.json", "N1000_{p}_dr1.0_s{s}.json", 0.224),
    ("정답: 예측기의 오차", "A1", "ea/eval/A1_{p}_s{s}.json", "A1_{p}_s{s}.json", 0.335),
]
SCN = ("scn_target_x", "scn_target_y", "scn_spawn_x", "scn_spawn_y", "scn_cruise_yaw", "scn_wind_x", "scn_wind_y", "scn_bc", "scn_delay")
WEAK = 0.5   # m/s


def arr(e, k):
    return np.array([np.nan if v is None else v for v in e[k]], float)


def load_file(key, p, s):
    """one re-run file -> dict of (200,) arrays in SLOT order (JSON is in finishing order)."""
    pat = next(r[3] for r in ROWS if r[1] == key)
    e = json.load(open(f"{H}/eval/" + pat.format(p=p, s=s)))["episodes"]
    o = np.argsort(e["slot"], kind="stable")
    d = {k: arr(e, k)[o] for k in e if k != "scn_obs0"}
    d["landed"] = d["landed"].astype(bool)
    w = np.stack([d["scn_wind_x"], d["scn_wind_y"]], -1); d["wind_mean"] = np.linalg.norm(w, axis=-1)
    u = w / d["wind_mean"][:, None]
    m = np.stack([d["miss_x"], d["miss_y"]], -1)
    d["down"], d["cross"] = (m * u).sum(-1), u[:, 0] * m[:, 1] - u[:, 1] * m[:, 0]
    return d


def load_row(key, pols=POL, seeds=SEEDS):
    """pooled dict of arrays, order = policy (outer) x seed x slot."""
    parts = [load_file(key, p, s) for p in pols for s in seeds]
    return {k: np.concatenate([q[k] for q in parts]) for k in parts[0]}


def main():
    L = ["# exp_091 집계: 절제 실험 표의 비행을 좌표와 함께 다시 실행", ""]
    # ---------------------------------------------------------------- 1. acceptance
    L += ["## 1. 같은 비행인지 확인 (다시 실행한 파일과 표를 만든 보관 파일, 파일마다 200회)", "",
          "값은 조건별 9개 파일(정책 3 x 평가 시드 3) 중 최대 절대 차이이다. `원래 열`은 보관 파일의 16개 열 전부가 값까지 같은 파일의 수이다.", "",
          "| 조건 | 보관 파일 | 착지 오차 차이 | 착지 여부 다른 비행 | 풍속 차이 | 원래 열 16개 일치 | 요약 일치 | hypot(miss_x, miss_y) − 착지 오차 (착지한 비행) |",
          "|---|---|---|---|---|---|---|---|"]
    worst = dict(err=0.0, land=0, wind=0.0, hyp=0.0, files=0, cols=0, summ=0)
    for lab, key, sp, npat, _ in ROWS:
        de = dw = dh = 0.0; dl = nc = ns = 0
        for p in POL:
            for s in SEEDS:
                a = json.load(open(f"{D}/" + sp.format(p=p, s=s))); b = json.load(open(f"{H}/eval/" + npat.format(p=p, s=s)))
                ea, eb = a["episodes"], b["episodes"]
                assert len(ea["landed"]) == len(eb["landed"]) == 200
                de = max(de, np.nanmax(np.abs(arr(ea, "release_impact_err") - arr(eb, "release_impact_err"))))
                dw = max(dw, np.nanmax(np.abs(arr(ea, "wind_speed") - arr(eb, "wind_speed"))))
                dl += int((arr(ea, "landed") != arr(eb, "landed")).sum())
                nc += all(np.array_equal(arr(ea, k), arr(eb, k), equal_nan=True) for k in ea)
                ns += a["summary"] == b["summary"]
                la = arr(eb, "landed").astype(bool)
                h = np.hypot(arr(eb, "miss_x"), arr(eb, "miss_y"))
                assert np.isfinite(h[la]).all() and np.isnan(h[~la]).all()
                dh = max(dh, np.abs(h - arr(eb, "release_impact_err"))[la].max())
                worst["files"] += 1
        worst.update(err=max(worst["err"], de), land=worst["land"] + dl, wind=max(worst["wind"], dw), hyp=max(worst["hyp"], dh),
                     cols=worst["cols"] + nc, summ=worst["summ"] + ns)
        L.append(f"| {lab} | `{os.path.dirname(sp)}/{key}_*` | {de:.1e} | {dl} | {dw:.1e} | {nc}/9 | {ns}/9 | {dh:.1e} |")
    L += ["", f"- 전체 {worst['files']}개 파일: 착지 오차 최대 차이 {worst['err']:.1e} m, 착지 여부가 다른 비행 {worst['land']}회, 풍속 최대 차이 {worst['wind']:.1e} m/s, "
              f"원래 열 16개가 모두 같은 파일 {worst['cols']}개, 요약(summary)이 같은 파일 {worst['summ']}개.",
          f"- 착지한 비행에서 hypot(miss_x, miss_y)와 착지 오차의 최대 차이는 {worst['hyp']:.1e} m이다. 두 값은 같은 양(착지점 − 목표의 크기)이며, 차이는 float32 반올림이다. "
          "착지하지 않은 비행은 miss_x, miss_y가 NaN이고 착지 오차 열은 0으로 남는다.",
          "- `wind_speed` 열은 종료 시점의 순간 풍속(평균풍 + 돌풍)이고, 바람 방향 정렬에는 재설정 때 뽑힌 평균풍 벡터(`scn_wind_x`, `scn_wind_y`)를 쓴다. 두 값은 정의가 다르다."]
    # ---------------------------------------------------------------- scenario identity across arms / policies
    data = {key: load_row(key) for _, key, _, _, _ in ROWS}
    ref = data["L0"]; n1 = 600
    same_arm = {key: max(float(np.abs(d[k] - ref[k]).max()) for k in SCN) for key, d in data.items()}
    same_pol = max(float(np.abs(ref[k][:n1] - ref[k][i * n1:(i + 1) * n1]).max()) for k in SCN for i in (1, 2))
    L += ["", "## 2. 조건 사이에서 시나리오가 같은지 (슬롯 순서로 정렬한 뒤 비교)", "",
          f"- 목표 위치, 출발 위치, 접근 방향, 평균풍, 화물 계수, 투하 지연의 조건 간 최대 차이(기반 정책 기준): "
          + ", ".join(f"{k} {v:.1e}" for k, v in same_arm.items()) + ".",
          f"- 같은 평가 시드에서 정책 사이(s1 대 s2, s4)의 최대 차이: {same_pol:.1e}.",
          "- 따라서 이 표본에서도 재설정 때 정해지는 시나리오는 조건과 정책 사이에서 같다(`--scenario_sync` 없이). 비행 중의 돌풍과 관측 잡음은 조건마다 다른 난수열에서 나온다."]
    # ---------------------------------------------------------------- 3. aggregate
    w = ref["wind_mean"]
    L += ["", "## 3. 조건별 집계 (세 정책, 1800회 비행, 착지한 비행만)", "",
          f"평균풍 크기: 최소 {w.min():.2f}, 중앙값 {np.median(w):.2f}, 최대 {w.max():.2f} m/s. {WEAK} m/s 미만인 시나리오는 1800개 중 {int((w < WEAK).sum())}개이다. "
          "아래 표는 모든 착지 비행을 평균풍 방향으로 돌린 값이다(평균풍이 정확히 0인 비행은 없다).", "",
          "| 조건 | 착지 수 | CEP50 m | 표의 CEP50 | CEP90 m | 바람 방향 평균 | 바람 방향 SD | 바람 옆 평균 | 바람 옆 SD | 비행 방향 평균 | 비행 방향 SD | 비행 옆 평균 | 비행 옆 SD |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    stats = {}
    for lab, key, _, _, tab in ROWS:
        d = data[key]; ok = d["landed"]; e = d["release_impact_err"][ok]
        r = dict(label=lab, landed=int(ok.sum()), n=int(ok.size), cep50=float(np.median(e)), cep90=float(np.quantile(e, 0.9)), table_cep50=tab)
        for k in ("down", "cross", "miss_along", "miss_left", "miss_x", "miss_y"):
            r[k + "_mean"], r[k + "_sd"] = float(d[k][ok].mean()), float(d[k][ok].std())
        for nm, m in (("weak", w < WEAK), ("w0_2", w < 2), ("w2_4", (w >= 2) & (w < 4)), ("w4_6", w >= 4)):
            q = ok & m
            r[nm] = dict(n=int(q.sum()), down_mean=float(d["down"][q].mean()), down_sd=float(d["down"][q].std()),
                         cross_mean=float(d["cross"][q].mean()), cross_sd=float(d["cross"][q].std()), cep50=float(np.median(d["release_impact_err"][q])))
        q = ok & (w >= WEAK)
        r["strong_only"] = dict(n=int(q.sum()), down_mean=float(d["down"][q].mean()), down_sd=float(d["down"][q].std()),
                                cross_mean=float(d["cross"][q].mean()), cross_sd=float(d["cross"][q].std()))
        assert abs(round(r["cep50"], 3) - tab) < 1e-9, (lab, r["cep50"], tab)
        stats[key] = r
        L.append(f"| {lab} | {r['landed']}/{r['n']} | {r['cep50']:.3f} | {tab:.3f} | {r['cep90']:.3f} | {r['down_mean']:+.3f} | {r['down_sd']:.3f} | {r['cross_mean']:+.3f} | {r['cross_sd']:.3f} "
                 f"| {r['miss_along_mean']:+.3f} | {r['miss_along_sd']:.3f} | {r['miss_left_mean']:+.3f} | {r['miss_left_sd']:.3f} |")
    L += ["", "- 바람 방향 = 평균풍이 부는 쪽이 +, 바람 옆 = 평균풍 벡터의 왼쪽이 +. 비행 방향 = 투하 명령 시점의 수평 속도 방향이 +, 비행 옆 = 그 왼쪽이 + (`miss_along`, `miss_left`).",
          "- SD는 모집단 표준편차(ddof 0)이다. CEP50, CEP90은 착지한 비행의 착지 오차 분위수이며 표(tab:ablation)의 값과 소수 셋째 자리까지 같다(스크립트에서 assert).", "",
          f"### 평균풍 {WEAK} m/s 미만 비행을 뺀 경우 (민감도)", "",
          "| 조건 | 착지 수 | 바람 방향 평균 | 바람 방향 SD | 바람 옆 평균 | 바람 옆 SD |", "|---|---|---|---|---|---|"]
    for lab, key, *_ in ROWS:
        q = stats[key]["strong_only"]
        L.append(f"| {lab} | {q['n']} | {q['down_mean']:+.3f} | {q['down_sd']:.3f} | {q['cross_mean']:+.3f} | {q['cross_sd']:.3f} |")
    L += ["", "### 평균풍 구간별 바람 방향 평균 / SD [m] 과 CEP50", "",
          "| 조건 | 0–2 m/s (착지 수) | 2–4 m/s | 4–6 m/s |", "|---|---|---|---|"]
    for lab, key, *_ in ROWS:
        c = [stats[key][k] for k in ("w0_2", "w2_4", "w4_6")]
        L.append(f"| {lab} | " + " | ".join(f"{q['down_mean']:+.3f} / {q['down_sd']:.3f}, CEP50 {q['cep50']:.3f} ({q['n']})" for q in c) + " |")
    open(f"{H}/agg_abl_xy.md", "w").write("\n".join(L) + "\n")
    json.dump(dict(acceptance=worst, scenario_max_diff_vs_L0=same_arm, scenario_max_diff_between_policies=same_pol, rows=stats),
              open(f"{H}/abl_xy_stats.json", "w"), ensure_ascii=False, indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
