---
date: 2026-12-07
tags: [experiment, evaluation, seeds, external-baselines, wind-estimation, nmpc, rule-baselines, rmr, l0, bootstrap, local, r2, m1]
status: completed
type: experiment
wandb_run: "none (local eval)"
---

# exp_069 — M1: 외부 비교 방법의 새 평가 seed {6000, 7000, 8000} 재평가

관련: [[research/paper_revision/30_review_r1]] (8절 재심 조건 1, M1) · [[research/paper_revision/14_advisor_review_draft_r2]] (4절 M1 판정 틀) · [[research/paper_revision/27_r1_results_and_next_experiments]] (3절 E1·E2·E4·E9) · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] · [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] · [[experiments/exp_068_r2exp_fig6_fitseed_altitude]] · [[experiments/training_history]] · [[00_index]]

## 목적

리뷰어 재심 조건 1([[research/paper_revision/30_review_r1]] 8절, M1)을 채운다. 다른 세션이 구 평가 seed {3000, 4000, 5000}에서만 돌린 외부 비교 방법을 **확인용 평가 seed {6000, 7000, 8000} × 200 에피소드**로 다시 평가한다(사용자 승인 Q-B1). 코드는 고치지 않고 실행만 했다. 27번 3절의 E1(같은 정책 위 추정 바람 보정, 정책별 이득), E2(규칙 팔·NMPC), E4(낙하 고도 맞춤), E9(조건 스윕)이 대상이다.

## 조건

- 실행 사본 `~/yoonho_ws/isaac_verify_restore/tmp/rebuild_airdrop`(저장소 `isaac_lab/`과 같음, `play.py`에 `--const_residual`만 없음), 로컬 RTX 5070 Ti, 목표 지점 거리 18–22 m, `--paired_eval`, 평가 seed당 200 에피소드. 정책 체크포인트는 exp_065·068과 같은 새 이름 링크(`l0_s2r7/*_s1`, `*_s2`의 `model_1000.pt`, `l0_s2r7b/*_s4`의 `model_final.pt`).
- **같은 정책 위 보정**: `WIND` = `play.py --wind_residual out/windreg/fit/<s>/wind_gi.pt --wind_gain g`(다른 세션의 바람 회귀 추정기, 참 바람 레이블로 학습), `TRUEW` = `--wind_residual_true --wind_gain g`(참 바람, 배치 불가 참조). 이득은 사전 규칙대로 **정책마다 검증 seed 1000에서 고른 값**(`r1_ext/windreg/val_tables.md`의 CEP50 최소): `WIND` s1/s2/s4 = 0.5/0.75/0.5, `TRUEW` = 0.5/0.5/0.75. 공통 이득 0.5도 함께 평가(연속성).
- **규칙 팔**: `baseline_drop.py --release_alt 5.3 --dr_scale 1.0 --marker_dist 18 22`에 `--arm windccip --pass_speed V`(바람 인지 규칙 통과), `--arm bottledrop --pass_speed V`(PX4 낙하 기능 재현), `--arm hoverwind`(바람 보정 정지 낙하, 기존 판정), `--arm nmpc --pass_speed V`(축소 모델 MPC + 외란 관측기, 파라미터는 검증 seed 1000에서 동결된 기본값), 참 바람 참조판 `--wind_source true`. 추정기 계수는 출력 meta로 확인: `wind_drag_M` 0.00195, `wind_drag_c` 0.03084, 저역 통과 1.0 s(다른 세션의 동결값, 무풍 비행 식별).
- 바람 구조·돌풍 조건 플래그는 exp_068과 같다(`OU="wind_std=2.449 wind_max=8.165"`; steady `--model_err_set wind_gust_model=none`, realA `--wind_tau 10 --wind_gust 0.2 --model_err_set $OU`, realB `--wind_tau 3 --wind_gust 0.3 …`, tauX `--wind_tau X --model_err_set wind_speed_dist=gaussian $OU`). 규칙 팔과 학습 팔이 같은 변수에서 같은 플래그를 받는다.
- 재사용(회귀 확인 후): 기반 정책·잔차 $s=1$은 exp_065(`m4_fresh/eval`), 조건 스윕의 기반 정책·잔차와 T0/T2v1.0($s \ne 1$)·고도 6.1 m 우리 기준선은 exp_068(`r2exp/eval`), $s=1$ 우리 기준선(T0, 근접 저속 낙하, 등속 통과, 바람 보정 정지 낙하 수정 판정)은 exp_066(`r1_ext/r1exp/eval`).
- 스크립트: `out/m1fresh/m1_run.sh`(r2_run.sh 사본: GPU 여유 ≥ 4.5 GiB 대기, 한 번에 1개, 진행 한 줄 자동 기록, 종료 멈춤 감시 — JSON이 파싱된 뒤 90 s 넘게 살아 있으면 그 평가의 프로세스 트리만 kill -9). 실행 도중(e1 시작 직후) PM 지시로 모든 Isaac 실행을 `flock out/gpu.lock`으로 감쌌다(다른 에이전트의 Q-B2 실행과 상호 배제; 시간 제한은 잠금 획득 시점부터 계산).
- 집계: `m1_agg.py`(`r1_ext/agg_r1_ext.py`의 Arm·정렬·쌍 판정을 그대로 import). 시나리오 식별값(평가 seed, payload_bc_scale, release_delay)으로 정렬, 식별값 목록이 같으면 같은 재표집 색인(쌍), 다르면 독립(비쌍). 시나리오 군집 부트스트랩 10,000회, 백분위 95%, rng 20261207. 2단계 = 정책 seed 재표집 → 시나리오 재표집 10,000회. $s=0$은 식별값이 상수라 모든 팔 비쌍. **규칙 팔(baseline_drop.py) 대 학습 팔(play.py)은 공유 시나리오 0 / 600이므로 비쌍(독립 재표집)**. 규칙 팔끼리와 규칙 팔 대 T0·T2는 같은 스크립트·같은 시나리오 600 / 600이라 쌍.

## 회귀 확인

| 확인 | 결과 |
|---|---|
| `REGR_L0_s1_dr1.0_s6000` 대 exp_065 `m4_fresh/eval/L0_s1_dr1.0_s6000.json` | 에피소드 단위 동일(착지 오차·착지·시나리오 필드·배달 시간·낙하 고도) |
| `REGR_HAND_s1_dr1.0_s6000` 대 exp_065 `HAND_s1_dr1.0_s6000.json` | 동일 |
| `TRUEW` 정책별 이득 9개 대 exp_066 `r1exp/eval/TRUEW_*` | 9개 모두 동일(주입 경로 확인) |
| `HW_dr1.0` 3개 대 exp_066 `r1exp/eval/HW_dr1.0_*` | 3개 모두 동일(baseline_drop.py 경로 확인) |
| NMPC dry-run(20 에피소드) | 21 s. 200 에피소드 본 실행도 다른 팔과 비슷한 시간 |

따라서 exp_065·066·068의 새 seed 값을 그대로 재사용했다.

## 결과 E1 — 같은 정책 위 추정 바람 보정(쌍, 1800 에피소드)

| 팔 | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 대 기반 정책 % | 대 잔차 % |
|---|---|---|---|---|---|---|---|
| 기반 정책 | 97.9 | 6.17 | 0.347 | 0.866 | 68.2 | — | +62.9 [+55.1, +75.6] |
| **+ 잔차(제안)** | 97.9 | 6.18 | **0.213** | **0.475** | **89.4** | −38.6 [−43.0, −35.5] | — |
| + 추정 바람 표류 × 정책별 이득 | 97.9 | 6.17 | 0.275 | 0.603 | 81.5 | −20.7 [−26.2, −16.7] | +29.2 [+22.8, +36.0] |
| + 추정 바람 표류 × 0.5 | 98.0 | 6.17 | 0.270 | 0.620 | 80.8 | −22.0 [−26.7, −17.4] | +27.1 [+21.5, +35.2] |
| (참조) + 참 바람 표류 × 정책별 이득 | 97.9 | 6.18 | 0.261 | 0.574 | 83.9 | −24.6 [−29.7, −20.9] | +22.9 [+17.3, +29.4] |
| (참조) + 참 바람 표류 × 0.5 | 97.9 | 6.17 | 0.255 | 0.575 | 84.1 | −26.5 [−31.2, −23.1] | +19.8 [+13.9, +26.1] |

**판정(14번 4.2절 축 P, 사전 규칙 = 정책별 이득): P-갑.**

| 축 | 잔차 − 추정 바람 보정(정책별 이득) | (참고) 공통 이득 0.5 |
|---|---|---|
| 합산 쌍 | **−22.6% [−26.5, −18.6]**, −0.062 m [−0.075, −0.050] | −21.3% [−26.0, −17.7] |
| 2단계(정책 seed 재표집) | **−22.6% [−28.3, −17.0]** | −21.3% [−27.6, −16.1] |
| 정책 seed 1 / 2 / 4 | −24.9 [−30.1, −17.2] / −25.4 [−30.8, −18.3] / −20.1 [−25.2, −13.2] | −24.9 / −23.1 [−28.6, −14.8] / −20.1 |
| 다른 지표 | CEP90 −21.2% [−25.5, −16.6], ≤0.5 m +7.9 %p [+6.1, +9.8], 배달률 0.0 %p [−0.2, +0.2], 시간 +0.01 s [−0.00, +0.02] | — |

- 추정 바람 보정 − 기반 정책: −20.7% [−26.2, −16.7](2단계 [−29.5, −12.0]). 보정 자체는 유효하지만 잔차 이득의 약 절반이다.
- 참 바람 − 추정 바람(정책별 이득): −4.9% [−8.4, −1.1]. 추정 오차가 손해의 일부지만 작다. 잔차 − 참 바람 참조 −18.6% [−22.7, −14.7](2단계 [−23.8, −13.2]).
- **정책 seed 2의 사전 선택 이득 0.75는 새 seed에서 0.5보다 약간 나빴다**(0.267 대 0.259 m). 구 seed에서도 같다(0.273 대 0.264). 검증 seed 1000에서의 0.006 m 차이는 평가 seed로 옮겨지지 않았지만 판정은 두 규칙에서 같다.
- 구 seed(연속성, 이번에 `WIND_g0.75_s2`·`TRUEW_g0.75_s4`를 구 seed 6회로 채워 사전 규칙을 완결): 잔차 − 정책별 이득 −24.3% [−27.8, −20.1], 2단계 [−29.9, −18.7], 정책별 −28.4 / −22.7 / −23.1, 모두 P-갑. 공통 0.5는 27번의 −23.6%를 재현.

## 결과 E2 — 규칙 팔·NMPC, $s=1$, 낙하 고도 5.3 m (새 seed; 대 잔차는 비쌍)

| 팔 | 고도 m | 배달률 % | 시간 s | CEP50 m | CEP90 m | ≤0.5 m % | 낙하 속도 m/s | 대 잔차 CEP50 % (비쌍) | 대 잔차 시간 s | 구 seed CEP50 |
|---|---|---|---|---|---|---|---|---|---|---|
| 바람 인지 규칙 통과 1.0 m/s | 5.32 | 91.0 | 8.61 | 0.208 | 0.478 | 82.8 | 0.98 | −2.4 [−9.7, +9.4] | +2.43 [+2.28, +2.59] | 0.209 |
| 바람 인지 규칙 통과 1.5 | 5.32 | 91.5 | 7.25 | 0.242 | 0.566 | 78.2 | 1.55 | +14.0 [+2.2, +25.5] | +1.07 [+0.94, +1.20] | 0.249 |
| 바람 인지 규칙 통과 2.5 | 5.33 | 92.0 | 6.22 | 0.603 | 1.204 | 37.7 | 2.69 | +183.5 [+162.7, +210.0] | +0.04 [−0.08, +0.16] | 0.580 |
| PX4 낙하 기능 재현 1.0 | 5.31 | 91.0 | 8.56 | 0.204 | 0.505 | 81.5 | 0.98 | −4.3 [−11.0, +6.7] | +2.39 [+2.23, +2.54] | 0.207 |
| PX4 낙하 기능 재현 1.5 | 5.32 | 91.7 | 7.20 | 0.234 | 0.588 | 78.2 | 1.55 | +10.0 [+1.3, +22.2] | +1.02 [+0.89, +1.16] | 0.239 |
| PX4 낙하 기능 재현 2.5 | 5.34 | 92.0 | 6.19 | 0.610 | 1.206 | 36.3 | 2.70 | +186.8 [+164.7, +216.8] | +0.01 [−0.11, +0.12] | 0.594 |
| 바람 보정 정지 낙하(기존 판정) | 5.32 | 91.2 | 7.99 | 0.464 | 0.766 | 52.0 | 0.53 | +117.9 [+104.0, +132.8] | +1.81 [+1.69, +1.93] | 0.479 |
| 바람 보정 정지 낙하(수정 판정 0.5 m·0.1 m/s, exp_066) | 5.31 | 89.7 | 10.36 | 0.291 | 0.474 | 84.0 | 0.09 | +36.8 [+28.4, +47.4] | +4.18 [+4.01, +4.36] | — |
| NMPC 통과 1.0 | 5.30 | 89.8 | 8.60 | 0.383 | 0.899 | 54.8 | 1.00 | +79.8 [+61.6, +98.6] | +2.42 [+2.30, +2.54] | 0.383 |
| NMPC 통과 2.5 | 5.30 | 90.8 | 6.27 | 0.574 | 1.037 | 35.5 | 2.66 | +169.9 [+153.8, +189.6] | +0.09 [−0.02, +0.20] | 0.589 |
| (참조) 바람 인지 1.0 / 2.5, 참 바람 | 5.32 / 5.33 | 91.2 / 92.0 | 8.60 / 6.23 | 0.210 / 0.599 | 0.484 / 1.177 | 83.3 / 34.8 | 0.98 / 2.69 | −1.3 / +181.6 | +2.42 / +0.05 | 0.206 / 0.574 |
| (참조) 바람 보정 정지 낙하, 참 바람 | 5.31 | 91.0 | 7.96 | 0.457 | 0.756 | 52.3 | 0.52 | +114.6 | +1.79 | 0.471 |
| 잔차(학습 팔, 참고) | 6.05 | 97.9 | 6.18 | 0.213 | 0.475 | 89.4 | 2.53 | — | — | 0.211 |

