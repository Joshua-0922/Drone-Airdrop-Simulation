---
date: 2026-12-08
tags: [experiment, sim2sim, gazebo, px4, ros2, sitl, rmr, fine-tune, reproduction, local]
status: running
type: experiment
wandb_run: "none (local SITL)"
---

# exp_074 — 두 번째 시뮬레이터(PX4 SITL + Gazebo)를 이 컴퓨터에서 저장소 파일로 다시 구축해 PX4 v1.16.2로 재실행

> **한 줄.** (결과 뒤 작성)

관련: [[experiments/exp_063_sitl_rmr_gazebo_px4_matrix]] (원 정합 플랜트 실행) · [[experiments/exp_064_sitl_rmr_finetune_drag_mismatch]] (원 기본 항력 실행) · [[experiments/exp_062_sitl_rmr_port_prep]] (이식·상수 대조) · [[experiments/exp_043_gazebo_px4_sim2sim]] · [[research/paper_revision/34_local_reproduction_plan]] (D-가) · [[errors/err_20261208_px4_1162_topic_airframe_rename]] · [[research/rl_rules]] (Rule 47, 48) · [[experiments/training_history]] · [[00_index]]

## 0. 원 프로토콜 (서버 실행, 11-29 ~ 11-30) — 이번 실행이 따르는 정의

| 항목 | 원 실행 | 출처 |
|---|---|---|
| 환경 | 서버 호스트의 SITL 컨테이너: PX4 **v1.15.4** SITL, Gazebo Harmonic, **ROS 2 Humble**(`run_drag_mismatch_finetune.sh:9`의 `/opt/ros/humble`). 미세조정·배포 변환은 Isaac 컨테이너 | exp_063 설정, 34번 계획 |
| 기체 | `gazebo_models/x500_drop`(질량 1.7955 kg, 관성 (0.020, 0.020, 0.025), 팔 ±0.159 m, 최대 1066 rad/s = 38.9 N, 로터 시정수 상승 0.08 / 하강 0.12 s, 기체 항력 0.06 Hydrodynamics), airframe `4020_gz_x500_drop`(`MPC_Z_VEL_MAX_DN` 1.5, 기울기 35°, `MPC_THR_HOVER` 0.50, 자세·각속도 이득은 PX4 기본) | exp_062 4절 |
| 화물 | `payload_drop` 0.1 kg, Ø10 × 6 cm, 항력 0.005(Hydrodynamics, 축별 $u\lvert u\rvert$), 장착 −0.14 m, 분리 = 판정 0.0813 s 뒤 DetachableJoint 해제(고정 지연). Isaac 예측기는 노름형 $\lvert v\rvert v$, 화물 항력 ±20% 무작위화 — SITL은 무작위화 없음(화물 항력 모형 불일치는 한계로 기록, 수 cm 추정) | exp_043 4·7절, exp_062 |
| 바람 | 에피소드 시작 4 s 뒤 `/ocean_current`에 한 번 발행하는 수평 **일정풍**(기체·화물 Hydrodynamics가 상대 기류로 사용), 돌풍 없음 | `run_gazebo_eval.py` 머리말 |
| 정책 | 기반 정책 `l0_s2r7` seed 1 `model_1000.pt`(26→256→256→7), 잔차 `abl9/fit/s1/mlp_gi.pt`(38→128→128→2), numpy 노드 10 Hz, 상태 = Gazebo 참값(`gz_truth`), `use_sim_time` | exp_062 1절 |
| 회전자 항력 | 정합 플랜트 = `rotorDragCoefficient` 0(저장소 값), 기본 항력 플랜트 = 8.06428e-05(Gazebo x500 기본; Isaac에 없는 선형 항력 약 0.24 N/(m/s)) | exp_063 재실행 원인, exp_064 |
| 시나리오 | 무작위: `random.Random(seed)`, 방위 U[−30, 30]°, 속도 U[2, 6] m/s, 고도 U[6, 8] m, 거리 U[18, 22] m, 횡 U[−3, 3] m, 일정풍 U[0, 6] m/s 임의 방향. 미세조정 기록 seed 7(100개), 평가 seed 8(50개). 고정 6개: S1 직선, S2 좌 20°·3 m/s, S3 우 25°·5 m/s, W1 옆바람 3, W2 맞바람 4, W3 뒷바람 3 m/s | `run_gazebo_eval.py` |
| 미세조정 | 기록 = seed 7 시나리오 100개의 기반 정책 단독 비행, 앞에서부터 N회(파일 이름 순), 출발 = 학습 시뮬레이터 잔차, Adam 1e-4·전체 배치 100 스텝(`isaac_lab/_gz_finetune.py`), 정답 = 착지점 − 목표 지점(에피소드마다 상수), 화물이 붙어 있는 프레임 → `_export_deploy.py`로 노드 npz | exp_063 미세조정 절차 |
| 비행 구성 (772회) | 정합: 기록 100 + 평가 50 × {기반, 잔차, 미세조정 20, 100} = 300 · 기본 항력: 기록 100 + 평가 50 × {기반, 잔차, 미세조정 20, 50, 100} = 350 · 고정 6 × 5회 × {근접 저속 낙하 T0, 등속 통과 T2, 기반, 잔차} = 120 (정합) · 순항 피치 S1 × 2 플랜트 = 2 | 34번 계획 D-가 |
| 지표 | 착지 오차(착지점과 목표 지점의 수평 거리) 중앙값(CEP50), 90 백분위(CEP90), 평균, RMS, ≤ 0.5 m 비율, 평균 편차 (x, y) | exp_063, exp_064 |
| 통계 | 시나리오 50개 단위 짝 재표집 5000회, 백분위 95% 구간. 변화율 = 중앙값(팔) / 중앙값(기반) − 1, 평균 차, "작은 수" = 기반보다 착지 오차가 작은 시나리오 수 | exp_063 결과 B 각주 |
| 부록 A | 미세조정 기록 100회에 잔차를 그대로 적용한 결정계수(서버 정합 0.351, 기본 항력 −0.064), 순항 피치(S1 조건 4.0 m/s·7 m: 기본 항력 5.97°, 정합 3.15°, Isaac 약 2.9°) | exp_063, exp_064 |

