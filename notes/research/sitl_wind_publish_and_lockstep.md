---
date: 2026-12-08
tags: [research, sitl, gazebo, px4, lockstep, wind, reproducibility]
status: active
type: research
---

# SITL의 일정풍 1회 발행은 가끔 사라지고, PX4–Gazebo는 PX4 쪽만 lockstep이다

관련: [[experiments/exp_074_sitl_local_rebuild_px4_1162]] (발견·측정) · [[experiments/exp_063_sitl_rmr_gazebo_px4_matrix]] · [[experiments/exp_064_sitl_rmr_finetune_drag_mismatch]] · [[research/rl_rules]] (Rule 58) · [[00_index]]

## 발견
1. **바람 1회 발행의 손실.** `drop_eval.launch.py`는 시작 4 s에 `gz topic -p`로 `/ocean_current`를 한 번 발행했다. 받는 쪽(기체·화물의 Hydrodynamics 플러그인 2개)은 이미 있었지만(24 / 24회 첫 확인에서 구독자 2), 수명이 짧은 발행자가 gz-transport 연결 전에 끝나면 메시지가 사라지고 그 비행은 **무풍**으로 돈다. 이 컴퓨터에서 전 코어 부하 시 맞바람 규칙 팔 3회 중 2회, 서버 원 실행(복원본 `gz_eval_exp062`)에서 규칙 팔 바람 비행 60회 중 1회(W2 T2 r0: 0.113 m, 배달 6.98 s — 같은 조건 나머지 4회 0.50–0.56 m)가 이렇게 보인다.
2. **lockstep 범위.** PX4 SITL은 lockstep 스케줄러이고 `GZBridge::clockCallback`이 Gazebo 시계로 PX4 시계를 맞춘다. Gazebo는 실시간 비율 1을 목표로 자유 진행하며 PX4·ROS를 기다리지 않는다. 정책·제어 노드는 `use_sim_time`이지만 상태·명령은 DDS로 오간다. 따라서 같은 조건의 반복에서도 학습 팔 비행은 달라진다(S1 L0 0.18–0.61 m). 실시간 비율은 8코어 전 부하에서도 약 0.93으로 같았다.

## 원인 분석
- 1은 메시지 전달의 경쟁이며 플랜트·정책과 무관하다. 발생 확률은 CPU 상황에 달려 있어 서버(학습 2개와 병행)와 이 컴퓨터에서 다르다.
- 학습 팔 비행은 결과만으로는 바람 손실을 가를 수 없다. 규칙 팔(근접 저속 낙하)은 배달 시간이 바람에 민감해(맞바람 4 m/s에서 약 12 s, 무풍 약 9 s) 손실이 보인다.

## 적용 규칙
- 외란 입력(바람 등)은 구독자를 확인한 뒤 반복 발행하고, 비행마다 설정 결과를 로그로 남겨 집계에서 센다(`WIND_SET ... subscribers=N`, `agg_sitl.py`의 "바람 설정 확인" 열).
- SITL 결과를 "lockstep이라 부하와 무관"하다고 쓰지 않는다. PX4만 Gazebo 시계에 종속이고, 반복 간 차이(학습 팔 0.1–0.4 m)는 비결정성으로 보고한다.

## 향후 조건
- 서버 표 tab:sitl의 무작위 시나리오 값에는 바람이 빠진 비행이 소수 섞였을 수 있다(확인 불가). exp_074의 재실행 값은 모든 비행의 바람 설정을 로그로 확인한 값이다.
- 돌풍(시간에 따라 바뀌는 바람)을 넣으려면 반복 발행 구조가 필요하므로 같은 경로를 쓴다.
