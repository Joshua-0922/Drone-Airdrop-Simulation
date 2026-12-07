---
date: 2026-12-07
tags: [experiment, evaluation, seeds, selection-bias, ablation, baselines, hover-drop, constant-bias, rmr, l0, bootstrap, local, r1]
status: completed
type: experiment
wandb_run: "none (local eval)"
---

# exp_066 — r1 추가 실험: 표 III 행·기준선의 새 seed 재평가, 정지 낙하 규칙 수정, 상수 편향 행

관련: [[research/paper_revision/11_advisor_review_plan_r1]] (4.2, 4.3, 4.5절, 6.1절 R4·R5) · [[research/time_accuracy_tradeoff_and_bias_check]] · [[research/paper_revision/27_r1_results_and_next_experiments]] · [[research/paper_revision/22_student_revision_plan_r1]] · [[research/paper_revision/23_ablation_intervals]] · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] · [[experiments/exp_058_s2r_rmr_part_ablations]] · [[experiments/training_history]] · [[00_index]]

## 목적

지도교수 r1 검토(11번)의 리뷰어 제출 조건 가운데 다음을 채운다.

1. **R5 / 4.5절** — 표 III(학습 목표·주입 경로·추정기·학습 기록 수)의 모든 행을 방법 선택에 쓰지 않은 새 평가 seed {6000, 7000, 8000}, 같은 기계(로컬)에서 다시 평가한다. 잔차 가중치는 그대로(평가만).
2. **4.5절 1항** — 표 II의 규칙 기준선(정지 낙하, 등속 통과 1.0 / 1.5 / 2.5 m/s)을 새 seed로 평가한다.
3. **R4 / 4.2절** — 정지 낙하 두 팔(정지 낙하, 바람 보정 정지 낙하)의 판정 문턱을 검증 seed 1000에서 다시 고르고, 새 seed로 평가한다(코드 수정 없음, 인자만).
4. **4.3절** — 상수 편향 보정 행: 정책별 고정 보정 벡터를 잔차와 같은 주입 경로로 넣는 인자를 `play.py`에 추가하고, $s \in \{0, 1\}$ × 정책 3 × 새 seed 3으로 평가한다.

## 조건 (공통)

- exp_065와 같은 실행 사본(`~/yoonho_ws/isaac_verify_restore/tmp/rebuild`), 같은 기계(로컬 RTX 5070 Ti), 같은 조건: 외란 세기 $s$(`--dr_scale`) 1.0(상수 편향 행은 0도), 목표 지점 거리 18–22 m, 평가 seed당 200 에피소드, `--paired_eval`.
- 기반 정책(L0): 학습 seed 1·2·4, exp_065와 같은 체크포인트. 기준 팔(L0 단독, L0 + RMR)의 $s=1$ 새 seed 값은 `out/m4/eval/`을 재사용한다(같은 기계에서 결정론적임을 exp_065에서 확인).
- 스크립트: `~/yoonho_ws/isaac_verify_restore/out/r1exp/r1_run.sh` (단계 `regr`, `dry`, `abl`, `truew`, `base`, `hoverval`, `hoverfinal`, `const`, `const0`). 결과 JSON: `~/yoonho_ws/isaac_verify_restore/out/r1exp/eval/`.
- GPU 규칙: 평가 전마다 여유 메모리 4.5 GiB 이상을 기다리고(exp_065의 `wait_gpu`), 한 번에 평가 1개.

## 평가한 팔과 명령

| 표 | 행(내부 이름) | 가중치·인자 |
|---|---|---|
| III 학습 목표 | 상수 편향 보정(`CONST`) | `--const_residual ALONG LEFT` (아래 4절의 정책별 벡터, 진행 방향 좌표) |
| III 학습 목표 | 정책 착지 오차 = L0 + RMR(`HAND`) | `abl9/fit/<s>/mlp_gi.pt` — `out/m4/eval` 재사용 |
| III 학습 목표 | 바람 표류 × 1 / × 0.5 (`DRIFT_g1`, `DRIFT_g0.5`) | `abl10/fit/<s>/drift.pt`, `--sl_gain 1 / 0.5` |
| III 학습 목표(참조) | 참 바람 표류 × 이득(`TRUEW`, 배치 불가) | `--wind_residual_true --wind_gain g`; $g$는 검증 seed 1000(`out/windreg/val_tables.md`)에서 정책별 CEP50 최소: seed 1 0.5(0.279), seed 2 0.5(0.238), seed 4 0.75(0.261, 0.5는 0.272) |
| III 주입 경로 | 관측만 / 낙하 판정만 (`OBSPATH`, `GATE`) | `mlp_gi.pt` + `--residual_path obs / gate` |
| III 추정기 | 순간 관측 MLP(`OBS`) / GRU(`GRU`) | `abl9/fit/<s>/mlp_obs.pt` / `grus8/<s>/res_gru_S.pt`(GRU는 `out/m4/eval` 재사용) |
| III 학습 기록 수 | 300 / 1000 (`N300`, `N1000`) | `abl10/fit/<s>/N300.pt`, `N1000.pt` |
| II 규칙 기준선 | 정지 낙하(`T0`), 등속 통과 1.0 / 1.5 / 2.5 m/s(`T2v*`), 바람 보정 정지 낙하(`HW`) | `baseline_drop.py --arm hover / argmin --pass_speed V / hoverwind --release_alt 5.3` (`out/run_rule_final.sh`와 같은 인자) |
| II 수정 정지 낙하 | `T0fix_r*_v*`, `HWfix_r*_v*` | 위 + `--hover_radius R --hover_speed V` (3절에서 선택) |

모든 학습 팔: `il.sh -p play.py --policy <CK> --paired_eval --dr_scale <s> --marker_dist 18 22 --seed <S> --headless --episodes 200 --num_envs 200 --out-json <f> <팔 인자>`.

## 1. 코드 변경과 회귀 확인

