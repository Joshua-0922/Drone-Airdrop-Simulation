---
date: 2026-12-07
tags: [research, baseline, survey, ccip, wind-estimation, nmpc, aerothrow, rma, e2e, reward, comparison]
status: active
type: research
---

# 외부 비교 방법 후보군 — L0 계열 밖의 비교 행을 무엇으로 채울 것인가

> **한 줄.** 논문 표 `tab:base`의 외부 방법은 정지 투하(T0)와 AeroThrow 규칙 이식(T2)뿐이다. 문헌·공개 코드·저장소를 조사해 후보 13개를 뽑았다. 가장 중요한 추가 행은 **바람 인지 CCIP**(온보드 바람 추정 + 항력 탄도 적분)이며, T2는 AeroThrow의 판정 규칙만 옮긴 것이라 "이미 반영"에 해당하지 않는다.
> 관련: [[research/related_work_survey]] · [[research/final_tables_v7]] · [[experiments/exp_055_s2r_baselines_unseen_dr_matched_gru]] · [[research/reward_design]] · [[research/residual_rl_exploration_collapse]] · [[sessions/session_2026-12-07]] · [[00_index]]

조사 방법: 하위 에이전트 4개(저장소 감사, 고전·바람 인지 문헌, 학습 기반 문헌, AeroThrow 대조)의 보고를 취합했다. **[확인]**은 원문이나 소스를 직접 열어 본 것, **[미확인]**은 서지나 검색 요약만 본 것이다. 미확인 항목의 수치는 원문 대조 전에는 논문에 쓰지 않는다.

## 1. 지금 표의 상태 (DR 1.0, 18–22 m, [[research/final_tables_v7]])

| 방법 | n | 배달률 % | 시간 s | CEP50 m | CEP90 m | succ@0.5 % | 출처 |
|---|---|---|---|---|---|---|---|
| T0 정지 투하 | 600 | 92.7 | 8.09 | 0.489 | 0.953 | 48.3 | 외부(퇴화 전략) |
| T2 1.0 m/s | 600 | 91.8 | 8.58 | 0.401 | 0.971 | 56.5 | 외부(AeroThrow 규칙) |
| T2 2.5 m/s | 600 | 93.0 | 6.16 | 0.746 | 1.447 | 26.0 | 외부(AeroThrow 규칙) |
| L0 | 1800 | 97.0 | 6.15 | 0.345 | 0.897 | 66.4 | 자체 |
| L0 + GRU | 1800 | 96.9 | 6.15 | 0.249 | 0.558 | 84.7 | 자체 |
| L0 + RMR | 1800 | 96.9 | 6.15 | 0.212 | 0.481 | 88.1 | 자체(제안) |

저장소 감사에서 확인한 사실:
- **"단순 CCIP"는 이미 있다.** 공칭 예측기 `_nominal_impact`(`drone_bombard_env.py:1379`)는 수직 속도, 투하 지연 평균, 장착 기하, 자기 속도 항력을 포함하고 바람만 모른다. T1(임계 CCIP)은 판정 100 Hz에서 T2와 수치가 같아져 표에서 빠졌다(Rule 32).
- **바람만 아는 오라클**이 코드에 있다(`oracle_impact_residual(wind_only=True)`, `drone_bombard_env.py:1451`). 새 플랜트에서 규칙 팔로 돌린 적은 없다.
- L0는 바람 표류의 약 45%를 스스로 보정한다(exp_050). 그래서 L0 위에 참 바람 보정을 전량 주입하면 나빠진다. 바람 인지 규칙 팔은 L0가 아니라 **스크립트 통과 비행 위**에 얹어야 한다.
- 기준선과 학습 팔은 같은 평가 seed인데도 공유 시나리오가 0개여서 비쌍 비교이다(exp_061). 새 규칙 팔을 `baseline_drop.py`에 넣으면 T0·T2와는 쌍이 된다.
- `baseline_drop.py`에는 `--wind_gust`, `--model_err_set`이 없어 기준선은 바람 시간 구조 조건에서 평가된 적이 없다.
- 기준선은 잡음·지연이 없는 참 상태를 읽는다(`baseline_drop.py:260-262`). 기준선에 유리한 쪽이다.
- E2E 팔(L2, `--e2e`, `residual.mode="direct"`)은 구현만 되어 있고 실행한 적이 없다.

## 2. T2와 AeroThrow 대조 — 판정: 부분 반영

원문 arXiv:2507.13903v1 [확인]. 기체는 쿼드로터 + 델타 팔 + 전자석(약 1.59 kg, 화물 200 g)이다.