- **축 U(14번 4.2절): U-1.** 잔차보다 느리지 않으면서 중앙값이 유의하게 작은 팔이 없다(U-4 아님). 가장 정확한 팔(PX4 재현 1.0, 바람 인지 1.0)은 중앙값 차이 구간이 0을 포함하고 배달이 2.4 s 길다. 비슷한 시간(6.2 s)의 2.5 m/s 판은 중앙값이 2.8–2.9배.
- 지표 하나하나(30번 M1 요구 7): 바람 인지 1.0·PX4 재현 1.0·바람 보정 정지 낙하 수정 판정은 **CEP90이 잔차와 구별되지 않는다**(+0.7 [−8.3, +11.2], +6.3 [−7.7, +14.9], −0.2 [−7.5, +6.0] %). 배달률은 모든 규칙 팔이 6–8 %p 낮다(규칙 팔 공통 미배달 47 / 600 시나리오, 기준선 공통 실패). ≤0.5 m 비율(분모 전 에피소드)도 3–8 %p 낮다.
- 규칙 팔끼리(쌍): 바람 추정은 등속 통과 CEP50을 1.0 / 1.5 / 2.5 m/s에서 −46.9 / −38.4 / −20.7% 줄인다. 참 바람은 추정 바람과 구별되지 않는다(1.0 m/s +1.1% [−7.6, +7.0], 2.5 m/s −0.7%, 정지 낙하 −1.5%). PX4 재현 = 바람 인지 규칙(−1.9% [−8.9, +4.0]). NMPC 1.0 m/s는 등속 통과와 구별 안 됨(−2.2% [−10.8, +5.3]), 2.5 m/s는 −24.5%. 기존 판정 바람 보정 정지 낙하는 정지 낙하와 구별 안 됨(−6.3% [−12.1, +1.6]), 수정 판정은 기존보다 −37.2%.
- 온보드 바람 추정 오차(낙하 순간, 3 seed): RMSE 0.24–0.26 m/s, 중앙값 0.12–0.15 m/s, 90 백분위 0.39–0.44 m/s(구 seed 0.25–0.27 / 0.13–0.16).

## 결과 E4 — 낙하 고도 6.1 m (학습 팔 6.04 m와 맞춤; 대 5.3 m는 쌍, 대 잔차는 비쌍)

| 팔 @6.1 m | 배달률 % | 시간 s | CEP50 m | CEP90 m | 대 5.3 m % | 대 잔차 CEP50 % | 대 잔차 시간 s |
|---|---|---|---|---|---|---|---|
| 바람 인지 규칙 통과 1.0 | 91.8 | 8.55 | 0.243 | 0.574 | +17.2 [+4.7, +23.3] | **+14.4 [+0.8, +23.9]** | +2.37 |
| 바람 인지 규칙 통과 1.5 / 2.5 | 91.8 / 91.8 | 7.24 / 6.24 | 0.267 / 0.682 | 0.722 / 1.270 | +10.2 / +13.0 | +25.6 / +220.4 | +1.06 / +0.06 |
| PX4 낙하 기능 재현 1.0 | 91.8 | 8.48 | 0.238 | 0.592 | +17.0 [+8.2, +25.4] | **+12.0 [+3.1, +22.8]** | +2.30 |
| PX4 낙하 기능 재현 1.5 / 2.5 | 91.7 / 91.8 | 7.18 / 6.22 | 0.263 / 0.690 | 0.777 / 1.271 | +12.2 / +13.1 | +23.5 / +224.2 | +1.00 / +0.04 |
| 바람 보정 정지 낙하(기존 / 수정 판정) | 91.7 / 90.2 | 8.09 / 10.47 | 0.489 / 0.307 | 0.818 / 0.476 | +5.4 / +5.3 [−0.7, +9.8] | +129.8 / +44.1 | +1.91 / +4.29 |
| NMPC 통과 1.0 / 2.5 | 89.8 / 90.8 | 8.63 / 6.30 | 0.457 / 0.664 | 1.055 / 1.201 | +19.4 / +15.6 | +114.7 / +212.0 | +2.45 / +0.12 |
| (exp_068) 정지 낙하, 근접 저속 낙하, 등속 1.0 / 1.5 / 2.5 | — | — | 0.525, 0.432, 0.449 / 0.450 / 0.887 | — | +6.1, +19.6, +14.8 / +14.2 / +16.6 | 모두 유의하게 큼 | — |

- 고도를 맞추면 모든 규칙 팔의 중앙값이 5–20% 커진다(쌍, 대부분 유의). 5.3 m 낙하는 규칙 팔에 유리한 조건이었다.
- **축 U(6.1 m 팔만): U-2** — 모든 규칙 팔의 중앙값이 잔차보다 유의하게 크다. 바람 인지 1.0은 +14.4% [+0.8, +23.9]로 하한이 0에 가깝다. 수정 판정 바람 보정 정지 낙하의 CEP90은 고도를 맞춰도 잔차와 같다(0.476 대 0.475).

## 결과 E9 — 조건 스윕(새 seed, 모든 조건, 정책별 이득)

잔차 − 추정 바람 보정(정책별 이득) CEP50 상대 변화 %(쌍; $s=0$은 비쌍):

| 조건 | $s$=0 | 0.5 | 1 | 1.5 | 2.0 | 2.5 | 평균풍만 | 약한 돌풍 | 강한 돌풍 | 돌풍만 τ10 | τ3 | τ1 | τ0.3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 잔차 − 추정 바람 보정 | −19.3* | −22.8* | −22.6* | −22.3* | −17.3* | −16.6* | −27.4* | −23.6* | −16.3* | −12.9* | −11.0* | −6.2* | −3.7 [−7.9, +0.6] |
| 추정 바람 보정 − 기반 정책 | +4.9 | −5.9* | −20.7* | −24.9* | −33.3* | −31.9* | −24.2* | −23.4* | −20.2* | +2.7 | **+12.7*** | **+15.1*** | **+11.5*** |

규칙 팔(대 잔차, 비쌍) CEP50 상대 변화 %; 괄호는 해당 팔의 구 seed CEP50과 새 seed CEP50:

| 조건 | 바람 인지 1.0 | PX4 재현 1.0 | 바람 인지 2.5 | 바람 보정 정지 낙하 | 등속 1.0 |
|---|---|---|---|---|---|
| $s$=0 | +28.8* | +27.8* | +247.4* | +183.8* | +33.4* |
| 0.5 | +19.2* | +16.2* | +256.4* | +165.9* | +44.3* |
| 1.5 | −1.4 | −1.7 | +128.7* | +77.7* | +110.2* |
| 2.0 | −0.4 | +1.1 | +91.6* | +40.3* | +139.8* |
| 2.5 | −4.4 | −1.9 | +69.5* | +28.6* | +134.8* |
| 평균풍만 | −3.5 | −3.4 | +213.7* | +133.3* | +98.1* |
| 약한 돌풍 | −3.9 | −8.6 | +189.4* | +110.5* | +88.9* |
| 강한 돌풍 | **−9.1*** | **−16.9*** | +132.1* | +78.7* | +53.1* |
| 돌풍만 τ10 | **−18.5*** | — | — | — | +6.9 |
| τ3 | **−18.1*** | — | — | — | **−14.9*** |
| τ1 | **−14.6*** | — | — | — | **−29.1*** |
| τ0.3 | **−17.3*** | — | — | — | **−23.3*** |

(`*` = 구간이 0을 포함하지 않음. 규칙 팔 1.0 m/s 판은 모든 조건에서 잔차보다 배달이 약 2.2–2.5 s 길고 배달률이 5–12 %p 낮다. 전체 표·구간은 `agg_m1.md` E9 절.)

- 잔차는 돌풍만 τ0.3 s를 뺀 11조건에서 추정 바람 보정보다 유의하게 작다. 빠른 돌풍(τ ≤ 3 s)에서는 추정 바람 보정이 기반 정책보다 **나쁘다**(+11–15%): 순간 추정 바람으로 표류를 옮기면 낙하 뒤 바뀐 바람과 어긋난다.
- **보조 축 G: G-1.** 같은 플래그·같은 seed·같은 기계로 확인했다(27번 1.3 (다) 3번의 플래그 대조 조건 충족). 평균이 0인 돌풍만 조건 네 개 모두에서 바람 인지 1.0 m/s가 잔차보다 15–19% 작고, **바람을 추정하지 않는 등속 통과 1.0도 τ ≤ 3 s에서 잔차보다 작다**. 바람 인지 − 등속 통과(쌍)는 τ10 −23.7%*, τ3 −3.7, τ1 +20.4%*, τ0.3 +7.8이라, 빠른 돌풍에서의 이득은 바람 추정이 아니라 느린 통과·낮은 낙하 고도(짧은 체공) 쪽에서 온다는 해석과 맞는다(고도를 맞춘 돌풍 행은 평가하지 않음).
- 강한 돌풍(realB)에서도 바람 인지 1.0과 PX4 재현 1.0이 잔차보다 유의하게 작다(−9.1%, −16.9%). 구 seed에서 같은 팔은 0.240 / 0.231 m(이번 0.241 / 0.220), 잔차 서버 0.262(이번 0.265)라 구 seed에서도 같은 방향이었다.
- 구 seed 값과 새 seed 값은 규칙 팔 대부분이 ±0.03 m 안이다. 예외: 돌풍만 τ1의 바람 인지 1.0(구 0.471, seed 2개 / 새 0.556), 외란 세기 2.5의 기반 정책(서버 0.675 / 새 0.777, exp_068에 기록).

## 해석

1. **M1 쌍 축은 사전 규칙대로 확정되었다(P-갑).** 같은 정책 위에서 추정 바람에 정책별 이득을 곱한 보정보다 잔차가 22.6% [−26.5, −18.6](2단계 [−28.3, −17.0]) 작고, 세 정책 모두 유의하다. 12개 조건 중 11개에서도 같다. 참 바람 참조와의 차이(−18.6%)와 합치면 "추정 바람이든 참 바람이든 이득을 맞춘 표류 보정은 잔차보다 크다"(14번 4.4절 W7)를 새 seed로 쓸 수 있다.
2. **비쌍 축은 고도 5.3 m에서 U-1, 고도 6.1 m에서 U-2.** 5.3 m에서 바람 인지 1.0 m/s는 중앙값·90 백분위가 잔차와 구별되지 않고 2.4 s 느리며 배달률이 6.9 %p 낮다. 학습 팔과 같은 고도로 낙하하면 잔차보다 14% 크다. 14번 4.3절 7항("E4가 U-1/U-2를 뒤집지 않아야 한다")은 충족되며, 오히려 U-2 쪽으로 강해진다. 다만 6.1 m 하한 구간(+0.8%)이 0에 가까워 "고도를 맞추면 잔차가 작다"는 경계에 가까운 결과로 써야 한다.
3. **돌풍만 조건은 G-1.** 평균이 0인 돌풍에서는 느리게 통과하는 규칙 팔이 잔차보다 작다. 14번 4.5 (다)의 G-1 문장(V-D, 한계 (b), VI-B)을 쓸 조건이 되었다. 바람 추정 없는 등속 통과도 같은 경향이라, 문장은 "바람을 추정하는 규칙"보다 "느리게 통과하는 규칙"에 무게를 두는 것이 정확하다.
4. 이 노트의 규칙 팔 대 학습 팔 비교는 모두 비쌍이다. 같은 시기 [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]](Q-B2, `--scenario_sync`, 별도 사본)가 쌍 시나리오로 비교한 값(바람 인지 1.0 − 잔차 −3.8% [−11.9, +5.2])은 이 노트의 비쌍 값(−2.4% [−9.7, +9.4])과 같은 결론이다. 이 노트에서 그 값을 다시 계산하지는 않았다.

## 원고 반영 제안 (paper/sections는 수정하지 않음)

- 초록·기여 2·V-B 쌍 묶음·VI-A·결론 Q2: 14번 4.5 (가)의 **P-갑** 열 문장. 수치 X = 22.6% [18.6, 26.5], 정책 seed별 24.9 / 25.4 / 20.1%. W5(추정기가 참 바람 레이블로 학습, 이득은 seed 1000에서 정책마다 선택)를 같은 문장에.
- V-B `05_experiments.tex:138` 대체: 14번 4.5 (나) **U-1** 문장(5.3 m 표의 값: 비쌍 −2.4% [−9.7, +9.4], 시간 +2.43 s [2.28, 2.59], 2.5 m/s에서 2.8배) + 4.3절 7항에 따라 "학습 팔과 같은 고도(6.1 m)로 낙하하면 바람 인지 1.0 m/s도 잔차보다 14.4% [0.8, 23.9] 컸다". 단서 "0.7 m 낮게 낙하해 규칙 쪽에 유리"는 고도 맞춤 행으로 대체 가능.
- 서론 `:9`: 규칙 팔(등속·바람 인지·PX4 재현)과 NMPC 모두 통과 속도를 높이면 나빠짐(새 seed) — 조향 법칙 한정과 함께.
- 표 IV·V·IX, 그림 5: 새 seed 외부 행. 표 IX 공통 미배달은 규칙 팔 18개 기준 47 / 600.
- 부록 A2·A3: E9 표(구 seed 열 대신 새 seed). 돌풍만 조건 외부 행은 G-1이므로 싣는다.

