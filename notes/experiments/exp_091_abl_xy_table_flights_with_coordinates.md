---
date: 2026-12-18
tags: [experiment, evaluation, ablation, landing-scatter, paper]
status: completed
type: experiment
wandb_run: "none (local eval)"
---

# exp_091 — 절제 실험 표의 비행을 좌표와 함께 다시 실행

관련: [[experiments/exp_088_ablation_landing_scatter]] · [[experiments/exp_089_ablation_fixed_condition]] · [[experiments/exp_079_EA_predictor_error_label]] · [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] · [[experiments/training_history]]

## 1. 배경과 질문

절제 실험 표(`paper/assets/tables/table5_ablation.tex`, 9행)는 행마다 정책 3개 × 평가 시드 6000·7000·8000 × 200회 = 1800회 비행으로 계산했다. 이 표를 만든 평가 JSON에는 착지 오차의 크기(`release_impact_err`)와 종료 시점의 풍속(`wind_speed`)만 있고 착지점의 좌표가 없다. 지금까지의 산포도는 다른 비행으로 그렸다. exp_088은 `--scenario_sync` 표본이고, exp_089는 조건을 고정한 반복 낙하이다.

**질문.** 표와 완전히 같은 비행의 착지점을 그릴 수 있는가. 그렇게 그리면 조건이 눈으로 구분되는가.

## 2. 설계

- 새 학습은 없다. 표를 만든 81개 평가(9행 × 정책 3 × 시드 3)를 같은 명령으로 다시 실행하고, 착지점 좌표와 평균풍 벡터만 추가로 기록한다.
- `--scenario_sync`는 쓰지 않는다. 쓰면 난수열이 바뀌어 다른 비행이 된다.
- 코드를 고치기 전에 보관 파일 하나(`L0_s1_s6000`)를 현재 코드로 다시 실행해 재현되는지 먼저 확인한다. 재현되지 않으면 중단한다.
- 통과 기준: 81개 파일 모두에서 비행별 착지 오차, 착지 여부, 풍속이 보관 파일과 같다.

### 행과 보관 파일의 대응 (보관 파일에서 CEP50을 다시 계산해 표와 같음을 확인)

| 표의 행 | 보관 파일 (`paper/data/` 아래) | 가중치 | 원래 실행 스크립트 |
|---|---|---|---|
| 기반 정책(잔차 없음) | `ea/eval/L0_<P>_s<S>.json` | `--no_residual` | `ea/ea_run.sh eval` |
| 착지점 잔차(제안) | `ea/eval/R_*` | `tmp/abl9/fit/<P>/mlp_gi.pt` | 같음 |
| 관측 경로만 | `r1_ext/r1exp/eval/OBSPATH_<P>_dr1.0_s<S>.json` | `mlp_gi.pt`, `--residual_path obs` | `r1_ext/r1exp/r1_run.sh abl` |
| 낙하 판정 경로만 | `r1_ext/r1exp/eval/GATE_*` | `mlp_gi.pt`, `--residual_path gate` | 같음 |
| 누적 평균 없음 | `r1_ext/r1exp/eval/OBS_*` | `tmp/abl9/fit/<P>/mlp_obs.pt` | 같음 |
| GRU | `m4_fresh/eval/GRU_<P>_dr1.0_s<S>.json` | `tmp/grus8/<P>/res_gru_S.pt` | `m4_fresh/m4_run.sh gru` |
| 학습 기록 300회 / 1000회 | `r1_ext/r1exp/eval/N300_*`, `N1000_*` | `tmp/abl10/fit/<P>/N300.pt`, `N1000.pt` | `r1_run.sh abl` |
| 정답: 예측기의 오차 | `ea/eval/A1_*` | `out/ea/fit/<P>/A1.pt` | `ea_run.sh eval` |

- `ea/eval/L0_*`, `R_*`는 `m4_fresh/eval/L0_*`, `HAND_*`와 비행별 값까지 같다(같은 명령).
- 공통 조건: `--paired_eval --dr_scale 1.0 --marker_dist 18 22 --episodes 200 --num_envs 200`.

## 3. 코드 변경

`play.py --log_xy`(기본값 꺼짐)를 추가했다. `--scenario_sync`가 쓰는 시나리오 열(`scn_*`, 평균풍 벡터 포함)과 부호 있는 착지 오차 열(`miss_x`, `miss_y`, `miss_along`, `miss_left` 등)을, 난수를 다시 심지 않고 잡음 동기화도 하지 않은 채 기록한다. 재설정 직후와 종료 스냅숏에서 텐서를 읽기만 하므로 난수열과 시뮬레이션은 바뀌지 않는다.

