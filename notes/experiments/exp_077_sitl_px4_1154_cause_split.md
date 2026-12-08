---
date: 2026-12-08
tags: [experiment, sim2sim, gazebo, px4, ros2, sitl, cause-split, reproduction, local, r4]
status: running
type: experiment
wandb_run: "none (local SITL)"
---

# exp_077 — E74-x: 착지점 이동의 원인 분리 (같은 컴퓨터, ROS 2 Jazzy, PX4 v1.15.4 SITL 재빌드)

> **한 줄.** exp_074(PX4 v1.16.2·Jazzy)와 이전 실행(PX4 v1.15.4·Humble) 사이의 같은 시나리오 착지점 이동(진행 +0.24 m, 횡 +0.14 m)이 PX4 판에서 오는지 가르기 위해, 같은 컴퓨터·같은 Gazebo 8.15·같은 ROS 2 Jazzy·같은 launch(Rule 58)에서 PX4만 v1.15.4로 바꿔 정합 플랜트 seed 7 기반 정책 단독 100회를 비행한다. 갈래 P-가/나/다는 실행 전에 고정했다(1절).

관련: [[research/paper_revision/35_advisor_decision_r4]] (13.3절, 사전 규칙 E74-x) · [[experiments/exp_074_sitl_local_rebuild_px4_1162]] (v1.16.2 실행, 4절 착지점 이동) · [[research/sitl_flight_stack_release_shift]] · [[research/sitl_wind_publish_and_lockstep]] · [[errors/err_20261208_px4_1162_topic_airframe_rename]] · [[experiments/training_history]] · [[00_index]]

## 1. 사전 규칙 E74-x (35번 13.3절의 전사; 출처 커밋 94ce29b, 이 절 기록 12-08 19:03, 빌드·비행 전)

35번 13.3절을 그대로 옮긴다.

- **조건.** 같은 컴퓨터, ROS 2 Jazzy, 바람 수정 launch(Rule 58)에 PX4 **v1.15.4** SITL을 빌드한다. airframe은 저장소 파일 그대로이고, 노드는 이미 두 토픽을 모두 구독한다.
- **비행.** 정합 플랜트에서 seed 7 기반 정책 단독 비행 100회를 한다. exp_074의 같은 시나리오 비교와 같은 시나리오이고, 시나리오 매개변수 100/100 일치를 단언한다.
- **척도.** 같은 시나리오 쌍의 착지점 평균 차 벡터를 구한다(진행·횡, m).
  - $\Delta_{\text{prev}}$ = 이번 v1.15.4 − 이전 실행
  - $\Delta_{\text{new}}$ = 이번 v1.15.4 − v1.16.2 실행
- **갈래.**
  - **P-가**: $\lVert\Delta_{\text{prev}}\rVert < 0.10$ m이고 $\lVert\Delta_{\text{new}}\rVert > 0.15$ m. V-E 괄호를 "(같은 컴퓨터에서 PX4 v1.15.4로 다시 비행하면 이전 실행과 가까웠다)"로 바꾼다.
  - **P-나**: $\lVert\Delta_{\text{new}}\rVert < 0.10$ m이고 $\lVert\Delta_{\text{prev}}\rVert > 0.15$ m. "(같은 컴퓨터에서 PX4 v1.15.4로 다시 비행해도 이번 실행과 가까웠다)"로 바꾼다.
  - **P-다**: 그 밖의 경우. "(원인은 가르지 않았다)"를 그대로 둔다.
- **쓰지 않는 것.** 어느 갈래든 "PX4 판이 원인이다" 같은 인과 문장은 쓰지 않고 위의 사실 괄호만 쓴다. 표 sitl은 다시 돌리지 않는다.
- **기한.** 원고가 확정되기 전에 끝나지 않으면 P-다 문안으로 낸다. 결과는 exp_077과 답변서에만 적는다.

