---
date: 2026-12-18
tags: [research, evaluation, baselines, controller]
status: complete
type: research
---

# 비교 방법이 함께 실패하면 공통 제어기를 먼저 확인한다

관련: [[experiments/exp_090_E90_same_condition_comparison]] · [[research/rule_arm_observed_state_gap]] · [[research/rl_rules]]

## 현상
모델 기반 방법의 배달률이 방법과 관계없이 91–93%였고, 600개 시나리오 중 39개에서 모든 방법이 함께 실패했다.

## 원인
목표를 검출하기 전에 공통 접근 제어기가 "현재 속도의 방향"으로 비행했다. 출발 속도의 잡음과 바람에 의한 방향 변화가 그대로 남아 목표를 검출 반경 밖으로 지나쳤다. 정책은 요 각을 유지하므로 이 문제가 없었다.

## 적용
- `baseline_drop.py --blind_heading yaw`로 출발 방향을 유지한다. 배달률은 95.8–97.3%, 공통 실패는 14개로 바뀌었다.
- 비교 방법에만 불리한 구현이 없는지 관측 해독, 요청 방식, 순항 방향을 먼저 맞춘다(exp_090 0.1절).
- 잡음의 유무에 따라 순위가 바뀔 수 있으므로 두 조건을 모두 평가해 밝힌다.