## 1. v1.15.4 → v1.16.2 차이와 이번에 한 조치

| 항목 | v1.15.4 (원 실행) | v1.16.2 (이번) | 조치 |
|---|---|---|---|
| uXRCE-DDS 토픽 | `/fmu/out/vehicle_status` | 메시지 판 번호가 붙어 `/fmu/out/vehicle_status_v1`(VehicleStatus 메시지 판 1) | `drone_controller_node.py`, `drop_mission_node.py`가 두 토픽을 모두 구독(구독만 추가, v1.15.4에서도 동작). 없으면 노드가 PX4 연결을 못 보고 시동 대기에 머문다 → [[errors/err_20261208_px4_1162_topic_airframe_rename]] |
| px4_msgs | release/1.15 | release/1.16(`VehicleStatus.msg`가 PX4 트리의 `msg/versioned/VehicleStatus.msg`와 같음을 `build_sitl.sh`가 확인) | 이 컴퓨터의 `~/yoonho_ws/ros2_ws/install` 사용 |
| airframe 번호 | `4020_gz_x500_drop` | v1.16.2의 4020은 `4020_gz_tiltrotor` | 저장소 파일 `gazebo_models/px4_airframes/4020_gz_x500_drop`를 **내용 그대로** PX4 etc 사본에 `4900_gz_x500_drop`로 설치(rcS는 이름 끝 `_gz_x500_drop`으로 찾는다; 번호 충돌만 피함). PX4 소스 트리는 건드리지 않음 |
| 제어 매개변수 기본값 | — | `git diff v1.15.4 v1.16.2`(mc_pos/att/rate_control): 새 `MC_YAW_TQ_CUTOFF` 2 Hz(요 토크 저역 통과, 루프에 영향), 새 `MPC_VEL_LP`·`MPC_VEL_NF_FRQ`(기본 0 = 꺼짐). 속도 PID·자세·각속도 이득 기본값은 같음 | 그대로(학습 시뮬레이터도 v1.16 요 토크 필터를 넣었으므로(03절) 오히려 맞춰짐) |
| 모터 시정수 (Rule 48) | 모델 파일 값 상승 0.08 / 하강 0.12 s | 같음 — 시정수는 PX4가 아니라 Gazebo 모터 플러그인(`model.sdf`)에 있으므로 판과 무관 | 변경 없음(저장소 값 그대로 확인) |
| GZBridge 시계 | gz `/world/<w>/clock`으로 PX4 시계 설정, lockstep 스케줄러 | 같은 방식(`GZBridge::clockCallback`이 매 메시지마다 `CLOCK_MONOTONIC` 설정), 로그 `lockstep_scheduler setting initial absolute time` | 2절 lockstep 확인 |
| ROS 2 | Humble(컨테이너) | **Jazzy**(이 컴퓨터, `/opt/ros/jazzy`) | 원고 09절의 "ROS 2 Jazzy" 표기가 이번 실행과 맞게 됨 |
| Gazebo | Harmonic(판 미기록) | Harmonic, `gz sim` 8.15.0 | — |

