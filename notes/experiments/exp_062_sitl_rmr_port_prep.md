---
date: 2026-11-28
tags: [experiment, sim2sim, sim2real, gazebo, px4, ros2, deployment, rmr, audit]
status: in-progress
type: experiment
wandb_run: none
---

# exp_062 — Gazebo + PX4 SITL 재실행 준비: 새 L0 + RMR을 ROS 2 패키지로 이식, 상수·수식 전수 대조

> **한 줄.** `ros2_ws/src/drop_policy`를 새 플랜트의 L0(`l0_s2r7` seed 1, `model_1000`)와 RMR(`mlp_gi.pt`)로 교체하고,
> 코어의 상수·수식을 현재 Isaac 코드와 대조해 불일치 9건을 고쳤다. numpy 포팅은 torch 원본과 실제 Isaac 에피소드 55개
> (3216 스텝)에서 일치한다(행동 3.8e-6, RMR 2.1e-6 m). **Gazebo·PX4는 이번에 실행하지 않았다** — 기체 모델·airframe 수정과
> 노드 변경은 비행으로 확인되지 않은 상태이며, 실행 명령과 점검 순서만 준비했다.

관련: [[experiments/exp_043_gazebo_px4_sim2sim]] (이전 플랜트 12/12 착지) · [[research/paper_outline_v6]] §IV-B 실험 2 ·
[[experiments/exp_057_s2r_rmr_cross_injection]] (RMR은 L0 seed별) · [[research/sim2real_hardware_f450]] · [[experiments/training_history]]

## 1. 사용한 모델과 값의 출처
| 항목 | 값 |
|---|---|
| L0 | `isaac-verify:/tmp/l0_s2r7/logs/drone_airdrop_ppo/2026-11-23_12-11-18_l0_s2r7_s1/model_1000.pt` (seed 1, 결과로 고른 것이 아니라 첫 seed). actor 26 → 256 → 256 → 7, ELU, 관측 정규화 없음(체크포인트 키로 확인) |
| RMR | `isaac-verify:/tmp/abl9/fit/s1/mlp_gi.pt` — 입력 38(관측 26 + 누적 평균 10 + 속도 변화 평균 2) → 128 → 128 → 2, ELU, `mu`·`sd` 버퍼 |
| GRU(ablation, 선택) | `isaac-verify:/tmp/grus8/s1/res_gru_S.pt` |
| 학습 명령 | `train.py --task_env --no_residual --dr_scale 1.0 --num_envs 2048 --max_iterations 2000 --seed 1 --l0_std_fix` (`_l0_s2r_run.sh`). **실행 폴더에 `params/env.yaml`이 없다**(`git/` 폴더도 비어 있음). 따라서 값은 cfg 기본값 + 위 플래그로 판단했고, 학습 로그(`control mass=1.899kg max_thrust=38.93N`, actor 구조)와 11-28 덤프의 `consts`(지연 0.0813, 장착 −0.14, 착지면 0.10, g 9.81)로 교차 확인했다 |
| 코드 동일성 | repo `isaac_lab/`의 `task_env.py`·`drone_airdrop_env.py`·`math_utils.py`·`play.py`·`baseline_drop.py`는 컨테이너 `/tmp/rebuild`와 md5가 같다 |