- `isaac_lab/play.py`에 `--const_residual ALONG LEFT`(기본값 None)와 `--const_residual_frame {track, world}`(기본 track)를 추가했다. 보정 벡터는 RMR과 **같은 경로**(행동 5:7 채널, `residual.scale`(= oracle_scale 2.0)로 나눈 뒤 ±1 포화, `--residual_path` 적용)로 들어간다. track 좌표는 매 정책 스텝의 **현재 수평 속도 방향**(진행, 왼쪽 횡)이며, 0.5 m/s 미만이면 기체가 유지하는 접근 방위(`_yaw_ref`)를 쓴다. 다른 잔차 인자와 함께 쓰면 종료한다. JSON `meta`에 벡터·좌표계·주입 경로를 기록한다.
- 잔차가 더해지는 좌표계 확인: `task_env._ccip`가 `nominal + residual_action × scale`을 **세계 좌표**(환경 원점 기준 ENU)에서 더한다(`task_env.py:770–772`). 접근 방위가 ±30°로 무작위이므로(`heading_range_deg`), 세계 좌표의 고정 벡터 대신 진행 방향 좌표의 벡터를 매 스텝 세계 좌표로 돌려 넣는다.
- 단위시험: 새 파일 `isaac_lab/tests/test_const_residual.py`(7개; 좌표 변환이 벡터 계산에 쓴 사영의 역변환인지, 노름 보존, 저속 시 방위 대체, 인자 기본값 None). 실행 사본에서 `il.sh -p -m pytest tests -p no:cacheprovider -q` → **134 passed**.
- 실행 사본 반영: 실행 사본 `tmp/rebuild`는 이름 변경 전 사본(모듈 `drone_airdrop`)이어서 저장소 `play.py`(모듈 `drone_airdrop`)를 그대로 복사하면 import가 깨진다. 그래서 저장소 변경분만 담은 패치(`out/r1exp/const_residual_play.patch`)를 실행 사본 `play.py`에 `patch`로 적용했다(다른 파일은 건드리지 않음, 적용 전 사본 `out/r1exp/play.py.rebuild_before`). 적용 후 두 파일의 차이는 모듈 이름 줄뿐이다. 테스트 파일은 `cp`.
- 회귀 확인(기본값에서 기존 동작 불변): 고친 `play.py`로 L0 단독과 L0 + RMR을 seed 1, 평가 seed 6000에서 다시 돌려 `out/m4/eval`의 같은 칸과 **에피소드 배열 전체가 비트 단위로 같음**을 확인했다(`REGR_*`).
- dry-run: 상수 편향 팔, seed 1, 평가 seed 6000, 50 에피소드 — 정상 종료, meta 기록 확인(CEP50 0.327).

## 2. 정지 낙하 판정 문턱 선택 (검증 seed 1000, 결과를 보기 전에 정한 규칙)

규칙(11번 4.2절): 격자 수평 속도 문턱 {0.1, 0.2, 0.3} m/s × 반경 {0.3, 0.5} m. **배달률이 현재 팔(0.8 m, 0.6 m/s)보다 2 %p 이상 떨어지지 않는 조합** 가운데 착지 오차 중앙값이 가장 작은 것. "2 %p 이상 떨어지지 않는"은 하락폭 < 2.0 %p로 읽었다(200 에피소드에서 4개 이상 줄면 탈락). 낙하 순간 수평 속도 중앙값이 0.15 m/s 이하가 아니면 이름을 "근접 저속 낙하"로 바꾼다.

| 설정 | 정지 낙하 배달률 % | CEP50 m | 낙하 속도 중앙값 m/s | 바람 보정 정지 낙하 배달률 % | CEP50 m | 낙하 속도 중앙값 m/s |
|---|---|---|---|---|---|---|
| 현재 (0.8 m, 0.6 m/s) | 89.5 | 0.508 | 0.52 | 89.5 | 0.507 | 0.54 |
| 0.3 m, 0.1 m/s | 85.5 (탈락) | 0.313 | 0.09 | 84.5 (탈락) | 0.208 | 0.09 |
| 0.5 m, 0.1 m/s | 87.0 (탈락) | 0.359 | 0.08 | **88.0** | **0.279** | 0.09 |
| 0.3 m, 0.2 m/s | 85.0 (탈락) | 0.327 | 0.15 | 85.5 (탈락) | 0.233 | 0.17 |
| 0.5 m, 0.2 m/s | 89.0 | 0.369 | 0.17 | 89.0 | 0.344 | 0.17 |
| 0.3 m, 0.3 m/s | **88.0** | **0.350** | 0.21 | 87.5 (경계, 탈락) | 0.238 | 0.21 |
| 0.5 m, 0.3 m/s | 88.5 | 0.382 | 0.25 | 89.5 | 0.353 | 0.25 |

- **선택**: 정지 낙하 0.3 m, 0.3 m/s(낙하 속도 중앙값 0.21 m/s > 0.15 → 규칙상 이름은 "근접 저속 낙하"). 바람 보정 정지 낙하 0.5 m, 0.1 m/s(0.09 m/s → "정지" 이름 유지 가능).
- 경계 해석의 영향: 하락폭 2.0 %p를 허용으로 읽었다면 바람 보정 팔은 0.3 m, 0.3 m/s(0.238 m)가 선택되었을 것이다. 정지 낙하 팔의 선택은 어느 해석에서도 같다.
- 배달 실패가 늘어나는 이유: 문턱을 조일수록 정지에 걸리는 시간이 늘어 배달 시간 평균이 8.2 s → 9.9–11.9 s로 길어지고, 시간 초과(13 → 14–20개)와 자세 종료(8 → 8–13개)가 늘었다. "진짜로 멈춘 뒤 낙하"는 이 시뮬레이션의 에피소드 시간 한도 안에서 배달률을 잃는다.
- 보충 행(규칙으로 고르지 않음): 정지 낙하 팔을 바람 보정 팔과 같은 문턱(0.5 m, 0.1 m/s, 낙하 속도 0.08 m/s)으로도 새 seed에서 평가해, "정지" 이름을 쓸 수 있는 정지 낙하 행의 값을 함께 둔다.
- 바람 보정 정지 낙하(`hoverwind`)는 다른 세션의 팔이다. 지도교수 지시대로 결과 디렉터리를 `out/r1exp/`로 분리했고, 그 세션의 기존 결과(`out/final/HW_*`, 0.8 m·0.6 m/s 판정)도 같은 문제(정지하지 않고 0.54 m/s로 낙하)를 가진다는 사실을 이 노트와 `00_process.md`에 적어 전달한다.

## 진행 기록 (평가 하나마다 자동 추가)

