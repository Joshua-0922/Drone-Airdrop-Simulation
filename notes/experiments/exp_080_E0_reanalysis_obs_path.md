---
date: 2026-12-10
tags: [experiment, residual, self-compensation, predictor-error, obs-path, gate-path, rmr, pre-registration, local, r6, E-0]
status: preregistered
type: experiment
wandb_run: none
---

# exp_080 — E-0: 자체 보정 기울기(외생 변수 회귀)와 관측 경로만 팔의 재비행 검사

관련: [[research/paper_revision/46d_reframe_experiments]] (설계, E-0 소절) · [[research/paper_revision/46b_advisor_critique]] (M4: 순환 회귀 지적) · [[experiments/exp_079_EA_predictor_error_label]] (E-A, 가설의 출처) · [[research/label_policy_miss_vs_predictor_error]] · [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]] (`--scenario_sync`, 부호 있는 오차 필드) · [[experiments/training_history]] · [[research/rl_rules]] · [[00_index]]

## 0. 사전 등록 (결과를 보기 전, 2026-12-10 작성)

이 절은 코드 수정·평가·분석 전에 썼고, 이 파일만 먼저 커밋해 고정한다. 결과를 본 뒤 분석 정의·판정 기준·갈래를 바꾸지 않는다. 모든 분석과 팔을 결과 방향과 무관하게 보고한다.

이 시점에 본 것: 46d·46b 설계, E-A(exp_079) 결과 전부(A1 − A0 +59.4%, 덤프에서 $\mathbf{a}$와 $\mathbf{m}$의 단순 상관 −0.44 ~ −0.72), 기존 코드(`eval_harness.signed_fields`, `task_env._resolve_release`, `_ccip`), 기존 쌍 시나리오 평가 파일(`paper/data/pair/eval/SY_*`)의 필드 목록과 메타 정보. 지도교수의 E-A 검토([[research/paper_revision/49_advisor_experiment_reviews]] E-A 절: corr($\mathbf{a}$, $\mathbf{m}$)은 순환 통계, 분산 부등식·외생 변수 회귀로 대체, A3 배율 팔은 다음 실험). 기존 `SY_*` 파일로 아래 회귀를 계산해 본 적은 없고, E-A 덤프로 분산 부등식을 계산해 본 적도 없다.

### 0.1 기호

착지한 에피소드마다(세계 좌표 → 접근 축 좌표; 접근 축은 시나리오가 정하는 `scn_cruise_yaw`라 모든 팔에서 같다)

- $\mathbf{e}$ = 착지점 − 참 목표 지점(`miss_x/y`)
- $\mathbf{a}$ = 낙하 순간 공칭 예측 착지점 − 참 목표 지점(정책이 남긴 몫)
- $\mathbf{m} = \mathbf{e} - \mathbf{a}$(예측기 오차)
- $\hat{\boldsymbol\delta}(t_r)$ = 낙하 명령 순간 잔차가 예측 착지점에 더한 보정량(어느 경로에 썼는지와 무관하게 기록, 이번에 추가)
- $\mathbf{z}$ = 시나리오가 정하는 외생 변수: 평균풍 `scn_wind_x/y`(접근 축 좌표 $w_\parallel, w_\perp$), 화물 낙하 궤적계수 배율 `payload_bc_scale`($b$), 낙하 지연 `release_delay`($d$)
- 성분: 진행(접근 축 방향) ∥, 옆(왼쪽 +) ⊥

### 0.2 평가 (모두 로컬, `--scenario_sync`)

공통: `play.py --paired_eval --scenario_sync --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale 1.0 --seed S`, 평가 seed S ∈ {6000, 7000, 8000}, 정책 seed 1·2·4(exp_079와 같은 체크포인트). 팔마다 9회.

| 팔 | 인자 | 쓰는 분석 | 46d와의 관계 |
|---|---|---|---|
| L0 | `--no_residual` | 1, 2, 3, 4 | 46d의 "기반 정책 팔 9회" |
| OBS | `--sl_residual abl9/fit/<s>/mlp_gi.pt --residual_path obs` | 2 | 46d의 "관측 경로만 팔 9회" |
| GATE | 같은 모형, `--residual_path gate` | 3 | 46d는 기존 자료를 쓰라고 했으나 보정량 필드를 같은 코드로 얻기 위해 다시 돌린다(추가) |
| HAND | 같은 모형, 두 경로 | 보정량 필드 점검, 4(참고) | 추가 |
| A0, A1 | exp_079 모형 `out/ea/fit/<s>/{A0,A1}.pt`, 두 경로 | 4 | 추가(탐색적) |