| 파일 | 변경 |
|---|---|
| `isaac_lab/eval_harness.py` | `collect(..., log_xy=False)`, `run_and_report(..., log_xy=False)`. 시나리오·부호 열 기록을 `sync or log_xy`로 묶고, 재시드와 `chk_wind_*`는 `sync`에만 남김. `meta["log_xy"]` (+24 / −9줄) |
| `isaac_lab/play.py` | `--log_xy` 인자와 전달 (+6줄) |
| `isaac_lab/tests/test_scenario_sync.py` | 시험 2개 추가: 깃발을 켜도 원래 열이 같고 순서가 유지됨, 짝 평가가 아니면 오류 (+27줄) |

- 기본 동작은 그대로이다. 깃발이 없으면 JSON의 열과 `meta`가 이전과 같다.
- 실행 사본(`isaac_verify_restore/tmp/rebuild`)에는 위 세 파일만 복사했다. 실행 사본의 `baseline_drop.py`, `baseline_nmpc.py`, `tests/test_nmpc_observed.py`는 저장소보다 오래된 판이고(12-08, 저장소는 12-17) `tests/test_request_lead.py`가 없다. 이번 실험은 이 파일들을 쓰지 않으므로 건드리지 않았다.
- 단위 시험: 실행 사본에서 `il.sh -p -m pytest tests -p no:cacheprovider -q` → 232 통과. 저장소 쪽 `tests/test_scenario_sync.py` → 11 통과.
- `graphify update .` 실행.

## 4. 실행

```bash
# 0) 코드 변경 전 재현 확인 (현재 코드, 깃발 없음) -> out/abl_xy/pre/L0_s1_s6000.json
# 1) 시험 실행 1회, 2) 본 실행 81회
bash paper/data/abl_xy/run.sh dry
bash paper/data/abl_xy/run.sh main
python3 paper/data/abl_xy/sync.py                                    # out/abl_xy -> paper/data/abl_xy (scn_obs0 열만 제외)
~/yoonho_ws/env_isaaclab/bin/python paper/data/abl_xy/abl_xy_agg.py  # agg_abl_xy.md, abl_xy_stats.json
python3 paper/data/abl_xy/fig_abl_xy.py                              # 그림 4장
```

- 명령은 원래 명령에 `--log_xy`만 더한 것이다. 한 번에 Isaac 프로세스 하나, `flock out/gpu.lock`.
- 본 실행 81회: 10:54:49–11:09:50, 약 15분(평가 하나에 10–13초). 실패와 강제 종료는 없다(`paper/data/abl_xy/status`).

## 5. 결과

### 5.1 같은 비행인가

| 확인 | 결과 |
|---|---|
| 코드 변경 전, `L0_s1_s6000` 다시 실행 | 보관 파일의 16개 열, `summary`, `meta`가 모두 같음 |
| `--log_xy` 시험 실행(`L0_s1_s6000`) | 16개 열과 `summary`가 같음. `meta`에는 `log_xy: true`만 추가 |
| 본 실행 81개 파일 | 착지 오차 최대 차이 0, 착지 여부가 다른 비행 0회, 풍속 최대 차이 0. 16개 열이 모두 같은 파일 81/81, `summary`가 같은 파일 81/81 |
| `hypot(miss_x, miss_y)`와 착지 오차 | 착지한 비행에서 최대 차이 $1.2\times10^{-7}$ m (float32 반올림). 같은 양이다 |

- 다시 실행한 비행은 표의 비행과 비트 단위로 같다.
- 착지하지 않은 비행은 `miss_x`, `miss_y`가 NaN이고 `release_impact_err`는 0으로 남는다. 표와 같이 착지한 비행만 쓴다.
- `miss_x`, `miss_y`는 **시뮬레이터 좌표(x, y)** 의 착지점 − 목표이다. 비행 좌표는 `miss_along`, `miss_left`(투하 명령 시점의 수평 속도 방향과 그 왼쪽)이다.
- `wind_speed` 열은 종료 시점의 순간 풍속(평균풍 + 돌풍)이다. 바람 방향 정렬에는 재설정 때 뽑힌 평균풍 벡터(`scn_wind_x`, `scn_wind_y`)를 썼다. 두 값의 차이는 한 파일에서 최대 2.5 m/s였다.
- 재설정 때 정해지는 시나리오(목표, 출발, 접근 방향, 평균풍, 화물 계수, 지연)는 `--scenario_sync` 없이도 9개 조건과 3개 정책 사이에서 같다(최대 차이 0). 비행 중의 돌풍과 잡음은 조건마다 다른 난수열에서 나온다.