- 09:54:27 `REGR_L0_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.364, CEP90 0.766, release v_xy med 2.17, 32 s
- 09:54:59 `REGR_HAND_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.217, CEP90 0.502, release v_xy med 2.16, 32 s
- 09:55:37 `DRY_CONST_s1_dr1.0_s6000.json`: landed 50/50, CEP50 0.327, CEP90 0.587, release v_xy med 2.27, 38 s
- 09:56:43 `VAL_hover_r0.8_v0.6_s1000.json`: landed 179/200, CEP50 0.508, CEP90 0.966, release v_xy med 0.52, 58 s
- 09:57:41 `VAL_hover_r0.3_v0.1_s1000.json`: landed 171/200, CEP50 0.313, CEP90 0.878, release v_xy med 0.09, 58 s
- 09:58:38 `VAL_hover_r0.5_v0.1_s1000.json`: landed 174/200, CEP50 0.359, CEP90 0.876, release v_xy med 0.08, 57 s
- 09:59:36 `VAL_hover_r0.3_v0.2_s1000.json`: landed 170/200, CEP50 0.327, CEP90 0.805, release v_xy med 0.15, 58 s
- 10:00:35 `VAL_hover_r0.5_v0.2_s1000.json`: landed 178/200, CEP50 0.369, CEP90 0.846, release v_xy med 0.17, 58 s
- 10:01:34 `VAL_hover_r0.3_v0.3_s1000.json`: landed 176/200, CEP50 0.350, CEP90 0.782, release v_xy med 0.21, 59 s
- 10:02:35 `VAL_hover_r0.5_v0.3_s1000.json`: landed 177/200, CEP50 0.382, CEP90 0.875, release v_xy med 0.25, 61 s
- 10:03:52 `VAL_hoverwind_r0.8_v0.6_s1000.json`: landed 179/200, CEP50 0.507, CEP90 0.846, release v_xy med 0.54, 77 s
- 10:05:06 `VAL_hoverwind_r0.3_v0.1_s1000.json`: landed 169/200, CEP50 0.208, CEP90 0.309, release v_xy med 0.09, 74 s
- 10:06:21 `VAL_hoverwind_r0.5_v0.1_s1000.json`: landed 176/200, CEP50 0.279, CEP90 0.478, release v_xy med 0.09, 75 s
- 10:07:38 `VAL_hoverwind_r0.3_v0.2_s1000.json`: landed 171/200, CEP50 0.233, CEP90 0.383, release v_xy med 0.17, 77 s
- 10:08:54 `VAL_hoverwind_r0.5_v0.2_s1000.json`: landed 178/200, CEP50 0.344, CEP90 0.538, release v_xy med 0.18, 76 s
- 10:10:11 `VAL_hoverwind_r0.3_v0.3_s1000.json`: landed 175/200, CEP50 0.238, CEP90 0.448, release v_xy med 0.21, 77 s
- 10:11:28 `VAL_hoverwind_r0.5_v0.3_s1000.json`: landed 179/200, CEP50 0.353, CEP90 0.571, release v_xy med 0.25, 77 s
- 10:12:01 `DRIFT_g1_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.431, CEP90 0.906, release v_xy med 2.29, 33 s
- 10:12:44 `DRIFT_g0.5_s1_dr1.0_s6000.json`: landed 192/200, CEP50 0.287, CEP90 0.742, release v_xy med 2.22, 43 s
- 10:13:20 `GATE_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.322, CEP90 0.738, release v_xy med 2.20, 36 s
- 10:14:00 `OBSPATH_s1_dr1.0_s6000.json`: landed 192/200, CEP50 0.203, CEP90 0.529, release v_xy med 2.15, 40 s
- 10:14:43 `OBS_s1_dr1.0_s6000.json`: landed 192/200, CEP50 0.279, CEP90 0.642, release v_xy med 2.15, 43 s
- 10:15:31 `N300_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.284, CEP90 0.650, release v_xy med 2.17, 48 s
- 10:16:10 `N1000_s1_dr1.0_s6000.json`: landed 192/200, CEP50 0.237, CEP90 0.489, release v_xy med 2.16, 39 s
- 10:16:46 `DRIFT_g1_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.318, CEP90 0.661, release v_xy med 2.70, 36 s
- 11:31:53 `DRIFT_g0.5_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.254, CEP90 0.562, release v_xy med 2.67, 4507 s
- 11:32:05 `GATE_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.301, CEP90 0.784, release v_xy med 2.63, 12 s
- 11:32:16 `OBSPATH_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.197, CEP90 0.469, release v_xy med 2.64, 11 s
- 11:32:28 `OBS_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.264, CEP90 0.592, release v_xy med 2.62, 12 s
- 11:32:39 `N300_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.264, CEP90 0.635, release v_xy med 2.66, 11 s
- 11:32:56 `N1000_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.219, CEP90 0.452, release v_xy med 2.66, 17 s
- 11:33:08 `DRIFT_g1_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.336, CEP90 0.750, release v_xy med 2.60, 12 s
- 11:33:26 `DRIFT_g0.5_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.254, CEP90 0.630, release v_xy med 2.58, 18 s
- 11:33:43 `GATE_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.358, CEP90 0.837, release v_xy med 2.59, 17 s
- 11:33:55 `OBSPATH_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.211, CEP90 0.479, release v_xy med 2.52, 12 s
- 11:34:13 `OBS_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.287, CEP90 0.641, release v_xy med 2.59, 18 s
- 11:34:31 `N300_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.280, CEP90 0.638, release v_xy med 2.57, 18 s
- 11:34:42 `N1000_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.236, CEP90 0.485, release v_xy med 2.57, 11 s
- 11:35:02 `DRIFT_g1_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.443, CEP90 0.891, release v_xy med 2.32, 20 s
- 11:35:21 `DRIFT_g0.5_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.295, CEP90 0.596, release v_xy med 2.28, 19 s
- 11:35:34 `GATE_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.319, CEP90 0.665, release v_xy med 2.23, 13 s
- 11:35:53 `OBSPATH_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.213, CEP90 0.445, release v_xy med 2.20, 19 s
- 11:36:06 `OBS_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.292, CEP90 0.533, release v_xy med 2.27, 13 s
- 11:36:21 `N300_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.274, CEP90 0.570, release v_xy med 2.24, 15 s
- 11:36:36 `N1000_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.231, CEP90 0.465, release v_xy med 2.23, 15 s
- 11:36:50 `DRIFT_g1_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.309, CEP90 0.704, release v_xy med 2.69, 14 s
- 11:37:04 `DRIFT_g0.5_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.233, CEP90 0.506, release v_xy med 2.69, 14 s
- 11:37:15 `GATE_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.323, CEP90 0.700, release v_xy med 2.65, 10 s
- 11:37:26 `OBSPATH_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.211, CEP90 0.434, release v_xy med 2.63, 11 s
- 11:37:43 `OBS_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.271, CEP90 0.562, release v_xy med 2.67, 17 s
- 11:38:02 `N300_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.257, CEP90 0.640, release v_xy med 2.69, 19 s
- 11:38:18 `N1000_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.217, CEP90 0.466, release v_xy med 2.66, 16 s
- 11:38:31 `DRIFT_g1_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.361, CEP90 0.791, release v_xy med 2.67, 13 s
- 11:38:42 `DRIFT_g0.5_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.274, CEP90 0.525, release v_xy med 2.66, 11 s
- 11:38:56 `GATE_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.375, CEP90 0.814, release v_xy med 2.62, 14 s
- 11:39:07 `OBSPATH_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.236, CEP90 0.443, release v_xy med 2.60, 11 s
- 11:39:17 `OBS_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.293, CEP90 0.572, release v_xy med 2.64, 10 s
- 11:39:28 `N300_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.257, CEP90 0.602, release v_xy med 2.60, 11 s
- 11:39:38 `N1000_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.223, CEP90 0.466, release v_xy med 2.65, 10 s
- 11:39:48 `DRIFT_g1_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.391, CEP90 0.870, release v_xy med 2.26, 10 s
- 11:39:59 `DRIFT_g0.5_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.278, CEP90 0.653, release v_xy med 2.26, 11 s
- 11:40:10 `GATE_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.316, CEP90 0.876, release v_xy med 2.19, 11 s
- 11:40:21 `OBSPATH_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.232, CEP90 0.476, release v_xy med 2.16, 11 s
- 11:40:31 `OBS_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.264, CEP90 0.673, release v_xy med 2.22, 10 s
- 11:40:42 `N300_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.289, CEP90 0.658, release v_xy med 2.21, 11 s
- 11:40:53 `N1000_s1_dr1.0_s8000.json`: landed 191/200, CEP50 0.228, CEP90 0.492, release v_xy med 2.20, 11 s
- 11:41:04 `DRIFT_g1_s2_dr1.0_s8000.json`: landed 198/200, CEP50 0.313, CEP90 0.635, release v_xy med 2.69, 11 s
- 11:41:13 `DRIFT_g0.5_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.295, CEP90 0.592, release v_xy med 2.67, 9 s
- 11:41:23 `GATE_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.341, CEP90 0.956, release v_xy med 2.62, 10 s
- 11:41:33 `OBSPATH_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.227, CEP90 0.494, release v_xy med 2.60, 10 s
- 11:41:43 `OBS_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.305, CEP90 0.744, release v_xy med 2.64, 10 s
- 11:41:53 `N300_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.274, CEP90 0.644, release v_xy med 2.68, 10 s
- 11:42:02 `N1000_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.219, CEP90 0.527, release v_xy med 2.67, 9 s
- 11:42:12 `DRIFT_g1_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.303, CEP90 0.707, release v_xy med 2.65, 9 s
- 11:42:22 `DRIFT_g0.5_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.280, CEP90 0.584, release v_xy med 2.63, 10 s
- 11:42:32 `GATE_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.375, CEP90 0.976, release v_xy med 2.57, 10 s
- 11:42:42 `OBSPATH_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.234, CEP90 0.558, release v_xy med 2.56, 10 s
- 11:42:52 `OBS_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.295, CEP90 0.669, release v_xy med 2.59, 10 s
- 11:43:02 `N300_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.283, CEP90 0.652, release v_xy med 2.61, 10 s
- 11:43:12 `N1000_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.216, CEP90 0.550, release v_xy med 2.61, 10 s
- 11:43:23 `TRUEW_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.266, CEP90 0.639, release v_xy med 2.23, 11 s
- 11:43:35 `TRUEW_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.231, CEP90 0.567, release v_xy med 2.67, 12 s
- 11:43:47 `TRUEW_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.258, CEP90 0.556, release v_xy med 2.60, 12 s
- 11:43:59 `TRUEW_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.274, CEP90 0.555, release v_xy med 2.28, 12 s
- 11:44:11 `TRUEW_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.229, CEP90 0.490, release v_xy med 2.68, 12 s
- 11:44:23 `TRUEW_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.276, CEP90 0.560, release v_xy med 2.64, 12 s
- 11:44:35 `TRUEW_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.270, CEP90 0.611, release v_xy med 2.23, 12 s
- 11:44:46 `TRUEW_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.258, CEP90 0.601, release v_xy med 2.67, 11 s
- 11:44:57 `TRUEW_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.268, CEP90 0.569, release v_xy med 2.66, 11 s
- 11:45:12 `T0_dr1.0_s6000.json`: landed 183/200, CEP50 0.492, CEP90 0.962, release v_xy med 0.52, 15 s
- 11:45:28 `T2v1.0_dr1.0_s6000.json`: landed 183/200, CEP50 0.379, CEP90 0.970, release v_xy med 0.97, 16 s
- 11:45:44 `T2v1.5_dr1.0_s6000.json`: landed 184/200, CEP50 0.398, CEP90 0.869, release v_xy med 1.54, 16 s
- 11:46:00 `T2v2.5_dr1.0_s6000.json`: landed 185/200, CEP50 0.807, CEP90 1.404, release v_xy med 2.70, 16 s
- 11:46:15 `T0_dr1.0_s7000.json`: landed 182/200, CEP50 0.479, CEP90 0.959, release v_xy med 0.52, 15 s
- 11:46:31 `T2v1.0_dr1.0_s7000.json`: landed 182/200, CEP50 0.424, CEP90 0.942, release v_xy med 0.96, 16 s
- 11:46:46 `T2v1.5_dr1.0_s7000.json`: landed 182/200, CEP50 0.408, CEP90 1.063, release v_xy med 1.53, 15 s
- 11:47:02 `T2v2.5_dr1.0_s7000.json`: landed 183/200, CEP50 0.894, CEP90 1.490, release v_xy med 2.68, 16 s
- 11:47:18 `T0_dr1.0_s8000.json`: landed 182/200, CEP50 0.502, CEP90 0.948, release v_xy med 0.52, 16 s
- 11:47:33 `T2v1.0_dr1.0_s8000.json`: landed 181/200, CEP50 0.379, CEP90 0.754, release v_xy med 0.95, 15 s
- 11:47:49 `T2v1.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.364, CEP90 0.931, release v_xy med 1.57, 16 s
- 11:48:05 `T2v2.5_dr1.0_s8000.json`: landed 182/200, CEP50 0.650, CEP90 1.436, release v_xy med 2.74, 16 s
- 11:48:15 `CONST_s1_dr1.0_s6000.json`: landed 191/200, CEP50 0.350, CEP90 0.742, release v_xy med 2.27, 10 s
- 11:48:26 `CONST_s2_dr1.0_s6000.json`: landed 197/200, CEP50 0.332, CEP90 0.864, release v_xy med 2.65, 11 s
- 11:48:36 `CONST_s4_dr1.0_s6000.json`: landed 197/200, CEP50 0.350, CEP90 0.888, release v_xy med 2.59, 10 s
- 11:48:47 `CONST_s1_dr1.0_s7000.json`: landed 192/200, CEP50 0.320, CEP90 0.647, release v_xy med 2.26, 11 s
- 11:48:57 `CONST_s2_dr1.0_s7000.json`: landed 198/200, CEP50 0.379, CEP90 0.717, release v_xy med 2.65, 10 s
- 11:49:07 `CONST_s4_dr1.0_s7000.json`: landed 197/200, CEP50 0.392, CEP90 0.773, release v_xy med 2.62, 10 s
- 11:49:18 `CONST_s1_dr1.0_s8000.json`: landed 192/200, CEP50 0.334, CEP90 0.823, release v_xy med 2.21, 11 s
- 11:49:28 `CONST_s2_dr1.0_s8000.json`: landed 199/200, CEP50 0.366, CEP90 1.001, release v_xy med 2.63, 10 s
- 11:49:38 `CONST_s4_dr1.0_s8000.json`: landed 200/200, CEP50 0.413, CEP90 1.010, release v_xy med 2.57, 10 s
- 11:49:47 `L0_s1_dr0_s6000.json`: landed 196/200, CEP50 0.193, CEP90 0.332, release v_xy med 2.20, 9 s
- 11:49:57 `HAND_s1_dr0_s6000.json`: landed 196/200, CEP50 0.149, CEP90 0.287, release v_xy med 2.15, 10 s
- 11:50:07 `CONST_s1_dr0_s6000.json`: landed 196/200, CEP50 0.199, CEP90 0.370, release v_xy med 2.20, 10 s
- 11:50:18 `L0_s2_dr0_s6000.json`: landed 197/200, CEP50 0.172, CEP90 0.313, release v_xy med 2.69, 11 s
- 11:50:29 `HAND_s2_dr0_s6000.json`: landed 197/200, CEP50 0.153, CEP90 0.273, release v_xy med 2.67, 11 s
- 11:50:41 `CONST_s2_dr0_s6000.json`: landed 197/200, CEP50 0.153, CEP90 0.313, release v_xy med 2.69, 12 s
- 11:50:51 `L0_s4_dr0_s6000.json`: landed 200/200, CEP50 0.160, CEP90 0.342, release v_xy med 2.62, 10 s
- 11:51:01 `HAND_s4_dr0_s6000.json`: landed 200/200, CEP50 0.169, CEP90 0.294, release v_xy med 2.65, 10 s
- 11:51:12 `CONST_s4_dr0_s6000.json`: landed 200/200, CEP50 0.177, CEP90 0.357, release v_xy med 2.65, 11 s
- 11:51:25 `L0_s1_dr0_s7000.json`: landed 193/200, CEP50 0.181, CEP90 0.414, release v_xy med 2.22, 13 s
- 11:51:35 `HAND_s1_dr0_s7000.json`: landed 192/200, CEP50 0.170, CEP90 0.299, release v_xy med 2.23, 10 s
- 11:51:46 `CONST_s1_dr0_s7000.json`: landed 193/200, CEP50 0.189, CEP90 0.347, release v_xy med 2.25, 11 s
- 11:51:57 `L0_s2_dr0_s7000.json`: landed 198/200, CEP50 0.210, CEP90 0.413, release v_xy med 2.67, 11 s
- 11:52:08 `HAND_s2_dr0_s7000.json`: landed 198/200, CEP50 0.149, CEP90 0.307, release v_xy med 2.70, 11 s
- 11:52:19 `CONST_s2_dr0_s7000.json`: landed 198/200, CEP50 0.190, CEP90 0.397, release v_xy med 2.69, 11 s
- 11:52:29 `L0_s4_dr0_s7000.json`: landed 197/200, CEP50 0.176, CEP90 0.380, release v_xy med 2.60, 10 s
- 11:52:39 `HAND_s4_dr0_s7000.json`: landed 198/200, CEP50 0.161, CEP90 0.324, release v_xy med 2.63, 10 s
- 11:52:49 `CONST_s4_dr0_s7000.json`: landed 197/200, CEP50 0.208, CEP90 0.397, release v_xy med 2.64, 9 s
- 11:53:00 `L0_s1_dr0_s8000.json`: landed 194/200, CEP50 0.188, CEP90 0.382, release v_xy med 2.23, 11 s
- 11:53:11 `HAND_s1_dr0_s8000.json`: landed 194/200, CEP50 0.154, CEP90 0.313, release v_xy med 2.25, 11 s
- 11:53:22 `CONST_s1_dr0_s8000.json`: landed 194/200, CEP50 0.192, CEP90 0.371, release v_xy med 2.25, 11 s
- 11:53:32 `L0_s2_dr0_s8000.json`: landed 198/200, CEP50 0.189, CEP90 0.350, release v_xy med 2.67, 10 s
- 11:53:42 `HAND_s2_dr0_s8000.json`: landed 198/200, CEP50 0.153, CEP90 0.296, release v_xy med 2.67, 10 s
- 11:53:51 `CONST_s2_dr0_s8000.json`: landed 198/200, CEP50 0.184, CEP90 0.322, release v_xy med 2.70, 9 s
- 11:54:02 `L0_s4_dr0_s8000.json`: landed 199/200, CEP50 0.208, CEP90 0.371, release v_xy med 2.63, 11 s
- 11:54:12 `HAND_s4_dr0_s8000.json`: landed 199/200, CEP50 0.164, CEP90 0.299, release v_xy med 2.63, 10 s
- 11:54:22 `CONST_s4_dr0_s8000.json`: landed 199/200, CEP50 0.191, CEP90 0.354, release v_xy med 2.63, 10 s
- 11:54:50 `T0fix_r0.3_v0.3_dr1.0_s6000.json`: landed 180/200, CEP50 0.361, CEP90 0.976, release v_xy med 0.23, 15 s
- 11:55:10 `HWfix_r0.5_v0.1_dr1.0_s6000.json`: landed 179/200, CEP50 0.289, CEP90 0.472, release v_xy med 0.09, 20 s
- 11:55:31 `HW_dr1.0_s6000.json`: landed 183/200, CEP50 0.464, CEP90 0.756, release v_xy med 0.53, 21 s
- 11:55:46 `T0fix_r0.3_v0.3_dr1.0_s7000.json`: landed 178/200, CEP50 0.382, CEP90 0.933, release v_xy med 0.23, 15 s
- 11:56:06 `HWfix_r0.5_v0.1_dr1.0_s7000.json`: landed 178/200, CEP50 0.295, CEP90 0.477, release v_xy med 0.09, 20 s
- 11:56:26 `HW_dr1.0_s7000.json`: landed 182/200, CEP50 0.461, CEP90 0.807, release v_xy med 0.53, 20 s
- 11:56:42 `T0fix_r0.3_v0.3_dr1.0_s8000.json`: landed 176/200, CEP50 0.358, CEP90 0.869, release v_xy med 0.21, 16 s
- 11:57:02 `HWfix_r0.5_v0.1_dr1.0_s8000.json`: landed 181/200, CEP50 0.296, CEP90 0.469, release v_xy med 0.08, 20 s
- 11:57:23 `HW_dr1.0_s8000.json`: landed 182/200, CEP50 0.470, CEP90 0.763, release v_xy med 0.53, 21 s
- 11:57:38 `T0fix_r0.5_v0.1_dr1.0_s6000.json`: landed 182/200, CEP50 0.340, CEP90 0.821, release v_xy med 0.08, 15 s
- 11:57:53 `T0fix_r0.5_v0.1_dr1.0_s7000.json`: landed 179/200, CEP50 0.383, CEP90 0.929, release v_xy med 0.08, 15 s
- 11:58:08 `T0fix_r0.5_v0.1_dr1.0_s8000.json`: landed 178/200, CEP50 0.359, CEP90 0.741, release v_xy med 0.09, 15 s


> 진행 기록의 `DRIFT_g0.5_s2_dr1.0_s6000.json`(11:31:53, 4507 s)은 실행 상태 파일(`out/r1exp/status`)에 `FAIL`로 찍혔다. JSON은 기록이 끝난 뒤 Isaac 종료 단계에서 75분 멈춘 프로세스를 PM이 강제 종료한 것이어서 비정상 종료 코드가 남았을 뿐이고, JSON은 200 에피소드가 모두 정상이다(`summary.episodes` = 200, 집계 스크립트의 시나리오 식별값 검사 통과). 집계에 그대로 넣었다.

## 결과 JSON과 집계

- 평가 JSON 162개(바람 보정 정지 낙하의 `*.windest.json` 13개 포함): 원본 `~/yoonho_ws/isaac_verify_restore/out/r1exp/eval/`, 저장소 사본 `paper/data/r1_ext/r1exp/eval/`. L0·RMR·GRU의 $s=1$ 새 seed 값은 `paper/data/m4_fresh/eval/`(exp_065)을 재사용했다.
- 집계: `paper/data/r1_ext/agg_r1_ext.py` → `agg_r1_ext.md`, `r1_ext_stats.json`. 쌍 부트스트랩 10,000회(시나리오 600개 재표집, 정책 seed 3개를 한 묶음으로), 난수 seed 20261207(`abl_ci/ablation_ci.py`와 같음), 백분위 95% 구간. 2단계(정책 seed → 시나리오) 2,000회. 실행 약 40 s(CPU).
  ```bash
  ~/yoonho_ws/env_isaaclab/bin/python paper/data/r1_ext/agg_r1_ext.py > paper/data/r1_ext/agg_r1_ext.md
  ```
- 이전 에이전트의 `r1exp/r1_agg.py`(5,000회, 원 실행 경로를 읽음)와 `r1exp/r1_stats.json`(L0·RMR·GRU 세 팔만 집계된 중간본)은 위 스크립트로 대체한다. 수치의 출처는 `r1_ext_stats.json`이다.
- 점검(집계 스크립트 C절): 학습 팔 15개 행 모두 시나리오 600개가 같은 목록이다. 고친 `play.py`의 회귀 확인 두 파일(`REGR_L0`, `REGR_HAND`, seed 6000)은 `m4_fresh`의 같은 칸과 착지 여부·착지 오차가 비트 단위로 같다(최대 차이 0). **규칙 기준선과 학습 팔의 공유 시나리오는 0 / 600**이다(기준선끼리는 600 / 600 일치). 따라서 기준선 대 학습 팔은 비쌍(독립 재표집)이다.

## 결과 1 — 표 III 행, $s=1$, 새 seed {6000, 7000, 8000}, 로컬 (쌍, 1800 에피소드)

모든 행의 배달률은 97.9–98.0%, 기반 정책 대비 배달률 차이는 −0.1 ~ +0.1 %p(구간 [−0.2, +0.2] 안), 배달 시간은 6.17–6.23 s이다. "대 RMR"은 (행 / RMR − 1), 즉 원고 표 III의 "제안 방법 대비"와 같은 방향이다.

| 묶음 | 행 | CEP50 m [95%] | CEP90 m | 대 L0 ΔCEP50 % | 대 RMR ΔCEP50 % | 2단계 대 L0 % | 구 seed 서버 CEP50 / 대 L0 % |
|---|---|---|---|---|---|---|---|
| — | 기반 정책(L0) | 0.347 [0.332, 0.374] | 0.866 | — | +62.9 [+55.1, +75.6] | — | 0.345 / — |
| — | **L0 + RMR(제안)** | **0.213 [0.203, 0.223]** | **0.475** | **−38.6 [−43.0, −35.5]** | — | −38.6 [−44.8, −33.5] | 0.212 / −38.7 |
| 학습 목표 | 상수 편향 보정(`CONST`) | 0.354 [0.334, 0.378] | 0.844 | +2.2 [−2.2, +5.5] (n.s.) | +66.4 [+57.7, +77.5] | +2.2 [−3.7, +7.7] | 없음 |
| 학습 목표 | 바람 표류 × 1 | 0.348 [0.335, 0.365] | 0.800 | +0.4 [−6.6, +6.7] (n.s.) | +63.5 [+56.4, +73.8] | +0.4 [−14.9, +22.5] | 0.367 / +6.2 |
| 학습 목표 | 바람 표류 × 0.5 | 0.274 [0.260, 0.286] | 0.600 | −20.9 [−26.2, −17.4] | +28.7 [+22.7, +35.1] | −20.9 [−30.0, −12.7] | 0.274 / −20.6 |
| 학습 목표(참조) | 참 바람 표류 × 정책별 이득(`TRUEW`, 배치 불가) | 0.261 [0.251, 0.273] | 0.574 | −24.6 [−29.7, −20.9] | +22.9 [+17.3, +29.4] | −24.6 [−32.1, −17.1] | 없음 |
| 주입 경로 | 관측 경로만 | 0.218 [0.209, 0.227] | 0.481 | −37.1 [−41.4, −33.9] | +2.5 [−0.4, +6.1] (n.s.) | −37.1 [−42.6, −32.5] | 0.224 / −35.2 |
| 주입 경로 | 낙하 판정 경로만 | 0.334 [0.317, 0.357] | 0.828 | −3.6 [−7.6, −1.8] | +57.0 [+48.4, +66.8] | −3.6 [−8.0, −0.8] | 0.325 / −5.9 |
| 추정기 | 순간 관측 MLP | 0.282 [0.270, 0.298] | 0.637 | −18.8 [−23.5, −14.2] | +32.3 [+26.7, +40.6] | −18.8 [−25.2, −12.8] | 0.285 / −17.5 |
| 추정기 | GRU(exp_065) | 0.237 [0.225, 0.249] | 0.509 | −31.5 [−36.2, −27.9] | +11.5 [+6.5, +17.2] | −31.5 [−38.7, −24.9] | 0.249 / −27.9 |
| 학습 기록 수 | 300 | 0.272 [0.259, 0.283] | 0.638 | −21.5 [−27.1, −17.6] | +27.8 [+21.8, +34.2] | −21.5 [−30.1, −13.3] | 0.274 / −20.5 |
| 학습 기록 수 | 1000 | 0.224 [0.215, 0.236] | 0.496 | −35.3 [−39.7, −31.8] | +5.4 [+1.2, +10.5] | −35.3 [−41.6, −29.5] | 0.235 / −32.1 |

(n.s.) = 95% 구간이 0을 포함. 나머지는 모두 0을 포함하지 않는다.

추가 비교(쌍):

| 비교 | ΔCEP50 | ΔCEP90 | 구 seed 서버 값(23번) |
|---|---|---|---|
| 바람 표류 × 0.5 − × 1 | −21.2% [−25.6, −18.0] | −25.0% [−30.6, −18.1] | −25.3% [−28.9, −21.5] |
| 학습 기록 1000 − 300 | −17.6% [−21.0, −13.4] | −22.3% [−25.9, −18.2] | −14.5% [−18.6, −10.0] |
| 관측 경로만 − GRU | −8.1% [−12.6, −3.2] | −5.5% [−10.0, −0.1] | −10.2% [−14.8, −5.7] |
| 참 바람 × 이득 − 바람 표류 × 0.5 | −4.6% [−7.9, −0.6] | −4.4% [−9.7, +0.7] | 없음 |
| 바람 표류 × 1의 90 백분위 대 L0 | — | −7.6% [−15.6, +1.2] (n.s.) | −11.6% [−20.5, −2.0] |

RMR 이득(L0 − 행의 CEP50 감소량)에 대한 몫: 관측 경로만 96.0% [90.9, 100.6](구 seed 91.0%), 낙하 판정만 9.3% [4.7, 18.6](구 15.1%), 상호작용 −0.007 m [−0.023, +0.001](0 포함), 바람 표류 × 0.5 54.3%, 참 바람 × 이득 63.6% [55.4, 72.5], GRU 81.7%, 순간 관측 MLP 48.6%, 학습 기록 300 55.8%, 1000 91.4%, **상수 편향 −5.6% [−14.5, +5.4]**.

묶음 안 순서(CEP50 작은 순)는 네 묶음 모두 구 seed 서버 표와 같다: 학습 목표 RMR < × 0.5 < × 1, 주입 경로 둘 다 < 관측만 < 낙하 판정만, 추정기 누적 평균 MLP < GRU < 순간 관측, 학습 기록 약 1950 < 1000 < 300. 12번 8절의 "순서가 바뀌면 논의" 조건에 해당하지 않는다.

정책 seed별(600 시나리오, 쌍; 전체 표는 `agg_r1_ext.md` A1): 상수 편향 대 L0는 +0.3 / +4.4 / +1.8%로 세 정책 모두 0을 포함한다. 바람 표류 × 1은 seed 1에서 +26.8% [+15.4, +41.8](나쁨), seed 2·4에서 −8.2% [−16.0, −0.3], −11.6% [−18.5, −3.0](좋음)으로 갈린다(구 seed에서는 seed 2·4가 0을 포함). 관측 경로만 대 RMR은 세 정책 모두 0을 포함한다(+0.7, +6.1, +4.9%). 학습 기록 1000 대 RMR은 seed 2만 유의(+9.7%).

## 결과 2 — 규칙 기준선(새 seed, 로컬)과 정지 낙하 규칙 수정

### 2.1 문턱 선택 (검증 seed 1000, 사전 규칙의 기계적 적용)

`agg_r1_ext.py` A4절이 2절의 규칙을 그대로 코드로 적용한 결과는 이전 에이전트의 손 선택과 같다.

| 팔 | 엄격한 해석(하락 < 2.0 %p) | 느슨한 해석(하락 ≤ 2.0 %p) | 이름 규칙(낙하 속도 중앙값 ≤ 0.15 m/s) |
|---|---|---|---|
| 정지 낙하 | 통과 {0.3 m·0.3, 0.5·0.2, 0.5·0.3} → **0.3 m, 0.3 m/s**(CEP50 0.350) | 같음 | 0.21 m/s → **"근접 저속 낙하"** |
| 바람 보정 정지 낙하 | 통과 {0.5·0.1, 0.5·0.2, 0.5·0.3} → **0.5 m, 0.1 m/s**(0.279) | 0.3 m·0.3 m/s(0.238, 하락 정확히 2.0 %p)가 통과해 그것이 선택됨 | 0.09 m/s → **"정지 낙하" 이름 유지** |

엄격한 해석을 2절에 적어 둔 대로 따른다. 느슨한 해석의 선택(0.3 m, 0.3 m/s)은 새 seed에서 평가하지 않았다(한계).

### 2.2 새 seed 결과 (3 seed × 200 = 600 에피소드, 기준선끼리 쌍, 학습 팔과 공유 시나리오 0)

| 팔 | 낙하 고도 m | 배달률 % | 배달 시간 s | CEP50 m [95%] | CEP90 m | ≤0.5 m % | 낙하 속도 중앙값 m/s | 시간 초과 / 자세 종료 | 대 RMR ΔCEP50 %(비쌍) |
|---|---|---|---|---|---|---|---|---|---|
| 정지 낙하, 기존 판정(0.8 m, 0.6 m/s) = 근접 저속 낙하 | 5.31 | 91.2 | 8.09 | 0.495 [0.460, 0.519] | 0.962 | 46.3 | 0.52 | 36 / 17 | +132.5 [+113.5, +149.5] |
| **수정 정지 낙하(0.3 m, 0.3 m/s) = 근접 저속 낙하** | 5.31 | 89.0 | 9.57 | **0.361 [0.341, 0.394]** | 0.914 | 59.7 | 0.22 | 46 / 20 | +69.8 [+58.6, +87.9] |
| (보충) 정지 낙하(0.5 m, 0.1 m/s) | 5.30 | 89.8 | 10.37 | 0.364 [0.332, 0.389] | 0.855 | 61.2 | 0.09 | 36 / 25 | +71.1 [+56.2, +86.8] |
| 등속 통과 1.0 m/s | 5.31 | 91.0 | 8.61 | 0.391 [0.357, 0.430] | 0.898 | 58.2 | 0.97 | 37 / 17 | +83.8 [+67.5, +105.4] |
| 등속 통과 1.5 m/s | 5.32 | 91.3 | 7.23 | 0.394 [0.354, 0.421] | 0.960 | 58.5 | 1.55 | 36 / 16 | +85.2 [+65.5, +102.0] |
| 등속 통과 2.5 m/s | 5.33 | 91.7 | 6.20 | 0.761 [0.701, 0.828] | 1.439 | 25.3 | 2.70 | 36 / 14 | +257.6 [+228.8, +294.4] |
| 바람 보정 정지 낙하, 기존 판정 | 5.31 | 91.2 | 7.99 | 0.464 [0.440, 0.485] | 0.766 | 52.0 | 0.53 | 36 / 17 | +117.9 [+104.4, +133.4] |
| **바람 보정 정지 낙하, 수정(0.5 m, 0.1 m/s)** | 5.31 | 89.7 | 10.36 | **0.291 [0.278, 0.306]** | **0.474** | 84.0 | 0.09 | 37 / 25 | +36.8 [+28.5, +47.6] |
| (참조) L0 + RMR, 새 seed | 6.04 | 97.9 | 6.18 | 0.213 [0.203, 0.223] | 0.475 | 89.4 | 2.53 | 0 / — | — |

수정 전후(쌍):

| 비교 | ΔCEP50 | ΔCEP90 | Δ배달률 | Δ배달 시간 |
|---|---|---|---|---|
| 수정 정지 낙하(0.3, 0.3) − 기존 | −26.9% [−31.0, −20.0] | −5.0% [−10.4, +1.3] | −2.2 %p [−3.5, −1.2] | +1.48 s [+1.32, +1.65] |
| 정지 낙하(0.5, 0.1) − 기존 | −26.4% [−32.3, −19.3] | −11.1% [−18.2, −5.7] | −1.3 %p [−2.3, −0.5] | +2.27 s [+2.17, +2.38] |
| 바람 보정 정지 낙하 수정 − 기존 | −37.2% [−41.1, −32.2] | −38.1% [−41.6, −35.6] | −1.5 %p [−2.5, −0.7] | +2.38 s [+2.26, +2.50] |
| 바람 보정 − 바람 없음(둘 다 0.5 m, 0.1 m/s) | −20.0% [−26.1, −12.3] | −44.6% [−48.7, −38.8] | −0.2 %p [−1.0, +0.7] | −0.00 s [−0.10, +0.11] |

기존 기준선의 새 seed 값은 구 seed 서버 값(0.489 / 0.401 / 0.419 / 0.746 m)과 같은 수준이다. 기준선의 미배달은 대부분 시간 초과(600 중 36–37개)이며 팔 사이에 거의 같다(구 seed의 "같은 시나리오 약 30개" 관찰과 같은 성격).

## 결과 3 — 상수 편향 행과 "편향 보정이 아니다" 판정

보정 벡터(진행 방향 좌표, 진행 / 왼쪽 m): seed 1 (−0.0848, +0.0236), seed 2 (−0.0605, −0.0657), seed 4 (−0.0512, −0.0542). L0 단독 검증 seed 1000 덤프의 평균 착지 오차에서 구했고(`r1_run.sh`의 `CB`), 같은 벡터를 $s=0$에도 썼다.

| 조건 | L0 CEP50 | CONST CEP50 | RMR CEP50 | CONST − L0 | RMR − CONST | RMR − L0 |
|---|---|---|---|---|---|---|
| $s=1$ (쌍) | 0.347 | 0.354 | 0.213 | +2.2% [−2.2, +5.5] | −39.8% [−43.7, −36.6](대 RMR 행 +66.4% [+57.7, +77.5]의 단조 변환, 백분위 구간이므로 그대로 옮겨짐) | −38.6% [−43.0, −35.5] |
| $s=0$ (비쌍) | 0.186 [0.180, 0.193] | 0.188 [0.181, 0.192] | 0.158 [0.153, 0.164] | +0.8% [−4.2, +5.3] | −16.0% [−19.6, −11.6] | −15.3% [−19.5, −10.9] |

- $s=0$ 정책 seed별 CONST − L0: +1.8% [−4.2, +10.0], −6.7% [−12.6, +1.8], +6.5% [−3.9, +15.7]. 모두 0을 포함한다. 같은 조건의 RMR − L0는 −16.7, −20.3, −8.5%로 모두 유의하다.
- 90 백분위도 상수 편향은 L0와 구별되지 않는다($s=1$ −2.6% [−5.7, +1.3], $s=0$ −2.3% [−8.3, +5.2]).
- **판정(20번 M3 2단계의 사전 기준: "상수 편향 행이 L0와 구별되지 않으면 '편향 보정이 아니다'를 쓴다"): 충족.** 정책별 평균 착지 오차를 같은 주입 경로로 빼는 보정은 $s=0$과 $s=1$ 어느 쪽에서도 기반 정책과 구별되지 않고, RMR 이득에 대한 몫은 −5.6% [−14.5, +5.4]이다. $s=0$에서 RMR이 얻는 15.3%의 이득도 상수 보정으로는 재현되지 않는다(RMR − CONST −16.0%). 따라서 "잔차는 정책의 고정 편향을 빼는 것에 불과하다"는 설명은 닫힌 루프에서 기각된다. 다만 $s=0$의 이득이 무엇을 고치는지는 여전히 분리하지 않았다(11번 W2의 가설 격하는 유지).

## 해석

1. **표 III의 결론은 새 seed에서 유지된다.** 네 묶음의 순서가 모두 같고, 행별 기반 정책 대비 변화가 구 seed 서버 값과 1–3 %p 안에서 같다. 방법 선택에 쓴 seed에서 결정한 학습 목표·추정기 순서는 선택에 쓰지 않은 seed에서도 재현되었다.
2. **바뀐 수치 네 가지는 원고 문장을 고쳐야 한다.** (가) 바람 표류 × 1의 90 백분위 감소(구 −11.6%, 유의)가 새 seed에서 −7.6% [−15.6, +1.2]로 0을 포함한다. 11번 3.2절이 V-C에 쓰라고 한 "전량 보정은 꼬리는 줄인다"는 새 seed 표에서는 쓰지 않는다. (나) 관측 경로만 − 전체(구 +5.7%, 유의)가 +2.5% [−0.4, +6.1]로 0을 포함한다. 관측 경로의 몫은 96.0%로 오히려 커졌다. (다) × 0.5 − × 1의 차이는 25.3%에서 21.2%로, 낙하 판정만의 몫은 15.1%에서 9.3%로 줄었다. (라) GRU 대 RMR 격차는 exp_065대로 +17.6%에서 +11.5%로 줄었다.
3. **참 바람을 알고 이득을 정책마다 맞춰도(배치 불가) RMR보다 22.9% 크다.** 바람 표류 × 0.5(추정기가 학습한 것)보다는 4.6% 작다. 학습 목표를 정책이 남긴 착지 오차로 두는 것의 이점이 바람 추정 오차만으로 설명되지 않는다는 뜻이며, 12번 7.2절의 "참조 행이 잔차보다 작으면 V-C 문장을 좁힌다"는 경우에 해당하지 않는다.
4. **상수 편향 보정은 이득이 없다(결과 3).** 리뷰어 규칙 M6의 "더 단순한 대안" 가운데 남아 있던 것이 닫힌 루프로 답해졌다.
5. **정지 낙하 기준선은 "진짜로 멈추면" 오차가 26–37% 줄지만 배달 시간이 1.5–2.4 s 늘고 배달률이 1.3–2.2 %p 준다.** 수정한 바람 보정 정지 낙하(0.291 m, 10.36 s)는 바람을 추정하지 않는 기준선 가운데 어느 것보다 작고 90 백분위는 RMR과 같은 수준(0.474 대 0.475 m)이지만, 중앙값은 RMR보다 37% 크고 배달에 4.2 s 더 걸린다(비쌍). 정지 낙하 계열은 정확도를 시간으로 산다는 그림이 새 seed에서 정량화되었다.

## 한계

- 규칙 기준선과 학습 팔은 같은 평가 seed에서도 공유 시나리오가 0개라 비쌍이다(M2 (1)). 규칙 팔은 참 상태를 읽고 5.3 m에서 낙하한다(학습 팔 6.04 m).
- 바람 보정 정지 낙하의 문턱 선택은 경계 해석에 따라 달라진다. 느슨한 해석의 선택(0.3 m, 0.3 m/s)은 새 seed에서 평가하지 않았다.
- 수정 정지 낙하의 배달률 하락은 검증 seed에서 1.5 %p였으나 새 seed에서는 2.2 %p이다. 규칙은 검증 seed에서만 적용했다.
- 상수 편향 벡터는 $s=1$ 검증 덤프의 평균이며 $s=0$에도 같은 벡터를 썼다. $s=0$ 전용 벡터는 시험하지 않았다(벡터 크기 0.05–0.09 m는 $s=0$ CEP50 0.19 m보다 작다).
- 표 III에서 다시 학습한 행의 구간에는 잔차 학습 seed의 변동이 들어 있지 않다(23번 7.3절과 같음). 정책 seed는 3개이다.
- 모든 수치는 로컬 RTX 5070 Ti 한 기계의 값이다. 같은 기계에서는 결정론적이다(회귀 확인).

## 실행 시간

평가 149회(JSON 162개 가운데 13개는 바람 추정 기록 `*.windest.json`): 회귀·dry-run 3회 09:54–09:56, 검증 격자 14회 09:56–10:11(57–77 s/회, 다른 세션과 GPU 공유), 나머지 132회 10:12–11:58. 10:16:46–11:31:53에 한 평가가 종료 단계에서 75분 멈췄다. 그 뒤 GPU를 혼자 쓴 구간은 9–21 s/회(Isaac 기동 포함)였다. 집계 CPU 약 40 s.

## 관련 노트

[[research/time_accuracy_tradeoff_and_bias_check]] · [[research/paper_revision/27_r1_results_and_next_experiments]] · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] · [[research/paper_revision/23_ablation_intervals]] · [[research/paper_revision/11_advisor_review_plan_r1]] · [[experiments/training_history]] · [[00_index]]
