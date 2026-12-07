---
date: 2026-12-07
tags: [research, paper, revision, proposal, sitl, gazebo, px4, baseline, sim2sim, environment]
status: proposed
type: research
---

# 제안서 — SITL 무작위 시나리오에 기준선 행 추가와 로컬 SITL 환경 재구축 (지도교수 M6, N6)

관련: [[research/paper_revision/20_research_plan]] · [[research/paper_revision/10_advisor_memo_r1]] · [[experiments/exp_063_sitl_rmr_gazebo_px4_matrix]] · [[experiments/exp_064_sitl_rmr_finetune_drag_mismatch]] · [[00_index]]

## 1. 목적

Gazebo + PX4 SITL의 무작위 시나리오 50개(seed 8)에 기준선 행(정지 낙하 T0, 등속 통과 T2 1.0 m/s)을 추가하고, 기반 정책·RMR과 시나리오 단위로 쌍 비교한다. 논문의 SITL 표가 "기준선 없이 학습 방법만 싣는다"는 선택적 보고의 인상을 없애는 것이 목적이다.

## 2. 지도교수 근거

- 맹점 2-8: 고정 시나리오 6개 × 5회에서 항력 정합 플랜트의 중앙값은 정지 낙하 0.228, 등속 통과 0.234, 기반 정책 0.287, RMR 0.303 m로 기준선이 더 좋았는데 논문에 없다(`exp_063` 재실행 결과 A).
- 3.3 명제 판정: "플랜트 결합과 미세조정 — 예비 수준. 구간이 넓고 기준선 행이 없다."
- 02b W4: "재적합 없이 −38.6%"는 Gazebo 회전자 항력을 0으로 맞춘 뒤의 값, 원래 항력에서는 −20.8% [−37.1, +35.9].

## 3. 현재 환경의 문제 (09:05 확인)

| 항목 | 기존 결과를 낸 환경 (서버) | 로컬 현재 |
|---|---|---|
| 실행 방식 | Docker 컨테이너 `drone-airdrop-harmonic` (`run_sitl_matrix.sh`) | 컨테이너·이미지 없음(`docker images` 비어 있음) |
| PX4 | v1.15.4 | `~/yoonho_ws/PX4-Autopilot` v1.16.2, `px4_sitl_default` 빌드 완료(`px4_sitl_build.log`) |
| ROS 2 | Humble | Jazzy(`/opt/ros/jazzy`) |
| `drop_policy` 패키지 | 컨테이너 안 `/root/ros2_ws`에서 빌드 | 저장소 `ros2_ws/src/drop_policy`만 있고 로컬 빌드 흔적 없음 |
| 기존 결과 | `/opt/drone-airdrop/gz_eval_*`, `gzd_*` (서버) | 일부가 `~/yoonho_ws/isaac_verify_restore/tmp/gz_eval_exp062`, `gz_ft*`, `gzd_*`로 복원됨 |

PX4 v1.16.2에는 요 토크 2 Hz 저역 필터가 추가되어 있다(02b §5.3 "펌웨어 버전 정합"). 따라서 **로컬 SITL의 결과는 서버 결과와 한 표에 섞을 수 없다.** Isaac에서와 같은 원칙으로, 기준선 행만 새로 돌리는 것이 아니라 L0·RMR 행도 같은 환경에서 다시 돌려야 한다.

## 4. 설계

**선택지 A (권고): 로컬 네이티브 재구축, 실기와 같은 펌웨어.**
1. 저장소 `ros2_ws`를 Jazzy에서 빌드(`colcon build --packages-select drone_controller drop_policy px4_msgs`), `gazebo_models/px4_airframes/4020_gz_x500_drop`을 PX4 빌드의 airframe 폴더로 복사, 단위테스트(`src/drop_policy/test`).
2. 동작 확인: `REPS=1 ARMS=L0 --only S1_straight` 해당 판(스크립트의 docker 부분을 네이티브로 바꾼 사본을 저장소 밖에 둔다).
3. 본 실행: `run_gazebo_eval.py --random 50 --seed 8 --arms T0,T2,L0,RMR --reps 1` × 두 플랜트(회전자 항력 원래값 / Isaac에 맞춘 0). 항력 설정 방식은 `run_drag_mismatch_finetune.sh`와 exp_063 "원인" 절의 설정을 따른다.
4. (선택, N6) 기반 정책 seed 2·4의 L0·RMR 행 추가(같은 50개 시나리오), 일정풍 대신 돌풍 포함 시나리오 10개.
5. 집계: `agg_gazebo_eval.py`로 시나리오 단위 쌍 부트스트랩(5000회).