### 5.2 조건별 집계 (세 정책 합계 1800회, 착지한 비행만)

바람 방향 = 평균풍이 부는 쪽이 +, 바람 옆 = 평균풍의 왼쪽이 +. 비행 방향 = 투하 명령 시점의 수평 속도 방향. SD는 모집단 표준편차. 단위 m.

| 조건 | 착지 수 | CEP50 | CEP90 | 바람 방향 평균 | 바람 방향 SD | 바람 옆 평균 | 바람 옆 SD | 비행 방향 평균 | 비행 방향 SD | 비행 옆 평균 | 비행 옆 SD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 기반 정책(잔차 없음) | 1763 | 0.347 | 0.866 | +0.322 | 0.377 | +0.002 | 0.219 | −0.056 | 0.403 | −0.009 | 0.359 |
| 착지점 잔차(제안) | 1763 | 0.213 | 0.475 | +0.030 | 0.237 | −0.004 | 0.186 | −0.013 | 0.217 | +0.005 | 0.210 |
| 관측 경로만 | 1764 | 0.218 | 0.481 | +0.045 | 0.239 | −0.008 | 0.198 | −0.015 | 0.223 | +0.006 | 0.220 |
| 낙하 판정 경로만 | 1763 | 0.334 | 0.828 | +0.300 | 0.363 | −0.004 | 0.218 | −0.050 | 0.383 | −0.013 | 0.345 |
| 누적 평균 없음 | 1764 | 0.282 | 0.637 | +0.161 | 0.312 | +0.001 | 0.223 | +0.006 | 0.296 | +0.014 | 0.291 |
| GRU | 1763 | 0.237 | 0.509 | +0.034 | 0.263 | −0.013 | 0.210 | +0.004 | 0.244 | +0.005 | 0.235 |
| 학습 기록 300회 | 1763 | 0.272 | 0.638 | +0.033 | 0.301 | −0.003 | 0.252 | −0.014 | 0.275 | +0.000 | 0.282 |
| 학습 기록 1000회 | 1763 | 0.224 | 0.496 | +0.024 | 0.240 | −0.006 | 0.207 | −0.009 | 0.226 | +0.004 | 0.223 |
| 정답: 예측기의 오차 | 1762 | 0.335 | 0.700 | −0.154 | 0.330 | −0.005 | 0.264 | +0.142 | 0.298 | +0.008 | 0.306 |

- CEP50과 CEP90은 표(tab:ablation)와 소수 셋째 자리까지 같다(집계 스크립트에서 assert).
- **평균풍이 약한 비행의 처리.** 평균풍 크기는 최소 0.04, 중앙값 2.91, 최대 6.00 m/s이고, 정확히 0인 비행은 없으므로 모든 비행을 돌렸다. 0.5 m/s 미만인 시나리오는 1800개 중 150개이다. 이들을 빼도 바람 방향 평균은 기반 정책 +0.349, 제안 +0.030, 누적 평균 없음 +0.174, 예측기의 오차 −0.167 m로 거의 같다(`agg_abl_xy.md`).
- 평균풍 구간별 바람 방향 평균(0–2 / 2–4 / 4–6 m/s): 기반 정책 +0.11 / +0.26 / +0.63, 제안 +0.01 / −0.01 / +0.09, 누적 평균 없음 +0.05 / +0.11 / +0.35, 예측기의 오차 −0.04 / −0.20 / −0.22 m.
- 치우침의 방향과 크기는 exp_088(맞춤 표본)과 같다. exp_088: 기반 +0.354, 제안 +0.027, 누적 평균 없음 +0.178, 예측기의 오차 −0.144 m.

### 5.3 그림 초안 (바람 방향 정렬, 축 범위 ±1.5 m)