| AeroThrow 요소 | T2 반영 | 결과 |
|---|---|---|
| Alg. 1 판정(예측 구간 착지 오차의 argmin이 현재이면 투하) | 반영 | 같은 규칙 |
| 예측 상태열 = NMPC 풀이 | 미반영(등속 외삽 12스텝) | 핵심 격차. 이식 가능 |
| NMPC 궤적 추종(식 11, 상태 $[p, v, q]$, 입력 $[T, \omega]$, ACADO + qpOASES) | 미반영(방위 추종 속도 명령 + PX4 PID) | 축약 모델로 이식 가능 |
| NDOB 외란 추정(식 13) | 미반영 | 가속도 잔차 관측기로 이식 가능 |
| INDI 각속도 루프 | 미반영 | 저수준 루프는 플랜트로 고정, 이식 대상 아님 |
| MINCO 계획기 + 착지 제약 창 $\tau$ | 미반영(통과 속도 직접 지정) | 등속 직선 참조로 대체 |
| 델타 팔 추종 오차 보상 | 없음 | 이식 불가(하드웨어 부재) |
| 탄도: 중력만(항력·바람 없음) | T2가 더 강함(항력 + 명목 지연) | 기준선에 유리, 유지 |

- NMPC의 $N$, 주기, 가중치, NDOB 이득은 원문에 수치가 없다. 원 구현 코드는 공개되지 않았다(저장소에 README와 그림 1장뿐).
- 추론(실행으로 검증 필요): 환경이 투하 순간을 100 Hz 첫 교차로 정하므로 예측열을 NMPC 것으로 바꿔도 투하 시점은 거의 같을 것이다. 차이는 NMPC + 외란 관측기가 바람 속 통과 궤적을 얼마나 지키는가에서 나올 것이다.
- 서지 주의 [미확인]: arXiv v1 저자는 5명, `refs.bib`의 `li2026aerothrow`는 6명이다. RA-L 게재본과 대조가 필요하다.

**재구현 설계(권고 A안).** 축약 속도 응답 모델 위의 배치 MPC(torch):
$$\dot p=v,\quad \dot v=\mathrm{sat}\big(k_p(v_f-v)\big)+\hat d,\quad \dot v_f=(u-v_f)/\tau_f$$
외란 관측기 $\hat d\leftarrow\hat d+c\,(a_{meas}-a_{model}-\hat d)\Delta t$, 비용은 식 11의 참조 추종형, $N=12$, $dt=0.1$ s. 풀이의 예측 상태열을 `_nominal_impact`에 넣어 Alg. 1을 그대로 적용한다. `--arm nmpc`로 추가하고 `argmin`은 남긴다. 조정은 검증 seed 1000에서만 하고 선택 기준은 CEP이 아니라 참조 추종 RMSE로 둔다. 공수 2–3일. acados per-env(B안)는 속도 명령 인터페이스를 우회해 플랜트 조건이 달라지므로 권하지 않는다.

## 3. 후보군

### 3.1 학습 없는 규칙·모델 기반

| # | 후보 | 출처 | 쓰는 정보 | 공수 | 공정성 위험 |
|---|---|---|---|---|---|
| C1 | **바람 인지 CCIP**: 온보드 바람 추정 + 바람 포함 항력 탄도 적분으로 조준점·게이트 보정 | 탄도: Mathisen 외, *Autonomous Robots* 2020 [확인]. 추정: PX4 EKF2 drag fusion [확인], Neumann & Bartholmai 2015 [미확인] | 자세, 속도, 명령 속도 (RMR과 같은 정보) | 1–2일 | 기체 항력 계수를 참값으로 주면 특권. 무풍 로그에서 식별해야 함 |
| C2 | **PX4 `bottle_drop` 재현**: 로그 바람 프로파일, $v_z=0$, 신호 지연 항, "멀어지기 시작하면 투하" | PX4-Autopilot v1.10.2 `src/examples/bottle_drop`, BSD-3 [확인] | 바람 추정값(C1의 추정기 공용) | 0.5일 | 논문이 아님. 원형 투하 조건이 공용 게이트와 다름 |
| C3 | **바람 보정 정지 투하**: 정지 중 기울기로 바람 추정 후 오프셋 | Liuswanto & Jenie, IOP 2021 [미확인: 본문 수치] | 자세 | 0.5일 | 정지 투하이므로 T0의 강화판 |
| C4 | **NMPC 투하 팔**(§2 A안) | AeroThrow [확인] | 자기 상태 | 2–3일 | 축약 모델이므로 "NMPC" 명칭에 한정 서술 필요 |
| C5 | 바람 오라클 CCIP(참 바람) | CARP 계보(Yakimenko) | 특권 | 0.5일 | 기준선이 아니라 참조 행으로 표기 |
| C6 | 단순 CCIP(T1) | Mathisen 2017 [미확인: 본문] | 자기 상태 | 0 | T2와 수치가 같아 중복. 각주용 |