## 2. 대조표 (코어·노드 대 현재 Isaac)
| # | 상수·수식 | 이전 값(패키지) | 현재 Isaac 값 | 출처 | 수정 |
|---|---|---|---|---|---|
| 1 | 투하 지연 공칭(예측기 전파 + 노드 대기) | 0.22 s | 0.0813 s | `drone_airdrop_env.py:385`, `:1421` | ✅ |
| 2 | 게이트 고도 하한 | 3.0 m | 5.0 m | `task_env.py:132` | ✅ |
| 3 | 게이트 수직 속도 | \|vz\| ≤ 3.0 | \|vz\| ≤ 0.5 m/s | `task_env.py:135` | ✅ |
| 4 | 하강 명령 하한 | 없음(−3 m/s까지) | `vz_cmd ≥ −1.5 m/s` (정규화 행동과 `prev_action`은 그대로) | `drone_airdrop_env.py:120`, `task_env.py:798` | ✅ |
| 5 | 관측의 남은 시간 채널 분모 | 300 스텝 | 200 스텝(20 s) | `task_env.py:581`, `:892`; 덤프 확인(채널 20 − (1 − k/200) 평균 −1e-5, /300이면 −0.052) | ✅ |
| 6 | 표적 인식 시점 | 반경 7 m 진입 즉시 | 진입 후 검출 지연 U[0.076, 0.110] s 경과 뒤(10 Hz에서 71%는 1스텝, 29%는 2스텝 뒤) | `drone_airdrop_env.py:585`, `task_env.py:859–861` | ✅ 공칭 0.093 s(1스텝)로 재현 |
| 7 | 잔차 모델 | GRU 26 → 64 → 2 | RMR(누적 평균 10 + 속도 변화 2 → MLP). 누적은 handoff에서 초기화 | `play.py:453–505`, `math_utils.py:356–380`, `_fit_sl_residual.py:208` | ✅ `RMRResidual` 추가, GRU는 선택 |
| 8 | 미션 노드 에피소드 제한 시간 | 30 s | 20 s | `task_env.py:581` | ✅ |
| 9 | 정책 구간의 yaw | PX4에 yaw = NaN, yaw 속도만 | handoff 방위 유지(P 2.8) + yaw 속도 앞먹임 | `drone_airdrop_env.py:1743–1750`, `task_env.py:980` | ✅ `drone_controller`가 `/drone/cmd/yaw`를 받은 뒤에는 속도 모드에서도 yaw 설정값 유지. **비행 미확인** |
| 10 | handoff 고도·속도·거리(시험 환경, 노드 기본값) | 고도 9–11 m | 고도 6–8 m, 속도 2–6 m/s, 거리 18–22 m, 방위 ±30°, 측방 ±3 m | `task_env.py:77–101` | ✅ 시험 환경 6.5–7.5 m, 노드 기본 7 m |
| — | 행동 스케일 4/3/3/1, rate limit 0.2, LPF α 0.4(20 Hz) | 같음 | 같음 | `drone_airdrop_env.py:117–124` | 변경 없음 |
| — | 게이트 반경 1.5, 고도 상한 8, 속도 5, 기울기 0.35, 각속도 4.0 | 같음 | 같음 | `task_env.py:124–137` | 변경 없음 |
| — | 인식 반경 7 m | 같음 | 같음 | `task_env.py:264` | 변경 없음 |
| — | 장착 −0.14, 착지면 0 + 0.10, 예측기 항력 0.07, g 9.81 | 같음 | 같음 | `drone_airdrop_env.py:748–760`, `:463`, `:449` | 변경 없음 |
| — | 잔차 주입: `clip(d / 2.0, ±1) × 2.0`, 계수 1, 평활 없음 | 같음(±2 m) | 같음(`--sl_residual`만 사용, `--sl_ema` 1.0·`--sl_gain` 1.0) | `play.py:604`, `:867`; `_a9_cross.sh:12` | 변경 없음 |
| — | 관측 26채널의 배치·스케일, 최초 교차 규칙(`d ≥ d_prev`, 초기 ∞), handoff 시 `prev_action = clip(순항 속도/스케일)` | 같음 | 같음 | `task_env.py:851–915`, `:840`, `:1006–1013` | 변경 없음 |
| — | 드롭 의도 임계 `action[4] > 0.5` | 같음 | 같음 | `task_env.py:779` | 변경 없음 |