경로 수정(동작 불변, 기본값 = 원 컨테이너 경로): `drop_eval.launch.py`는 `DROP_PX4_DIR`, `DROP_PX4_ETC`, `DROP_PX4_ROOTFS`, `DROP_GZ_MODELS`, `DROP_PX4_LOG`, `run_gazebo_eval.py`는 `DROP_GZ_MODELS`, `DROP_POLICY_PKG`를 환경변수로 받는다(설정하지 않으면 원래 `/opt/PX4-Autopilot`, `/workspace/...`). `run_gazebo_eval.py`에는 결과 JSON에 `wall_to_result_s`(실시간 비율 계산용) 한 필드만 더했다. 플랜트 전환은 원 실행처럼 저장소 `model.sdf`를 `sed`로 바꾸지 않고, `build_sitl.sh`가 만든 두 모델 사본(`models/match`, `models/drag`; `rotorDragCoefficient`만 다름)을 `DROP_GZ_MODELS`로 고른다(원 실행의 `git pull --autostash` 사고(exp_064 한계) 같은 일이 생기지 않음).

## 2. 구축과 정합·lockstep 확인 (12-08 08:20 – 09:10)

**구축 결과.** `scripts/sitl/build_sitl.sh`(저장소 파일만 사용, 출력은 `~/yoonho_ws/isaac_verify_restore/out/sitl/`): PX4 **v1.16.2**(54f0455ffc, `px4_sitl_default`, 깨끗한 트리에서 증분 빌드 "no work to do"), Gazebo Harmonic **gz sim 8.15.0**, ROS 2 **Jazzy**, MicroXRCEAgent, px4_msgs release/1.16, colcon 2 패키지(`drop_policy`, `drone_controller`), numpy 코어 단위시험 13 통과. 환경은 `source scripts/sitl/env.sh`(ROS_DOMAIN_ID 77, GZ_PARTITION `drop_sitl`, localhost 한정).

**모델 파일.** `_export_deploy.py`(CPU, Isaac 실행 없이 venv torch)로 복원 가중치(`l0_s2r7` seed 1 `model_1000.pt` + `abl9/fit/s1/mlp_gi.pt`)에서 만든 `models_base.npz`는 저장소 `ros2_ws/src/drop_policy/models/drop_policy_models.npz`와 공통 배열 42개가 전부 같다(차 0; 저장소 파일에는 GRU·재생 자료가 더 있음).

**미세조정 경로 점검.** 서버 원 기록(복원본 `tmp/gz_ft_data`, `tmp/gzd_data`, 각 100회)에 이 컴퓨터의 `_gz_finetune.py`를 돌리면 결정계수 **0.351 / −0.064**, 보류 비행 RMS(N = 20) 0.449/0.357/0.368, 0.489/0.478/0.368 — exp_063·064의 값과 소수 셋째 자리까지 같다. 미세조정 코드·출발 가중치는 서버와 같다.

**첫 시험 비행(정합 플랜트, 원 launch).** S1 직선 L0 0.613 m, T0 0.045 m(서버 고정 시나리오 결과 A: L0 S1 중앙값 0.309, 범위 상한 0.618 / T0 0.076). 이어서 아래 부하 시험에서 S1 L0 3 + 3회, T0 6회, W2 맞바람 T0 0.37–0.42 m(서버 0.374), L0 0.13–0.18 m(서버 0.281). 착지 24 / 24, 장착 오프셋 정지 비행 −0.1400 m, 인수인계 순항 피치(ULog) 3.52°(서버 정합 3.15°). L0 반복 간 차이가 크다(S1 0.18–0.61 m) — 서버도 "L0 반복 간 표준편차 0.05–0.35 m"였다(exp_063 결과 3).

**lockstep 판정(코드 근거).**
- PX4 SITL은 lockstep 스케줄러로 돈다(PX4 콘솔 `lockstep_scheduler setting initial absolute time`, 바이너리 문자열 `Running in lockstep mode`; 보드 설정에 NOLOCKSTEP 없음). `GZBridge::clockCallback`이 gz `/world/drop_world/clock` 메시지마다 `CLOCK_MONOTONIC`을 시뮬 시각으로 맞춘다 → PX4 제어 루프는 Gazebo 시각에 묶인다(v1.15.4도 같은 구조).
- **Gazebo는 PX4·ROS를 기다리지 않는다.** 월드 `real_time_factor 1`, `max_step_size 0.004`(250 Hz)로 자유 진행하고 PX4 모터 명령과의 손 맞춤이 없다. 정책·제어 노드는 `/clock` 브리지로 `use_sim_time`이지만 상태·명령은 DDS로 오가므로 시뮬 시각 기준 지연이 CPU 상황에 따라 달라질 수 있다. 즉 **완전한 lockstep이 아니다**(PX4만 Gazebo 시계에 종속). 같은 시나리오 반복의 L0 차이(위)가 이 비결정성의 크기다.