Mathisen 2020의 모델(식 3–4, [확인]):
$$\dot{\mathbf v} = \begin{bmatrix}0\\0\\g\end{bmatrix} - \frac{C_D\rho A}{2m}\,V_r\,(\mathbf v-\mathbf w),\qquad V_r=\lVert \mathbf v-\mathbf w\rVert$$
고정익 X8, 50 m, 18 m/s에서 평균 오차 5.5–7.2 m. 바람은 자동조종장치 추정값을 쓴다. 본 저장소의 `integrate_payload_impact`와 구조가 같다.

PX4 drag fusion의 모델(튜닝 스크립트, [확인]):
$$a_{x}^{b} = -M\,v^{b}_{rel,x} - \frac{\rho}{2\,B_x}\,v^{b}_{rel,x}\,\lVert \mathbf v_{rel}\rVert,\qquad \mathbf v_{rel}=\mathbf v_{gps}-\mathbf w$$

찾지 못한 것: 멀티로터가 이동 중 투하하면서 온보드 추정 바람을 투하점 계산에 넣고 착지 정확도를 보고한 출판물. C1은 문헌 구성요소의 조합이며, "없다"가 아니라 "찾지 못했다"로 쓴다.

### 3.2 학습은 하지만 RL은 아닌 것

| # | 후보 | 출처 | 내용 | 공수 |
|---|---|---|---|---|
| C7 | **바람 회귀 → 해석 CCIP** | Neural-Fly(Science Robotics 2022), WA-TD3(IJCAI-26) 계열 | RMR과 같은 특징·자료로 $(\hat w_x,\hat w_y)$를 지도 회귀해 탄도식에 대입. 정답 공간(바람 대 착탄 오차)만 다르다 | RMR 적합 수준 |
| C8 | 상수 편향 보정 | MC-PILOT(arXiv:2502.05595) 계열 | 과거 착지 오차 평균으로 고정 보정. 조건 무관 편향의 몫을 분리하는 하한선 | 수 시간 |
| C9 | 무이력 잔차(TossingBot식) | Zeng 외, RSS 2019 | 이미 제거 실험 행으로 있다(`/tmp/abl9/fit/sT/mlp_obs.pt`) | 0 |

### 3.3 강화학습 (재학습 필요)

| # | 후보 | 출처 | 보상 | 재학습 |
|---|---|---|---|---|
| C10 | **E2E 투하 정책** | Zhai 외(Scaramuzza), "Learning to Throw", arXiv:2606.27603 [확인]. 코드 미공개 | **변경** (아래) | PPO 전체 |
| C11 | **RMA식 잠재 적응**: 특권 $e=(w_x,w_y,\mathrm{bc},t_{delay})$ → 잠재 $z$, 2단계에서 이력으로 $\hat z$ 회귀. 정책이 보정 채널 `[5:7]`을 직접 출력 | Kumar 외, RSS 2021 [확인] | L0 보상 그대로 | PPO 전체 + 2단계 |
| C12 | 순환 정책 + 특권 critic | Peng 외, ICRA 2018 [확인] | L0 보상 그대로 | PPO 전체 |
| C13 | 외란 추정 입력 정책(DATT식) | Huang 외, CoRL 2023 [확인] | L0 보상 그대로 | PPO 전체 |

원 논문 보상을 가져올 수 있는 것은 C10뿐이다. C11–C13의 원 보상은 다른 과제용(보행, 푸시, 궤적 추종)이라 L0 보상을 써야 한다.

공통 위험: 보정 채널을 PPO로 학습하면 Rule 44(탐험 std 소멸)가 그대로 적용된다(exp_032·033). 실패를 "RMA가 진다"로 보고하면 허수아비 비교가 된다. dry-run 판정 기준(보정 출력의 참 표류 대비 $R^2 > 0$, 300 iteration 이내)을 미리 정한다.

## 4. 보상 함수

### 4.1 현재 L0 보상 (`TaskRewardCfg`, `task_env.py`)

$f$ = 투하 전, $det$ = 참 거리 7 m 이내, $d$ = 표적까지 수평 거리, $\hat d$ = 공칭 예측 착탄 오차, $e$ = 실제 착지 오차.