**13.3이 정하지 않은 세부 — SITL 담당이 비행 전에 정한 것(19:03).**
1. **비교 대상 자료.** 이전 실행 = `paper/data/sitl/prev_px4_1154/gz_ft_data`(서버 seed 7 기반 정책 100개, 대학원생이 13.2대로 옮긴 복사본). v1.16.2 실행 = `paper/data/sitl/runs/gz_ft_data`(exp_074). 이번 = `out/sitl_v1154/runs/gz_ft_data`.
2. **좌표.** 차 벡터 $d_i = (\text{impact}_i - \text{target}_i)_{\text{이번}} - (\text{impact}_i - \text{target}_i)_{\text{비교}}$를 시나리오의 진행 방향(heading) 좌표로 바꿔 진행·횡(왼쪽 +) 성분을 평균한다. `prev_shift.py`와 같은 정의이다. 노름은 좌표와 무관하다.
3. **완결성.** 35번 11.1을 따른다. 기반 시설 실패(결과 JSON 없음·반쯤 쓰임, 로그에 `WIND_SET … subscribers=2` 없음)는 같은 시드로 최대 2회 다시 비행한다. 미배달(`timeout_*`)은 다시 비행하지 않고, 그 시나리오는 세 실행 중 하나라도 `landed`가 아니면 두 평균에서 모두 뺀다. 뺀 시나리오가 5개를 넘으면 갈래 밖으로 보고한다.
4. **노름의 경계.** 규칙의 부등호를 그대로 쓴다(0.10 m 미만, 0.15 m 초과). 반올림 전 값으로 판정한다.
5. **판정에 쓰지 않는 보조값.** 성분별 재표집 95% 구간(5000회), 낙하 순간 상태(진행·횡·수직 속도, 분리 시점)의 같은 시나리오 차, 착지 오차 중앙값. 해석용이며 갈래를 바꾸지 않는다.
6. **빌드 실패.** v1.15.4가 이 컴퓨터(Ubuntu 24.04, Jazzy)에서 빌드·비행되지 않으면 13.6의 "갈래 밖(13.3 실행 실패)"으로 보고하고, 저장소 파일을 고쳐 억지로 맞추지 않는다.

## 2. 구축 (12-08 19:03 – 19:06, 저장소 파일, sudo 불필요)

| 항목 | v1.16.2 실행(exp_074) | 이번(v1.15.4) |
|---|---|---|
| PX4 트리 | `~/yoonho_ws/PX4-Autopilot` (v1.16.2) | `~/yoonho_ws/PX4-Autopilot-v1154`: 같은 저장소의 git worktree, 태그 v1.15.4(99c40407ff), 하위 모듈은 그 태그의 것으로 새로 받음. v1.16.2 트리는 건드리지 않음 |
| 빌드 | `make px4_sitl_default` | 같음(ccache로 약 30초) |
| airframe | 저장소 `4020_gz_x500_drop`을 `4900_`으로 설치(v1.16.2에서 4020은 gz_tiltrotor) | 저장소 파일을 **이름 그대로** `4020_gz_x500_drop`으로 설치(v1.15.4에서 4020이 비어 있음, 원 서버와 같음). PX4 로그 `SYS_AUTOSTART=4020` 확인 |
| px4_msgs | release/1.16 (`~/yoonho_ws/ros2_ws`) | release/1.15(a1045ec)를 `out/sitl_v1154/px4_msgs_ws`에 새로 빌드. 메시지 정의 전부가 v1.15.4 트리의 `msg/*.msg`와 같음(바꾼 파일 0) |
| uXRCE 상태 토픽 | `/fmu/out/vehicle_status_v1` | `/fmu/out/vehicle_status`(노드가 둘 다 구독, 코드 변경 없음) |
| ROS 노드 작업공간 | `out/sitl/ws` | `out/sitl_v1154/ws`(같은 저장소 소스, 1.15 px4_msgs에 대해 빌드). 오프라인 시험 13/13 통과 |
| Gazebo·ROS·launch·모델 | gz sim 8.15.0, ROS 2 Jazzy, 바람 확인 launch(Rule 58), `models/match`(회전자 항력 0) | 같음(같은 저장소 파일에서 `out/sitl_v1154/models`에 다시 생성) |
| 정책 파일 | `runs/models/models_base.npz` | 다시 내보냄. sha256이 v1.16.2 실행의 것과 같음(3c824a6f…) |
| 출력 | `out/sitl/runs` | `out/sitl_v1154/runs`(덮어쓰지 않음) |