- 합계 54회(46d의 18회 + 추가 36회). 1회 약 10–15 s.
- 46d (d)는 기존 기반 정책 기록이 서버 L4에서 나왔다고 적었으나, `paper/data/pair/eval/SY_*`의 meta `policy`는 모두 이 컴퓨터의 경로이다(exp_070 로컬 실행). 그래서 다시 돌린 L0·OBS·GATE·HAND는 기존 `SY_*` 파일과 **기존 필드가 에피소드 단위로 같아야 한다**(회귀 확인 겸용, 0.7절).

### 0.3 분석 1 — 외생 변수 회귀로 자체 보정 기울기 $k$ (46d 분석 1)

- 자료: L0 팔, 정책 3개 × 600 시나리오 중 착지·낙하한 에피소드.
- 1단계(성분 $c$ ∈ {∥, ⊥}마다 OLS): $m_c \sim$ 정책 seed 절편 $+ w_\parallel + w_\perp + b + d$. 적합값 $\hat m_c$는 $\mathbf{z}$와 정책 절편만의 함수라 $\mathbf{a}$와 공유항이 없다.
- 2단계: $a_c \sim$ 정책 seed 절편 $+ \beta_c \hat m_c$, $k_c = -\beta_c$. ($\mathbf{z}$를 도구 변수로 쓴 2단계 최소제곱과 같은 추정이다.)
- 1단계 설명력: 성분별 결정계수 $R^2$를 보고한다. **$R^2 < 0.3$인 성분의 $k$는 해석하지 않는다.**
- 보조(판정에 쓰지 않음): (i) 1단계에 교호작용 $w\cdot b$, $w\cdot d$ 4항 추가, (ii) 평균풍 대신 `chk_wind_x/y`, (iii) 바람을 뺀 $\mathbf{z} = (b, d)$만으로 1단계(바람에 묶이지 않은 부분), (iv) 정책 seed별.
- 단순 상관 corr($\mathbf{a}$, $\mathbf{m}$)은 공유항 때문에 근거로 쓰지 않는다(46b M4). 참고로만 함께 적는다.

#### 0.3a 분석 1 추가 항목 (지도교수 지시 49번 E-A 절 5-1, **이 사전 등록의 커밋 전·실행 전에 추가**)

- **(가) 분산 부등식(비순환).** 성분마다 $\mathrm{Var}(e) - \mathrm{Var}(m) = \mathrm{Var}(a) + 2\,\mathrm{Cov}(a, m) = 2C$, $C = \mathrm{Cov}(a, m) + \mathrm{Var}(a)/2$. $C < 0$이면(즉 $\mathrm{Var}(e) < \mathrm{Var}(m)$) 정책 몫이 예측기 오차를 일부 상쇄한다는 것이 공유항 없이 성립한다.
  - 자료 ①: exp_079 덤프 6개(`out/ea/dump/<s>/v3_s1{a,b}.npz`)의 착지 에피소드, 세계 좌표 x·y 성분. 구간은 정책 seed 안에서 에피소드를 재표집(B = 10,000, rng 20261210), 정책별과 세 정책 합산(정책별 층화).
  - 자료 ②: 이번 L0 평가(접근 축 ∥·⊥), 시나리오 군집 재표집.
  - 판정: 성분별로 $C$의 95% 구간 상한 < 0이면 "상쇄가 있다(비순환 근거)".
  - 한계(미리 적음): 공칭 예측 착지점에만 들어가는 잡음 $\eta$(관측 지연·센서 잡음으로 계산한 공칭 예측)는 $\mathbf{a}$에 $+\eta$, $\mathbf{m}$에 $-\eta$로 들어가 $C$를 $\mathrm{Var}(\eta)/2$만큼 낮춘다. 그래서 (가)만으로는 "정책의 거동이 보정한다"와 "예측 잡음"을 가르지 못한다. 이 구분은 (나)가 한다.
- **(나) 외생 변수 회귀.** 0.3절의 1·2단계 회귀가 이것이다(주 판정). 덤프 자료로도 같은 회귀를 보조로 한다: 덤프에는 화물 배율·지연이 기록되지 않으므로 1단계 $\mathbf{z}$ = 낙하 프레임(마지막 화물 탑재 프레임)의 참 바람 2채널 + 그 프레임의 바람 표류 추정(`drift`, 공칭 지연·공칭 계수로 참 바람을 적분한 값) 2채널, 성분 x·y. 낙하 시점은 정책이 정하므로 이 $\mathbf{z}$는 시나리오 변수만큼 외생적이지 않다는 한계를 함께 적는다.
- **(다) 정책 seed별 표.** 정책 seed별 $k_c$, $C_c$와 exp_079의 A1 − 기반 정책(s1 +11.5%, s2 −13.9%, s4 −8.5%)을 한 표에 둔다. 순서 일치 여부는 해석하지 않는다(정책 셋).
- 판정 갈래(0.7절)에는 (가)를 넣지 않는다. 46d 갈래는 (나)의 $k$로 정한다. (가)는 분석 4와 함께 E-A 가설의 근거 수준을 정하는 데 쓴다: 분석 4의 "H 지지"를 쓰려면 (가)의 $C$ 구간 상한 < 0도 같은 성분에서 성립해야 한다고 덧붙인다.

