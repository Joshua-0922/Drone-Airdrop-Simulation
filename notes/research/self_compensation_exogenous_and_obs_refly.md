---
date: 2026-12-10
tags: [research, self-compensation, predictor-error, obs-path, gate-path, rmr, instrumental-variable, r6, E-0]
status: active
type: research
---

# 기반 정책의 자체 보정(외생 변수 회귀)과 관측 경로 잔차의 재비행

근거 실험: [[experiments/exp_080_E0_reanalysis_obs_path]] · 앞선 가설: [[experiments/exp_079_EA_predictor_error_label]], [[research/label_policy_miss_vs_predictor_error]] · 규칙: [[research/rl_rules]] Rule 50, 61, 62 · 설계: [[research/paper_revision/46d_reframe_experiments]] (E-0) · [[00_index]]

## 1. 무엇을 측정했나

착지 에피소드마다 $\mathbf{e} = \mathbf{a} + \mathbf{m}$($\mathbf{e}$ 착지 오차, $\mathbf{a}$ 낙하 순간 공칭 예측 착지점 − 목표 지점, $\mathbf{m}$ 예측기 오차). $\mathbf{m} = \mathbf{e} - \mathbf{a}$라서 corr($\mathbf{a}$, $\mathbf{m}$)은 공유항 때문에 근거가 되지 않는다. 대신

- **외생 변수 2단계 회귀**: 시나리오가 정하는 평균풍·화물 배율·지연으로 $m$을 적합한 $\hat m$에 $a$를 회귀, $k = -\beta$. $\hat m$은 $\mathbf{a}$와 공유항이 없다.
- **분산 부등식**: $\mathrm{Var}(e) < \mathrm{Var}(m) \Leftrightarrow C = \mathrm{Cov}(a,m) + \mathrm{Var}(a)/2 < 0$. 공유항은 없지만 공칭 예측의 잡음으로도 $C<0$이 생길 수 있다.

## 2. 결과 (exp_080, seed 6000–8000 × 200 × 정책 3, 구간 10,000회)

- $k_\parallel$ = +0.424 [+0.385, +0.464], $k_\perp$ = +0.248 [+0.212, +0.286], 1단계 $R^2$ 0.85. 덤프(exp_079, 낙하 프레임 바람·표류)로도 +0.40 / +0.25. 바람을 빼면 1단계 $R^2$ 0.02라 "바람과 무관한" 자체 보정은 말할 수 없다.
- $C$ 상한 < 0: 평가 ∥ −0.060, ⊥ −0.019 m², 덤프 x −0.054, y −0.030 m².
- 관측 경로만 잔차: 정책이 보정량의 0.77(옆) / 0.74(진행)만큼 공칭 조준을 반대로 옮긴다(재비행). 낙하 판정 경로만: 옆 −0.10.
- E-A 가설(탐색적): 착지 오차의 $\hat m$ 기울기가 A0 +0.11 / +0.04, A1 −0.26 / −0.22(∥/⊥). A1은 외생 오차를 과보정한다. 옆 성분은 크기가 $-k$와 맞고, 진행 성분은 과보정이 $k$보다 작다.

## 3. 적용 규칙

- 자체 보정·이중 보정 주장은 외생 변수 회귀의 $k$로 한다. 단순 상관은 쓰지 않는다(Rule 62).
- 원고 표현: "외생 변수(주로 바람)로 추정한 자체 보정 $k_\parallel \approx 0.42$, $k_\perp \approx 0.25$". "바람에 묶이지 않은"은 쓰지 않는다.
- VI-A "정책이 다시 비행한다"는 "보정량의 약 3/4"으로 쓴다. 완전한 재비행(−1)은 구간 밖이다.
- E-A의 이중 보정 설명은 "탐색적으로 지지됨"까지만 쓴다. 진행 성분 크기 불일치를 함께 적는다.

## 4. 향후 조건

- A3(예측기 오차 정답 × 배율 $g$)는 이 결과로 동기가 생긴다: $g \approx 1-k$에서 과보정이 사라지는지. `play.py --sl_gain`으로 코드 변경 없이 가능.
- $k$는 축약형이다. 정책 의도와 바람의 직접 효과를 가르려면 바람을 고정하고 관측만 바꾸는 개입 실험이 필요하다.
