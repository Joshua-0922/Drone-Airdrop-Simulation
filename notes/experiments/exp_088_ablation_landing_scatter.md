---
date: 2026-12-17
tags: [experiment, evaluation, ablation, landing-scatter, paper]
status: running
type: experiment
wandb_run: "none (local eval)"
---

# exp_088 — 절제 실험의 착지점 분포

관련: [[research/paper_revision/60_full_outline]] · [[experiments/exp_058_s2r_rmr_part_ablations]] · [[experiments/exp_060_s2r_l0_variants_fidelity_and_training_dr]] · [[experiments/exp_080_E0_reanalysis_obs_path]] · [[experiments/training_history]] · [[00_index]]

## 설계 (새 평가를 돌리기 전에 작성)

**질문.** 구성 요소를 하나씩 빼면 착지점이 어느 쪽으로 치우치고 얼마나 흩어지는가. 중앙값만으로는 보이지 않는 차이를 그림으로 보인다.

**이미 본 것.** 아래 "있음" 조건은 이 설계를 쓰기 전에 바람 방향 성분을 계산해 보았다. 따라서 이 분석은 탐색적이다.

| 묶음 | 조건 | 자료 |
|---|---|---|
| 잔차의 구성 | 잔차 없음(기반 정책) / 전체(제안) / 낙하 판정 경로만 / 관측 경로만 / 정답을 예측기의 오차로 | 있음, `paper/data/e0/eval` |
| | 누적 평균 없음(`abl9/fit/*/mlp_obs.pt`) / GRU(`grus8/*/res_gru_S.pt`) | **새로 평가, 18회** |
| 다른 학습 방법 | 미세조정 / 강화학습 잔차 | 있음, `ec/eval`, `out/ed/eval` |
| 학습 환경(정책 1개씩) | 지연 없음(B3) / 모터 모형 없음(B2) / 바람 없음(B4b) × (잔차 없음, 있음) | **새로 평가, 18회** |

- 새 학습은 없다. 맞춤 표본(`--scenario_sync`), $s=1$, 목표 거리 18–22 m, 평가 seed 6000·7000·8000 × 200.
- 좌표: 각 비행의 평균풍 방향을 한 축으로 돌린다. 양수는 바람에 밀린 쪽이다. 축마다 평균과 표준편차를 적고, 평균의 95% 구간은 시나리오 재표집으로 구한다.
- 그림에는 모든 착지점을 같은 축 범위로 그리고, 범위를 벗어난 점의 수를 적는다. 조건을 결과에 따라 빼지 않는다.
