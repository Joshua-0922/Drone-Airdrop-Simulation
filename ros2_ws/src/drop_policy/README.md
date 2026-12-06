# drop_policy — Isaac Lab 투하 정책의 ROS 2 배포 패키지 (Gazebo SITL 검증 → 실기)

Isaac Lab에서 학습한 비행 정책 L0(PPO)와 착탄점 보정 RMR(Running-Mean Residual)을 PX4 위에서 그대로 돌린다.
정책 출력은 **속도 명령**(`[vx, vy, vz, yaw_rate]`, ENU, 10 Hz)이며 기존 `drone_controller`가 PX4 offboard
`TrajectorySetpoint`로 보낸다(20 Hz LPF α 0.4 = Isaac과 동일).

2026-11-28 갱신(exp_062): 새 플랜트(F450 실측, PX4 PID 이식)에서 학습한 L0 `l0_s2r7` seed 1 `model_1000`과
RMR `mlp_gi.pt`로 교체했고, 상수·수식을 현재 Isaac 코드와 다시 대조했다. 이 판은 **SITL에서 아직 비행하지 않았다**
(오프라인 골든 테스트만 통과). 대조표와 미결 사항은 `notes/experiments/exp_062_sitl_rmr_port_prep.md`.

## 구성
| 파일 | 역할 |
|---|---|
| `drop_policy/policy_core.py` | ROS·torch 없는 numpy 코어: 관측 26채널(표적 인식은 반경 7 m 진입 후 검출 지연 0.093 s 뒤), 행동 처리(clip·rate limit 0.2·scale 4/3/3/1·하강 명령 하한 −1.5 m/s), 공칭 착탄 예측(투하 지연 0.0813 s), 잔차(RMR 또는 GRU, ±2 m 제한, 평활 없음), 릴리즈 게이트(고도 5–8 m, \|vz\| ≤ 0.5 m/s)와 최초 교차 규칙, 규칙 기반 기준선 T0·T2, PX4 NED/FRD ↔ ENU/FLU 변환 |
| `drop_policy/drop_mission_node.py` | 한 에피소드: CLIMB(접근 방위로 yaw 고정) → CRUISE(handoff 상태 재현) → POLICY(10 Hz 정책, 상태 주기마다 릴리즈 판정, 0.0813 s 뒤 투하 명령) → HOLD. 결과 JSON |
| `models/drop_policy_models.npz` | L0 actor, RMR·GRU 가중치, torch 원본과의 골든 입출력, Isaac cfg 기본값(`cfg_*`), 실제 Isaac 에피소드 재생 자료(`replay_*`). `isaac_lab/_export_deploy.py`로 생성 |
| `models/drop_policy_models_gru_oldplant.npz` | exp_043 당시(이전 플랜트 L0 + GRU) 파일. 현재 코드의 기본 경로가 아니다 |
| `launch/drop_eval.launch.py` | Gazebo(서버) + PX4 v1.15.4 SITL(airframe 4020_gz_x500_drop) + uXRCE agent + ros_gz_bridge + drone_controller + 미션 노드 |
| `config/gz_bridge.yaml` | 페이로드·기체 참값 오도메트리, 투하 명령(DetachableJoint) |
| `scripts/run_gazebo_eval.py` | 시험 환경 6개 × 팔 × 반복. 에피소드마다 결과 JSON 하나(`<환경>_<팔>_r<k>.json`), 이미 있는 결과는 건너뜀 |
| `scripts/agg_gazebo_eval.py` | 결과 JSON 집계(팔별·환경별 착지 오차 중앙값·최대, 0.5 m 이내 비율, 투하 속도·고도, 배달 시간) |
| `scripts/run_sitl_matrix.sh` | 호스트에서 실행: 컨테이너 시작 → 빌드 → 단위 테스트 → 행렬 실행 → 집계 → 결과 복사 |
| `test/test_policy_core.py` | numpy 포팅 = torch 원본(행동·RMR·GRU 1e-4, 착탄 예측 1e-3), 상수 = Isaac cfg, 실제 Isaac 에피소드 재생, 기준선·게이트 논리, 좌표 변환 부호 |

## 미션 노드 파라미터
| 이름 | 기본값 | 설명 |
|---|---|---|
| `arm` | `L0` | `L0`(비행 정책만) · `RMR`(L0 + RMR, 본 방법) · `GRU`(ablation) · `T0`(정지 후 투하) · `T2`(1.0 m/s 통과 + 투하 시점 규칙). 기준선은 투하 고도 5.3 m, `isaac_lab/baseline_drop.py`의 `hover`·`argmin`과 같은 규칙 |
| `cruise_speed` | 4.0 | handoff 속도 [m/s]. 학습 범위 2–6 |
| `cruise_alt` | 7.0 | handoff 고도 [m]. 학습 범위 6–8 |
| `marker_dist` | 20.0 | handoff 지점에서 표적까지 접근 방향 거리 [m]. 학습 범위 18–22 |
| `heading_deg` | 0.0 | 접근 방위(ENU, 동쪽 기준 반시계). 학습 범위 ±30° |
| `release_delay` | 0.0813 | 투하 판정에서 분리 명령까지 [s]. SITL은 기구 지연이 없으므로 공칭 전체를 기다린다. 실기에서는 기구가 스스로 지연하므로 0으로 둔다 |
| `episode_timeout` | 20.0 | Isaac 에피소드 길이와 같다(관측의 남은 시간 채널 기준) |
| `state_source` | `gz_truth` | `gz_truth`(SITL 참값, RTK 대용) 또는 `px4`(EKF) |
| `target_x/y`, `spawn_x/y`, `alt_offset`, `models_path`, `result_path`, `tag` | — | 이전과 같다 |

