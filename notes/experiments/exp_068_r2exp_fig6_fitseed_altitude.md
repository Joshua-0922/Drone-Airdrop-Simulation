---
date: 2026-12-07
tags: [experiment, evaluation, seeds, wind-conditions, disturbance-scale, fit-seed, baselines, release-altitude, rmr, l0, bootstrap, local, r2]
status: completed
type: experiment
wandb_run: "none (local eval)"
---

# exp_068 — r2 재심 조건: 그림 6 조건의 새 seed, 잔차 적합 seed 변동, 규칙 기준선 낙하 고도 맞춤

관련: [[research/paper_revision/30_review_r1]] (8.2절 S3·S4, M5, M7-②, 질문 2) · [[research/paper_revision/27_r1_results_and_next_experiments]] (3.2절 E4, E10) · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] · [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] · [[research/final_tables_v7]] · [[experiments/training_history]] · [[00_index]]

## 목적

리뷰어 1차 심사([[research/paper_revision/30_review_r1]], Weak reject)의 재심 조건 가운데, 사용자 승인이 필요 없는 세 가지 실험을 확인용 평가 seed {6000, 7000, 8000}에서 수행한다. 외부 비교 방법(바람 인지 규칙, 바람 회귀, NMPC, end-to-end)은 사용자 승인 대기라서 돌리지 않았다.

1. **그림 6 새 seed (E10의 그림 부분, M7-②·S3).** 그림 6(a) 풍속 구간, (b) 바람의 시간 구조 7조건, (c) 외란 세기 $s \in \{0, 0.5, 1, 1.5, 2, 2.5\}$를 기반 정책(L0, `--no_residual`)과 L0 + 잔차(RMR, `abl9/fit/<s>/mlp_gi.pt`)로 평가. 원고 그림 6에는 GRU가 없으므로 GRU는 평가하지 않았다(풍속 구간 변수에만 exp_065의 GRU JSON을 씀). 그림 6(c)의 규칙 기준선(근접 저속 낙하 기존 문턱 0.8 m·0.6 m/s, 등속 통과 1.0 m/s, 낙하 고도 5.3 m)도 같은 $s$에서 새 seed로 평가했다.
2. **잔차 적합 seed 변동 (M5·S5).** 같은 덤프(`tmp/grus8/<s>/v2_s1{a,b}.npz`), 같은 방법(`_fit_sl_residual.py --label miss --gi --export_arm tilt`)으로 적합 seed만 바꾼 잔차 5개(정책마다)를 $s=1$에서 평가.
3. **규칙 기준선의 낙하 고도 맞춤 (E4의 이 연구 기준선 부분, S4·질문 2).** 근접 저속 낙하 수정판(0.3 m, 0.3 m/s), 등속 통과 1.0 / 1.5 / 2.5 m/s, 참고로 근접 저속 낙하 기존 문턱을 `--release_alt 6.1`(학습 팔 평균 6.04 m)로 평가해 5.3 m 값(exp_066)과 쌍 비교.

## 조건

- exp_065·exp_066과 같은 실행 사본(`~/yoonho_ws/isaac_verify_restore/tmp/rebuild`), 같은 기계(로컬 RTX 5070 Ti), 목표 지점 거리 18–22 m, 평가 seed당 200 에피소드, `--paired_eval`. 정책 체크포인트는 새 이름 링크 경로(`l0_s2r7/.../*_s1`, `*_s2`의 `model_1000.pt`, `l0_s2r7b/.../*_s4`의 `model_final.pt`).
- 결정성 확인: `REGR_L0_s1_dr1.0_s6000`이 `out/m4/eval/L0_s1_dr1.0_s6000.json`과 에피소드 단위로 동일(`REGR identical: True`). 따라서 $s=1$의 L0·RMR·GRU는 exp_065 JSON을, $s=0$의 L0·RMR은 exp_066(`const0`) JSON을 재사용했다.
- 바람 구조 조건 플래그(exp_054, `isaac_lab/_w9_chain.sh`와 같음, 모두 $s=1$): 평균풍만 `--model_err_set wind_gust_model=none` / 약한 돌풍 `--wind_tau 10 --wind_gust 0.2 --model_err_set wind_std=2.449 wind_max=8.165` / 강한 돌풍 `--wind_tau 3 --wind_gust 0.3 …` / 돌풍만 τ `--wind_tau τ --model_err_set wind_speed_dist=gaussian wind_std=2.449 wind_max=8.165`. dry-run에서 로그의 `model_err.wind_*` 변경 출력으로 적용을 확인했다.
- 적합 seed: 0 = `abl9/fit/<s>/mlp_gi.pt`(본 모델, 서버 적합, 기본 seed 0), 1·2 = `abl10/fit/<s>/seed{1,2}.pt`(서버 적합, exp_058), 3·4 = 이번 로컬 적합(`out/r2exp/fit/<s>/seed{3,4}.pt`, 각 11–12 s). seed는 학습·시험 에피소드 분할과 초기값을 함께 바꾼다(학습 에피소드 1934/1975/1963개로 같음).
- 스크립트: `~/yoonho_ws/isaac_verify_restore/out/r2exp/r2_run.sh`(r1_run.sh 사본 + 종료 멈춤 감시: 출력 JSON이 파싱된 뒤 90 s 넘게 살아 있으면 그 평가의 프로세스 트리만 kill -9). 단계 `regr`, `dry`, `alt`, `fit`, `fitseed`, `fig`, `figbase`.
- 집계: `r2_agg.py`(`isaac_lab/_stat10_boot.py`의 지표·쌍 정렬·백분위 구간, 시나리오 군집 부트스트랩 10,000회, rng 20261207; 2단계 = 정책 seed 재표집 → 시나리오 재표집 10,000회). $s=0$은 시나리오 식별값이 상수라 **비쌍**. 규칙 기준선 대 학습 팔은 공유 시나리오 0개라 **비쌍**. 구 seed 값은 `paper/data/stat10/stats.json`(평가 seed 3000–5000, 서버, 원고 그림 6의 값), 새 − 구 차이는 `paper/data`의 구 원자료를 독립 재표집.
- 실행: 평가 282회(dry/회귀 3회 포함) + 적합 6회, 15:57–17:04(약 66분), 평가 1회 평균 13.4 s(9–18 s). 실패 0회, **종료 멈춤 kill 0회**.

## 결과 A — 그림 6 조건별 (RMR − L0, 쌍; 새 seed 로컬 대 구 seed 서버)

| 조건 | L0 CEP50 | RMR CEP50 | ΔCEP50 % 새 [95%] | 2단계 구간 | ΔCEP90 % | 배달률 L0/RMR % | ΔCEP50 % 구 | 새 − 구 pp |
|---|---|---|---|---|---|---|---|---|
| $s=0$ (비쌍) | 0.186 | 0.158 | −15.3 [−19.6, −10.9]\* | [−22.1, −7.2] | −18.5\* | 98.4 / 98.4 | −16.9 | +1.5 [−4.4, +7.7] |
| $s=0.5$ | 0.230 | 0.167 | −27.4 [−30.9, −23.5]\* | [−34.2, −19.9] | −29.9\* | 98.1 / 98.1 | −30.2 | +2.9 [−2.4, +8.4] |
| $s=1$ | 0.347 | 0.213 | −38.6 [−42.9, −35.6]\* | [−44.6, −33.2] | −45.1\* | 97.9 / 97.9 | −38.7 | +0.1 [−6.1, +4.8] |
| $s=1.5$ | 0.482 | 0.281 | −41.6 [−46.0, −37.7]\* | [−47.9, −35.6] | −49.2\* | 97.8 / 97.9 | −42.1 | +0.4 [−6.4, +6.0] |
| $s=2$ | 0.682 | 0.376 | −44.9 [−48.2, −40.5]\* | [−48.9, −39.3] | −47.3\* | 92.9 / 92.7 | −39.3 | −5.6 [−11.7, +0.2] |
| $s=2.5$ | 0.777 | 0.442 | −43.2 [−48.1, −39.3]\* | [−49.0, −38.2] | −38.1\* | 79.9 / 79.9 | −33.8 | **−9.4 [−18.1, −1.9]** |
| 평균풍만 | 0.351 | 0.193 | −44.9 [−47.8, −42.0]\* | [−49.8, −38.2] | −49.0\* | 97.7 / 97.7 | −46.3 | +1.4 |
| 약한 돌풍 (0.49 m/s, 10 s) | 0.360 | 0.211 | −41.5 [−45.7, −37.4]\* | [−48.8, −33.6] | −47.2\* | 97.8 / 97.8 | −42.7 | +1.3 |
| 강한 돌풍 (0.735 m/s, 3 s) | 0.397 | 0.265 | −33.2 [−36.7, −29.4]\* | [−37.5, −28.5] | −39.8\* | 98.0 / 98.1 | −36.0 | +2.8 |
| 돌풍만 τ 10 s | 0.485 | 0.434 | −10.5 [−14.8, −5.9]\* | [−16.5, −3.2] | −16.9\* | 98.3 / 98.3 | −7.1 | −3.4 |
| 돌풍만 τ 3 s | 0.577 | 0.579 | +0.3 [−3.7, +6.1] | [−5.3, +9.7] | −4.9\* | 97.9 / 97.8 | +1.8 | −1.5 |
| 돌풍만 τ 1 s | 0.603 | 0.651 | **+8.0 [+2.1, +13.8]\*** | [−4.8, +21.9] | +2.2 | 97.6 / 97.6 | +4.3 | +3.6 |
| 돌풍만 τ 0.3 s | 0.503 | 0.540 | **+7.4 [+2.4, +13.2]\*** | [−2.4, +19.6] | +4.7 | 97.8 / 97.7 | +2.7 | +4.7 |