**스크립트(판 선택 추가).** `scripts/sitl/env.sh`·`build_sitl.sh`에 `SITL_PX4=1162|1154`를 넣었다. 판마다 PX4 트리, px4_msgs, ROS 작업공간, 출력 디렉터리가 따로이다. `build_sitl.sh`는 트리가 그 판의 태그에 있는지 단언하고, airframe 번호가 트리에서 비어 있는지 확인한다. `run_sitl_batch.sh`는 `SITL_PX4=1154`에서 기본으로 `SITL_PROTOCOL=cause`(정합 플랜트 seed 7 기반 정책 100회만)를 돌린다. 집계·판정은 `scripts/sitl/agg_cause_split.py`이다. 기본값(`SITL_PX4` 없음)은 exp_074와 같은 동작이다.

```bash
git -C ~/yoonho_ws/PX4-Autopilot worktree add --detach ~/yoonho_ws/PX4-Autopilot-v1154 v1.15.4
git -C ~/yoonho_ws/PX4-Autopilot-v1154 submodule update --init --recursive
SITL_PX4=1154 bash scripts/sitl/build_sitl.sh
SITL_PX4=1154 bash scripts/sitl/run_sitl_batch.sh start      # status | stop; 다시 start 하면 이어서
python3 scripts/sitl/agg_cause_split.py --md … --json …
```

**구축 시험 비행(판정에 쓰지 않음).** 고정 시나리오 S1_straight 기반 정책 1회(`runs/smoke`): 착지, 오차 0.155 m, 바람 로그 `subscribers=2`. 이 값은 갈래와 무관하며 결과 절의 100회에 들어가지 않는다.

## 3. 결과

(비행 후)

## 4. 이전 실행 근거 기록의 위치 (35번 13.2)

대학원생이 13.2 전제대로 이미 옮겼다(25d 감사 노트 r4.3). 새로 복사하지 않았고 경로만 적는다.

| 기록 | 저장소 경로 | 비고 |
|---|---|---|
| 이전 실행의 seed 7 기반 정책 100회 × 두 플랜트(시나리오별, 10 Hz 기록 포함) | `paper/data/sitl/prev_px4_1154/{gz_ft_data,gzd_data}/*.json.gz` | 옛 이름 치환, `grep -rli`·`zgrep -li` 0건(12-08 19:08 다시 확인: 0건) |
| 착지점 이동 재현 | `paper/data/sitl/scripts/prev_shift.py` | 정합 +0.244·+0.139, 기본 항력 +0.251·+0.121 m |
| 이전 실행의 표·고정 시나리오·결정계수·피치 집계값 | `paper/data/sitl/scripts/agg_sitl.py`의 `SERVER*` 상수, `paper/data/sitl/agg_sitl.md`·`sitl_stats.json`(병기) | 무작위·고정 시나리오 평가의 시나리오별 원자료는 복원본에도 없다(집계값만) |
| 이 실험의 판정 | 3절, `agg_cause_split.py` | 복사는 3절 참고 |

복원본에만 있고 옮기지 않은 것: `isaac_verify_restore/tmp/gz_eval_exp062`(exp_062 첫 실행, 표에 쓰지 않음), `tmp/gz{,d}_ft`(가중치, 공개하지 않음).