장점: 실기 기체와 같은 PX4 v1.16.2이므로 "SITL이 실기 펌웨어와 다르다"는 지적(02b §5.3)이 함께 해소된다. 단점: 서버의 기존 SITL 수치와 비교가 끊기므로 SITL 표 전체를 새 결과로 바꾼다.

**선택지 B: 서버와 같은 컨테이너(PX4 v1.15.4 + Humble)를 로컬에 다시 만든다.** 기존 수치와 이어지지만 Docker NVIDIA 런타임이 로컬에 없어(`session_2026-12-07.md` §1) Gazebo 렌더링 없이 돌려야 하고, 이미지 구축에 시간이 더 든다.

**선택지 C: 하지 않는다.** 6절 문장으로 대응.

## 5. 비용과 위험

| 항목 | 추정 | 근거 |
|---|---|---|
| 환경 재구축(A) | 0.5–1일 | colcon 빌드, airframe 설치, 단위테스트, 동작 확인 1회 |
| 본 실행 | 50 시나리오 × 4팔 × 2플랜트 = 400 에피소드 × 약 45 s ≈ **5 h 벽시계** | 에피소드당 실시간 약 45 s(`exp_063` "실행") |
| N6 선택 항목 | + 200 에피소드(약 2.5 h) | 같은 기준 |
| GPU | 작다. 다만 `run_sitl_matrix.sh` 머리말이 "Isaac이 바쁠 때 돌리지 말 것"이라고 적으므로 Isaac 작업이 없는 시간대에 돌린다 | |

**위험.**
- PX4 버전 차이로 기반 정책·RMR의 SITL 결과가 서버 때와 달라질 수 있다. 그것도 그대로 보고한다.
- 로컬 재구축이 하루를 넘기면 일정(3.3절)이 하루 밀린다.
- 기준선이 다시 더 좋게 나올 수 있다(고정 시나리오에서는 그랬다). 그 경우 지도교수 지시대로 이유(일정풍, 낙하 지연·화물 편차의 무작위화 없음, 참값 상태가 규칙 비행에 유리)를 분석해 함께 적고 SITL 절의 주장을 "잔차의 이전 여부"로만 한정한다.

## 6. 성공 판정 기준

- 400 에피소드가 모두 착지 판정까지 끝나고(실패 에피소드는 사유와 함께 집계), 시나리오 단위 쌍 구간이 나온다.
- 판정은 결과의 방향과 무관하다. "기준선 대비 우위"는 이 실험의 성공 조건이 아니다. 성공 조건은 SITL 표에 기준선 행이 쌍 구간과 함께 실리는 것이다.

## 7. 하지 않을 때 논문에서의 대응

- V-E: "SITL 무작위 시나리오에서는 학습 방법만 평가했다. 고정 시나리오 6개 × 5회에서는 항력을 맞춘 플랜트에서 정지 낙하(0.228 m)와 등속 통과(0.234 m)의 착지 오차 중앙값이 기반 정책(0.287 m)과 잔차를 더한 경우(0.303 m)보다 작았다. SITL 결과는 잔차가 다른 시뮬레이터로 옮겨 가는지에 대한 예비 확인으로만 해석한다."
- VI 한계: "SITL은 PX4 v1.15.4, 실기는 v1.16.2이다."

## 8. 결정 요청

- [ ] 선택지: A(로컬 네이티브, v1.16.2) / B(서버 동일 컨테이너) / C(하지 않음)
- [ ] N6 선택 항목(seed 2·4, 돌풍 시나리오)을 함께 하는가
- [ ] 실행 시간대: Isaac 작업이 없는 시간(예: 12-10 낮)을 비워 두는 데 동의하는가