- 배달률 변화는 모든 조건에서 |Δ| ≤ 0.2 %p, 배달 시간 변화는 |Δ| ≤ 0.04 s.
- **외란 세기 추세(조건 간 차이, 독립 재표집):** $s=0.5 - s=1$ +11.2 [+6.6, +17.3] pp(유의), $s=1.5 - s=1$ −3.0 [−8.2, +3.1], $s=2 - s=1.5$ −3.3 [−8.3, +3.1], $s=2.5 - s=1.5$ −1.5 [−8.0, +4.2], $s=2.5 - s=1$ −4.6 [−10.3, +1.1]. 즉 감소율은 $s=0 \to 1$에서 커지고 **$s \ge 1$에서는 41.6–44.9%로 평탄**하다. 구 seed의 "$s=1.5$ 정점 후 $s=2.5$에서 33.8%로 감소"는 재현되지 않았다($s=2.5$의 새 − 구 −9.4 pp가 유의).
- **돌풍만 조건:** τ 10 s에서는 이득(−10.5%), τ 3 s에서는 차이 없음, τ 1·0.3 s에서는 시나리오 구간으로 **유의하게 나빠졌다**(+8.0%, +7.4%; 구 seed에서는 +4.3, +2.7% n.s.). 정책 seed를 재표집하는 2단계 구간은 0을 포함한다. 악화는 정책 seed 4에 몰려 있다(τ 1 s: seed 1 −3.1, seed 2 +10.6, seed 4 +19.6\*; τ 0.3 s: +1.0, +6.8, +18.0\*). 0.5 m 이내 비율 등 다른 지표는 `agg_r2.md`.
- **풍속 구간(그림 6(a), $s=1$, 종료 시점 바람 9개 표본 평균):** < 2, 2–4, ≥ 4 m/s(시나리오 208, 205, 187개)에서 −21.5 [−28.5, −14.7], −40.4 [−45.5, −34.9], −55.8 [−59.7, −51.3]%(구 −21.2, −42.1, −53.1%). 평균풍만 조건(정확한 평균풍): −25.4, −45.5, −60.7%(구 −18.6, −50.7, −60.0%).
- **규칙 기준선의 외란 세기 스윕(그림 6(c), 5.3 m, 비쌍):** 새 seed CEP50은 구 seed와 가깝다(근접 저속 낙하 0.442/0.419/0.495/0.623/0.728/0.908 m, 등속 1.0 m/s 0.210/0.241/0.391/0.591/0.901/1.036 m, $s$ = 0…2.5). RMR은 모든 $s$에서 두 규칙보다 CEP50이 25–64% 작다(비쌍, 모두 유의).

## 결과 B — 잔차 적합 seed 변동 ($s=1$, 쌍)

| 적합 seed | CEP50 m | CEP90 m | ΔCEP50 % vs L0 | ΔCEP90 % vs L0 | vs 적합 seed 0 |
|---|---|---|---|---|---|
| 0 (본 모델) | 0.213 | 0.475 | −38.6 [−42.9, −35.6] | −45.1 | 0 |
| 1 | 0.208 | 0.463 | −40.1 [−44.2, −37.2] | −46.5 | −2.4 [−6.3, +2.0] |
| 2 | 0.213 | 0.469 | −38.7 [−42.9, −35.5] | −45.9 | −0.1 [−4.4, +4.7] |
| 3 (로컬 적합) | 0.208 | 0.452 | −40.0 [−44.1, −36.9] | −47.7 | −2.2 [−6.1, +2.5] |
| 4 (로컬 적합) | 0.208 | 0.454 | −40.1 [−44.3, −36.6] | −47.6 | −2.4 [−6.3, +2.6] |

- **적합 seed 간 표준편차:** 합산 ΔCEP50 0.76 pp(범위 −40.1 ~ −38.6%), ΔCEP90 1.11 pp, CEP50 0.0026 m(0.208–0.213 m). 정책 seed별로는 1.30 / 1.24 / 0.75 pp(seed 1: −37.8 ~ −34.6, seed 2: −43.3 ~ −40.3, seed 4: −43.3 ~ −41.3%). 정책 seed 간 차이(−35 ~ −43%)보다 훨씬 작다.
- 본 모델(적합 seed 0)은 다섯 가운데 감소율이 가장 작은 축이다(유리하게 고른 모델이 아님). 어느 적합 seed도 본 모델과 유의하게 다르지 않다.
- **무작위 효과 구간(적합 seed 5개 합산 점추정 −39.5%):** 시나리오만 [−43.4, −36.9] / 적합 seed + 시나리오(정책 고정) [−43.9, −36.2] / 정책 seed + 시나리오(적합 seed 0, 원고 방식) −38.6 [−44.7, −33.0] / **정책 seed + 적합 seed + 시나리오 −39.5 [−45.0, −34.3]**. ΔCEP90 −46.3 [−50.7, −40.7], Δsucc@0.5 +21.7 [+17.2, +26.4] pp. 적합 seed를 넣어도 구간 폭은 거의 그대로다.

## 결과 C — 규칙 기준선의 낙하 고도 맞춤 ($s=1$; 6.1 대 5.3 m는 같은 시나리오의 쌍)

| 팔 | 낙하 고도 m | CEP50 m 5.3 → 6.1 | 6.1 − 5.3 ΔCEP50 % | CEP90 m 5.3 → 6.1 | 배달률 % (6.1) | 배달 시간 s (6.1) | RMR − 팔(6.1) ΔCEP50 % (비쌍) |
|---|---|---|---|---|---|---|---|
| 근접 저속 낙하 수정판 (0.3 m, 0.3 m/s) | 6.10 | 0.361 → 0.432 | +19.6 [+12.1, +26.0]\* | 0.914 → 1.012 | 88.8 | 9.59 | −50.8 [−55.4, −46.6]\* |
| 등속 통과 1.0 m/s | 6.11 | 0.391 → 0.449 | +14.8 [+6.3, +21.2]\* | 0.898 → 1.124 | 91.2 | 8.59 | −52.6 [−56.8, −48.5]\* |
| 등속 통과 1.5 m/s | 6.11 | 0.394 → 0.450 | +14.2 [+8.4, +23.1]\* | 0.960 → 1.245 | 91.7 | 7.20 | −52.7 [−57.7, −47.8]\* |
| 등속 통과 2.5 m/s | 6.12 | 0.761 → 0.887 | +16.6 [+9.5, +20.1]\* | 1.439 → 1.633 | 92.0 | 6.20 | −76.0 [−77.5, −73.5]\* |
| (참고) 근접 저속 낙하 기존 문턱 | 6.11 | 0.495 → 0.525 | +6.1 [+1.7, +11.6]\* | 0.962 → 1.113 | 91.5 | 8.17 | −59.5 [−62.4, −56.4]\* |
| 학습 팔 L0 / RMR | 6.04 | 0.347 / 0.213 | | 0.866 / 0.475 | 97.9 | 6.17 / 6.18 | |