## Gazebo 모델
`gazebo_models/x500_drop`(이름만 x500, 내용은 F450 실측값)과 PX4 airframe `gazebo_models/px4_airframes/4020_gz_x500_drop`을
현재 Isaac 플랜트에 맞췄다: 기체 1.7955 kg + 화물 0.1 kg, 관성 (0.020, 0.020, 0.025), 로터 팔 0.225 m,
T/W 2.09(최대 로터 1066 rad/s), 로터 시정수 상승 0.08 s·하강 0.12 s, 기체 항력 0.06, 기울기 35°, 하강 한계 1.5 m/s.
화물은 원통 Ø10 × 6 cm 0.1 kg(항력 0.005), 기체 원점 0.14 m 아래 장착. 바람은 `/ocean_current`로 한 번 설정하는
**일정풍**이다(돌풍 없음). 남은 차이(추력 곡선, 자세·각속도 이득, 항력 모형)는 exp_062 노트 참조.

## 실행
호스트에서(무거운 실행이므로 Isaac 작업이 없을 때):
```bash
cd /opt/drone-airdrop/Drone-Airdrop-Simulation/ros2_ws/src/drop_policy/scripts
REPS=1 ARMS=L0 bash run_sitl_matrix.sh --only S1_straight   # 1 에피소드 연기 시험 (먼저 실행)
bash run_sitl_matrix.sh                                     # 6 환경 × 5회 × {T0, T2, L0, RMR} = 120 에피소드
```
컨테이너 안에서 직접 실행할 때(`docker start drone-airdrop-harmonic && docker exec -it drone-airdrop-harmonic bash`):
```bash
cp /workspace/gazebo_models/px4_airframes/4020_gz_x500_drop /opt/PX4-Autopilot/build/px4_sitl_default/etc/init.d-posix/airframes/
source /opt/ros/humble/setup.bash && source /root/ros2_ws/install/setup.bash
cd /workspace/ros2_ws && colcon build --packages-select drone_controller drop_policy --symlink-install && source install/setup.bash
python3 -m pytest src/drop_policy/test -q
python3 src/drop_policy/scripts/run_gazebo_eval.py --out /tmp/gz_eval_exp062 --reps 5 --arms T0,T2,L0,RMR
python3 src/drop_policy/scripts/agg_gazebo_eval.py /tmp/gz_eval_exp062 --json /tmp/gz_eval_exp062/summary.json
```

## 모델 파일 재생성 (isaac-verify 컨테이너, CPU만 사용)
```bash
docker cp isaac_lab/_export_deploy.py isaac-verify:/tmp/rebuild/_export_deploy.py
docker exec isaac-verify bash -c "cd /tmp/rebuild && /workspace/isaaclab/isaaclab.sh -p _export_deploy.py \
  --ckpt /tmp/l0_s2r7/logs/drone_airdrop_ppo/2026-11-23_12-11-18_l0_s2r7_s1/model_1000.pt \
  --rmr /tmp/abl9/fit/s1/mlp_gi.pt --gru /tmp/grus8/s1/res_gru_S.pt --dump /tmp/grus8/s1/v2_s1a.npz \
  --out /tmp/dp_export/drop_policy_models.npz"
docker cp isaac-verify:/tmp/dp_export/drop_policy_models.npz ros2_ws/src/drop_policy/models/drop_policy_models.npz
```
RMR과 GRU는 L0 seed별로 적합한 것이므로 L0와 같은 seed의 파일을 써야 한다(exp_057).

## 규약 (실기에서도 그대로)
- 과제 좌표계: ENU, 원점 = 이륙 지점, 고도 = 기체 원점의 지면 위 높이. PX4 로컬 원점이 달라도 위치 명령은 측정한 PX4 − 상태 오프셋으로 변환한다.
- 기체는 접근 방위를 바라본 채 handoff하고, 정책 구간에서도 PX4가 그 방위를 유지한다(`/drone/cmd/yaw`를 한 번 받으면 `drone_controller`가 속도 모드에서도 yaw 설정값을 유지하고 yaw 속도는 앞먹임으로 넣는다 = Isaac PX4 모드).
- 상태 출처 `state_source`: `gz_truth`(SITL 참값, RTK 대용) 또는 `px4`(EKF). PX4 SITL GPS는 수평 0.2 m·수직 0.5 m 잡음이라 RTK보다 나쁘다.
- 릴리즈 지연: 예측기는 공칭 평균 0.0813 s(링크 5 + PX4 2 + PWM 10 + 서보 5 + 기구 59.3 ms, 11-08 벤치 실측)를 가정한다. SITL의 분리는 즉시이므로 노드가 같은 시간만큼 기다린 뒤 분리한다.
- 표적 인식: 표적 반경 7 m 안에 들어온 뒤 0.093 s(카메라 → 검출 지연의 학습 범위 0.076–0.110 s 중앙) 뒤에 관측에 나타난다. 10 Hz에서는 한 스텝 뒤다. 실기에서 검출기를 쓰면 이 지연은 검출기가 만든다.