재현하지 않은 것(의도적, SITL이 자체적으로 갖는 요소): 관측 잡음·편향, 행동 잡음, 명령 지연 0–20 ms·상태 지연 0–12 ms(ROS·uXRCE 경로의 실제 지연이 대신함),
Isaac의 실패 종료 조건(고도 3 m 미만, 각속도 3.8 rad/s 초과 등 — 노드에는 시간 초과만 있다).

## 3. 오프라인 검증 결과
실행: `isaac-verify`에서 `python.sh -m pytest test/test_policy_core.py` → **13 passed**.

| 시험 | 내용 | 결과 |
|---|---|---|
| 상수 = Isaac cfg | `_export_deploy.py`가 cfg 소스에서 읽은 27개 기본값(`cfg_*`)과 덤프의 실행 시 값(`replay_consts`)에 대해 코어 상수 단언 | 통과 |
| actor | 무작위 관측 32개 | 오차 < 1e-4 |
| RMR 연속열 | 40스텝 관측열, torch 경로(`tilt_channels` 누적)와 38채널 입력·출력 비교, 초기화 후 재현 | 입력 < 1e-5, 출력 최대 1.4e-6 m |
| GRU 연속열 | 같은 40스텝 | < 1e-4 |
| 공칭 착탄 예측 | 64개 상태, 현재 상수 | < 1e-3 m |
| **실제 Isaac 에피소드 재생** | 덤프 `v2_s1a.npz`의 8개 환경 슬롯 × 402스텝(에피소드 55개, 3216스텝, 초기화 포함) | actor 최대 3.8e-6, RMR 최대 2.1e-6 m |
| **관측 빌더 대 Isaac 관측** | 덤프의 참 상태로 numpy 관측을 만들어 덤프 관측과 비교(위치·속도·표적·플래그에 의존하는 15채널) | 채널별 평균 절대 오차 < 0.02(잡음 수준), 평균 편향 < 0.005 |
| 기준선·게이트 논리 | T2 지평선 최소 규칙, T0 정지 판정, 최초 교차 1회 발화, 고도 5 m·수직 속도 0.5 m/s 게이트, 검출 1스텝 지연, 하강 하한 | 통과 |
| 좌표 변환 | 기존 2건 | 통과 |

민감도 확인(상수를 일부러 틀리게 넣었을 때): 지연 0.22 → 관측 시험·예측 시험 모두 실패, 에피소드 300스텝 → 관측 시험 실패, 예측기 항력 0 → 둘 다 실패,
착지면 여유 0 → 예측 시험만 실패(관측 시험은 통과: 이 항의 영향이 잡음보다 작다).

운동학 연기 시험(1차 지연 속도 추종의 임시 플랜트, **Isaac·Gazebo 플랜트가 아님**): 5개 팔 × 3개 handoff 모두 게이트를 통과해 투하했다.
T0 고도 5.3 m·속도 0.57 m/s, T2 고도 5.3 m·속도 1.0 m/s, L0·RMR·GRU 고도 6.4–7.3 m·속도 1.3–1.8 m/s. 정확도 수치로는 의미가 없다.

**오프라인으로 확인하지 못한 것**
- 관측의 자세·각속도 채널(9–15)과 `prev_action` 채널(21–24): 덤프에 자세가 없어 관측 자체에서 되먹였다. 수식은 exp_043에서 검증한 것과 같고 이번에 바꾸지 않았다. GPU가 비면 `_trace_policy_obs.py --controller px4`로 한 에피소드를 기록해 대조할 수 있다(스크립트의 handoff 고도 주석은 이전 값).
- 닫힌 루프 거동 전체(PX4 + Gazebo 위에서의 비행·투하), 수정한 Gazebo 모델·airframe·`drone_controller` yaw 유지.
- SITL 컨테이너 내부(정지 상태라 `docker ps -a`·`docker inspect`·`docker cp`로만 확인): PX4 버전, 빌드 상태.