- 낙하 고도를 학습 팔에 맞추면 이 연구의 규칙 기준선은 모두 **14–20% 나빠진다**(배달률·배달 시간은 거의 그대로). 원고가 밝힌 대로 5.3 m 낙하는 규칙 쪽에 유리한 조건이었고, 고도를 맞추면 학습 팔과의 격차가 커진다. 규칙 팔과 학습 팔의 공유 시나리오는 여전히 0개(비쌍).

## 해석과 원고 반영 제안 (paper/sections는 이 실험에서 수정하지 않음)

1. **M11-a / 그림 6(c):** 확인용 seed에서 감소율은 $s=0.5$ 27.4%, $s=1$ 38.6%, $s \ge 1.5$에서 42–45%로 평탄하다. "셀수록 커진다"는 $s \le 1$에서만, "정점 후 감소"는 재현되지 않음. → "학습 분포 이상의 세기에서는 감소율이 약 42–45%로 유지되었다" 수준으로 쓰고, $s=2.5$의 구 seed 33.8%는 선택 seed 값으로 각주 처리.
2. **V-D 돌풍만 문장:** "3, 1, 0.3 s에서는 차이가 유의하지 않다"는 새 seed에서 성립하지 않는다. τ 1·0.3 s는 +8.0%, +7.4%(시나리오 구간 유의, 정책 seed 재표집 구간은 0 포함, 정책 seed 4에 집중). 이득이 사라지는 조건이 아니라 **약간 해로워지는 조건**으로 써야 한다.
3. **M5:** 잔차 적합 seed 변동은 감소율 기준 SD 0.8 pp로 작고, 정책·적합 seed·시나리오를 모두 넣은 구간 −39.5% [−45.0, −34.3]도 원고 구간과 거의 같다. 표 VI의 작은 차이 행(학습 기록 1000개 +5.4%, 관측 경로만 +2.5%)을 판정할 때는 적합 seed 교체만으로 ±2.4% 정도가 생긴다는 기준을 함께 적는다.
4. **S4 / 질문 2:** 고도를 맞춰도 순서는 바뀌지 않으며, 오히려 규칙 기준선이 나빠진다. 표 V 캡션의 "낙하 고도 차이는 규칙에 유리한 방향" 단서를 수치(+14–20%)로 바꿀 수 있다.

발견 정리: [[research/fresh_seed_condition_sweep_and_fit_seed]] · 규칙: [[research/rl_rules]] Rule 53

## 자료

- 원 결과: `~/yoonho_ws/isaac_verify_restore/out/r2exp/` (`eval/` JSON 297개 + dry/회귀 3개, `fit/`, `status`, `r2_run.sh`, `r2_agg.py`, `r2_stats.json`, `agg_r2.md`)
- 저장소 사본: `paper/data/r2exp/` (JSON 297개·적합 로그는 옛 용어 치환, 적합 가중치 6개, 스크립트 2개, `r2_stats.json`, `agg_r2.md`). `paper/data/r2exp`에서 `r2_agg.py`를 다시 돌리면 `r2_stats.json`과 `agg_r2.md`가 바이트 단위로 같게 나온다.
- 재사용: $s=1$ L0·RMR·GRU `paper/data/m4_fresh/eval/`(exp_065), $s=1$ 규칙 기준선 5.3 m `paper/data/r1_ext/r1exp/eval/`(exp_066), $s=0$ L0·RMR(exp_066 `const0`, `paper/data/r2exp/eval/`에 복사).

## 진행 기록 (평가 하나마다 자동 추가)