### 0.4 분석 2 — 관측 경로만 팔에서 정책이 향하는 점을 옮기는가 (46d 분석 2)

- 같은 (정책, 시나리오)에서 OBS와 L0이 모두 착지·낙하한 에피소드. $\Delta a_c = a^{\mathrm{OBS}}_c - a^{\mathrm{L0}}_c$, $x_c = \hat\delta^{\mathrm{OBS}}_c(t_r)$.
- OLS: $\Delta a_c \sim$ 정책 seed 절편 $+ \gamma_c x_c$. **옆 성분 $\gamma_\perp$가 주 근거**(진행 성분은 낙하 시점 변화와 섞임).

### 0.5 분석 3 — 낙하 판정 경로만 팔과의 대조 (46d 분석 3)

- 분석 2와 같은 방법으로 GATE 팔: $\Delta a_c = a^{\mathrm{GATE}}_c - a^{\mathrm{L0}}_c$를 $\hat\delta^{\mathrm{GATE}}_c(t_r)$에 회귀. 판정 경로만으로는 조향이 바뀌지 않아야 하므로 $\gamma_\perp \approx 0$이 예상이다. 진행 성분(낙하 시점)은 보고만 한다.

### 0.6 분석 4 — E-A 가설 검사 (탐색적)

- 가설 H(exp_079): 기반 정책이 예측기 오차 가운데 예측 가능한 몫의 일부($k$)를 이미 보정하므로, 예측기 오차 전체를 더하는 A1은 그 몫을 한 번 더 보정한다.
- H가 맞으면 정답 공간의 외생 성분에 대한 착지 오차의 기울기가 L0 ≈ $1-k$, A0 ≈ 0, A1 ≈ $-k$가 된다. 계산: 팔 X ∈ {L0, A0, A1, HAND}의 $e^{X}_c$를 정책 seed 절편 $+ s^{X}_c \hat m_c$로 OLS. $\hat m_c$는 분석 1의 L0 1단계 계수를 같은 시나리오의 $\mathbf{z}$에 적용한 값(팔과 무관).
- H 지지(탐색적) = 같은 성분 $c$에서 세 조건이 모두 성립: 분석 1의 $k_c$ 구간 > 0, $s^{A1}_c$ 구간 상한 < 0, $s^{A1}_c - s^{A0}_c$ 구간 상한 < 0. 부가로 $s^{A1}_c + k_c$의 구간이 0을 포함하는지(크기 일치) 적는다.
- H 불지지 = 두 성분 모두에서 $s^{A1}_c$ 구간이 0을 포함하거나 0보다 큼. 그 밖은 "부분 지지".
- 보조(서술용): $\Delta a = a^{A1} - a^{L0}$를 $\hat\delta^{A1}$에 회귀한 기울기, A0도 같게.
- 다중 비교 보정은 하지 않는다. 판정은 탐색적이며 원고의 주장으로 쓰려면 별도 실험이 필요하다고 적는다.
- 다음 실험 A3(예측기 오차 정답 × 배율, 49번 E-A 절 5-2)은 이번에 하지 않는다. `play.py --sl_gain`이 학습한 보정에 배율을 곱하는 인자로 이미 있어 코드 변경은 필요 없을 것으로 본다(A3 배정 때 확인).

### 0.7 통계, 회귀 확인, 결과 갈래

- 구간: 시나리오 군집 부트스트랩(600 시나리오를 재표집, 세 정책 seed를 한 시나리오에 묶음), 재표집마다 1·2단계를 다시 적합, **B = 10,000, rng 20261210**, 백분위 95%. 모든 분석이 같은 재표집 인덱스를 쓴다.
- 쌍 단언: 모든 팔·정책 seed에서 시나리오 필드(`scn_*` 12종과 `payload_bc_scale`, `release_delay`)가 같아야 한다. 평가 seed 집합 {6000, 7000, 8000}, 정책 seed 집합 {s1, s2, s4}, 파일당 200 에피소드.
- 회귀 확인(기존 동작 비트 불변): (1) 고치기 전 코드로 L0 s1 × seed 6000을 짧게(50 에피소드) 돌린 JSON과 고친 코드의 같은 실행이 기존 필드에서 같다. (2) 본 실행의 L0·OBS·GATE·HAND 36개 파일이 기존 `paper/data/pair/eval/SY_*`와 공통 필드에서 에피소드 단위로 같다. 다르면 원인을 노트에 적고 판정은 이번 재실행끼리 한다. (3) 단위 테스트: 두 경로 팔에서 `pred_gate − pred_nom` = 기록한 보정량, 관측 경로만 팔에서는 `pred_gate = pred_nom`이고 보정량은 0이 아님; 실제 HAND 팔 기록에서도 같은 항등식을 확인한다.

