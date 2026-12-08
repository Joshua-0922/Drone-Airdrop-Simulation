---
date: 2026-12-08
tags: [error, px4, sitl, ros2, uxrce-dds, airframe, gazebo]
status: resolved
type: error
---

# PX4 v1.16.2 SITL에서 낙하 미션 노드가 PX4 상태를 받지 못하고, 낙하 airframe 번호가 다른 기체와 겹쳤다

관련: [[experiments/exp_074_sitl_local_rebuild_px4_1162]] · [[experiments/exp_062_sitl_rmr_port_prep]] · [[00_index]]

**증상.** 원 SITL 체인(PX4 v1.15.4 컨테이너용)을 이 컴퓨터의 PX4 v1.16.2로 옮길 때 (1) `drone_controller`·`drop_mission_node`가 구독하는 `vehicle_status` 토픽을 PX4가 내지 않아 노드가 PX4 연결·시동 가능 상태를 알 수 없고(PX4 연결 판정이 이 메시지에 달려 있음), (2) 저장소 airframe `4020_gz_x500_drop`을 PX4 etc에 넣으면 v1.16.2의 `4020_gz_tiltrotor`와 번호가 겹친다. 구축 단계(앞 담당자)에서 찾아 고쳤으며 수정 전 비행 기록은 남아 있지 않다.

**원인.**
1. v1.16부터 uXRCE-DDS 클라이언트가 판 번호가 있는 메시지의 토픽 이름에 `_v<N>`을 붙인다. `VehicleStatus`는 판 1이라 `/fmu/out/vehicle_status_v1`로 나온다(PX4 콘솔: `successfully created rt/fmu/out/vehicle_status_v1 data writer`). 노드는 `/fmu/out/vehicle_status`만 구독했다.
2. v1.16.2의 `ROMFS/px4fmu_common/init.d-posix/airframes`에 4020이 이미 있다(`4020_gz_tiltrotor`).

**해결.**
1. 두 노드가 `/fmu/out/vehicle_status`와 `/fmu/out/vehicle_status_v1`을 모두 구독(같은 콜백). v1.15.4에서는 앞의 것, v1.16.2에서는 뒤의 것만 들어오므로 어느 판에서도 동작한다. px4_msgs도 release/1.16으로(`build_sitl.sh`가 `VehicleStatus.msg`가 PX4 트리의 `msg/versioned/`와 같은지 확인).
2. 저장소 airframe 파일을 내용 그대로 PX4 etc **사본**에 `4900_gz_x500_drop`으로 설치(`scripts/sitl/build_sitl.sh` 2단계). rcS는 `PX4_SIM_MODEL=gz_x500_drop`으로 이름 끝을 찾으므로 번호만 바꾸면 된다. PX4 소스 트리와 저장소 파일은 바꾸지 않았다.

**확인.** 시험 비행에서 `PX4 connected — vehicle_status received` → OFFBOARD → 시동 → 착지(exp_074 1·2절).

**규칙.** PX4 판을 바꾸면 (a) `/fmu/out/*` 토픽 이름(판 접미사), (b) airframe 번호 충돌, (c) px4_msgs 판을 먼저 확인한다.