- 15:57:54 `REGR_L0_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.364, CEP90 0.766, release alt med 6.34, 12 s
- 15:58:06 `DRY_HAND_s1_tau10_s6000.json`: landed 48/50, CEP50 0.483, CEP90 0.817, release alt med 6.44, 12 s
- 15:58:21 `DRY_T0fix_alt6.1_s6000.json`: landed 42/50, CEP50 0.442, CEP90 1.276, release alt med 6.10, 15 s
- 15:58:41 `T0fix_r0.3_v0.3_alt6.1_dr1.0_s6000.json`: landed 182/200, CEP50 0.442, CEP90 0.950, release alt med 6.11, 15 s
- 15:58:59 `T2v1.0_alt6.1_dr1.0_s6000.json`: landed 184/200, CEP50 0.449, CEP90 0.996, release alt med 6.11, 15 s
- 15:59:17 `T2v1.5_alt6.1_dr1.0_s6000.json`: landed 184/200, CEP50 0.450, CEP90 1.095, release alt med 6.11, 15 s
- 15:59:35 `T2v2.5_alt6.1_dr1.0_s6000.json`: landed 185/200, CEP50 0.871, CEP90 1.446, release alt med 6.12, 18 s
- 15:59:50 `T0_alt6.1_dr1.0_s6000.json`: landed 184/200, CEP50 0.507, CEP90 1.024, release alt med 6.11, 15 s
- 16:00:05 `T0fix_r0.3_v0.3_alt6.1_dr1.0_s7000.json`: landed 177/200, CEP50 0.437, CEP90 1.089, release alt med 6.09, 15 s
- 16:00:23 `T2v1.0_alt6.1_dr1.0_s7000.json`: landed 181/200, CEP50 0.485, CEP90 1.186, release alt med 6.10, 15 s
- 16:00:41 `T2v1.5_alt6.1_dr1.0_s7000.json`: landed 184/200, CEP50 0.459, CEP90 1.316, release alt med 6.11, 15 s
- 16:00:59 `T2v2.5_alt6.1_dr1.0_s7000.json`: landed 185/200, CEP50 1.009, CEP90 1.778, release alt med 6.11, 18 s
- 16:01:14 `T0_alt6.1_dr1.0_s7000.json`: landed 183/200, CEP50 0.528, CEP90 1.143, release alt med 6.10, 15 s
- 16:01:29 `T0fix_r0.3_v0.3_alt6.1_dr1.0_s8000.json`: landed 174/200, CEP50 0.401, CEP90 0.906, release alt med 6.11, 15 s
- 16:01:47 `T2v1.0_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.431, CEP90 1.026, release alt med 6.12, 15 s
- 16:02:06 `T2v1.5_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.412, CEP90 1.178, release alt med 6.12, 18 s
- 16:02:24 `T2v2.5_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.763, CEP90 1.485, release alt med 6.12, 18 s
- 16:02:39 `T0_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.535, CEP90 1.134, release alt med 6.11, 15 s
- 16:02:50 fit `s1/seed3.pt` (11 s): train 97905 frames / 1934 eps    test 48290 frames / 966 eps
- 16:03:02 fit `s1/seed4.pt` (12 s): train 97806 frames / 1934 eps    test 48389 frames / 966 eps
- 16:03:13 fit `s2/seed3.pt` (11 s): train 96350 frames / 1975 eps    test 48303 frames / 987 eps
- 16:03:25 fit `s2/seed4.pt` (12 s): train 96346 frames / 1975 eps    test 48307 frames / 987 eps
- 16:03:36 fit `s4/seed3.pt` (11 s): train 95014 frames / 1963 eps    test 47763 frames / 981 eps
- 16:03:48 fit `s4/seed4.pt` (12 s): train 95103 frames / 1963 eps    test 47674 frames / 981 eps
- 16:04:00 `FS1_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.205, CEP90 0.445, release alt med 6.32, 12 s
- 16:04:12 `FS2_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.205, CEP90 0.443, release alt med 6.33, 12 s
- 16:04:24 `FS3_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.225, CEP90 0.477, release alt med 6.31, 12 s
- 16:04:36 `FS4_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.221, CEP90 0.451, release alt med 6.33, 12 s
- 16:04:48 `FS1_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.193, CEP90 0.503, release alt med 5.72, 12 s
- 16:05:00 `FS2_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.196, CEP90 0.456, release alt med 5.69, 12 s
- 16:05:12 `FS3_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.186, CEP90 0.450, release alt med 5.70, 12 s
- 16:05:24 `FS4_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.182, CEP90 0.441, release alt med 5.71, 12 s
- 16:05:36 `FS1_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.216, CEP90 0.501, release alt med 6.20, 12 s
- 16:05:48 `FS2_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.209, CEP90 0.528, release alt med 6.21, 12 s
- 16:06:00 `FS3_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.225, CEP90 0.489, release alt med 6.19, 12 s
- 16:06:12 `FS4_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.223, CEP90 0.483, release alt med 6.21, 12 s
- 16:06:24 `FS1_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.211, CEP90 0.396, release alt med 6.27, 12 s
- 16:06:36 `FS2_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.230, CEP90 0.449, release alt med 6.29, 12 s
- 16:06:48 `FS3_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.195, CEP90 0.423, release alt med 6.29, 12 s
- 16:07:00 `FS4_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.201, CEP90 0.430, release alt med 6.29, 12 s
- 16:07:12 `FS1_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.203, CEP90 0.465, release alt med 5.68, 12 s
- 16:07:24 `FS2_s2_dr1.0_s7000.json`: landed 197/200, CEP50 0.206, CEP90 0.441, release alt med 5.65, 12 s
- 16:07:36 `FS3_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.193, CEP90 0.436, release alt med 5.69, 12 s
- 16:07:49 `FS4_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.193, CEP90 0.430, release alt med 5.69, 12 s
- 16:08:01 `FS1_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.221, CEP90 0.439, release alt med 6.16, 12 s
- 16:08:13 `FS2_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.217, CEP90 0.446, release alt med 6.19, 12 s
- 16:08:25 `FS3_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.212, CEP90 0.415, release alt med 6.18, 12 s
- 16:08:37 `FS4_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.214, CEP90 0.435, release alt med 6.17, 12 s
- 16:08:49 `FS1_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.205, CEP90 0.507, release alt med 6.29, 12 s
- 16:09:01 `FS2_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.221, CEP90 0.494, release alt med 6.28, 12 s
- 16:09:13 `FS3_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.211, CEP90 0.498, release alt med 6.24, 12 s
- 16:09:25 `FS4_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.216, CEP90 0.453, release alt med 6.28, 12 s
- 16:09:37 `FS1_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.192, CEP90 0.459, release alt med 5.72, 12 s
- 16:09:49 `FS2_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.217, CEP90 0.515, release alt med 5.74, 12 s
- 16:10:01 `FS3_s2_dr1.0_s8000.json`: landed 198/200, CEP50 0.210, CEP90 0.452, release alt med 5.74, 12 s
- 16:10:13 `FS4_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.212, CEP90 0.451, release alt med 5.74, 12 s
- 16:10:25 `FS1_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.227, CEP90 0.501, release alt med 6.20, 12 s
- 16:10:37 `FS2_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.227, CEP90 0.427, release alt med 6.19, 12 s
- 16:10:49 `FS3_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.224, CEP90 0.493, release alt med 6.19, 12 s
- 16:11:01 `FS4_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.228, CEP90 0.493, release alt med 6.19, 12 s
- 16:11:13 `L0_s1_dr0.5_s6000.json`: landed 194/200, CEP50 0.209, CEP90 0.537, release alt med 6.38, 12 s
- 16:11:25 `HAND_s1_dr0.5_s6000.json`: landed 194/200, CEP50 0.173, CEP90 0.343, release alt med 6.34, 12 s
- 16:11:41 `L0_s1_dr1.5_s6000.json`: landed 193/200, CEP50 0.451, CEP90 1.636, release alt med 6.24, 16 s
- 16:11:56 `HAND_s1_dr1.5_s6000.json`: landed 193/200, CEP50 0.270, CEP90 0.742, release alt med 6.25, 15 s
- 16:12:14 `L0_s1_dr2.0_s6000.json`: landed 188/200, CEP50 0.629, CEP90 1.970, release alt med 6.23, 18 s
- 16:12:32 `HAND_s1_dr2.0_s6000.json`: landed 189/200, CEP50 0.343, CEP90 1.079, release alt med 6.27, 18 s
- 16:12:50 `L0_s1_dr2.5_s6000.json`: landed 160/200, CEP50 0.790, CEP90 2.359, release alt med 6.23, 18 s
- 16:13:08 `HAND_s1_dr2.5_s6000.json`: landed 161/200, CEP50 0.407, CEP90 1.350, release alt med 6.26, 18 s
- 16:13:20 `L0_s1_steady_s6000.json`: landed 195/200, CEP50 0.324, CEP90 0.720, release alt med 6.30, 12 s
- 16:13:32 `HAND_s1_steady_s6000.json`: landed 196/200, CEP50 0.205, CEP90 0.451, release alt med 6.34, 12 s
- 16:13:44 `L0_s1_realA_s6000.json`: landed 196/200, CEP50 0.325, CEP90 0.792, release alt med 6.32, 12 s
- 16:13:56 `HAND_s1_realA_s6000.json`: landed 196/200, CEP50 0.221, CEP90 0.378, release alt med 6.30, 12 s
- 16:14:08 `L0_s1_realB_s6000.json`: landed 195/200, CEP50 0.402, CEP90 0.889, release alt med 6.35, 12 s
- 16:14:20 `HAND_s1_realB_s6000.json`: landed 195/200, CEP50 0.251, CEP90 0.506, release alt med 6.32, 12 s
- 16:14:32 `L0_s1_tau10_s6000.json`: landed 195/200, CEP50 0.481, CEP90 1.108, release alt med 6.30, 12 s
- 16:14:44 `HAND_s1_tau10_s6000.json`: landed 195/200, CEP50 0.458, CEP90 0.944, release alt med 6.26, 12 s
- 16:14:56 `L0_s1_tau3_s6000.json`: landed 193/200, CEP50 0.623, CEP90 1.269, release alt med 6.34, 12 s
- 16:15:08 `HAND_s1_tau3_s6000.json`: landed 194/200, CEP50 0.622, CEP90 1.193, release alt med 6.26, 12 s
- 16:15:20 `L0_s1_tau1_s6000.json`: landed 194/200, CEP50 0.673, CEP90 1.327, release alt med 6.26, 12 s
- 16:15:32 `HAND_s1_tau1_s6000.json`: landed 194/200, CEP50 0.550, CEP90 1.128, release alt med 6.20, 12 s
- 16:15:44 `L0_s1_tau0.3_s6000.json`: landed 194/200, CEP50 0.543, CEP90 1.061, release alt med 6.29, 12 s
- 16:15:57 `HAND_s1_tau0.3_s6000.json`: landed 194/200, CEP50 0.486, CEP90 0.981, release alt med 6.27, 13 s
- 16:16:09 `L0_s2_dr0.5_s6000.json`: landed 196/200, CEP50 0.239, CEP90 0.479, release alt med 5.72, 12 s
- 16:16:21 `HAND_s2_dr0.5_s6000.json`: landed 196/200, CEP50 0.153, CEP90 0.332, release alt med 5.72, 12 s
- 16:16:33 `L0_s2_dr1.5_s6000.json`: landed 197/200, CEP50 0.463, CEP90 1.450, release alt med 5.68, 12 s
- 16:16:45 `HAND_s2_dr1.5_s6000.json`: landed 197/200, CEP50 0.269, CEP90 0.753, release alt med 5.67, 12 s
- 16:17:03 `L0_s2_dr2.0_s6000.json`: landed 188/200, CEP50 0.654, CEP90 2.099, release alt med 5.80, 18 s
- 16:17:21 `HAND_s2_dr2.0_s6000.json`: landed 186/200, CEP50 0.384, CEP90 1.084, release alt med 5.80, 18 s
- 16:17:39 `L0_s2_dr2.5_s6000.json`: landed 160/200, CEP50 0.745, CEP90 1.983, release alt med 5.82, 18 s
- 16:17:57 `HAND_s2_dr2.5_s6000.json`: landed 160/200, CEP50 0.401, CEP90 1.415, release alt med 5.78, 18 s
- 16:18:09 `L0_s2_steady_s6000.json`: landed 199/200, CEP50 0.378, CEP90 0.724, release alt med 5.73, 9 s
- 16:18:21 `HAND_s2_steady_s6000.json`: landed 199/200, CEP50 0.178, CEP90 0.390, release alt med 5.72, 12 s
- 16:18:33 `L0_s2_realA_s6000.json`: landed 199/200, CEP50 0.347, CEP90 0.728, release alt med 5.70, 12 s
- 16:18:45 `HAND_s2_realA_s6000.json`: landed 199/200, CEP50 0.203, CEP90 0.430, release alt med 5.71, 12 s
- 16:18:57 `L0_s2_realB_s6000.json`: landed 199/200, CEP50 0.377, CEP90 0.768, release alt med 5.68, 12 s
- 16:19:09 `HAND_s2_realB_s6000.json`: landed 199/200, CEP50 0.266, CEP90 0.543, release alt med 5.70, 12 s
- 16:19:21 `L0_s2_tau10_s6000.json`: landed 197/200, CEP50 0.481, CEP90 1.135, release alt med 5.77, 12 s
- 16:19:33 `HAND_s2_tau10_s6000.json`: landed 197/200, CEP50 0.422, CEP90 0.960, release alt med 5.77, 12 s
- 16:19:45 `L0_s2_tau3_s6000.json`: landed 197/200, CEP50 0.522, CEP90 1.135, release alt med 5.73, 12 s
- 16:19:57 `HAND_s2_tau3_s6000.json`: landed 197/200, CEP50 0.575, CEP90 1.139, release alt med 5.76, 12 s
- 16:20:10 `L0_s2_tau1_s6000.json`: landed 196/200, CEP50 0.519, CEP90 1.101, release alt med 5.75, 13 s
- 16:20:22 `HAND_s2_tau1_s6000.json`: landed 196/200, CEP50 0.604, CEP90 1.213, release alt med 5.80, 12 s
- 16:20:34 `L0_s2_tau0.3_s6000.json`: landed 196/200, CEP50 0.516, CEP90 0.902, release alt med 5.76, 12 s
- 16:20:46 `HAND_s2_tau0.3_s6000.json`: landed 196/200, CEP50 0.516, CEP90 0.916, release alt med 5.77, 12 s
- 16:20:58 `L0_s4_dr0.5_s6000.json`: landed 196/200, CEP50 0.230, CEP90 0.475, release alt med 6.22, 12 s
- 16:21:10 `HAND_s4_dr0.5_s6000.json`: landed 196/200, CEP50 0.185, CEP90 0.353, release alt med 6.21, 12 s
- 16:21:25 `L0_s4_dr1.5_s6000.json`: landed 196/200, CEP50 0.491, CEP90 1.497, release alt med 6.19, 15 s
- 16:21:40 `HAND_s4_dr1.5_s6000.json`: landed 197/200, CEP50 0.299, CEP90 0.826, release alt med 6.22, 15 s
- 16:21:55 `L0_s4_dr2.0_s6000.json`: landed 189/200, CEP50 0.708, CEP90 2.066, release alt med 6.20, 15 s
- 16:22:10 `HAND_s4_dr2.0_s6000.json`: landed 189/200, CEP50 0.367, CEP90 1.095, release alt med 6.22, 15 s
- 16:22:28 `L0_s4_dr2.5_s6000.json`: landed 165/200, CEP50 0.777, CEP90 2.270, release alt med 6.25, 18 s
- 16:22:46 `HAND_s4_dr2.5_s6000.json`: landed 163/200, CEP50 0.437, CEP90 1.412, release alt med 6.20, 18 s
- 16:22:58 `L0_s4_steady_s6000.json`: landed 198/200, CEP50 0.376, CEP90 0.722, release alt med 6.19, 12 s
- 16:23:10 `HAND_s4_steady_s6000.json`: landed 199/200, CEP50 0.190, CEP90 0.379, release alt med 6.21, 12 s
- 16:23:22 `L0_s4_realA_s6000.json`: landed 199/200, CEP50 0.385, CEP90 0.792, release alt med 6.21, 12 s
- 16:23:34 `HAND_s4_realA_s6000.json`: landed 199/200, CEP50 0.203, CEP90 0.427, release alt med 6.22, 12 s
- 16:23:46 `L0_s4_realB_s6000.json`: landed 199/200, CEP50 0.399, CEP90 0.899, release alt med 6.20, 12 s
- 16:23:58 `HAND_s4_realB_s6000.json`: landed 199/200, CEP50 0.271, CEP90 0.538, release alt med 6.24, 12 s
- 16:24:10 `L0_s4_tau10_s6000.json`: landed 197/200, CEP50 0.467, CEP90 1.129, release alt med 6.27, 12 s
- 16:24:23 `HAND_s4_tau10_s6000.json`: landed 197/200, CEP50 0.443, CEP90 0.942, release alt med 6.29, 13 s
- 16:24:35 `L0_s4_tau3_s6000.json`: landed 197/200, CEP50 0.640, CEP90 1.310, release alt med 6.26, 12 s
- 16:24:47 `HAND_s4_tau3_s6000.json`: landed 196/200, CEP50 0.631, CEP90 1.315, release alt med 6.29, 12 s
- 16:24:59 `L0_s4_tau1_s6000.json`: landed 196/200, CEP50 0.570, CEP90 1.200, release alt med 6.28, 12 s
- 16:25:11 `HAND_s4_tau1_s6000.json`: landed 196/200, CEP50 0.726, CEP90 1.298, release alt med 6.33, 12 s
- 16:25:23 `L0_s4_tau0.3_s6000.json`: landed 196/200, CEP50 0.471, CEP90 0.986, release alt med 6.32, 12 s
- 16:25:35 `HAND_s4_tau0.3_s6000.json`: landed 195/200, CEP50 0.580, CEP90 1.095, release alt med 6.32, 12 s
- 16:25:47 `L0_s1_dr0.5_s7000.json`: landed 193/200, CEP50 0.216, CEP90 0.451, release alt med 6.34, 12 s
- 16:26:02 `HAND_s1_dr0.5_s7000.json`: landed 193/200, CEP50 0.169, CEP90 0.346, release alt med 6.35, 12 s
- 16:26:14 `L0_s1_dr1.5_s7000.json`: landed 194/200, CEP50 0.439, CEP90 1.308, release alt med 6.30, 12 s
- 16:26:29 `HAND_s1_dr1.5_s7000.json`: landed 194/200, CEP50 0.282, CEP90 0.767, release alt med 6.30, 12 s
- 16:26:47 `L0_s1_dr2.0_s7000.json`: landed 184/200, CEP50 0.645, CEP90 2.059, release alt med 6.29, 15 s
- 16:27:05 `HAND_s1_dr2.0_s7000.json`: landed 184/200, CEP50 0.378, CEP90 1.065, release alt med 6.24, 18 s
- 16:27:23 `L0_s1_dr2.5_s7000.json`: landed 162/200, CEP50 0.821, CEP90 2.733, release alt med 6.26, 18 s
- 16:27:41 `HAND_s1_dr2.5_s7000.json`: landed 164/200, CEP50 0.457, CEP90 1.641, release alt med 6.27, 18 s
- 16:27:53 `L0_s1_steady_s7000.json`: landed 199/200, CEP50 0.323, CEP90 0.811, release alt med 6.34, 12 s
- 16:28:05 `HAND_s1_steady_s7000.json`: landed 199/200, CEP50 0.189, CEP90 0.401, release alt med 6.33, 12 s
- 16:28:17 `L0_s1_realA_s7000.json`: landed 197/200, CEP50 0.336, CEP90 0.710, release alt med 6.37, 12 s
- 16:28:29 `HAND_s1_realA_s7000.json`: landed 197/200, CEP50 0.216, CEP90 0.397, release alt med 6.36, 12 s
- 16:28:42 `L0_s1_realB_s7000.json`: landed 198/200, CEP50 0.328, CEP90 0.840, release alt med 6.39, 12 s
- 16:28:54 `HAND_s1_realB_s7000.json`: landed 198/200, CEP50 0.249, CEP90 0.523, release alt med 6.35, 12 s
- 16:29:06 `L0_s1_tau10_s7000.json`: landed 196/200, CEP50 0.472, CEP90 0.952, release alt med 6.34, 12 s
- 16:29:21 `HAND_s1_tau10_s7000.json`: landed 196/200, CEP50 0.451, CEP90 0.885, release alt med 6.38, 12 s
- 16:29:33 `L0_s1_tau3_s7000.json`: landed 192/200, CEP50 0.603, CEP90 1.410, release alt med 6.37, 12 s
- 16:29:45 `HAND_s1_tau3_s7000.json`: landed 191/200, CEP50 0.620, CEP90 1.173, release alt med 6.38, 12 s
- 16:29:57 `L0_s1_tau1_s7000.json`: landed 192/200, CEP50 0.572, CEP90 1.305, release alt med 6.33, 12 s
- 16:30:09 `HAND_s1_tau1_s7000.json`: landed 192/200, CEP50 0.662, CEP90 1.276, release alt med 6.33, 12 s
- 16:30:24 `L0_s1_tau0.3_s7000.json`: landed 194/200, CEP50 0.517, CEP90 1.072, release alt med 6.36, 12 s
- 16:30:36 `HAND_s1_tau0.3_s7000.json`: landed 194/200, CEP50 0.545, CEP90 0.910, release alt med 6.35, 12 s
- 16:30:48 `L0_s2_dr0.5_s7000.json`: landed 198/200, CEP50 0.223, CEP90 0.474, release alt med 5.74, 12 s
- 16:31:00 `HAND_s2_dr0.5_s7000.json`: landed 198/200, CEP50 0.156, CEP90 0.321, release alt med 5.76, 12 s
- 16:31:12 `L0_s2_dr1.5_s7000.json`: landed 195/200, CEP50 0.511, CEP90 1.247, release alt med 5.69, 12 s
- 16:31:24 `HAND_s2_dr1.5_s7000.json`: landed 196/200, CEP50 0.274, CEP90 0.672, release alt med 5.72, 12 s
- 16:31:39 `L0_s2_dr2.0_s7000.json`: landed 182/200, CEP50 0.734, CEP90 1.927, release alt med 5.75, 15 s
- 16:31:57 `HAND_s2_dr2.0_s7000.json`: landed 182/200, CEP50 0.376, CEP90 1.156, release alt med 5.75, 15 s
- 16:32:15 `L0_s2_dr2.5_s7000.json`: landed 163/200, CEP50 0.928, CEP90 2.361, release alt med 5.78, 18 s
- 16:32:33 `HAND_s2_dr2.5_s7000.json`: landed 161/200, CEP50 0.405, CEP90 1.634, release alt med 5.79, 18 s
- 16:32:45 `L0_s2_steady_s7000.json`: landed 197/200, CEP50 0.377, CEP90 0.783, release alt med 5.70, 12 s
- 16:32:58 `HAND_s2_steady_s7000.json`: landed 197/200, CEP50 0.192, CEP90 0.378, release alt med 5.71, 12 s
- 16:33:10 `L0_s2_realA_s7000.json`: landed 197/200, CEP50 0.381, CEP90 0.780, release alt med 5.70, 12 s
- 16:33:22 `HAND_s2_realA_s7000.json`: landed 197/200, CEP50 0.197, CEP90 0.430, release alt med 5.70, 12 s
- 16:33:34 `L0_s2_realB_s7000.json`: landed 199/200, CEP50 0.379, CEP90 0.853, release alt med 5.72, 12 s
- 16:33:46 `HAND_s2_realB_s7000.json`: landed 199/200, CEP50 0.264, CEP90 0.545, release alt med 5.70, 12 s
- 16:33:58 `L0_s2_tau10_s7000.json`: landed 198/200, CEP50 0.514, CEP90 1.050, release alt med 5.73, 12 s
- 16:34:10 `HAND_s2_tau10_s7000.json`: landed 198/200, CEP50 0.397, CEP90 0.845, release alt med 5.76, 12 s
- 16:34:22 `L0_s2_tau3_s7000.json`: landed 198/200, CEP50 0.530, CEP90 1.105, release alt med 5.71, 12 s
- 16:34:34 `HAND_s2_tau3_s7000.json`: landed 198/200, CEP50 0.552, CEP90 1.083, release alt med 5.72, 12 s
- 16:34:46 `L0_s2_tau1_s7000.json`: landed 197/200, CEP50 0.577, CEP90 1.157, release alt med 5.76, 12 s
- 16:34:58 `HAND_s2_tau1_s7000.json`: landed 197/200, CEP50 0.644, CEP90 1.246, release alt med 5.77, 12 s
- 16:35:10 `L0_s2_tau0.3_s7000.json`: landed 198/200, CEP50 0.467, CEP90 0.960, release alt med 5.77, 12 s
- 16:35:22 `HAND_s2_tau0.3_s7000.json`: landed 198/200, CEP50 0.538, CEP90 0.980, release alt med 5.76, 12 s
- 16:35:34 `L0_s4_dr0.5_s7000.json`: landed 198/200, CEP50 0.227, CEP90 0.434, release alt med 6.16, 12 s
- 16:35:46 `HAND_s4_dr0.5_s7000.json`: landed 198/200, CEP50 0.188, CEP90 0.357, release alt med 6.17, 12 s
- 16:36:01 `L0_s4_dr1.5_s7000.json`: landed 197/200, CEP50 0.506, CEP90 1.429, release alt med 6.17, 15 s
- 16:36:13 `HAND_s4_dr1.5_s7000.json`: landed 198/200, CEP50 0.272, CEP90 0.729, release alt med 6.19, 12 s
- 16:36:31 `L0_s4_dr2.0_s7000.json`: landed 185/200, CEP50 0.687, CEP90 2.189, release alt med 6.18, 18 s
- 16:36:49 `HAND_s4_dr2.0_s7000.json`: landed 188/200, CEP50 0.389, CEP90 1.278, release alt med 6.19, 18 s
- 16:37:08 `L0_s4_dr2.5_s7000.json`: landed 163/200, CEP50 0.870, CEP90 2.504, release alt med 6.19, 18 s
- 16:37:26 `HAND_s4_dr2.5_s7000.json`: landed 161/200, CEP50 0.474, CEP90 1.345, release alt med 6.26, 18 s
- 16:37:38 `L0_s4_steady_s7000.json`: landed 197/200, CEP50 0.358, CEP90 0.854, release alt med 6.21, 12 s
- 16:37:50 `HAND_s4_steady_s7000.json`: landed 197/200, CEP50 0.203, CEP90 0.386, release alt med 6.22, 12 s
- 16:38:02 `L0_s4_realA_s7000.json`: landed 198/200, CEP50 0.408, CEP90 0.890, release alt med 6.18, 12 s
- 16:38:14 `HAND_s4_realA_s7000.json`: landed 198/200, CEP50 0.210, CEP90 0.395, release alt med 6.22, 12 s
- 16:38:26 `L0_s4_realB_s7000.json`: landed 198/200, CEP50 0.437, CEP90 1.040, release alt med 6.22, 12 s
- 16:38:38 `HAND_s4_realB_s7000.json`: landed 198/200, CEP50 0.268, CEP90 0.522, release alt med 6.26, 12 s
- 16:38:50 `L0_s4_tau10_s7000.json`: landed 199/200, CEP50 0.516, CEP90 1.109, release alt med 6.23, 12 s
- 16:39:02 `HAND_s4_tau10_s7000.json`: landed 199/200, CEP50 0.444, CEP90 0.995, release alt med 6.23, 12 s
- 16:39:14 `L0_s4_tau3_s7000.json`: landed 198/200, CEP50 0.580, CEP90 1.319, release alt med 6.22, 12 s
- 16:39:26 `HAND_s4_tau3_s7000.json`: landed 198/200, CEP50 0.582, CEP90 1.207, release alt med 6.22, 12 s
- 16:39:38 `L0_s4_tau1_s7000.json`: landed 198/200, CEP50 0.651, CEP90 1.274, release alt med 6.28, 12 s
- 16:39:50 `HAND_s4_tau1_s7000.json`: landed 198/200, CEP50 0.721, CEP90 1.433, release alt med 6.26, 12 s
- 16:40:02 `L0_s4_tau0.3_s7000.json`: landed 198/200, CEP50 0.522, CEP90 1.039, release alt med 6.27, 12 s
- 16:40:14 `HAND_s4_tau0.3_s7000.json`: landed 198/200, CEP50 0.618, CEP90 1.119, release alt med 6.30, 12 s
- 16:40:26 `L0_s1_dr0.5_s8000.json`: landed 194/200, CEP50 0.237, CEP90 0.466, release alt med 6.37, 12 s
- 16:40:38 `HAND_s1_dr0.5_s8000.json`: landed 194/200, CEP50 0.159, CEP90 0.310, release alt med 6.34, 12 s
- 16:40:53 `L0_s1_dr1.5_s8000.json`: landed 193/200, CEP50 0.463, CEP90 1.645, release alt med 6.27, 15 s
- 16:41:06 `HAND_s1_dr1.5_s8000.json`: landed 193/200, CEP50 0.309, CEP90 0.890, release alt med 6.19, 13 s
- 16:41:24 `L0_s1_dr2.0_s8000.json`: landed 189/200, CEP50 0.693, CEP90 2.442, release alt med 6.16, 15 s
- 16:41:39 `HAND_s1_dr2.0_s8000.json`: landed 187/200, CEP50 0.388, CEP90 1.177, release alt med 6.09, 15 s
- 16:41:57 `L0_s1_dr2.5_s8000.json`: landed 155/200, CEP50 0.740, CEP90 2.853, release alt med 6.16, 18 s
- 16:42:15 `HAND_s1_dr2.5_s8000.json`: landed 154/200, CEP50 0.434, CEP90 1.816, release alt med 6.11, 18 s
- 16:42:27 `L0_s1_steady_s8000.json`: landed 186/200, CEP50 0.316, CEP90 0.791, release alt med 6.35, 12 s
- 16:42:39 `HAND_s1_steady_s8000.json`: landed 185/200, CEP50 0.195, CEP90 0.413, release alt med 6.37, 12 s
- 16:42:54 `L0_s1_realA_s8000.json`: landed 187/200, CEP50 0.342, CEP90 0.876, release alt med 6.35, 12 s
- 16:43:06 `HAND_s1_realA_s8000.json`: landed 186/200, CEP50 0.225, CEP90 0.419, release alt med 6.35, 12 s
- 16:43:18 `L0_s1_realB_s8000.json`: landed 188/200, CEP50 0.378, CEP90 0.946, release alt med 6.36, 12 s
- 16:43:30 `HAND_s1_realB_s8000.json`: landed 189/200, CEP50 0.264, CEP90 0.560, release alt med 6.31, 12 s
- 16:43:42 `L0_s1_tau10_s8000.json`: landed 194/200, CEP50 0.491, CEP90 0.949, release alt med 6.31, 12 s
- 16:43:54 `HAND_s1_tau10_s8000.json`: landed 194/200, CEP50 0.443, CEP90 0.877, release alt med 6.28, 12 s
- 16:44:06 `L0_s1_tau3_s8000.json`: landed 193/200, CEP50 0.573, CEP90 1.281, release alt med 6.34, 12 s
- 16:44:18 `HAND_s1_tau3_s8000.json`: landed 193/200, CEP50 0.533, CEP90 1.193, release alt med 6.34, 12 s
- 16:44:30 `L0_s1_tau1_s8000.json`: landed 192/200, CEP50 0.672, CEP90 1.272, release alt med 6.35, 12 s
- 16:44:42 `HAND_s1_tau1_s8000.json`: landed 191/200, CEP50 0.600, CEP90 1.256, release alt med 6.33, 12 s
- 16:44:54 `L0_s1_tau0.3_s8000.json`: landed 192/200, CEP50 0.504, CEP90 0.975, release alt med 6.36, 12 s
- 16:45:06 `HAND_s1_tau0.3_s8000.json`: landed 191/200, CEP50 0.522, CEP90 1.011, release alt med 6.35, 12 s
- 16:45:19 `L0_s2_dr0.5_s8000.json`: landed 198/200, CEP50 0.237, CEP90 0.518, release alt med 5.73, 12 s
- 16:45:31 `HAND_s2_dr0.5_s8000.json`: landed 198/200, CEP50 0.158, CEP90 0.322, release alt med 5.72, 12 s
- 16:45:43 `L0_s2_dr1.5_s8000.json`: landed 196/200, CEP50 0.469, CEP90 1.779, release alt med 5.70, 12 s
- 16:45:55 `HAND_s2_dr1.5_s8000.json`: landed 196/200, CEP50 0.256, CEP90 0.871, release alt med 5.72, 12 s
- 16:46:13 `L0_s2_dr2.0_s8000.json`: landed 182/200, CEP50 0.582, CEP90 2.440, release alt med 5.76, 18 s
- 16:46:31 `HAND_s2_dr2.0_s8000.json`: landed 182/200, CEP50 0.376, CEP90 1.225, release alt med 5.72, 18 s
- 16:46:49 `L0_s2_dr2.5_s8000.json`: landed 156/200, CEP50 0.703, CEP90 2.784, release alt med 5.82, 18 s
- 16:47:07 `HAND_s2_dr2.5_s8000.json`: landed 158/200, CEP50 0.474, CEP90 1.726, release alt med 5.81, 18 s
- 16:47:19 `L0_s2_steady_s8000.json`: landed 193/200, CEP50 0.335, CEP90 0.846, release alt med 5.71, 12 s
- 16:47:31 `HAND_s2_steady_s8000.json`: landed 192/200, CEP50 0.195, CEP90 0.426, release alt med 5.71, 12 s
- 16:47:43 `L0_s2_realA_s8000.json`: landed 194/200, CEP50 0.334, CEP90 0.861, release alt med 5.75, 12 s
- 16:47:55 `HAND_s2_realA_s8000.json`: landed 194/200, CEP50 0.222, CEP90 0.423, release alt med 5.72, 12 s
- 16:48:07 `L0_s2_realB_s8000.json`: landed 195/200, CEP50 0.395, CEP90 0.890, release alt med 5.73, 12 s
- 16:48:19 `HAND_s2_realB_s8000.json`: landed 195/200, CEP50 0.261, CEP90 0.523, release alt med 5.74, 12 s
- 16:48:31 `L0_s2_tau10_s8000.json`: landed 197/200, CEP50 0.482, CEP90 1.060, release alt med 5.71, 12 s
- 16:48:43 `HAND_s2_tau10_s8000.json`: landed 196/200, CEP50 0.434, CEP90 0.806, release alt med 5.75, 12 s
- 16:48:55 `L0_s2_tau3_s8000.json`: landed 197/200, CEP50 0.527, CEP90 1.183, release alt med 5.76, 12 s
- 16:49:07 `HAND_s2_tau3_s8000.json`: landed 197/200, CEP50 0.567, CEP90 1.180, release alt med 5.78, 12 s
- 16:49:19 `L0_s2_tau1_s8000.json`: landed 196/200, CEP50 0.601, CEP90 1.275, release alt med 5.73, 12 s
- 16:49:32 `HAND_s2_tau1_s8000.json`: landed 195/200, CEP50 0.649, CEP90 1.258, release alt med 5.74, 13 s
- 16:49:44 `L0_s2_tau0.3_s8000.json`: landed 197/200, CEP50 0.461, CEP90 0.936, release alt med 5.71, 12 s
- 16:49:56 `HAND_s2_tau0.3_s8000.json`: landed 197/200, CEP50 0.491, CEP90 1.024, release alt med 5.75, 12 s
- 16:50:08 `L0_s4_dr0.5_s8000.json`: landed 199/200, CEP50 0.242, CEP90 0.493, release alt med 6.23, 12 s
- 16:50:20 `HAND_s4_dr0.5_s8000.json`: landed 199/200, CEP50 0.166, CEP90 0.322, release alt med 6.23, 12 s
- 16:50:32 `L0_s4_dr1.5_s8000.json`: landed 199/200, CEP50 0.572, CEP90 1.671, release alt med 6.17, 12 s
- 16:50:44 `HAND_s4_dr1.5_s8000.json`: landed 199/200, CEP50 0.308, CEP90 0.913, release alt med 6.23, 12 s
- 16:51:02 `L0_s4_dr2.0_s8000.json`: landed 185/200, CEP50 0.704, CEP90 2.462, release alt med 6.24, 18 s
- 16:51:20 `HAND_s4_dr2.0_s8000.json`: landed 182/200, CEP50 0.397, CEP90 1.455, release alt med 6.23, 18 s
- 16:51:38 `L0_s4_dr2.5_s8000.json`: landed 154/200, CEP50 0.707, CEP90 2.702, release alt med 6.21, 18 s
- 16:51:56 `HAND_s4_dr2.5_s8000.json`: landed 157/200, CEP50 0.454, CEP90 1.537, release alt med 6.25, 18 s
- 16:52:08 `L0_s4_steady_s8000.json`: landed 194/200, CEP50 0.373, CEP90 0.854, release alt med 6.22, 12 s
- 16:52:20 `HAND_s4_steady_s8000.json`: landed 194/200, CEP50 0.191, CEP90 0.377, release alt med 6.17, 12 s
- 16:52:32 `L0_s4_realA_s8000.json`: landed 194/200, CEP50 0.409, CEP90 0.802, release alt med 6.18, 12 s
- 16:52:44 `HAND_s4_realA_s8000.json`: landed 194/200, CEP50 0.208, CEP90 0.456, release alt med 6.22, 12 s
- 16:52:56 `L0_s4_realB_s8000.json`: landed 193/200, CEP50 0.441, CEP90 0.912, release alt med 6.24, 12 s
- 16:53:08 `HAND_s4_realB_s8000.json`: landed 193/200, CEP50 0.285, CEP90 0.516, release alt med 6.26, 12 s
- 16:53:20 `L0_s4_tau10_s8000.json`: landed 197/200, CEP50 0.477, CEP90 1.060, release alt med 6.22, 12 s
- 16:53:32 `HAND_s4_tau10_s8000.json`: landed 197/200, CEP50 0.436, CEP90 0.895, release alt med 6.24, 12 s
- 16:53:45 `L0_s4_tau3_s8000.json`: landed 198/200, CEP50 0.569, CEP90 1.224, release alt med 6.22, 13 s
- 16:53:57 `HAND_s4_tau3_s8000.json`: landed 197/200, CEP50 0.575, CEP90 1.140, release alt med 6.24, 12 s
- 16:54:09 `L0_s4_tau1_s8000.json`: landed 196/200, CEP50 0.584, CEP90 1.231, release alt med 6.21, 12 s
- 16:54:21 `HAND_s4_tau1_s8000.json`: landed 198/200, CEP50 0.666, CEP90 1.333, release alt med 6.25, 12 s
- 16:54:33 `L0_s4_tau0.3_s8000.json`: landed 196/200, CEP50 0.507, CEP90 0.945, release alt med 6.22, 12 s
- 16:54:45 `HAND_s4_tau0.3_s8000.json`: landed 196/200, CEP50 0.562, CEP90 1.045, release alt med 6.21, 12 s
- 16:55:03 `T0_dr0_s6000.json`: landed 193/200, CEP50 0.474, CEP90 0.704, release alt med 5.31, 15 s
- 16:55:21 `T2v1.0_dr0_s6000.json`: landed 192/200, CEP50 0.221, CEP90 0.445, release alt med 5.31, 18 s
- 16:55:39 `T0_dr0.5_s6000.json`: landed 185/200, CEP50 0.409, CEP90 0.641, release alt med 5.31, 18 s
- 16:55:57 `T2v1.0_dr0.5_s6000.json`: landed 184/200, CEP50 0.244, CEP90 0.456, release alt med 5.32, 18 s
- 16:56:15 `T0_dr1.5_s6000.json`: landed 183/200, CEP50 0.586, CEP90 1.845, release alt med 5.32, 18 s
- 16:56:33 `T2v1.0_dr1.5_s6000.json`: landed 182/200, CEP50 0.650, CEP90 1.700, release alt med 5.32, 18 s
- 16:56:51 `T0_dr2.0_s6000.json`: landed 170/200, CEP50 0.732, CEP90 2.523, release alt med 5.32, 15 s
- 16:57:09 `T2v1.0_dr2.0_s6000.json`: landed 171/200, CEP50 0.917, CEP90 2.362, release alt med 5.31, 18 s
- 16:57:27 `T0_dr2.5_s6000.json`: landed 146/200, CEP50 0.920, CEP90 2.730, release alt med 5.33, 15 s
- 16:57:45 `T2v1.0_dr2.5_s6000.json`: landed 154/200, CEP50 1.169, CEP90 2.595, release alt med 5.32, 18 s
- 16:58:00 `T0_dr0_s7000.json`: landed 182/200, CEP50 0.431, CEP90 0.665, release alt med 5.31, 15 s
- 16:58:18 `T2v1.0_dr0_s7000.json`: landed 180/200, CEP50 0.212, CEP90 0.460, release alt med 5.31, 15 s
- 16:58:34 `T0_dr0.5_s7000.json`: landed 184/200, CEP50 0.398, CEP90 0.649, release alt med 5.31, 15 s
- 16:58:52 `T2v1.0_dr0.5_s7000.json`: landed 185/200, CEP50 0.241, CEP90 0.443, release alt med 5.31, 15 s
- 16:59:10 `T0_dr1.5_s7000.json`: landed 180/200, CEP50 0.718, CEP90 1.984, release alt med 5.31, 15 s
- 16:59:28 `T2v1.0_dr1.5_s7000.json`: landed 179/200, CEP50 0.706, CEP90 1.844, release alt med 5.30, 18 s
- 16:59:46 `T0_dr2.0_s7000.json`: landed 160/200, CEP50 0.884, CEP90 2.838, release alt med 5.31, 15 s
- 17:00:04 `T2v1.0_dr2.0_s7000.json`: landed 167/200, CEP50 0.924, CEP90 2.873, release alt med 5.30, 18 s
- 17:00:22 `T0_dr2.5_s7000.json`: landed 130/200, CEP50 0.932, CEP90 2.800, release alt med 5.31, 15 s
- 17:00:40 `T2v1.0_dr2.5_s7000.json`: landed 142/200, CEP50 1.025, CEP90 3.138, release alt med 5.31, 18 s
- 17:00:55 `T0_dr0_s8000.json`: landed 190/200, CEP50 0.426, CEP90 0.680, release alt med 5.32, 15 s
- 17:01:13 `T2v1.0_dr0_s8000.json`: landed 189/200, CEP50 0.188, CEP90 0.392, release alt med 5.32, 15 s
- 17:01:31 `T0_dr0.5_s8000.json`: landed 185/200, CEP50 0.440, CEP90 0.705, release alt med 5.32, 15 s
- 17:01:49 `T2v1.0_dr0.5_s8000.json`: landed 183/200, CEP50 0.229, CEP90 0.433, release alt med 5.32, 15 s
- 17:02:07 `T0_dr1.5_s8000.json`: landed 179/200, CEP50 0.578, CEP90 1.808, release alt med 5.33, 15 s
- 17:02:25 `T2v1.0_dr1.5_s8000.json`: landed 178/200, CEP50 0.522, CEP90 1.642, release alt med 5.33, 18 s
- 17:02:43 `T0_dr2.0_s8000.json`: landed 171/200, CEP50 0.666, CEP90 2.177, release alt med 5.32, 15 s
- 17:03:01 `T2v1.0_dr2.0_s8000.json`: landed 174/200, CEP50 0.810, CEP90 2.355, release alt med 5.32, 18 s
- 17:03:19 `T0_dr2.5_s8000.json`: landed 147/200, CEP50 0.813, CEP90 2.727, release alt med 5.32, 15 s
- 17:03:37 `T2v1.0_dr2.5_s8000.json`: landed 154/200, CEP50 0.955, CEP90 2.856, release alt med 5.32, 18 s