결과 갈래(46d E-0 (e) 그대로, 기준은 위 정의):

| 결과 | 원고 처리 |
|---|---|
| 분석 1의 $k$가 0보다 뚜렷이 크다(95% 구간 > 0) | "바람에 묶이지 않은 자체 보정"을 IV-C의 근거로 쓴다(46b D4 조건 충족) |
| $k$가 0과 구별되지 않거나 1단계 설명력이 낮다 | 자체 보정은 바람 사례(그림 3)로만 말한다. IV-C 식은 "근사적 설명" |
| 분석 2의 옆 성분 기울기가 −1에 가깝다(구간이 −1을 포함하거나 −0.7보다 작다) | VI-A "정책이 다시 비행한다"를 수치로 쓴다 |
| 기울기가 0에 가깝다 | 관측 경로의 이득은 낙하 시점 변화에서 온다고 쓴다. VI-A를 다시 쓴다. G-3을 필수로 올린다 |

해석 규칙(46d 표에 없는 경우를 미리 정함):

- 분석 1: 성분별로 판정한다. 첫 갈래는 "$R^2 \ge 0.3$인 성분 중 하나 이상에서 $k_c$ 구간 > 0"이면 성립으로 보고, 어느 성분인지 적는다. "바람에 묶이지 않은"이라는 표현은 보조 (iii)(바람 없는 1단계)에서도 $k_c$ 구간 > 0이고 그 1단계 $R^2 \ge 0.3$일 때만 쓴다. 그렇지 않으면 "외생 변수(주로 바람)로 추정한 자체 보정"으로 쓴다.
- 분석 2: "−1에 가깝다" = $\gamma_\perp$ 구간이 −1을 포함하거나 상한 < −0.7. "0에 가깝다" = 구간이 0을 포함하거나 구간 전체가 (−0.3, 0.3) 안. 둘 다 아니면 "중간(부분적 재비행)"으로 적고 46d 표의 어느 행도 그대로 적용하지 않는다(지도교수 논의).
- 분석 3: $\gamma_\perp$ 구간이 0을 포함하거나 (−0.3, 0.3) 안이면 "판정 경로만으로는 조향이 바뀌지 않는다" 확인. 아니면 이상으로 적는다.

### 0.8 코드 변경 계획

- `drone_airdrop/math_utils.py`: `release_correction(nominal, residual_action, scale, enabled)` = `apply_ccip_residual(...) − nominal`(잔차가 꺼져 있으면 0).
- `drone_airdrop/task_env.py` `_resolve_release`: 낙하 명령 순간 `_release_resid_xy`를 래치(`_release_nom_xy`와 같은 자리).
- `drone_airdrop/drone_airdrop_env.py`: 버퍼 초기화·리셋, 에피소드 스냅숏에 `release_resid_xy`.
- `eval_harness.signed_fields`: `resid_rel_along/left`(낙하 순간 진행 방향 좌표, 46d 이름), `resid_rel_x/y`, `pred_nom_x/y`(세계 좌표, 목표 지점 기준) 추가. 스냅숏에 키가 없으면 기존 필드만 낸다.
- 단위 테스트 `tests/test_release_resid.py`. 분석 스크립트 `paper/data/e0/e0_agg.py`.

### 0.9 실행 전 확인한 사실

- 관측 경로만 팔에서는 판정 호출이 공칭 예측을 쓰므로 `release_gate_xy` = `release_nom_xy`이고, 기존 기록의 `pred_gate − pred_nom`은 0이다. 그래서 보정량을 따로 기록해야 한다(46d (d)).
- 두 경로 팔에서는 `release_gate_xy = apply_ccip_residual(nominal, residual_action, scale)`이다(`task_env._ccip`, `math_utils.apply_ccip_residual`: 공칭 + 잔차 행동 × 2 m).
- 부호 있는 오차 필드는 `--scenario_sync`일 때만 기록된다(`eval_harness.collect`). exp_079의 평가는 `--scenario_sync` 없이 돌렸으므로 E-A 기록으로는 분석 4를 할 수 없어 A0·A1을 다시 돌린다.
- 기존 `SY_*` JSON에는 `scn_cruise_yaw`, `scn_wind_x/y`, `chk_wind_x/y`, `payload_bc_scale`, `release_delay`, `miss_x/y`, `pred_nom_along/left`(진행 방향 좌표)가 있다.
- 2026-12-10 시작 시 다른 GPU 계산 프로세스는 없었다.

## 1. 진행 기록

- 2026-12-10: 사전 등록 작성(이 파일).

## 2. 계획과 달라진 점

(실행 후 기록)

## 3. 결과

(실행 후 기록)