| 그림 | 내용 | 눈으로 본 판단 |
|---|---|---|
| `fig_xy_a_all.png` | 네 조건의 착지한 비행 전부(조건당 약 1760개)를 한 축에 겹침 | 가운데는 제안(검정)이 덮어 한 덩어리로 보인다. 바람이 불어오는 쪽에 초록(예측기의 오차), 바람이 부는 쪽에 파랑·주황이 퍼진 것은 보인다. 파랑(잔차 없음)과 주황(누적 평균 없음)은 서로 구분되지 않는다. 조건별 흩어짐의 크기는 읽기 어렵다. 범위 밖: 잔차 없음 24, 누적 평균 없음 5, 예측기의 오차 2, 제안 0 |
| `fig_xy_a_all_mean.png` | 위 그림에 조건별 평균 착지점을 크게 표시 | 평균 네 점(−0.15, +0.03, +0.16, +0.32 m)은 바람 축 위에서 분명히 나뉜다. 점 구름은 여전히 겹친다 |
| `fig_xy_b_first30.png` | 정책 s1, 시드 6000, 슬롯 순서로 처음 착지한 30회(네 조건 모두 슬롯 0–29, 같은 시나리오) | 제안이 목표 가까이 모이고, 초록은 왼쪽, 파랑은 오른쪽에 많다. 다만 비행마다 풍속이 0–6 m/s로 달라서 반경 0.3 m 안에서는 네 조건이 섞인다. 조건 고정 그림(exp_089, 5 m/s 옆바람)보다 분리가 약하다. 주황은 다른 조건과 구분되지 않는다. 30개 평균(바람 방향): 잔차 없음 +0.23, 누적 평균 없음 +0.04, 예측기의 오차 −0.29, 제안 −0.02 m |
| `fig_xy_c_rows.png` | 표의 9행을 행마다 한 칸(3×3), 착지한 비행 전부, CEP50 원과 평균 착지점 | 가장 읽기 쉽다. 기반 정책과 낙하 판정 경로만은 바람이 부는 쪽으로 꼬리가 길고, 예측기의 오차는 반대쪽으로 밀린 것이 보인다. 누적 평균 없음은 그 중간이다. 제안, 관측 경로만, 학습 기록 1000회, GRU는 CEP50 원의 크기 차이(0.21–0.24 m) 말고는 눈으로 구분되지 않는다. 9칸이라 한 단 폭에는 들어가지 않는다 |

- 축 범위를 벗어난 점은 그리지 않았고 수를 적었다. 조건을 결과에 따라 빼지 않았다.
- 그림은 초안이며 원고에는 넣지 않았다.

## 6. 파일

| 종류 | 경로 |
|---|---|
| 실행 스크립트 | `paper/data/abl_xy/run.sh` (`dry` / `main`), `paper/data/abl_xy/sync.py` |
| 평가 JSON 81개 | `paper/data/abl_xy/eval/` (원본은 `~/yoonho_ws/isaac_verify_restore/out/abl_xy/eval/`, 로그 포함. 저장소 사본은 `scn_obs0` 열만 뺌) |
| 재현 확인 | `paper/data/abl_xy/pre/L0_s1_s6000.json`(코드 변경 전), `paper/data/abl_xy/dry/L0_s1_s6000.json` |
| 집계 | `paper/data/abl_xy/abl_xy_agg.py` → `agg_abl_xy.md`, `abl_xy_stats.json` |
| 그림 | `paper/data/abl_xy/fig_abl_xy.py` → `fig_xy_a_all.png`, `fig_xy_a_all_mean.png`, `fig_xy_b_first30.png`, `fig_xy_c_rows.png` |
| 진행 기록 | `paper/data/abl_xy/status` |

## 7. 남은 일

- 원고의 그림을 바꿀지, 어느 그림을 쓸지는 저자와 논의한 뒤 정한다. 이 노트에서는 원고, 허브 노트, `RL_Project_Log.md`를 고치지 않았다.
- 허브 세 곳(`experiments/training_history`, `research/rl_rules`, `00_index`)에 이 실험의 행을 더해야 한다.
- 커밋하지 않았다.

## 결정 (12-18 16:40)

- 추가 초안: `fig_xy_d_row4.png`(네 조건을 한 칸씩), `fig_xy_e_first30_up.png`(기존 그림과 같은 형식: 정책 A, 같은 30개 시나리오, 한 축, 바람이 위쪽), `compare_old_new.png`(기존 그림과 나란히).
- 표의 비행은 바람이 비행마다 달라 한 축에 겹치면 네 조건이 가운데에서 섞인다(30회 평균 치우침: 잔차 없음 +0.23, 누적 평균 없음 +0.04, 예측기의 오차 −0.29, 제안 −0.02 m).
- **저자 결정: 원고의 그림은 바람을 고정한 기존 그림([[experiments/exp_089_ablation_fixed_condition]])을 유지한다.** 이 노트의 자료는 원고에 쓰지 않으며, 표의 비행에서도 치우침의 방향이 같다는 근거로 남긴다.