## 자료

- 원자료·스크립트: `paper/data/m1fresh/`(평가 JSON 478개와 규칙 팔 바람 추정 기록 `.windest.json`, `m1_run.sh`, `m1_agg.py`, 집계 `agg_m1.md`, `m1_stats.json`). 원본 위치 `~/yoonho_ws/isaac_verify_restore/out/m1fresh/`. 복사본에서 `m1_agg.py`를 다시 돌려 `agg_m1.md`가 같게 재현됨을 확인.
- 실행: 평가 478회(회귀 2, dry-run 2, E1 24, 구 seed 보완 6, E2 36, E4 30, 조건 스윕 378), 23:35–02:27(약 2시간 52분), 평가 1회 Isaac 시간 평균 13.9 s(잠금 대기·종료 포함 벽시계 약 22 s). 실패 0회, **종료 멈춤 kill 0회**, 시간 초과 0회.

## 진행 기록 (평가 하나마다 자동 추가)

- 23:35:58 `REGR_L0_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.364, CEP90 0.766, release alt med 6.34, 15 s
- 23:36:10 `REGR_HAND_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.217, CEP90 0.502, release alt med 6.33, 12 s
- 23:36:31 `DRY_NMPCv1.0_dr1.0_s6000.json`: landed 16/20, CEP50 0.415, CEP90 0.757, release alt med 5.30, 21 s
- 23:36:43 `DRY_WIND_s1_dr1.0_s6000.json`: landed 20/20, CEP50 0.279, CEP90 0.486, release alt med 6.54, 12 s
- 23:38:10 `WIND_g0.5_s1_dr1.0_s6000.json`: landed 192/200, CEP50 0.290, CEP90 0.695, release alt med 6.35, 12 s
- 23:38:22 `TRUEW_g0.5_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.266, CEP90 0.639, release alt med 6.31, 9 s
- 23:38:37 `WIND_g0.75_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.263, CEP90 0.516, release alt med 5.70, 12 s
- 23:38:52 `WIND_g0.5_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.248, CEP90 0.592, release alt med 5.73, 12 s
- 23:39:04 `TRUEW_g0.5_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.231, CEP90 0.567, release alt med 5.70, 9 s
- 23:39:16 `WIND_g0.5_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.265, CEP90 0.608, release alt med 6.20, 9 s
- 23:39:28 `TRUEW_g0.75_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.258, CEP90 0.556, release alt med 6.18, 9 s
- 23:39:40 `TRUEW_g0.5_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.246, CEP90 0.590, release alt med 6.23, 9 s
- 23:39:53 `WIND_g0.5_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.289, CEP90 0.632, release alt med 6.29, 10 s
- 23:40:08 `TRUEW_g0.5_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.274, CEP90 0.555, release alt med 6.29, 9 s
- 23:40:20 `WIND_g0.75_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.262, CEP90 0.567, release alt med 5.67, 9 s
- 23:40:32 `WIND_g0.5_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.238, CEP90 0.514, release alt med 5.68, 9 s
- 23:40:44 `TRUEW_g0.5_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.229, CEP90 0.490, release alt med 5.67, 9 s
- 23:40:56 `WIND_g0.5_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.270, CEP90 0.574, release alt med 6.17, 9 s
- 23:41:08 `TRUEW_g0.75_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.276, CEP90 0.560, release alt med 6.18, 9 s
- 23:41:20 `TRUEW_g0.5_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.244, CEP90 0.482, release alt med 6.19, 9 s
- 23:41:35 `WIND_g0.5_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.281, CEP90 0.650, release alt med 6.31, 9 s
- 23:41:47 `TRUEW_g0.5_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.270, CEP90 0.611, release alt med 6.33, 9 s
- 23:41:59 `WIND_g0.75_s2_dr1.0_s8000.json`: landed 198/200, CEP50 0.284, CEP90 0.566, release alt med 5.74, 9 s
- 23:42:11 `WIND_g0.5_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.287, CEP90 0.623, release alt med 5.72, 9 s
- 23:42:23 `TRUEW_g0.5_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.258, CEP90 0.601, release alt med 5.72, 9 s
- 23:42:35 `WIND_g0.5_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.280, CEP90 0.611, release alt med 6.19, 9 s
- 23:42:47 `TRUEW_g0.75_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.268, CEP90 0.569, release alt med 6.23, 9 s
- 23:42:59 `TRUEW_g0.5_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.259, CEP90 0.586, release alt med 6.20, 9 s
- 23:43:21 `WCv1.0_dr1.0_s6000.json`: landed 183/200, CEP50 0.219, CEP90 0.480, release alt med 5.31, 19 s
- 23:43:42 `WCv1.5_dr1.0_s6000.json`: landed 184/200, CEP50 0.227, CEP90 0.601, release alt med 5.32, 18 s
- 23:44:03 `WCv2.5_dr1.0_s6000.json`: landed 185/200, CEP50 0.684, CEP90 1.216, release alt med 5.34, 15 s
- 23:44:24 `BDv1.0_dr1.0_s6000.json`: landed 183/200, CEP50 0.206, CEP90 0.487, release alt med 5.32, 18 s
- 23:44:45 `BDv1.5_dr1.0_s6000.json`: landed 184/200, CEP50 0.233, CEP90 0.621, release alt med 5.32, 18 s
- 23:45:06 `BDv2.5_dr1.0_s6000.json`: landed 185/200, CEP50 0.702, CEP90 1.206, release alt med 5.34, 18 s
- 23:45:27 `HW_dr1.0_s6000.json`: landed 183/200, CEP50 0.464, CEP90 0.756, release alt med 5.31, 18 s
- 23:45:57 `NMPCv1.0_dr1.0_s6000.json`: landed 182/200, CEP50 0.379, CEP90 0.792, release alt med 5.30, 27 s
- 23:46:24 `NMPCv2.5_dr1.0_s6000.json`: landed 182/200, CEP50 0.587, CEP90 1.032, release alt med 5.30, 24 s
- 23:46:45 `WCTRUEv1.0_dr1.0_s6000.json`: landed 183/200, CEP50 0.199, CEP90 0.472, release alt med 5.32, 15 s
- 23:47:06 `WCTRUEv2.5_dr1.0_s6000.json`: landed 185/200, CEP50 0.684, CEP90 1.202, release alt med 5.34, 15 s
- 23:47:36 `HWTRUE_dr1.0_s6000.json`: landed 183/200, CEP50 0.461, CEP90 0.734, release alt med 5.32, 18 s
- 23:48:09 `WCv1.0_dr1.0_s7000.json`: landed 181/200, CEP50 0.203, CEP90 0.477, release alt med 5.31, 18 s
- 23:48:27 `WCv1.5_dr1.0_s7000.json`: landed 183/200, CEP50 0.241, CEP90 0.601, release alt med 5.31, 15 s
- 23:48:48 `WCv2.5_dr1.0_s7000.json`: landed 185/200, CEP50 0.591, CEP90 1.272, release alt med 5.33, 18 s
- 23:49:09 `BDv1.0_dr1.0_s7000.json`: landed 182/200, CEP50 0.204, CEP90 0.522, release alt med 5.31, 18 s
- 23:49:31 `BDv1.5_dr1.0_s7000.json`: landed 184/200, CEP50 0.230, CEP90 0.582, release alt med 5.32, 19 s
- 23:49:58 `BDv2.5_dr1.0_s7000.json`: landed 185/200, CEP50 0.603, CEP90 1.281, release alt med 5.33, 18 s
- 23:50:34 `HW_dr1.0_s7000.json`: landed 182/200, CEP50 0.461, CEP90 0.807, release alt med 5.31, 21 s
- 23:51:10 `NMPCv1.0_dr1.0_s7000.json`: landed 179/200, CEP50 0.439, CEP90 0.977, release alt med 5.30, 24 s
- 23:51:40 `NMPCv2.5_dr1.0_s7000.json`: landed 181/200, CEP50 0.606, CEP90 1.072, release alt med 5.30, 21 s
- 23:52:13 `WCTRUEv1.0_dr1.0_s7000.json`: landed 182/200, CEP50 0.218, CEP90 0.498, release alt med 5.31, 18 s
- 23:52:40 `WCTRUEv2.5_dr1.0_s7000.json`: landed 185/200, CEP50 0.606, CEP90 1.184, release alt med 5.33, 18 s
- 23:53:13 `HWTRUE_dr1.0_s7000.json`: landed 182/200, CEP50 0.438, CEP90 0.780, release alt med 5.31, 18 s
- 23:53:40 `WCv1.0_dr1.0_s8000.json`: landed 182/200, CEP50 0.211, CEP90 0.478, release alt med 5.32, 18 s
- 23:54:10 `WCv1.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.258, CEP90 0.521, release alt med 5.33, 18 s
- 23:54:37 `WCv2.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.547, CEP90 1.133, release alt med 5.33, 18 s
- 23:55:07 `BDv1.0_dr1.0_s8000.json`: landed 181/200, CEP50 0.200, CEP90 0.491, release alt med 5.33, 18 s
- 23:55:34 `BDv1.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.241, CEP90 0.586, release alt med 5.33, 18 s
- 23:56:04 `BDv2.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.552, CEP90 1.111, release alt med 5.34, 18 s
- 23:56:34 `HW_dr1.0_s8000.json`: landed 182/200, CEP50 0.470, CEP90 0.763, release alt med 5.33, 18 s
- 23:57:13 `NMPCv1.0_dr1.0_s8000.json`: landed 178/200, CEP50 0.346, CEP90 0.778, release alt med 5.30, 24 s
- 23:57:46 `NMPCv2.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.531, CEP90 0.956, release alt med 5.30, 24 s
- 23:58:14 `WCTRUEv1.0_dr1.0_s8000.json`: landed 182/200, CEP50 0.201, CEP90 0.474, release alt med 5.32, 18 s
- 23:58:44 `WCTRUEv2.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.552, CEP90 1.119, release alt med 5.34, 18 s
- 23:59:14 `HWTRUE_dr1.0_s8000.json`: landed 181/200, CEP50 0.460, CEP90 0.754, release alt med 5.32, 21 s
- 23:59:38 `WIND_g0.75_s2_dr1.0_s3000.json`: landed 193/200, CEP50 0.267, CEP90 0.681, release alt med 5.78, 15 s
- 00:00:02 `TRUEW_g0.75_s4_dr1.0_s3000.json`: landed 195/200, CEP50 0.286, CEP90 0.630, release alt med 6.30, 12 s
- 00:00:23 `WIND_g0.75_s2_dr1.0_s4000.json`: landed 195/200, CEP50 0.281, CEP90 0.586, release alt med 5.66, 12 s
- 00:00:44 `TRUEW_g0.75_s4_dr1.0_s4000.json`: landed 196/200, CEP50 0.290, CEP90 0.599, release alt med 6.11, 12 s
- 00:01:08 `WIND_g0.75_s2_dr1.0_s5000.json`: landed 193/200, CEP50 0.274, CEP90 0.545, release alt med 5.73, 12 s
- 00:01:35 `TRUEW_g0.75_s4_dr1.0_s5000.json`: landed 195/200, CEP50 0.259, CEP90 0.520, release alt med 6.17, 9 s
- 00:02:08 `WCv1.0_alt6.1_dr1.0_s6000.json`: landed 186/200, CEP50 0.244, CEP90 0.647, release alt med 6.12, 18 s
- 00:02:41 `WCv1.5_alt6.1_dr1.0_s6000.json`: landed 186/200, CEP50 0.246, CEP90 0.796, release alt med 6.11, 18 s
- 00:03:14 `WCv2.5_alt6.1_dr1.0_s6000.json`: landed 185/200, CEP50 0.772, CEP90 1.268, release alt med 6.13, 18 s
- 00:03:47 `BDv1.0_alt6.1_dr1.0_s6000.json`: landed 186/200, CEP50 0.234, CEP90 0.741, release alt med 6.12, 18 s
- 00:04:23 `BDv1.5_alt6.1_dr1.0_s6000.json`: landed 185/200, CEP50 0.264, CEP90 0.806, release alt med 6.11, 18 s
- 00:05:02 `BDv2.5_alt6.1_dr1.0_s6000.json`: landed 185/200, CEP50 0.772, CEP90 1.266, release alt med 6.13, 18 s
- 00:05:38 `HW_alt6.1_dr1.0_s6000.json`: landed 185/200, CEP50 0.477, CEP90 0.806, release alt med 6.10, 18 s
- 00:06:18 `HWfix_r0.5_v0.1_alt6.1_dr1.0_s6000.json`: landed 183/200, CEP50 0.296, CEP90 0.485, release alt med 6.11, 22 s
- 00:07:06 `NMPCv1.0_alt6.1_dr1.0_s6000.json`: landed 180/200, CEP50 0.451, CEP90 1.017, release alt med 6.10, 27 s
- 00:07:48 `NMPCv2.5_alt6.1_dr1.0_s6000.json`: landed 182/200, CEP50 0.678, CEP90 1.181, release alt med 6.09, 24 s
- 00:08:33 `WCv1.0_alt6.1_dr1.0_s7000.json`: landed 183/200, CEP50 0.252, CEP90 0.572, release alt med 6.10, 18 s
- 00:09:18 `WCv1.5_alt6.1_dr1.0_s7000.json`: landed 183/200, CEP50 0.275, CEP90 0.658, release alt med 6.10, 15 s
- 00:09:51 `WCv2.5_alt6.1_dr1.0_s7000.json`: landed 184/200, CEP50 0.682, CEP90 1.310, release alt med 6.11, 15 s
- 00:10:24 `BDv1.0_alt6.1_dr1.0_s7000.json`: landed 183/200, CEP50 0.255, CEP90 0.546, release alt med 6.10, 18 s
- 00:10:57 `BDv1.5_alt6.1_dr1.0_s7000.json`: landed 183/200, CEP50 0.258, CEP90 0.664, release alt med 6.10, 18 s
- 00:11:30 `BDv2.5_alt6.1_dr1.0_s7000.json`: landed 184/200, CEP50 0.690, CEP90 1.312, release alt med 6.12, 18 s
- 00:12:06 `HW_alt6.1_dr1.0_s7000.json`: landed 183/200, CEP50 0.485, CEP90 0.828, release alt med 6.10, 21 s
- 00:12:45 `HWfix_r0.5_v0.1_alt6.1_dr1.0_s7000.json`: landed 179/200, CEP50 0.311, CEP90 0.478, release alt med 6.09, 18 s
- 00:13:27 `NMPCv1.0_alt6.1_dr1.0_s7000.json`: landed 180/200, CEP50 0.496, CEP90 1.109, release alt med 6.10, 24 s
- 00:14:12 `NMPCv2.5_alt6.1_dr1.0_s7000.json`: landed 182/200, CEP50 0.726, CEP90 1.300, release alt med 6.09, 24 s
- 00:14:48 `WCv1.0_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.231, CEP90 0.549, release alt med 6.11, 18 s
- 00:15:24 `WCv1.5_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.268, CEP90 0.701, release alt med 6.12, 18 s
- 00:16:03 `WCv2.5_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.588, CEP90 1.218, release alt med 6.12, 18 s
- 00:16:49 `BDv1.0_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.238, CEP90 0.576, release alt med 6.11, 18 s
- 00:17:31 `BDv1.5_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.269, CEP90 0.783, release alt med 6.12, 18 s
- 00:18:07 `BDv2.5_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.643, CEP90 1.226, release alt med 6.13, 18 s
- 00:18:40 `HW_alt6.1_dr1.0_s8000.json`: landed 182/200, CEP50 0.500, CEP90 0.798, release alt med 6.12, 18 s
- 00:19:16 `HWfix_r0.5_v0.1_alt6.1_dr1.0_s8000.json`: landed 179/200, CEP50 0.307, CEP90 0.466, release alt med 6.11, 21 s
- 00:19:58 `NMPCv1.0_alt6.1_dr1.0_s8000.json`: landed 179/200, CEP50 0.435, CEP90 0.979, release alt med 6.10, 27 s
- 00:20:40 `NMPCv2.5_alt6.1_dr1.0_s8000.json`: landed 181/200, CEP50 0.614, CEP90 1.134, release alt med 6.10, 24 s
- 00:21:19 `WCv1.0_dr0_s6000.json`: landed 193/200, CEP50 0.218, CEP90 0.456, release alt med 5.31, 21 s
- 00:21:55 `WCv2.5_dr0_s6000.json`: landed 196/200, CEP50 0.628, CEP90 1.139, release alt med 5.33, 18 s
- 00:22:31 `BDv1.0_dr0_s6000.json`: landed 194/200, CEP50 0.214, CEP90 0.468, release alt med 5.31, 18 s
- 00:23:10 `HW_dr0_s6000.json`: landed 193/200, CEP50 0.477, CEP90 0.696, release alt med 5.32, 21 s
- 00:23:46 `T2v2.5_dr0_s6000.json`: landed 196/200, CEP50 0.629, CEP90 1.095, release alt med 5.33, 15 s
- 00:24:16 `WIND_g0.5_s1_dr0_s6000.json`: landed 196/200, CEP50 0.198, CEP90 0.389, release alt med 6.44, 12 s
- 00:24:55 `TRUEW_g0.5_s1_dr0_s6000.json`: landed 196/200, CEP50 0.188, CEP90 0.372, release alt med 6.44, 12 s
- 00:25:34 `WIND_g0.75_s2_dr0_s6000.json`: landed 197/200, CEP50 0.169, CEP90 0.326, release alt med 5.70, 9 s
- 00:25:58 `TRUEW_g0.5_s2_dr0_s6000.json`: landed 197/200, CEP50 0.169, CEP90 0.296, release alt med 5.70, 12 s
- 00:26:23 `WIND_g0.5_s4_dr0_s6000.json`: landed 200/200, CEP50 0.189, CEP90 0.349, release alt med 6.18, 12 s
- 00:26:47 `TRUEW_g0.75_s4_dr0_s6000.json`: landed 200/200, CEP50 0.174, CEP90 0.338, release alt med 6.18, 9 s
- 00:27:17 `WCv1.0_dr0_s7000.json`: landed 180/200, CEP50 0.199, CEP90 0.453, release alt med 5.31, 18 s
- 00:27:47 `WCv2.5_dr0_s7000.json`: landed 185/200, CEP50 0.552, CEP90 1.027, release alt med 5.33, 18 s
- 00:28:14 `BDv1.0_dr0_s7000.json`: landed 180/200, CEP50 0.204, CEP90 0.410, release alt med 5.31, 18 s
- 00:28:44 `HW_dr0_s7000.json`: landed 182/200, CEP50 0.427, CEP90 0.650, release alt med 5.31, 18 s
- 00:29:11 `T2v2.5_dr0_s7000.json`: landed 185/200, CEP50 0.535, CEP90 1.027, release alt med 5.33, 15 s
- 00:29:41 `WIND_g0.5_s1_dr0_s7000.json`: landed 194/200, CEP50 0.200, CEP90 0.402, release alt med 6.40, 12 s
- 00:30:05 `TRUEW_g0.5_s1_dr0_s7000.json`: landed 192/200, CEP50 0.188, CEP90 0.364, release alt med 6.41, 9 s
- 00:30:29 `WIND_g0.75_s2_dr0_s7000.json`: landed 198/200, CEP50 0.203, CEP90 0.414, release alt med 5.75, 12 s
- 00:30:53 `TRUEW_g0.5_s2_dr0_s7000.json`: landed 198/200, CEP50 0.190, CEP90 0.398, release alt med 5.74, 12 s
- 00:31:14 `WIND_g0.5_s4_dr0_s7000.json`: landed 198/200, CEP50 0.206, CEP90 0.386, release alt med 6.17, 12 s
- 00:31:35 `TRUEW_g0.75_s4_dr0_s7000.json`: landed 197/200, CEP50 0.188, CEP90 0.366, release alt med 6.18, 9 s
- 00:32:05 `WCv1.0_dr0_s8000.json`: landed 189/200, CEP50 0.190, CEP90 0.405, release alt med 5.32, 18 s
- 00:32:35 `WCv2.5_dr0_s8000.json`: landed 191/200, CEP50 0.502, CEP90 1.014, release alt med 5.34, 15 s
- 00:33:02 `BDv1.0_dr0_s8000.json`: landed 190/200, CEP50 0.180, CEP90 0.403, release alt med 5.32, 18 s
- 00:33:32 `HW_dr0_s8000.json`: landed 190/200, CEP50 0.430, CEP90 0.660, release alt med 5.32, 21 s
- 00:34:00 `T2v2.5_dr0_s8000.json`: landed 191/200, CEP50 0.503, CEP90 1.026, release alt med 5.34, 12 s
- 00:34:21 `WIND_g0.5_s1_dr0_s8000.json`: landed 194/200, CEP50 0.190, CEP90 0.389, release alt med 6.40, 9 s
- 00:34:42 `TRUEW_g0.5_s1_dr0_s8000.json`: landed 194/200, CEP50 0.206, CEP90 0.371, release alt med 6.40, 9 s
- 00:35:03 `WIND_g0.75_s2_dr0_s8000.json`: landed 198/200, CEP50 0.183, CEP90 0.357, release alt med 5.75, 9 s
- 00:35:24 `TRUEW_g0.5_s2_dr0_s8000.json`: landed 198/200, CEP50 0.168, CEP90 0.334, release alt med 5.78, 9 s
- 00:35:48 `WIND_g0.5_s4_dr0_s8000.json`: landed 199/200, CEP50 0.208, CEP90 0.374, release alt med 6.22, 9 s
- 00:36:09 `TRUEW_g0.75_s4_dr0_s8000.json`: landed 199/200, CEP50 0.196, CEP90 0.359, release alt med 6.22, 12 s
- 00:36:36 `WCv1.0_dr0.5_s6000.json`: landed 184/200, CEP50 0.200, CEP90 0.437, release alt med 5.32, 15 s
- 00:37:06 `WCv2.5_dr0.5_s6000.json`: landed 186/200, CEP50 0.665, CEP90 1.160, release alt med 5.34, 18 s
- 00:37:36 `BDv1.0_dr0.5_s6000.json`: landed 184/200, CEP50 0.203, CEP90 0.449, release alt med 5.32, 18 s
- 00:38:09 `HW_dr0.5_s6000.json`: landed 185/200, CEP50 0.444, CEP90 0.658, release alt med 5.32, 18 s
- 00:38:36 `T2v2.5_dr0.5_s6000.json`: landed 186/200, CEP50 0.638, CEP90 1.144, release alt med 5.34, 15 s
- 00:39:00 `WIND_g0.5_s1_dr0.5_s6000.json`: landed 194/200, CEP50 0.208, CEP90 0.464, release alt med 6.35, 12 s
- 00:39:27 `TRUEW_g0.5_s1_dr0.5_s6000.json`: landed 194/200, CEP50 0.200, CEP90 0.477, release alt med 6.34, 12 s
- 00:39:54 `WIND_g0.75_s2_dr0.5_s6000.json`: landed 196/200, CEP50 0.233, CEP90 0.408, release alt med 5.73, 12 s
- 00:40:21 `TRUEW_g0.5_s2_dr0.5_s6000.json`: landed 196/200, CEP50 0.210, CEP90 0.371, release alt med 5.73, 12 s
- 00:40:45 `WIND_g0.5_s4_dr0.5_s6000.json`: landed 196/200, CEP50 0.216, CEP90 0.415, release alt med 6.22, 9 s
- 00:41:06 `TRUEW_g0.75_s4_dr0.5_s6000.json`: landed 196/200, CEP50 0.192, CEP90 0.433, release alt med 6.23, 12 s
- 00:41:34 `WCv1.0_dr0.5_s7000.json`: landed 186/200, CEP50 0.202, CEP90 0.470, release alt med 5.31, 19 s
- 00:42:04 `WCv2.5_dr0.5_s7000.json`: landed 186/200, CEP50 0.564, CEP90 1.140, release alt med 5.33, 18 s
- 00:42:31 `BDv1.0_dr0.5_s7000.json`: landed 186/200, CEP50 0.194, CEP90 0.469, release alt med 5.30, 18 s
- 00:43:04 `HW_dr0.5_s7000.json`: landed 184/200, CEP50 0.427, CEP90 0.683, release alt med 5.31, 21 s
- 00:43:31 `T2v2.5_dr0.5_s7000.json`: landed 186/200, CEP50 0.688, CEP90 1.214, release alt med 5.33, 15 s
- 00:43:55 `WIND_g0.5_s1_dr0.5_s7000.json`: landed 193/200, CEP50 0.233, CEP90 0.463, release alt med 6.36, 12 s
- 00:44:19 `TRUEW_g0.5_s1_dr0.5_s7000.json`: landed 193/200, CEP50 0.195, CEP90 0.466, release alt med 6.34, 12 s
- 00:44:40 `WIND_g0.75_s2_dr0.5_s7000.json`: landed 198/200, CEP50 0.203, CEP90 0.400, release alt med 5.76, 9 s
- 00:45:04 `TRUEW_g0.5_s2_dr0.5_s7000.json`: landed 198/200, CEP50 0.196, CEP90 0.409, release alt med 5.74, 9 s
- 00:45:25 `WIND_g0.5_s4_dr0.5_s7000.json`: landed 198/200, CEP50 0.207, CEP90 0.381, release alt med 6.19, 12 s
- 00:45:46 `TRUEW_g0.75_s4_dr0.5_s7000.json`: landed 198/200, CEP50 0.203, CEP90 0.389, release alt med 6.19, 12 s
- 00:46:16 `WCv1.0_dr0.5_s8000.json`: landed 183/200, CEP50 0.195, CEP90 0.406, release alt med 5.32, 18 s
- 00:46:49 `WCv2.5_dr0.5_s8000.json`: landed 185/200, CEP50 0.528, CEP90 1.089, release alt med 5.34, 18 s
- 00:47:16 `BDv1.0_dr0.5_s8000.json`: landed 183/200, CEP50 0.184, CEP90 0.422, release alt med 5.32, 18 s
- 00:47:49 `HW_dr0.5_s8000.json`: landed 184/200, CEP50 0.452, CEP90 0.715, release alt med 5.32, 21 s
- 00:48:16 `T2v2.5_dr0.5_s8000.json`: landed 185/200, CEP50 0.559, CEP90 1.074, release alt med 5.33, 18 s
- 00:48:37 `WIND_g0.5_s1_dr0.5_s8000.json`: landed 194/200, CEP50 0.206, CEP90 0.421, release alt med 6.33, 12 s
- 00:49:01 `TRUEW_g0.5_s1_dr0.5_s8000.json`: landed 194/200, CEP50 0.205, CEP90 0.402, release alt med 6.33, 12 s
- 00:49:23 `WIND_g0.75_s2_dr0.5_s8000.json`: landed 198/200, CEP50 0.214, CEP90 0.371, release alt med 5.71, 12 s
- 00:49:47 `TRUEW_g0.5_s2_dr0.5_s8000.json`: landed 198/200, CEP50 0.202, CEP90 0.372, release alt med 5.73, 12 s
- 00:50:08 `WIND_g0.5_s4_dr0.5_s8000.json`: landed 199/200, CEP50 0.210, CEP90 0.406, release alt med 6.24, 12 s
- 00:50:29 `TRUEW_g0.75_s4_dr0.5_s8000.json`: landed 199/200, CEP50 0.193, CEP90 0.386, release alt med 6.25, 12 s
- 00:50:59 `WCv1.0_dr1.5_s6000.json`: landed 181/200, CEP50 0.269, CEP90 0.703, release alt med 5.32, 18 s
- 00:51:29 `WCv2.5_dr1.5_s6000.json`: landed 183/200, CEP50 0.699, CEP90 1.303, release alt med 5.34, 18 s
- 00:51:56 `BDv1.0_dr1.5_s6000.json`: landed 181/200, CEP50 0.250, CEP90 0.758, release alt med 5.32, 18 s
- 00:52:26 `HW_dr1.5_s6000.json`: landed 183/200, CEP50 0.502, CEP90 0.870, release alt med 5.31, 21 s
- 00:52:53 `T2v2.5_dr1.5_s6000.json`: landed 184/200, CEP50 0.945, CEP90 1.803, release alt med 5.34, 15 s
- 00:53:14 `WIND_g0.5_s1_dr1.5_s6000.json`: landed 192/200, CEP50 0.379, CEP90 0.975, release alt med 6.25, 12 s
- 00:53:41 `TRUEW_g0.5_s1_dr1.5_s6000.json`: landed 193/200, CEP50 0.375, CEP90 0.942, release alt med 6.27, 15 s
- 00:54:02 `WIND_g0.75_s2_dr1.5_s6000.json`: landed 197/200, CEP50 0.350, CEP90 0.917, release alt med 5.67, 12 s
- 00:54:26 `TRUEW_g0.5_s2_dr1.5_s6000.json`: landed 197/200, CEP50 0.307, CEP90 0.765, release alt med 5.67, 12 s
- 00:54:53 `WIND_g0.5_s4_dr1.5_s6000.json`: landed 196/200, CEP50 0.342, CEP90 0.937, release alt med 6.24, 18 s
- 00:55:20 `TRUEW_g0.75_s4_dr1.5_s6000.json`: landed 196/200, CEP50 0.348, CEP90 0.944, release alt med 6.22, 18 s
- 00:55:47 `WCv1.0_dr1.5_s7000.json`: landed 179/200, CEP50 0.296, CEP90 0.786, release alt med 5.31, 18 s
- 00:56:17 `WCv2.5_dr1.5_s7000.json`: landed 180/200, CEP50 0.646, CEP90 1.272, release alt med 5.32, 18 s
- 00:56:48 `BDv1.0_dr1.5_s7000.json`: landed 180/200, CEP50 0.317, CEP90 0.830, release alt med 5.30, 19 s
- 00:57:24 `HW_dr1.5_s7000.json`: landed 180/200, CEP50 0.495, CEP90 0.889, release alt med 5.31, 21 s
- 00:57:57 `T2v2.5_dr1.5_s7000.json`: landed 182/200, CEP50 1.093, CEP90 2.340, release alt med 5.32, 18 s
- 00:58:27 `WIND_g0.5_s1_dr1.5_s7000.json`: landed 194/200, CEP50 0.360, CEP90 1.000, release alt med 6.30, 15 s
- 00:58:57 `TRUEW_g0.5_s1_dr1.5_s7000.json`: landed 193/200, CEP50 0.352, CEP90 0.892, release alt med 6.30, 15 s
- 00:59:24 `WIND_g0.75_s2_dr1.5_s7000.json`: landed 196/200, CEP50 0.383, CEP90 0.919, release alt med 5.68, 12 s
- 00:59:57 `TRUEW_g0.5_s2_dr1.5_s7000.json`: landed 195/200, CEP50 0.352, CEP90 0.722, release alt med 5.70, 15 s
- 01:00:33 `WIND_g0.5_s4_dr1.5_s7000.json`: landed 198/200, CEP50 0.363, CEP90 0.864, release alt med 6.19, 15 s
- 01:01:06 `TRUEW_g0.75_s4_dr1.5_s7000.json`: landed 197/200, CEP50 0.352, CEP90 0.871, release alt med 6.17, 15 s
- 01:01:42 `WCv1.0_dr1.5_s8000.json`: landed 178/200, CEP50 0.274, CEP90 0.695, release alt med 5.32, 18 s
- 01:02:21 `WCv2.5_dr1.5_s8000.json`: landed 180/200, CEP50 0.585, CEP90 1.196, release alt med 5.35, 18 s
- 01:03:00 `BDv1.0_dr1.5_s8000.json`: landed 178/200, CEP50 0.276, CEP90 0.754, release alt med 5.33, 18 s
- 01:03:36 `HW_dr1.5_s8000.json`: landed 179/200, CEP50 0.495, CEP90 0.872, release alt med 5.32, 21 s
- 01:04:06 `T2v2.5_dr1.5_s8000.json`: landed 179/200, CEP50 0.884, CEP90 1.960, release alt med 5.34, 15 s
- 01:04:36 `WIND_g0.5_s1_dr1.5_s8000.json`: landed 194/200, CEP50 0.373, CEP90 0.973, release alt med 6.24, 15 s
- 01:05:06 `TRUEW_g0.5_s1_dr1.5_s8000.json`: landed 194/200, CEP50 0.373, CEP90 0.983, release alt med 6.22, 15 s
- 01:05:37 `WIND_g0.75_s2_dr1.5_s8000.json`: landed 196/200, CEP50 0.354, CEP90 0.925, release alt med 5.68, 16 s
- 01:06:07 `TRUEW_g0.5_s2_dr1.5_s8000.json`: landed 196/200, CEP50 0.334, CEP90 0.965, release alt med 5.71, 12 s
- 01:06:37 `WIND_g0.5_s4_dr1.5_s8000.json`: landed 199/200, CEP50 0.364, CEP90 1.005, release alt med 6.23, 12 s
- 01:07:10 `TRUEW_g0.75_s4_dr1.5_s8000.json`: landed 198/200, CEP50 0.348, CEP90 0.835, release alt med 6.20, 12 s
- 01:07:46 `WCv1.0_dr2.5_s6000.json`: landed 152/200, CEP50 0.450, CEP90 1.303, release alt med 5.32, 18 s
- 01:08:25 `WCv2.5_dr2.5_s6000.json`: landed 155/200, CEP50 0.784, CEP90 1.534, release alt med 5.33, 18 s
- 01:09:04 `BDv1.0_dr2.5_s6000.json`: landed 152/200, CEP50 0.420, CEP90 1.239, release alt med 5.32, 18 s
- 01:09:40 `HW_dr2.5_s6000.json`: landed 142/200, CEP50 0.563, CEP90 1.050, release alt med 5.32, 21 s
- 01:10:10 `T2v2.5_dr2.5_s6000.json`: landed 154/200, CEP50 1.293, CEP90 2.888, release alt med 5.34, 15 s
- 01:10:46 `WIND_g0.5_s1_dr2.5_s6000.json`: landed 165/200, CEP50 0.495, CEP90 1.373, release alt med 6.21, 18 s
- 01:11:19 `TRUEW_g0.5_s1_dr2.5_s6000.json`: landed 164/200, CEP50 0.550, CEP90 1.259, release alt med 6.24, 18 s
- 01:11:55 `WIND_g0.75_s2_dr2.5_s6000.json`: landed 165/200, CEP50 0.477, CEP90 1.524, release alt med 5.76, 21 s
- 01:12:31 `TRUEW_g0.5_s2_dr2.5_s6000.json`: landed 163/200, CEP50 0.471, CEP90 1.236, release alt med 5.80, 18 s
- 01:13:10 `WIND_g0.5_s4_dr2.5_s6000.json`: landed 161/200, CEP50 0.526, CEP90 1.245, release alt med 6.23, 18 s
- 01:13:46 `TRUEW_g0.75_s4_dr2.5_s6000.json`: landed 161/200, CEP50 0.453, CEP90 1.238, release alt med 6.24, 18 s
- 01:14:22 `WCv1.0_dr2.5_s7000.json`: landed 137/200, CEP50 0.473, CEP90 1.613, release alt med 5.31, 18 s
- 01:15:01 `WCv2.5_dr2.5_s7000.json`: landed 145/200, CEP50 0.692, CEP90 1.448, release alt med 5.32, 18 s
- 01:15:41 `BDv1.0_dr2.5_s7000.json`: landed 138/200, CEP50 0.497, CEP90 1.391, release alt med 5.31, 18 s
- 01:16:05 `HW_dr2.5_s7000.json`: landed 127/200, CEP50 0.593, CEP90 1.182, release alt med 5.31, 21 s
- 01:16:23 `T2v2.5_dr2.5_s7000.json`: landed 147/200, CEP50 1.378, CEP90 3.310, release alt med 5.32, 15 s
- 01:16:44 `WIND_g0.5_s1_dr2.5_s7000.json`: landed 167/200, CEP50 0.557, CEP90 1.725, release alt med 6.25, 18 s
- 01:17:05 `TRUEW_g0.5_s1_dr2.5_s7000.json`: landed 166/200, CEP50 0.489, CEP90 1.797, release alt med 6.26, 18 s
- 01:17:26 `WIND_g0.75_s2_dr2.5_s7000.json`: landed 161/200, CEP50 0.499, CEP90 1.484, release alt med 5.78, 18 s
- 01:17:47 `TRUEW_g0.5_s2_dr2.5_s7000.json`: landed 164/200, CEP50 0.482, CEP90 1.629, release alt med 5.78, 18 s
- 01:18:08 `WIND_g0.5_s4_dr2.5_s7000.json`: landed 159/200, CEP50 0.519, CEP90 1.382, release alt med 6.20, 18 s
- 01:18:29 `TRUEW_g0.75_s4_dr2.5_s7000.json`: landed 166/200, CEP50 0.520, CEP90 1.204, release alt med 6.24, 18 s
- 01:18:50 `WCv1.0_dr2.5_s8000.json`: landed 153/200, CEP50 0.386, CEP90 1.283, release alt med 5.33, 18 s
- 01:19:11 `WCv2.5_dr2.5_s8000.json`: landed 158/200, CEP50 0.733, CEP90 1.386, release alt med 5.34, 18 s
- 01:19:32 `BDv1.0_dr2.5_s8000.json`: landed 152/200, CEP50 0.398, CEP90 1.134, release alt med 5.33, 18 s
- 01:19:56 `HW_dr2.5_s8000.json`: landed 141/200, CEP50 0.555, CEP90 1.065, release alt med 5.33, 21 s
- 01:20:14 `T2v2.5_dr2.5_s8000.json`: landed 158/200, CEP50 1.127, CEP90 3.178, release alt med 5.33, 15 s
- 01:20:35 `WIND_g0.5_s1_dr2.5_s8000.json`: landed 154/200, CEP50 0.639, CEP90 1.765, release alt med 6.09, 18 s
- 01:20:56 `TRUEW_g0.5_s1_dr2.5_s8000.json`: landed 153/200, CEP50 0.564, CEP90 1.942, release alt med 6.10, 18 s
- 01:21:18 `WIND_g0.75_s2_dr2.5_s8000.json`: landed 154/200, CEP50 0.524, CEP90 1.683, release alt med 5.76, 18 s
- 01:21:39 `TRUEW_g0.5_s2_dr2.5_s8000.json`: landed 157/200, CEP50 0.504, CEP90 1.497, release alt med 5.80, 18 s
- 01:22:00 `WIND_g0.5_s4_dr2.5_s8000.json`: landed 154/200, CEP50 0.554, CEP90 1.571, release alt med 6.25, 18 s
- 01:22:21 `TRUEW_g0.75_s4_dr2.5_s8000.json`: landed 154/200, CEP50 0.418, CEP90 1.389, release alt med 6.24, 18 s
- 01:22:39 `T0_steady_s6000.json`: landed 184/200, CEP50 0.481, CEP90 0.847, release alt med 5.32, 15 s
- 01:23:00 `T2v1.0_steady_s6000.json`: landed 185/200, CEP50 0.370, CEP90 0.895, release alt med 5.32, 15 s
- 01:23:18 `T2v2.5_steady_s6000.json`: landed 187/200, CEP50 0.733, CEP90 1.351, release alt med 5.34, 15 s
- 01:23:36 `WCv1.0_steady_s6000.json`: landed 185/200, CEP50 0.178, CEP90 0.478, release alt med 5.32, 15 s
- 01:23:57 `WCv2.5_steady_s6000.json`: landed 187/200, CEP50 0.605, CEP90 1.176, release alt med 5.34, 15 s
- 01:24:18 `BDv1.0_steady_s6000.json`: landed 185/200, CEP50 0.169, CEP90 0.487, release alt med 5.32, 15 s
- 01:24:39 `HW_steady_s6000.json`: landed 184/200, CEP50 0.404, CEP90 0.705, release alt med 5.32, 18 s
- 01:24:54 `WIND_g0.5_s1_steady_s6000.json`: landed 196/200, CEP50 0.295, CEP90 0.621, release alt med 6.35, 9 s
- 01:25:06 `TRUEW_g0.5_s1_steady_s6000.json`: landed 196/200, CEP50 0.261, CEP90 0.637, release alt med 6.34, 9 s
- 01:25:18 `WIND_g0.75_s2_steady_s6000.json`: landed 199/200, CEP50 0.265, CEP90 0.569, release alt med 5.74, 9 s
- 01:25:30 `TRUEW_g0.5_s2_steady_s6000.json`: landed 199/200, CEP50 0.221, CEP90 0.502, release alt med 5.73, 9 s
- 01:25:42 `WIND_g0.5_s4_steady_s6000.json`: landed 199/200, CEP50 0.267, CEP90 0.480, release alt med 6.19, 9 s
- 01:25:54 `TRUEW_g0.75_s4_steady_s6000.json`: landed 198/200, CEP50 0.266, CEP90 0.582, release alt med 6.21, 9 s
- 01:26:10 `T0_steady_s7000.json`: landed 186/200, CEP50 0.520, CEP90 0.816, release alt med 5.32, 12 s
- 01:26:28 `T2v1.0_steady_s7000.json`: landed 187/200, CEP50 0.437, CEP90 0.884, release alt med 5.32, 12 s
- 01:26:46 `T2v2.5_steady_s7000.json`: landed 190/200, CEP50 0.759, CEP90 1.464, release alt med 5.34, 12 s
- 01:27:04 `WCv1.0_steady_s7000.json`: landed 187/200, CEP50 0.183, CEP90 0.494, release alt med 5.32, 15 s
- 01:27:25 `WCv2.5_steady_s7000.json`: landed 190/200, CEP50 0.570, CEP90 1.172, release alt med 5.34, 15 s
- 01:27:46 `BDv1.0_steady_s7000.json`: landed 186/200, CEP50 0.184, CEP90 0.489, release alt med 5.32, 18 s
- 01:28:07 `HW_steady_s7000.json`: landed 188/200, CEP50 0.489, CEP90 0.756, release alt med 5.32, 18 s
- 01:28:19 `WIND_g0.5_s1_steady_s7000.json`: landed 199/200, CEP50 0.264, CEP90 0.620, release alt med 6.36, 9 s
- 01:28:34 `TRUEW_g0.5_s1_steady_s7000.json`: landed 199/200, CEP50 0.248, CEP90 0.591, release alt med 6.32, 9 s
- 01:28:46 `WIND_g0.75_s2_steady_s7000.json`: landed 197/200, CEP50 0.267, CEP90 0.537, release alt med 5.74, 9 s
- 01:28:58 `TRUEW_g0.5_s2_steady_s7000.json`: landed 197/200, CEP50 0.250, CEP90 0.515, release alt med 5.71, 9 s
- 01:29:10 `WIND_g0.5_s4_steady_s7000.json`: landed 197/200, CEP50 0.265, CEP90 0.529, release alt med 6.20, 9 s
- 01:29:22 `TRUEW_g0.75_s4_steady_s7000.json`: landed 197/200, CEP50 0.263, CEP90 0.577, release alt med 6.23, 9 s
- 01:29:37 `T0_steady_s8000.json`: landed 186/200, CEP50 0.474, CEP90 0.871, release alt med 5.32, 12 s
- 01:29:55 `T2v1.0_steady_s8000.json`: landed 185/200, CEP50 0.355, CEP90 0.829, release alt med 5.32, 12 s
- 01:30:13 `T2v2.5_steady_s8000.json`: landed 187/200, CEP50 0.745, CEP90 1.395, release alt med 5.34, 15 s
- 01:30:31 `WCv1.0_steady_s8000.json`: landed 185/200, CEP50 0.192, CEP90 0.451, release alt med 5.32, 15 s
- 01:30:52 `WCv2.5_steady_s8000.json`: landed 187/200, CEP50 0.650, CEP90 1.235, release alt med 5.34, 15 s
- 01:31:14 `BDv1.0_steady_s8000.json`: landed 185/200, CEP50 0.199, CEP90 0.454, release alt med 5.32, 15 s
- 01:31:35 `HW_steady_s8000.json`: landed 186/200, CEP50 0.455, CEP90 0.762, release alt med 5.33, 18 s
- 01:31:50 `WIND_g0.5_s1_steady_s8000.json`: landed 186/200, CEP50 0.300, CEP90 0.663, release alt med 6.35, 9 s
- 01:32:02 `TRUEW_g0.5_s1_steady_s8000.json`: landed 185/200, CEP50 0.282, CEP90 0.617, release alt med 6.38, 9 s
- 01:32:17 `WIND_g0.75_s2_steady_s8000.json`: landed 192/200, CEP50 0.248, CEP90 0.554, release alt med 5.70, 12 s
- 01:32:32 `TRUEW_g0.5_s2_steady_s8000.json`: landed 193/200, CEP50 0.244, CEP90 0.569, release alt med 5.68, 9 s
- 01:32:44 `WIND_g0.5_s4_steady_s8000.json`: landed 194/200, CEP50 0.251, CEP90 0.530, release alt med 6.19, 9 s
- 01:32:56 `TRUEW_g0.75_s4_steady_s8000.json`: landed 194/200, CEP50 0.242, CEP90 0.571, release alt med 6.17, 9 s
- 01:33:11 `T0_realA_s6000.json`: landed 183/200, CEP50 0.469, CEP90 0.898, release alt med 5.33, 12 s
- 01:33:29 `T2v1.0_realA_s6000.json`: landed 184/200, CEP50 0.376, CEP90 0.891, release alt med 5.31, 12 s
- 01:33:47 `T2v2.5_realA_s6000.json`: landed 185/200, CEP50 0.727, CEP90 1.415, release alt med 5.35, 15 s
- 01:34:05 `WCv1.0_realA_s6000.json`: landed 184/200, CEP50 0.202, CEP90 0.424, release alt med 5.32, 15 s
- 01:34:26 `WCv2.5_realA_s6000.json`: landed 185/200, CEP50 0.664, CEP90 1.211, release alt med 5.35, 15 s
- 01:34:47 `BDv1.0_realA_s6000.json`: landed 184/200, CEP50 0.181, CEP90 0.428, release alt med 5.33, 15 s
- 01:35:08 `HW_realA_s6000.json`: landed 183/200, CEP50 0.416, CEP90 0.696, release alt med 5.32, 18 s
- 01:35:20 `WIND_g0.5_s1_realA_s6000.json`: landed 196/200, CEP50 0.302, CEP90 0.652, release alt med 6.31, 9 s
- 01:35:32 `TRUEW_g0.5_s1_realA_s6000.json`: landed 196/200, CEP50 0.278, CEP90 0.686, release alt med 6.35, 9 s
- 01:35:44 `WIND_g0.75_s2_realA_s6000.json`: landed 199/200, CEP50 0.258, CEP90 0.580, release alt med 5.71, 9 s
- 01:35:56 `TRUEW_g0.5_s2_realA_s6000.json`: landed 199/200, CEP50 0.218, CEP90 0.459, release alt med 5.70, 9 s
- 01:36:09 `WIND_g0.5_s4_realA_s6000.json`: landed 199/200, CEP50 0.285, CEP90 0.520, release alt med 6.22, 9 s
- 01:36:21 `TRUEW_g0.75_s4_realA_s6000.json`: landed 199/200, CEP50 0.281, CEP90 0.551, release alt med 6.23, 9 s
- 01:36:36 `T0_realA_s7000.json`: landed 188/200, CEP50 0.549, CEP90 0.866, release alt med 5.32, 12 s
- 01:36:54 `T2v1.0_realA_s7000.json`: landed 186/200, CEP50 0.447, CEP90 0.936, release alt med 5.32, 12 s
- 01:37:12 `T2v2.5_realA_s7000.json`: landed 189/200, CEP50 0.724, CEP90 1.437, release alt med 5.33, 12 s
- 01:37:30 `WCv1.0_realA_s7000.json`: landed 186/200, CEP50 0.212, CEP90 0.542, release alt med 5.32, 15 s
- 01:37:48 `WCv2.5_realA_s7000.json`: landed 190/200, CEP50 0.575, CEP90 1.168, release alt med 5.34, 15 s
- 01:38:09 `BDv1.0_realA_s7000.json`: landed 186/200, CEP50 0.196, CEP90 0.508, release alt med 5.31, 15 s
- 01:38:30 `HW_realA_s7000.json`: landed 187/200, CEP50 0.492, CEP90 0.789, release alt med 5.32, 18 s
- 01:38:42 `WIND_g0.5_s1_realA_s7000.json`: landed 197/200, CEP50 0.262, CEP90 0.592, release alt med 6.34, 9 s
- 01:38:54 `TRUEW_g0.5_s1_realA_s7000.json`: landed 197/200, CEP50 0.267, CEP90 0.547, release alt med 6.31, 9 s
- 01:39:09 `WIND_g0.75_s2_realA_s7000.json`: landed 197/200, CEP50 0.268, CEP90 0.532, release alt med 5.73, 9 s
- 01:39:21 `TRUEW_g0.5_s2_realA_s7000.json`: landed 197/200, CEP50 0.235, CEP90 0.491, release alt med 5.69, 9 s
- 01:39:33 `WIND_g0.5_s4_realA_s7000.json`: landed 198/200, CEP50 0.282, CEP90 0.581, release alt med 6.20, 9 s
- 01:39:45 `TRUEW_g0.75_s4_realA_s7000.json`: landed 198/200, CEP50 0.261, CEP90 0.644, release alt med 6.22, 9 s
- 01:40:00 `T0_realA_s8000.json`: landed 187/200, CEP50 0.465, CEP90 0.911, release alt med 5.33, 12 s
- 01:40:18 `T2v1.0_realA_s8000.json`: landed 187/200, CEP50 0.368, CEP90 0.842, release alt med 5.32, 12 s
- 01:40:36 `T2v2.5_realA_s8000.json`: landed 188/200, CEP50 0.788, CEP90 1.327, release alt med 5.34, 15 s
- 01:40:55 `WCv1.0_realA_s8000.json`: landed 186/200, CEP50 0.199, CEP90 0.455, release alt med 5.32, 16 s
- 01:41:16 `WCv2.5_realA_s8000.json`: landed 188/200, CEP50 0.629, CEP90 1.260, release alt med 5.35, 15 s
- 01:41:37 `BDv1.0_realA_s8000.json`: landed 187/200, CEP50 0.207, CEP90 0.472, release alt med 5.32, 15 s
- 01:41:58 `HW_realA_s8000.json`: landed 187/200, CEP50 0.426, CEP90 0.784, release alt med 5.33, 18 s
- 01:42:13 `WIND_g0.5_s1_realA_s8000.json`: landed 187/200, CEP50 0.290, CEP90 0.629, release alt med 6.37, 9 s
- 01:42:28 `TRUEW_g0.5_s1_realA_s8000.json`: landed 187/200, CEP50 0.283, CEP90 0.631, release alt med 6.35, 12 s
- 01:42:43 `WIND_g0.75_s2_realA_s8000.json`: landed 194/200, CEP50 0.267, CEP90 0.595, release alt med 5.71, 12 s
- 01:42:58 `TRUEW_g0.5_s2_realA_s8000.json`: landed 194/200, CEP50 0.243, CEP90 0.531, release alt med 5.73, 12 s
- 01:43:10 `WIND_g0.5_s4_realA_s8000.json`: landed 194/200, CEP50 0.284, CEP90 0.569, release alt med 6.19, 9 s
- 01:43:22 `TRUEW_g0.75_s4_realA_s8000.json`: landed 194/200, CEP50 0.243, CEP90 0.540, release alt med 6.21, 9 s
- 01:43:37 `T0_realB_s6000.json`: landed 181/200, CEP50 0.492, CEP90 0.947, release alt med 5.33, 12 s
- 01:43:55 `T2v1.0_realB_s6000.json`: landed 181/200, CEP50 0.407, CEP90 0.976, release alt med 5.32, 12 s
- 01:44:13 `T2v2.5_realB_s6000.json`: landed 183/200, CEP50 0.698, CEP90 1.463, release alt med 5.34, 15 s
- 01:44:31 `WCv1.0_realB_s6000.json`: landed 181/200, CEP50 0.243, CEP90 0.520, release alt med 5.32, 15 s
- 01:44:52 `WCv2.5_realB_s6000.json`: landed 184/200, CEP50 0.617, CEP90 1.279, release alt med 5.35, 15 s
- 01:45:13 `BDv1.0_realB_s6000.json`: landed 181/200, CEP50 0.208, CEP90 0.549, release alt med 5.33, 15 s
- 01:45:34 `HW_realB_s6000.json`: landed 182/200, CEP50 0.459, CEP90 0.785, release alt med 5.33, 18 s
- 01:45:49 `WIND_g0.5_s1_realB_s6000.json`: landed 195/200, CEP50 0.340, CEP90 0.767, release alt med 6.32, 12 s
- 01:46:02 `TRUEW_g0.5_s1_realB_s6000.json`: landed 194/200, CEP50 0.326, CEP90 0.696, release alt med 6.33, 10 s
- 01:46:14 `WIND_g0.75_s2_realB_s6000.json`: landed 199/200, CEP50 0.324, CEP90 0.685, release alt med 5.71, 9 s
- 01:46:26 `TRUEW_g0.5_s2_realB_s6000.json`: landed 199/200, CEP50 0.271, CEP90 0.562, release alt med 5.69, 9 s
- 01:46:38 `WIND_g0.5_s4_realB_s6000.json`: landed 199/200, CEP50 0.302, CEP90 0.643, release alt med 6.22, 9 s
- 01:46:50 `TRUEW_g0.75_s4_realB_s6000.json`: landed 199/200, CEP50 0.315, CEP90 0.666, release alt med 6.24, 9 s
- 01:47:05 `T0_realB_s7000.json`: landed 187/200, CEP50 0.552, CEP90 0.941, release alt med 5.32, 12 s
- 01:47:23 `T2v1.0_realB_s7000.json`: landed 186/200, CEP50 0.429, CEP90 1.064, release alt med 5.32, 15 s
- 01:47:41 `T2v2.5_realB_s7000.json`: landed 189/200, CEP50 0.755, CEP90 1.602, release alt med 5.34, 15 s
- 01:47:59 `WCv1.0_realB_s7000.json`: landed 184/200, CEP50 0.234, CEP90 0.606, release alt med 5.31, 15 s
- 01:48:20 `WCv2.5_realB_s7000.json`: landed 189/200, CEP50 0.591, CEP90 1.205, release alt med 5.34, 15 s
- 01:48:41 `BDv1.0_realB_s7000.json`: landed 185/200, CEP50 0.204, CEP90 0.597, release alt med 5.31, 15 s
- 01:49:02 `HW_realB_s7000.json`: landed 187/200, CEP50 0.494, CEP90 0.827, release alt med 5.32, 18 s
- 01:49:17 `WIND_g0.5_s1_realB_s7000.json`: landed 198/200, CEP50 0.333, CEP90 0.656, release alt med 6.39, 9 s
- 01:49:32 `TRUEW_g0.5_s1_realB_s7000.json`: landed 198/200, CEP50 0.289, CEP90 0.657, release alt med 6.37, 9 s
- 01:49:44 `WIND_g0.75_s2_realB_s7000.json`: landed 199/200, CEP50 0.316, CEP90 0.653, release alt med 5.72, 9 s
- 01:49:56 `TRUEW_g0.5_s2_realB_s7000.json`: landed 199/200, CEP50 0.288, CEP90 0.542, release alt med 5.73, 9 s
- 01:50:08 `WIND_g0.5_s4_realB_s7000.json`: landed 198/200, CEP50 0.314, CEP90 0.625, release alt med 6.24, 9 s
- 01:50:20 `TRUEW_g0.75_s4_realB_s7000.json`: landed 198/200, CEP50 0.284, CEP90 0.621, release alt med 6.24, 9 s
- 01:50:36 `T0_realB_s8000.json`: landed 189/200, CEP50 0.499, CEP90 0.969, release alt med 5.33, 12 s
- 01:50:54 `T2v1.0_realB_s8000.json`: landed 187/200, CEP50 0.373, CEP90 0.917, release alt med 5.32, 12 s
- 01:51:12 `T2v2.5_realB_s8000.json`: landed 187/200, CEP50 0.770, CEP90 1.337, release alt med 5.34, 15 s
- 01:51:30 `WCv1.0_realB_s8000.json`: landed 188/200, CEP50 0.241, CEP90 0.519, release alt med 5.32, 15 s
- 01:51:51 `WCv2.5_realB_s8000.json`: landed 188/200, CEP50 0.639, CEP90 1.236, release alt med 5.35, 15 s
- 01:52:12 `BDv1.0_realB_s8000.json`: landed 188/200, CEP50 0.233, CEP90 0.517, release alt med 5.32, 18 s
- 01:52:33 `HW_realB_s8000.json`: landed 188/200, CEP50 0.451, CEP90 0.832, release alt med 5.33, 18 s
- 01:52:48 `WIND_g0.5_s1_realB_s8000.json`: landed 189/200, CEP50 0.317, CEP90 0.734, release alt med 6.33, 9 s
- 01:53:00 `TRUEW_g0.5_s1_realB_s8000.json`: landed 189/200, CEP50 0.305, CEP90 0.678, release alt med 6.29, 9 s
- 01:53:15 `WIND_g0.75_s2_realB_s8000.json`: landed 195/200, CEP50 0.295, CEP90 0.707, release alt med 5.73, 12 s
- 01:53:30 `TRUEW_g0.5_s2_realB_s8000.json`: landed 195/200, CEP50 0.285, CEP90 0.594, release alt med 5.72, 12 s
- 01:53:42 `WIND_g0.5_s4_realB_s8000.json`: landed 192/200, CEP50 0.299, CEP90 0.606, release alt med 6.27, 9 s
- 01:53:57 `TRUEW_g0.75_s4_realB_s8000.json`: landed 193/200, CEP50 0.291, CEP90 0.570, release alt med 6.24, 9 s
- 01:54:18 `WCv1.0_dr2.0_s6000.json`: landed 170/200, CEP50 0.388, CEP90 1.184, release alt med 5.33, 15 s
- 01:54:39 `WCv2.5_dr2.0_s6000.json`: landed 175/200, CEP50 0.756, CEP90 1.344, release alt med 5.33, 18 s
- 01:55:00 `BDv1.0_dr2.0_s6000.json`: landed 168/200, CEP50 0.380, CEP90 1.116, release alt med 5.33, 18 s
- 01:55:21 `HW_dr2.0_s6000.json`: landed 166/200, CEP50 0.519, CEP90 0.996, release alt med 5.32, 18 s
- 01:55:39 `T2v2.5_dr2.0_s6000.json`: landed 175/200, CEP50 1.137, CEP90 2.452, release alt med 5.34, 15 s
- 01:55:58 `WIND_g0.5_s1_dr2.0_s6000.json`: landed 192/200, CEP50 0.468, CEP90 1.345, release alt med 6.25, 15 s
- 01:56:13 `TRUEW_g0.5_s1_dr2.0_s6000.json`: landed 192/200, CEP50 0.437, CEP90 1.348, release alt med 6.26, 12 s
- 01:56:34 `WIND_g0.75_s2_dr2.0_s6000.json`: landed 186/200, CEP50 0.472, CEP90 1.402, release alt med 5.73, 18 s
- 01:56:55 `TRUEW_g0.5_s2_dr2.0_s6000.json`: landed 188/200, CEP50 0.384, CEP90 1.011, release alt med 5.75, 18 s
- 01:57:13 `WIND_g0.5_s4_dr2.0_s6000.json`: landed 185/200, CEP50 0.433, CEP90 1.166, release alt med 6.24, 15 s
- 01:57:31 `TRUEW_g0.75_s4_dr2.0_s6000.json`: landed 188/200, CEP50 0.403, CEP90 1.148, release alt med 6.25, 15 s
- 01:57:52 `WCv1.0_dr2.0_s7000.json`: landed 168/200, CEP50 0.401, CEP90 1.214, release alt med 5.30, 15 s
- 01:58:13 `WCv2.5_dr2.0_s7000.json`: landed 168/200, CEP50 0.814, CEP90 1.413, release alt med 5.32, 18 s
- 01:58:34 `BDv1.0_dr2.0_s7000.json`: landed 167/200, CEP50 0.441, CEP90 1.166, release alt med 5.31, 18 s
- 01:58:55 `HW_dr2.0_s7000.json`: landed 160/200, CEP50 0.555, CEP90 1.175, release alt med 5.30, 18 s
- 01:59:13 `T2v2.5_dr2.0_s7000.json`: landed 169/200, CEP50 1.305, CEP90 2.817, release alt med 5.32, 15 s
- 01:59:34 `WIND_g0.5_s1_dr2.0_s7000.json`: landed 184/200, CEP50 0.458, CEP90 1.281, release alt med 6.25, 18 s
- 01:59:55 `TRUEW_g0.5_s1_dr2.0_s7000.json`: landed 183/200, CEP50 0.475, CEP90 1.258, release alt med 6.25, 18 s
- 02:00:16 `WIND_g0.75_s2_dr2.0_s7000.json`: landed 181/200, CEP50 0.472, CEP90 1.286, release alt med 5.72, 18 s
- 02:00:37 `TRUEW_g0.5_s2_dr2.0_s7000.json`: landed 182/200, CEP50 0.432, CEP90 1.062, release alt med 5.78, 18 s
- 02:00:58 `WIND_g0.5_s4_dr2.0_s7000.json`: landed 186/200, CEP50 0.439, CEP90 1.332, release alt med 6.16, 15 s
- 02:01:16 `TRUEW_g0.75_s4_dr2.0_s7000.json`: landed 188/200, CEP50 0.458, CEP90 1.113, release alt med 6.18, 15 s
- 02:01:37 `WCv1.0_dr2.0_s8000.json`: landed 171/200, CEP50 0.312, CEP90 0.950, release alt med 5.32, 15 s
- 02:01:59 `WCv2.5_dr2.0_s8000.json`: landed 176/200, CEP50 0.635, CEP90 1.345, release alt med 5.34, 19 s
- 02:02:20 `BDv1.0_dr2.0_s8000.json`: landed 172/200, CEP50 0.341, CEP90 0.953, release alt med 5.33, 18 s
- 02:02:41 `HW_dr2.0_s8000.json`: landed 165/200, CEP50 0.522, CEP90 0.920, release alt med 5.33, 18 s
- 02:02:59 `T2v2.5_dr2.0_s8000.json`: landed 175/200, CEP50 1.087, CEP90 2.665, release alt med 5.34, 15 s
- 02:03:17 `WIND_g0.5_s1_dr2.0_s8000.json`: landed 187/200, CEP50 0.513, CEP90 1.469, release alt med 6.12, 15 s
- 02:03:38 `TRUEW_g0.5_s1_dr2.0_s8000.json`: landed 188/200, CEP50 0.472, CEP90 1.387, release alt med 6.14, 18 s
- 02:03:59 `WIND_g0.75_s2_dr2.0_s8000.json`: landed 178/200, CEP50 0.420, CEP90 1.213, release alt med 5.69, 18 s
- 02:04:20 `TRUEW_g0.5_s2_dr2.0_s8000.json`: landed 183/200, CEP50 0.407, CEP90 1.408, release alt med 5.74, 18 s
- 02:04:41 `WIND_g0.5_s4_dr2.0_s8000.json`: landed 179/200, CEP50 0.449, CEP90 1.399, release alt med 6.21, 15 s
- 02:05:02 `TRUEW_g0.75_s4_dr2.0_s8000.json`: landed 181/200, CEP50 0.445, CEP90 1.133, release alt med 6.22, 18 s
- 02:05:20 `T2v1.0_tau10_s6000.json`: landed 179/200, CEP50 0.468, CEP90 0.998, release alt med 5.31, 12 s
- 02:05:38 `WCv1.0_tau10_s6000.json`: landed 178/200, CEP50 0.355, CEP90 0.839, release alt med 5.31, 15 s
- 02:05:50 `WIND_g0.5_s1_tau10_s6000.json`: landed 195/200, CEP50 0.509, CEP90 1.077, release alt med 6.30, 9 s
- 02:06:05 `TRUEW_g0.5_s1_tau10_s6000.json`: landed 195/200, CEP50 0.446, CEP90 0.919, release alt med 6.29, 12 s
- 02:06:17 `WIND_g0.75_s2_tau10_s6000.json`: landed 197/200, CEP50 0.513, CEP90 0.980, release alt med 5.79, 9 s
- 02:06:32 `TRUEW_g0.5_s2_tau10_s6000.json`: landed 197/200, CEP50 0.419, CEP90 0.833, release alt med 5.77, 12 s
- 02:06:44 `WIND_g0.5_s4_tau10_s6000.json`: landed 197/200, CEP50 0.482, CEP90 1.058, release alt med 6.28, 9 s
- 02:06:56 `TRUEW_g0.75_s4_tau10_s6000.json`: landed 197/200, CEP50 0.393, CEP90 0.836, release alt med 6.30, 9 s
- 02:07:15 `T2v1.0_tau10_s7000.json`: landed 176/200, CEP50 0.439, CEP90 1.126, release alt med 5.30, 12 s
- 02:07:33 `WCv1.0_tau10_s7000.json`: landed 176/200, CEP50 0.354, CEP90 0.852, release alt med 5.30, 15 s
- 02:07:48 `WIND_g0.5_s1_tau10_s7000.json`: landed 196/200, CEP50 0.538, CEP90 1.069, release alt med 6.34, 12 s
- 02:08:03 `TRUEW_g0.5_s1_tau10_s7000.json`: landed 196/200, CEP50 0.434, CEP90 0.930, release alt med 6.36, 12 s
- 02:08:15 `WIND_g0.75_s2_tau10_s7000.json`: landed 198/200, CEP50 0.479, CEP90 1.100, release alt med 5.75, 9 s
- 02:08:27 `TRUEW_g0.5_s2_tau10_s7000.json`: landed 198/200, CEP50 0.348, CEP90 0.815, release alt med 5.75, 9 s
- 02:08:39 `WIND_g0.5_s4_tau10_s7000.json`: landed 199/200, CEP50 0.467, CEP90 1.136, release alt med 6.25, 9 s
- 02:08:51 `TRUEW_g0.75_s4_tau10_s7000.json`: landed 199/200, CEP50 0.398, CEP90 0.862, release alt med 6.27, 9 s
- 02:09:09 `T2v1.0_tau10_s8000.json`: landed 177/200, CEP50 0.485, CEP90 1.186, release alt med 5.33, 15 s
- 02:09:27 `WCv1.0_tau10_s8000.json`: landed 177/200, CEP50 0.339, CEP90 0.907, release alt med 5.32, 15 s
- 02:09:39 `WIND_g0.5_s1_tau10_s8000.json`: landed 193/200, CEP50 0.507, CEP90 1.006, release alt med 6.30, 9 s
- 02:09:51 `TRUEW_g0.5_s1_tau10_s8000.json`: landed 193/200, CEP50 0.440, CEP90 0.864, release alt med 6.26, 9 s
- 02:10:03 `WIND_g0.75_s2_tau10_s8000.json`: landed 198/200, CEP50 0.528, CEP90 0.865, release alt med 5.76, 9 s
- 02:10:18 `TRUEW_g0.5_s2_tau10_s8000.json`: landed 197/200, CEP50 0.370, CEP90 0.821, release alt med 5.73, 9 s
- 02:10:30 `WIND_g0.5_s4_tau10_s8000.json`: landed 197/200, CEP50 0.466, CEP90 0.986, release alt med 6.23, 9 s
- 02:10:42 `TRUEW_g0.75_s4_tau10_s8000.json`: landed 197/200, CEP50 0.413, CEP90 0.839, release alt med 6.26, 9 s
- 02:11:00 `T2v1.0_tau3_s6000.json`: landed 175/200, CEP50 0.479, CEP90 1.190, release alt med 5.31, 12 s
- 02:11:18 `WCv1.0_tau3_s6000.json`: landed 174/200, CEP50 0.450, CEP90 1.124, release alt med 5.31, 15 s
- 02:11:30 `WIND_g0.5_s1_tau3_s6000.json`: landed 193/200, CEP50 0.694, CEP90 1.392, release alt med 6.29, 9 s
- 02:11:43 `TRUEW_g0.5_s1_tau3_s6000.json`: landed 193/200, CEP50 0.593, CEP90 1.124, release alt med 6.31, 10 s
- 02:11:55 `WIND_g0.75_s2_tau3_s6000.json`: landed 197/200, CEP50 0.638, CEP90 1.234, release alt med 5.76, 9 s
- 02:12:07 `TRUEW_g0.5_s2_tau3_s6000.json`: landed 197/200, CEP50 0.508, CEP90 1.024, release alt med 5.79, 9 s
- 02:12:19 `WIND_g0.5_s4_tau3_s6000.json`: landed 197/200, CEP50 0.675, CEP90 1.292, release alt med 6.30, 9 s
- 02:12:31 `TRUEW_g0.75_s4_tau3_s6000.json`: landed 197/200, CEP50 0.539, CEP90 1.063, release alt med 6.33, 9 s
- 02:12:49 `T2v1.0_tau3_s7000.json`: landed 176/200, CEP50 0.521, CEP90 1.246, release alt med 5.31, 12 s
- 02:13:10 `WCv1.0_tau3_s7000.json`: landed 176/200, CEP50 0.467, CEP90 1.030, release alt med 5.30, 15 s
- 02:13:22 `WIND_g0.5_s1_tau3_s7000.json`: landed 192/200, CEP50 0.684, CEP90 1.323, release alt med 6.37, 9 s
- 02:13:34 `TRUEW_g0.5_s1_tau3_s7000.json`: landed 192/200, CEP50 0.616, CEP90 1.167, release alt med 6.36, 9 s
- 02:13:46 `WIND_g0.75_s2_tau3_s7000.json`: landed 198/200, CEP50 0.633, CEP90 1.225, release alt med 5.71, 9 s
- 02:14:04 `TRUEW_g0.5_s2_tau3_s7000.json`: landed 198/200, CEP50 0.517, CEP90 1.038, release alt med 5.76, 12 s
- 02:14:16 `WIND_g0.5_s4_tau3_s7000.json`: landed 198/200, CEP50 0.603, CEP90 1.230, release alt med 6.22, 9 s
- 02:14:28 `TRUEW_g0.75_s4_tau3_s7000.json`: landed 198/200, CEP50 0.493, CEP90 1.155, release alt med 6.26, 9 s
- 02:14:46 `T2v1.0_tau3_s8000.json`: landed 176/200, CEP50 0.467, CEP90 1.071, release alt med 5.32, 12 s
- 02:15:07 `WCv1.0_tau3_s8000.json`: landed 177/200, CEP50 0.516, CEP90 1.024, release alt med 5.32, 15 s
- 02:15:19 `WIND_g0.5_s1_tau3_s8000.json`: landed 193/200, CEP50 0.666, CEP90 1.293, release alt med 6.32, 9 s
- 02:15:31 `TRUEW_g0.5_s1_tau3_s8000.json`: landed 193/200, CEP50 0.607, CEP90 1.108, release alt med 6.30, 9 s
- 02:15:46 `WIND_g0.75_s2_tau3_s8000.json`: landed 197/200, CEP50 0.645, CEP90 1.385, release alt med 5.78, 9 s
- 02:15:59 `TRUEW_g0.5_s2_tau3_s8000.json`: landed 197/200, CEP50 0.492, CEP90 1.070, release alt med 5.77, 9 s
- 02:16:11 `WIND_g0.5_s4_tau3_s8000.json`: landed 198/200, CEP50 0.603, CEP90 1.290, release alt med 6.21, 9 s
- 02:16:23 `TRUEW_g0.75_s4_tau3_s8000.json`: landed 197/200, CEP50 0.541, CEP90 1.008, release alt med 6.29, 9 s
- 02:16:41 `T2v1.0_tau1_s6000.json`: landed 174/200, CEP50 0.447, CEP90 1.089, release alt med 5.32, 12 s
- 02:16:59 `WCv1.0_tau1_s6000.json`: landed 173/200, CEP50 0.539, CEP90 1.104, release alt med 5.31, 15 s
- 02:17:11 `WIND_g0.5_s1_tau1_s6000.json`: landed 194/200, CEP50 0.666, CEP90 1.297, release alt med 6.29, 9 s
- 02:17:26 `TRUEW_g0.5_s1_tau1_s6000.json`: landed 194/200, CEP50 0.619, CEP90 1.244, release alt med 6.24, 12 s
- 02:17:38 `WIND_g0.75_s2_tau1_s6000.json`: landed 196/200, CEP50 0.726, CEP90 1.353, release alt med 5.76, 9 s
- 02:17:50 `TRUEW_g0.5_s2_tau1_s6000.json`: landed 196/200, CEP50 0.552, CEP90 1.110, release alt med 5.79, 9 s
- 02:18:02 `WIND_g0.5_s4_tau1_s6000.json`: landed 196/200, CEP50 0.682, CEP90 1.273, release alt med 6.31, 9 s
- 02:18:14 `TRUEW_g0.75_s4_tau1_s6000.json`: landed 196/200, CEP50 0.602, CEP90 1.203, release alt med 6.33, 9 s
- 02:18:32 `T2v1.0_tau1_s7000.json`: landed 175/200, CEP50 0.466, CEP90 1.147, release alt med 5.30, 12 s
- 02:18:53 `WCv1.0_tau1_s7000.json`: landed 175/200, CEP50 0.526, CEP90 1.167, release alt med 5.31, 15 s
- 02:19:05 `WIND_g0.5_s1_tau1_s7000.json`: landed 192/200, CEP50 0.741, CEP90 1.444, release alt med 6.33, 9 s
- 02:19:17 `TRUEW_g0.5_s1_tau1_s7000.json`: landed 194/200, CEP50 0.682, CEP90 1.239, release alt med 6.32, 9 s
- 02:19:29 `WIND_g0.75_s2_tau1_s7000.json`: landed 197/200, CEP50 0.699, CEP90 1.371, release alt med 5.75, 9 s
- 02:19:44 `TRUEW_g0.5_s2_tau1_s7000.json`: landed 197/200, CEP50 0.555, CEP90 1.169, release alt med 5.80, 9 s
- 02:19:56 `WIND_g0.5_s4_tau1_s7000.json`: landed 198/200, CEP50 0.686, CEP90 1.323, release alt med 6.28, 9 s
- 02:20:08 `TRUEW_g0.75_s4_tau1_s7000.json`: landed 198/200, CEP50 0.587, CEP90 1.239, release alt med 6.34, 9 s
- 02:20:27 `T2v1.0_tau1_s8000.json`: landed 175/200, CEP50 0.480, CEP90 1.083, release alt med 5.32, 13 s
- 02:20:45 `WCv1.0_tau1_s8000.json`: landed 175/200, CEP50 0.581, CEP90 1.129, release alt med 5.32, 15 s
- 02:20:57 `WIND_g0.5_s1_tau1_s8000.json`: landed 192/200, CEP50 0.688, CEP90 1.361, release alt med 6.36, 9 s
- 02:21:12 `TRUEW_g0.5_s1_tau1_s8000.json`: landed 192/200, CEP50 0.633, CEP90 1.262, release alt med 6.34, 9 s
- 02:21:24 `WIND_g0.75_s2_tau1_s8000.json`: landed 195/200, CEP50 0.676, CEP90 1.422, release alt med 5.73, 9 s
- 02:21:39 `TRUEW_g0.5_s2_tau1_s8000.json`: landed 195/200, CEP50 0.536, CEP90 1.130, release alt med 5.73, 9 s
- 02:21:51 `WIND_g0.5_s4_tau1_s8000.json`: landed 197/200, CEP50 0.686, CEP90 1.323, release alt med 6.23, 9 s
- 02:22:03 `TRUEW_g0.75_s4_tau1_s8000.json`: landed 198/200, CEP50 0.563, CEP90 1.175, release alt med 6.28, 9 s
- 02:22:21 `T2v1.0_tau0.3_s6000.json`: landed 172/200, CEP50 0.423, CEP90 0.889, release alt med 5.31, 12 s
- 02:22:42 `WCv1.0_tau0.3_s6000.json`: landed 172/200, CEP50 0.399, CEP90 0.867, release alt med 5.31, 15 s
- 02:22:54 `WIND_g0.5_s1_tau0.3_s6000.json`: landed 194/200, CEP50 0.543, CEP90 1.115, release alt med 6.30, 9 s
- 02:23:06 `TRUEW_g0.5_s1_tau0.3_s6000.json`: landed 194/200, CEP50 0.489, CEP90 0.990, release alt med 6.22, 9 s
- 02:23:18 `WIND_g0.75_s2_tau0.3_s6000.json`: landed 196/200, CEP50 0.547, CEP90 1.092, release alt med 5.77, 9 s
- 02:23:30 `TRUEW_g0.5_s2_tau0.3_s6000.json`: landed 196/200, CEP50 0.556, CEP90 1.004, release alt med 5.78, 9 s
- 02:23:42 `WIND_g0.5_s4_tau0.3_s6000.json`: landed 197/200, CEP50 0.588, CEP90 1.124, release alt med 6.32, 9 s
- 02:23:54 `TRUEW_g0.75_s4_tau0.3_s6000.json`: landed 197/200, CEP50 0.594, CEP90 1.096, release alt med 6.32, 9 s
- 02:24:12 `T2v1.0_tau0.3_s7000.json`: landed 175/200, CEP50 0.426, CEP90 0.841, release alt med 5.31, 12 s
- 02:24:30 `WCv1.0_tau0.3_s7000.json`: landed 174/200, CEP50 0.473, CEP90 1.032, release alt med 5.31, 15 s
- 02:24:43 `WIND_g0.5_s1_tau0.3_s7000.json`: landed 192/200, CEP50 0.611, CEP90 1.183, release alt med 6.32, 9 s
- 02:24:55 `TRUEW_g0.5_s1_tau0.3_s7000.json`: landed 192/200, CEP50 0.572, CEP90 1.041, release alt med 6.28, 9 s
- 02:25:07 `WIND_g0.75_s2_tau0.3_s7000.json`: landed 198/200, CEP50 0.570, CEP90 1.154, release alt med 5.78, 9 s
- 02:25:19 `TRUEW_g0.5_s2_tau0.3_s7000.json`: landed 198/200, CEP50 0.500, CEP90 1.015, release alt med 5.78, 9 s
- 02:25:31 `WIND_g0.5_s4_tau0.3_s7000.json`: landed 198/200, CEP50 0.561, CEP90 1.082, release alt med 6.28, 9 s
- 02:25:43 `TRUEW_g0.75_s4_tau0.3_s7000.json`: landed 198/200, CEP50 0.546, CEP90 1.104, release alt med 6.36, 9 s
- 02:26:01 `T2v1.0_tau0.3_s8000.json`: landed 171/200, CEP50 0.406, CEP90 0.998, release alt med 5.32, 12 s
- 02:26:19 `WCv1.0_tau0.3_s8000.json`: landed 171/200, CEP50 0.455, CEP90 0.964, release alt med 5.32, 15 s
- 02:26:31 `WIND_g0.5_s1_tau0.3_s8000.json`: landed 191/200, CEP50 0.570, CEP90 1.066, release alt med 6.36, 9 s
- 02:26:46 `TRUEW_g0.5_s1_tau0.3_s8000.json`: landed 192/200, CEP50 0.546, CEP90 1.025, release alt med 6.34, 12 s
- 02:27:01 `WIND_g0.75_s2_tau0.3_s8000.json`: landed 197/200, CEP50 0.504, CEP90 1.039, release alt med 5.75, 9 s
- 02:27:16 `TRUEW_g0.5_s2_tau0.3_s8000.json`: landed 196/200, CEP50 0.474, CEP90 1.046, release alt med 5.76, 9 s
- 02:27:28 `WIND_g0.5_s4_tau0.3_s8000.json`: landed 196/200, CEP50 0.539, CEP90 1.074, release alt med 6.24, 9 s
- 02:27:40 `TRUEW_g0.75_s4_tau0.3_s8000.json`: landed 197/200, CEP50 0.547, CEP90 1.164, release alt med 6.24, 9 s