## 4. Gazebo 측 대조 (`gazebo_models/x500_drop`, `px4_airframes/4020_gz_x500_drop`)
| 항목 | Gazebo 이전 값 | Isaac 현재 값 | 출처 | 조치 |
|---|---|---|---|---|
| 기체 질량(화물 제외) | 2.066 kg (`model.sdf` base 2.0 + 로터 4 × 0.016 + 2 g) | 1.7955 kg | `drone_airdrop_env.py:261` | ✅ base 1.7292 kg → 합 1.7955 kg |
| 관성 | base (0.0217, 0.0217, 0.040) + 로터 | (0.020, 0.020, 0.025) (추정값) | `:263` | ✅ base (0.0181, 0.0181, 0.0217) → 로터 포함 합이 Isaac 값 |
| 로터 팔 | ±0.174 m (대각 0.246 m), PX4 `CA_ROTOR*` 0.13/0.22·0.13/0.20 | 0.225 m | `:278` | ✅ 모델·`CA_ROTOR*` 모두 ±0.159 m |
| 최대 추력 | 1116 rad/s → 42.6 N (T/W 2.0 @ 2.17 kg) | 38.9 N (T/W 2.09 @ 1.8955 kg) | `:273`, 학습 로그 | ✅ 1066 rad/s, `SIM_GZ_EC_MAX` 1066 |
| 로터 시정수 | 상승 0.08 / 하강 0.08 s | 상승 0.08 / 하강 0.12 s | `:526–527` | ✅ 하강 0.12 s |
| 하강 속도 한계 | `MPC_Z_VEL_MAX_DN` 3.0 | 1.5 m/s | `:120` | ✅ 1.5 |
| 요 모멘트 계수, 기체 항력, 기울기 한계, 화물(0.1 kg, Ø10 × 6 cm, 항력 0.005, 장착 −0.14 m) | 0.016, 0.06, 35°, 같음 | 같음 | `:279`, `:734`, `:277`, `:744–748` | 변경 없음 |
| 속도 PID, `MPC_THR_MIN` 0.12, `MPC_THR_XY_MARG` 0.3, `MC_YAW_P` 2.8, 각속도 한계 220°/s | PX4 기본값 | 같은 값 | `:528–533`, `:514`, `:188` | 변경 없음(기본값 유지) |
| **추력 곡선** | 추력 ∝ (ESC 명령)², `THR_MDL_FAC` 0, `MPC_THR_HOVER` 0.50, `SIM_GZ_EC_MIN` 150 | 추력이 명령에 선형, 호버 0.478 | `math_utils.py:890–933`, `drone_airdrop_env.py:1667` | ❓ **결정 필요** (아래 §6-1) |
| **자세·각속도 이득** | PX4 기본(`MC_ROLL_P` 6.5, `MC_ROLLRATE_P` 0.15) | 자세 P 4.5, 각속도 P는 보정값의 12/18 | `:515–516` | ❓ **결정 필요** (§6-2) |
| 투하 기구 지연 | DetachableJoint 즉시 분리 | 공칭 0.0813 s(실측 분포 재표집) | `:385`, `:411` | 노드가 0.0813 s 뒤 분리(고정값, 분포 없음) |
| 바람 | `/ocean_current` 한 번 발행하는 **일정풍** | 평균풍 0–6 m/s + Dryden 돌풍 | `:423–433` | ❓ 돌풍 미재현 (§6-3) |
| 항력 모형 | 축별 u\|u\| (Hydrodynamics) | 노름형 \|v\|v | exp_043 §4-5 | 한계로 기록(변경 없음) |
| PX4 버전 | SITL v1.15.4 (README·launch 기준) | 이식 기준 v1.15.4 속도 제어 + v1.16 요 토크 필터, 실기 v1.16.2 | `:513` | 한계로 기록 |

모델 이름과 메쉬는 x500 그대로 두었다(airframe 이름, 브리지 토픽을 바꾸지 않기 위해).