$$r_t = 0.1\Big[f\big(-\lVert\omega\rVert^2-(\phi^2+\theta^2)-\lVert\Delta a_{vel}\rVert^2-2.3-2(1-det)-0.5\,h_{out}+3(d_{t-1}-d_t)-n_{gate}\big)$$
$$+\,det\cdot f\big(30(e^{-\hat d_t}-e^{-\hat d_{t-1}})+gate\big)+20\cdot\mathbb 1_{release}+\mathbb 1_{land}\big(300e^{-e}+100\cdot\mathbb 1[e\le1.0]\big)-200\cdot\mathbb 1_{fail}-30\cdot\mathbb 1_{timeout\wedge\neg release}\Big]$$

### 4.2 Zhai 2026 원문 보상 [확인]

$$r_t = r^{\mathrm{carry}}_t + r^{\mathrm{rel}}_t + r^{\mathrm{neg}}_t,\qquad r^{\mathrm{rel}} = \mathbb 1_{\mathrm{rel}}\big[k_\ell e^{-\lambda\|\hat x_{\mathrm{imp}}-x_g\|} - k_h t_{\mathrm{hit}} - k_p g_q\big],\quad r^{\mathrm{time}} = -\gamma_t\,\Delta t_{\mathrm{ctrl}}$$

$k_\ell=500$, $\lambda=2.5\,\mathrm{m^{-1}}$, $k_h=2.0$, $k_d=50$, $\gamma_t=2.0\,\mathrm{s^{-1}}$. $\hat x_{\mathrm{imp}}$는 투하 순간의 무항력 탄도 예측이다. 원 조건은 CTBR 50 Hz, 표적 1.5–2.5 m, 바람·항력 없음, 착지 오차 0.08–0.13 m.

### 4.3 C10용 각색안 (승인 대상)

$$r_t=\kappa\Big[f_t\Big(w_p(d_{t-1}-d_t)-\gamma_t\Delta t-\beta\sum_{j=1}^{4}c^\Delta_j\big(\eta|\Delta u_j|+\Delta u_j^2\big)+\alpha_v\|v\|^2+\alpha_\omega\|\omega\|^2\Big)+\mathbb 1_{\mathrm{landed}}\big(k_\ell e^{-\lambda\varepsilon}-k_h t_{\mathrm{hit}}\big)-k_d\mathbb 1_{\mathrm{fail}}\Big]$$

- 원문에서 가져온 것: 3분해 구조, $k_\ell=500$, $k_h=2$, $k_d=50$, $\beta=0.5$, $\eta=0.2$, $\alpha_v=\alpha_\omega=-10^{-3}$, 명령 변화율 형태.
- 각색: 무항력 예측 $\hat x_{\mathrm{imp}}$를 실제 착지 오차 $\varepsilon$로 교체(그대로 두면 바람을 배울 신호가 없다). 케이블 항 삭제. 20 m 접근 항 $w_p=3$ 추가. $c^\Delta_j=0.025$, $\kappa=0.1$.
- 변형 (1a) 원문 계수: $\gamma_t=2.0$/s, $\lambda=2.5$. 정확도 대 시간 교환비 $k_\ell/\gamma_t=250$ s로 L0($300/23\approx13$ s)의 약 19배이다. 정책이 감속해 정지 투하에 가까워질 가능성이 크다(추론).
- 변형 (1b) 교환비를 L0에 맞춤: $\gamma_t=38$/s, $\lambda=1.0$.
- L0 보상에 있고 여기에 없는 것: 조준 포텐셜, 게이트 항, 배회 벌점, 투하 신호, 성공 보너스, 미탐지 벌점.

## 5. 권고 우선순위

1. C1 바람 인지 CCIP — 심사자가 가장 먼저 물을 "바람을 해석적으로 추정해 넣으면 되지 않는가"에 대한 답이다.
2. C7 바람 회귀 → CCIP, C8 상수 편향 — 보상과 무관하고 비용이 작다.
3. C4 NMPC 투하 팔 — T2를 원 방법에 맞춘다.
4. C2 `bottle_drop`, C3 바람 보정 정지 투하 — 공개 구현과 T0 강화판.
5. C11 RMA식 — 보상 변경 없이 재학습만.
6. C10 E2E — 보상 변경 승인 후.

## 6. 확인하지 못한 것

- Mathisen 2017 본문 수식, Liuswanto 2021 본문 수치, 세르비아 CCIP/CCRP 논문 서지, AFMAN 11-231의 CARP 수식.
- RA-L 게재본 AeroThrow와 arXiv v1의 차이.
- NMPC 재구축 시 수치 변화의 크기.
- 공개 저장소에 투하·투척 과제를 담은 것은 찾지 못했다. Zhai 2026 코드는 "게재 승인 시 공개"로 적혀 있다.