**lockstep 판정(측정, `scripts/sitl/lockstep_check.sh`).** S1·W2 × {L0, T0} × 3회를 유휴와 전 코어 부하(바쁜 루프 8개, nice 0)에서 비행.

| 조건 | 실시간 비율(시뮬 s / 벽시계 s) | S1 T0 | W2 T0 | S1 L0 | W2 L0 |
|---|---|---|---|---|---|
| 원 launch(바람 1회 발행), 유휴 | 0.92–0.95 | 0.043–0.057 | 0.386–0.418 (배달 11.9–12.2 s) | 0.23–0.49 | 0.04–0.21 |
| 원 launch, 부하 | 0.91–0.94 | 0.039–0.058 | **0.048, 0.043**, 0.403 (배달 **9.0, 8.9**, 11.9 s) | 0.26–0.83 | 0.34–0.70 |
| 바람 수정 launch, 유휴 | 0.92–0.94 | 0.033–0.045 | 0.370–0.418 | 0.22–0.29 | 0.13–0.18 |
| 바람 수정 launch, 부하 | 0.91–0.94 | 0.038–0.056 | 0.397–0.409 | 0.18–0.37 | 0.14–0.35 |

- 실시간 비율은 부하와 무관하게 약 0.93이다(8코어에서 gz가 제 몫을 받음). T0(결정적에 가까운 규칙)는 바람이 들어간 경우 유휴·부하 차이가 반복 간 차이 안이다.
- **부하에서 맞바람이 빠진 비행이 나왔다.** 원 launch는 시작 4 s에 `gz topic -p`로 바람을 **한 번** 발행한다. 부하에서 W2 T0 3회 중 2회가 무풍 S1과 같은 오차·배달 시간(0.04 m, 8.9–9.0 s)이었다 = 바람 없이 비행. L0 W2의 부하 결과(0.34–0.70 m, 투하 속도 1.2–2.2 m/s)도 같은 원인으로 보인다.
- 수정 뒤(아래) 24회 모두 구독자 2개(기체·화물 Hydrodynamics)를 첫 확인에서 찾았으므로 구독자가 늦게 생긴 것이 아니라 **수명이 짧은 발행자 1회가 gz-transport 연결 전에 끝나는 경쟁**이 원인이다.
- **서버 원 실행에도 같은 일이 있었던 것으로 보인다.** 복원본 첫 실행(`tmp/gz_eval_exp062`, 기본 항력)의 W2 T2 5회: 0.113 m·배달 6.98 s(1회) 대 0.498–0.559 m(4회); S1 T2는 0.11–0.14 m. exp_063이 적은 "W2의 T2만 반복 간 표준편차 0.25 m"가 이 1회다. 규칙 팔 바람 비행 60회 중 확인 가능한 손실은 이 1회(서버는 exp_060 학습 2개와 CPU를 나눠 썼다). 무작위 시나리오의 학습 팔 비행은 손실 여부를 결과만으로 가릴 수 없으므로 **서버 표의 값에 바람이 빠진 비행이 소수 섞였을 가능성**이 있다(한계로 기록).

**수정(ros2_ws 최소 변경).** `drop_eval.launch.py`의 바람 발행: 구독자 2개를 확인(최대 30 s)한 뒤 같은 값을 0.5 s 간격으로 3번 발행하고 `WIND_SET x=.. y=.. subscribers=N checks=k`를 launch 로그에 남긴다. 일정풍이므로 반복 발행은 같은 상태를 다시 쓸 뿐이고, 발행 시각(시작 4 s 이후, 이륙 전)은 원래와 같다. `agg_sitl.py`가 모든 비행의 로그에서 이 줄을 세어 단계별로 보고한다.

**결론(2번 항목).** PX4는 Gazebo 시계에 lockstep으로 묶이고 실시간 비율은 부하에 둔감하지만, Gazebo–ROS 경로는 lockstep이 아니어서 L0 비행은 같은 조건에서도 반복마다 달라진다(비결정성은 서버와 같은 수준). CPU 부하가 결과를 바꾼 경로는 바람 1회 발행의 손실이었고, 수정 뒤에는 부하·유휴 결과가 반복 간 차이 안에서 같다. 본 실행은 GPU 잠금(`out/gpu.lock`)을 잡지 않고, 렌더링 없는 서버 모드(`gz sim -s -r --headless-rendering`, 카메라 없음)로 돈다.