## 5. 기준선 T0·T2
ROS 노드에는 없었다. `policy_core.baseline_action`으로 추가했고 미션 노드 파라미터 `arm`으로 고른다.
`baseline_drop.py`의 `hover`·`argmin`과 같은 규칙이며, 논문 표를 낸 설정(`_b9_chain.sh`: T0 `--release_alt 5.3`, T2 `--pass_speed 1.0 --release_alt 5.3`)의 값을 쓴다:
접근 속도 4.0 m/s, 수평 P 0.6, 수직 P 0.8, 지평선 12스텝, 정지 판정 반경 0.8 m·속도 0.6 m/s. 기준선의 행동도 학습 정책과 같은 행동 처리와 같은 게이트·최초 교차 규칙을 지난다(Isaac과 동일).

## 6. 미결 사항
1. **추력 곡선과 호버 추력.** Gazebo 모터는 추력이 회전수의 제곱이고 PX4는 명령을 회전수에 선형으로 보낸다. 호버 명령은 약 0.64이고 호버 근처 수직 루프 이득이 Isaac(선형, 0.478)보다 크다. 선택지: (a) 그대로 두고 PX4 호버 추력 추정기에 맡긴다(exp_043과 같은 조건, 그때도 0.50은 실제 0.66과 달랐고 비행은 정상), (b) `THR_MDL_FAC 1` + `MPC_THR_HOVER` 재계산으로 선형화한다. 현재 파일은 (a).
2. **자세·각속도 이득.** Isaac은 로터 지연 80 ms 때문에 4.5 / 12로 낮췄다. Gazebo 모델도 80 ms이므로 PX4 기본 이득에서 진동할 수 있다. 선택지: (a) 기본값으로 연기 시험 후 판단, (b) `MC_ROLL_P`·`MC_PITCH_P` 4.5와 `MC_*RATE_P`를 12/18배로. Isaac의 이득 자체가 실기 측정 전 보정값이라는 점도 함께 결정해야 한다.
3. **돌풍.** 학습은 Dryden 돌풍을 포함하지만 SITL은 일정풍이다. 실험 2는 "고정 시험 환경"이므로 그대로 두어도 개요와는 맞는다. 돌풍을 넣으려면 `/ocean_current`를 주기적으로 발행하는 스크립트가 필요하다.
4. **RMR의 SITL 적합성.** RMR은 Isaac L0 seed 1의 착지 기록으로 적합했다. PX4·Gazebo에서의 L0 잔여 오차 분포가 다르면 이득이 줄거나 반대가 될 수 있다(exp_043에서 GRU가 나빠진 것과 같은 위험, Rule 47). 결과가 나쁘면 SITL L0 착지 기록으로 재적합하는 행을 추가할지 결정한다.
5. **표본 수.** 고정 조건·무작위성 없음이라 5회 반복의 분산은 시뮬레이터 타이밍에서만 나온다. 반복을 늘릴지, 조건을 흩뜨릴지 결정한다.
6. **시험 환경 변경.** 고도를 6.5–7.5 m로 낮췄고 뒷바람 환경은 직진 접근(이전은 좌 20°)으로 바꿨다. exp_043 수치와 환경이 달라 직접 비교가 되지 않는다.
7. **`drone_controller` 변경.** yaw 유지는 `/drone/cmd/yaw`를 발행하는 노드(현재 `drop_mission_node`뿐)에만 영향을 준다. 다른 노드 사용자가 확인할 필요가 있다.

