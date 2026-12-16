---
date: 2026-12-16
tags: [experiment, evaluation, design, robustness, paper]
status: planned
type: experiment
wandb_run: "none (local eval)"
---

# exp_086 — 화물 질량, 관측 잡음, 목표 거리에 따른 착지 오차 (설계, 실행 전)

관련: [[research/paper_revision/60_full_outline]] · [[research/paper_revision/59_outline_task_centred]] · [[experiments/training_history]] · [[00_index]]

**질문.** 학습 때와 다른 화물 질량, 관측 잡음, 목표 거리에서도 잔차가 착지 오차를 줄이는가. 새로 학습하지 않고 평가만 한다.

| 축 | 조건(굵은 값은 이미 있는 학습 조건) | 바꾸는 값 |
|---|---|---|
| 화물 질량 | 0.05, 0.075, **0.1**, 0.15, 0.2 kg | `payload_phys_mass`, `asset.payload_mass`. 최대 추력은 그대로 두도록 `asset.thrust_to_weight_unloaded` = 2.09 × 1.8955 / (1.7955 + m). 화물 크기와 항력 계수, 예측기는 그대로 |
| 관측 잡음 | 0, **1**, 2, 4배 | `dyn_dr.obs_noise_std` 0.01, `obs_bias_std` 0.001, `vel_noise_mps` 0.05, `vel_bias_mps` 0.05에 같은 배율. 지연과 행동 잡음은 그대로. 0배는 1e-9로 두어 난수 순서를 유지 |
| 목표 거리 | 14–18, **18–22**, 22–26, 26–30 m | `--marker_dist` |

- 한 번에 한 축만 바꾼다. 새 조건 10개 × 정책 3(seed 1, 2, 4) × 평가 seed 3(6000, 7000, 8000) × 방법 2(기반 정책, + 잔차) = **180회**, 1회 200 비행.
- 설정: 기본 표본, `--paired_eval --dr_scale 1.0`, 기반 정책은 `--no_residual`, 잔차는 `abl9/fit/{s}/mlp_gi.pt`. 덮어쓰기는 `isaac_lab/_var10_run.py play.py KEY=VAL -- …`. 실행 사본은 `tmp/rebuild`(저장소와 같음을 12-16 확인).
- 비용: 1회 12–16 s(로컬 기록), 합계 약 36–48분.
- 지표: 중앙값과 95% 짝 구간, 90 백분위, 0.5 m 이내, 배달률.
- 판정: 조건마다 변화율 구간이 0 아래면 감소, 0을 포함하면 구별되지 않음, 0 위면 증가. **방향과 관계없이 열 조건을 모두 싣는다.**
- 순서: 단위 테스트 → 덮어쓰기 값 출력 확인과 20 비행 dry-run → 학습 조건 1회가 기존 JSON과 같은지 확인 → 본 실행.

**주의.** 4 m/s 이하로 나는 정책은 26–30 m에서 제한 시간 20 s에 가까워질 수 있으므로 배달률을 함께 본다. 관측 잡음의 크기는 실측값이 아니어서, 이 축은 한 값을 믿는 대신 크기에 따른 변화를 보는 것이다. 낙하 판정과 채점은 참 상태를 쓴다.

**논문에서의 자리.** IV-B의 새 그림(칸 셋).