## 7. 실행 방법 (GPU·CPU가 빌 때)
```bash
# 0) 오프라인 단위 테스트 (가벼움, isaac-verify)
docker exec -u 0 isaac-verify rm -rf /tmp/dp_test
docker cp ros2_ws/src/drop_policy isaac-verify:/tmp/dp_test
docker exec isaac-verify bash -c 'cd /tmp/dp_test && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /workspace/isaaclab/_isaac_sim/python.sh -m pytest test/test_policy_core.py -q -p no:cacheprovider'

# 1) 연기 시험: 1 에피소드 (컨테이너 시작 → airframe 복사 → 빌드 → 테스트 → 실행 → 집계)
cd /opt/drone-airdrop/Drone-Airdrop-Simulation/ros2_ws/src/drop_policy/scripts
REPS=1 ARMS=L0 bash run_sitl_matrix.sh --only S1_straight

# 2) 전체 행렬: 6 환경 × 5회 × {T0, T2, L0, RMR} = 120 에피소드, 결과는 /opt/drone-airdrop/gz_eval_exp062
bash run_sitl_matrix.sh
```
컨테이너 안에서 직접 실행하는 명령은 패키지 README에 있다. 결과 JSON(에피소드당 하나)에는 착지 오차(`impact_err`), 투하 판정 시점의 속도·고도·수직 속도
(`release_speed`·`release_alt`·`release_vz`), 배달 시간(`deliver_time_s`), 바람(`wind_enu`, `wind_steady`), 팔·시험 환경·반복 번호, 스텝별 기록(`trace`)이 들어간다.

점검 순서: (1) 연기 시험에서 이륙·호버가 안정적인지(질량·추력·팔 길이 변경), handoff 직전 고도·속도가 설정과 맞는지, 장착 오프셋 −0.14 m 유지, 분리·착지 감지.
(2) 로그의 `RELEASE decided` 고도가 5 m 이상, 수직 속도 0.5 m/s 이내인지. (3) T0·T2가 시간 안에 투하하는지. (4) 그다음 전체 행렬.

**소요 시간(추정).** exp_043 노트에는 에피소드당 벽시계 시간이 기록돼 있지 않다. 남아 있는 로그 하나에서 launch 시작부터 OFFBOARD 전환까지 약 10 s이고,
여기에 EKF·시동 대기 5 s 이상, 상승·정지 5–8 s, 순항 18 m 4–6 s, 정책 구간 6–9 s, 종료·정리 약 10 s를 더하면 에피소드당 약 45–60 s다.
120 에피소드에 약 1.5–2시간, 결과가 나오지 않는 에피소드는 240 s 뒤 넘어간다.

## 8. 바뀐 파일
| 파일 | 내용 |
|---|---|
| `isaac_lab/_export_deploy.py` | `--rmr`, `--gru`(선택), `--dump`(실제 에피소드 재생 자료), actor 구조를 체크포인트에서 읽음, cfg 기본값을 소스에서 읽어 `cfg_*`로 저장, RMR 연속열 골든 |
| `ros2_ws/src/drop_policy/drop_policy/policy_core.py` | 상수 수정, `RMRResidual`, `baseline_action`, `ARMS`, 검출 지연, 하강 하한 |
| `ros2_ws/src/drop_policy/drop_policy/drop_mission_node.py` | 파라미터 `arm`(이전 `use_residual` 대체), 기본 고도 7 m·제한 시간 20 s, 결과에 투하 속도·고도 |
| `ros2_ws/src/drop_policy/models/drop_policy_models.npz` | 새 L0 + RMR + GRU + 골든·재생 자료. 이전 파일은 `drop_policy_models_gru_oldplant.npz` |
| `ros2_ws/src/drop_policy/test/test_policy_core.py` | 5 → 13 시험 |
| `ros2_ws/src/drop_policy/scripts/run_gazebo_eval.py`, `agg_gazebo_eval.py`, `run_sitl_matrix.sh` | 팔 4개 × 반복, 에피소드별 JSON, 집계, 호스트 진입 스크립트 |
| `ros2_ws/src/drop_policy/README.md` | 갱신 |
| `gazebo_models/x500_drop/model.sdf`, `gazebo_models/px4_airframes/4020_gz_x500_drop` | F450 플랜트 값 |
| `ros2_ws/src/drone_controller/drone_controller/drone_controller_node.py` | 속도 모드 yaw 유지(한 줄) |
