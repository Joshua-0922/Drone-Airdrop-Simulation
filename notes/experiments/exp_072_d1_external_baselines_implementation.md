---
date: 2026-12-08
tags: [experiment, documentation, external-baselines, wind-estimation, nmpc, rule-baselines, reproducibility, m1, r3, d1]
status: completed
type: experiment
wandb_run: "none (documentation)"
---

# exp_072 — D1: 외부 비교 방법의 구현 기록

관련: [[research/paper_revision/15_advisor_decision_r3]] (8.3절 D1, 9절 D-3, 26번 행 36) · [[research/external_baseline_candidates]] (후보 조사) · [[research/external_baselines_fresh_seed_verdict]] (판정) · [[experiments/exp_069_m1fresh_external_baselines_fresh_seeds]] (확인용 seed 평가) · [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] (정지 낙하 문턱 재선택) · [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]] (쌍 시나리오) · [[experiments/training_history]] · [[00_index]]

## 목적과 범위

지도교수 r3 결정(15번 8.3절 D1)이 요구한 외부 비교 팔의 구현 기록이다. 이 팔들은 다른 작업 흐름에서 구현·조정되었고, 이 노트를 쓴 세션은 **코드·커밋 메시지·저장소에 복사된 평가 JSON의 meta·실험 노트만** 읽었다. GPU 실행, 코드 수정, 단위시험 실행은 하지 않았다(호스트 python3에 torch가 없음). 실행 사본·실행 로그 디렉터리는 읽지 않았다. 코드 기준은 커밋 `046598d`이다(작성 시점 작업 트리의 `baseline_drop.py`에는 다른 작업 흐름의 E20 횡 조향 인자 `--lat_steer_gain`이 기본값 0으로 추가되는 중이며, 이 노트는 그 변경을 다루지 않는다). 원고 줄 번호도 이 시점 작업 트리 기준이다.

대상 팔:

| 팔 | 실행 인자 | 코드 |
|---|---|---|
| 바람 인지 등속 통과 | `baseline_drop.py --arm windccip --pass_speed V` | `baseline_wind.py` + `baseline_drop.py` |
| PX4 낙하 기능 재현 | `--arm bottledrop --pass_speed V` | 같음 |
| 바람 보정 정지 낙하 | `--arm hoverwind [--hover_radius R --hover_speed S]` | 같음 |
| 참 바람 참조판(배치 불가) | 위 팔 + `--wind_source true` | 같음 |
| 축소 모델 MPC + 외란 관측기 | `--arm nmpc --pass_speed V` | `baseline_nmpc.py`, `_nmpc_ident.py` |
| 같은 정책 위 추정 바람 보정 | `play.py --wind_residual <wind_gi.pt> --wind_gain g` | `play.py`, `_fit_sl_residual.py --label wind` |
| 같은 정책 위 참 바람 참조 | `play.py --wind_residual_true --wind_gain g` | `play.py` |

모든 팔은 학습 팔과 같은 환경, 같은 낙하 판정(환경의 100 Hz 판정, 판정 반경 `cfg.release.radius` = 1.5 m, 고도·속도·기울기 조건), 같은 채점(참 목표 지점)을 쓴다(`baseline_drop.py` 머리 설명 "Fairness notes").

## 0. 공통 — 온보드 바람 추정기 (규칙 팔 세 개와 참조판이 공유)

### 0.1 식

`baseline_wind.py` 머리 설명과 `WindEstimator`(코드 확인). 기체를 몸체 $z$축 추력, 중력, 수평 공력 $d$를 받는 질점으로 보면

$$m\mathbf a = T\mathbf b_z + \mathbf d - mg\mathbf e_z \;\Rightarrow\; \frac{\mathbf d_{xy}}{m} = \mathbf a_{xy} - (a_z+g)\frac{\mathbf b_{xy}}{b_{zz}}$$

이므로 추력과 질량 없이 자세($\mathbf b_z$)와 자기 가속도만으로 항력 비력을 얻는다($b_{zz}$는 0.2 아래로 자르지 않음). 정상 비행에서는 기울기 방법(Neumann & Bartholmai 2015, 코드 주석의 인용)과 같고, 가속도 항을 포함하면 PX4 EKF2의 멀티로터 항력 융합이 읽는 양과 같다. 항력 모형은 PX4의 형태

$$\frac{\mathbf d}{m} = -M\mathbf v_{rel} - c\,\lVert\mathbf v_{rel}\rVert\,\mathbf v_{rel},\qquad \mathbf v_{rel} = \mathbf v - \mathbf w$$

이고, 매 정책 스텝(10 Hz) 이 식을 $\mathbf v_{rel}$에 대해 닫힌 꼴로 풀어 $\hat{\mathbf w} = \mathbf v - \mathbf v_{rel}$을 얻은 뒤 1차 저역 통과($\alpha = 1 - e^{-\Delta t/\tau}$, $\tau$ = 1.0 s)를 건다. 저역 통과 위치는 `wind`(스텝마다 역산 후 바람을 거름, 기본값)와 `accel`(비력·속도를 거른 뒤 한 번 역산) 두 가지가 구현되어 있다. 새 에피소드에서 추정값을 0으로 되돌리고 첫 유효 측정에서 다시 시작한다.

### 0.2 상태 입력 (코드 확인)

- **참 상태**: `u._robot.data.root_lin_vel_w`(시뮬레이터의 참 선속도)와 `u._robot.data.root_quat_w`(참 자세). 관측 잡음·주행 거리계 지연·편향이 없다.
- **가속도**: 가속도계가 아니라 참 속도의 정책 스텝 간 유한 차분($\Delta t$ = 0.1 s). 자세는 두 끝점의 평균.
- 참 바람(`u._wind_xy`)은 제어 경로에서 읽지 않는다. 읽는 곳은 `--wind_source true`(참조판)와 `WindDiagnostics`(낙하 순간 추정 오차 기록, 제어에 되먹임 없음) 두 곳뿐이다.
- 규칙 팔의 접근 제어기·낙하 규칙도 참 위치·속도를 읽는다(`--state_source true`가 기본값; exp_070이 `observed` 판을 따로 평가). 목표 지점은 정책과 같은 지각 목표(검출 반경 안에서만 보이고 화소 양자화된 값, `_perceived`)이다.

### 0.3 항력 계수 식별

| 항목 | 값 | 근거 |
|---|---|---|
| $M$ | 0.00195 s⁻¹ | `DRAG_LIN_M` 상수(코드), 모든 평가 JSON meta `wind_drag_M` |
| $c$ | 0.03084 m⁻¹ | `DRAG_QUAD_C` 상수(코드), meta `wind_drag_c` |
| 저역 통과 | 1.0 s, `wind` 영역 | `WIND_LPF_TAU_S`, `WIND_LPF_DOMAIN`(코드), meta `wind_lpf_tau`, `wind_lpf_domain` |
| 식별 자료 | 무풍(`--dr_scale 0`) 비행 4회: 등속 통과 1.0 / 2.5 / 4.0 m/s(seed 900 / 901 / 902), 정지 접근 1회(seed 903), 자기 속도 0.2–4.4 m/s, **156,758 표본** | `baseline_wind.py` 상수 위 주석 |
| 적합 품질 | 잔차 RMS **0.031 m/s²**, 신호 RMS 0.310 m/s² | 같은 주석 |
| 적합법 | $\mathbf a = -M\mathbf v - c\lVert\mathbf v\rVert\mathbf v$의 최소제곱(무풍이므로 $\mathbf v_{rel} = \mathbf v$). 한 계수가 음수이면 나머지 한 항만으로 다시 적합 | `fit_drag_model`, `_fit_main` |
| 재현 경로 | `baseline_drop.py --wind_id_dump PATH`(어느 팔 위에서든 추정기를 수동으로 돌려 (속도, 항력 비력) 표본 저장) → `baseline_wind.py --fit dump.pt ...` | 코드 |

- 시뮬레이터 설정의 기체 항력 계수를 복사하지 않고 식별했다는 것은 코드 주석의 서술이며, 상수 값이 설정 파일 값과 다른지는 이 세션이 대조하지 않았다.
- 지도교수 메모의 "무풍 비행 seed 900–903, 156,758 표본, 잔차 RMS 0.031 m/s²"는 **코드 주석과 일치한다**. 다만 식별 덤프 파일과 `--fit` 출력 기록은 저장소에 없어, 수치 자체를 자료에서 다시 확인하지는 못했다. 어느 팔 위에서 식별 비행을 했는지(등속 통과 = `argmin`인지)도 주석에 없다.
- 식별 덤프는 유효 측정이 있는 모든 스텝을 기록하며 낙하 전후를 구분하지 않는다(`WindArm.step`). 페이로드를 단 구간과 뗀 구간이 섞였을 수 있다(영향은 확인하지 않음).
- 낙하 순간 추정 오차(진단 기록, `*.windest.json`): 확인용 seed에서 RMSE 0.24–0.26 m/s, 중앙값 0.12–0.15 m/s, 90 백분위 0.39–0.44 m/s(exp_069 E2).

## 1. 바람 인지 등속 통과 (`--arm windccip`)

**원 방법과 출처.** 고정익 정밀 낙하의 탄도 예측(Mathisen 외 2020, `mathisen2020ballistic`, 식 3–4: 바람 포함 이차 항력 질점 상미분방정식)과 자동조종장치 바람 추정값의 조합. 추정기 쪽은 PX4 EKF2 항력 융합의 모형(refs.bib 키 없음)과 기울기 방법(Neumann & Bartholmai 2015, refs.bib 키 없음). 후보 조사(external_baseline_candidates 3.1절 C1)에 따르면 "멀티로터가 이동하며 온보드 추정 바람을 낙하점 계산에 넣고 착지 정확도를 보고한 출판물"은 찾지 못했으므로, 이 팔은 문헌 구성요소의 조합이다.

| 옮긴 것 | 옮기지 않은 것(이유) |
|---|---|
| 바람 포함 이차 항력 질점 낙하 적분(`wind_ccip_impact` → `integrate_payload_impact`, 물리 스텝 적분) | 고정익 기체·대기속도 센서·자동조종장치 바람 추정(멀티로터에 해당 센서 없음 → 0절 추정기로 대체) |
| 예측 착지점을 바람만큼 옮겨 낙하 시점을 정함 | Mathisen의 낙하 경로 계획(이 환경은 등속 직선 통과를 공용 접근 제어기로 비행) |
| — | 화물의 에피소드별 항력 계수·실제 낙하 지연(특권 정보라 공칭값 사용: 항력 계수 = `payload_phys_drag_k / payload_phys_mass`, 지연 = `release_delay_mean`) |

**동작(코드 확인).** 공칭 예측 착지점과 추정 바람 예측 착지점의 차이를 잔차 행동 채널(`act[:, 5:7]`)로 내보내고, 유도 목표점도 같은 양만큼 바람 반대쪽으로 옮긴다(오라클 팔 T3와 같은 "두 반쪽" 논리). 보정 권한은 오라클과 같은 ±2.0 m(`residual.scale` ← `oracle_scale`, 축별 ±1로 포화). 낙하 규칙은 등속 통과 T2(`argmin`)와 같다: 12 스텝 등속 외삽의 예측 착지 오차(보정 포함)가 지금 최소이고 판정 반경 안이면 낙하(AeroThrow Alg. 1의 이식). 환경의 100 Hz 판정도 보정이 더해진 예측으로 시점을 정한다.

**조정.** 통과 속도 1.0 / 1.5 / 2.5 m/s, 낙하 고도 `--release_alt 5.3`은 바람을 추정하지 않는 등속 통과 기준선(T2)과 같은 값을 그대로 썼다(exp_066 평가 팔 표의 `out/run_rule_final.sh`와 같은 인자). 이 팔을 위해 seed 1000에서 통과 속도·저역 통과 시간 상수·저역 통과 위치를 고른 기록은 **찾지 못했다**.

## 2. PX4 낙하 기능 재현 (`--arm bottledrop`)

**원 방법과 출처.** PX4-Autopilot v1.10.2 `src/examples/bottle_drop`(BSD-3, 논문 아님; refs.bib에는 PX4 자체 `meier2015px4`만 있고 이 예제의 키는 없음). 상수는 소스 파라미터 그대로: 지면 거칠기 $z_0$ = 0.03 m, 신호 지연 0.084 s, 낙하 적분 $\Delta t$ = 0.01 s, 정지 고도 0.05 m.

| 옮긴 것 | 옮기지 않은 것 / 바꾼 것(이유) |
|---|---|
| 0.01 s 명시적 오일러 낙하(이전 스텝 가속도로 속도·위치 갱신), 이차 항력 $F_d = \tfrac12\rho A c_d v^2$(여기서 `drag_k` = `payload_phys_drag_k`, 질량 = `payload_phys_mass`, 공칭값) | 원 소스는 1차원(바람을 맞받는 접근, $v_{rx} = v_x + v_w$). 여기서는 지면 속도와 바람을 2차원 벡터로 일반화하고 $\mathbf v - \mathbf w(h)$를 상대 속도로 씀. 순수 맞바람에서 원 루프와 같음을 단위시험으로 확인(`test_bottle_drop_matches_scalar_px4_loop_in_headwind`) |
| 로그 바람 분포 $\mathbf w(h) = \mathbf w\,\ln(h/z_0)/\ln(h_0/z_0)$ | `BD_WIND_MIN`(0.5 m/s 미만에서 임의 방향을 고르는 원 동작): 상수는 정의되어 있으나 코드에서 쓰이지 않음 |
| 낙하 순간 수직 속도 0 가정, 신호 지연 0.084 s 동안의 수평 이동 | 원 임무 비행(경로점·접근 방향 계획) → 공용 접근 제어기의 등속 통과로 대체. 바람 추정 → 0절 추정기(원 소스는 PX4 추정기의 바람) |
| "정밀도 안이고 곧 멀어질 때 낙하": 지금 거리 ≤ 판정 반경 그리고 지금 거리 < 한 루프 뒤(정책 한 스텝, 현재 지면 속도) 거리 | 정밀도 문턱 → 환경 판정 반경(1.5 m)으로 통일(모든 팔 같은 판정) |

- 커밋 `7ff68e2`가 "곧 멀어질 때" 조건(미래 거리 시험)을 넣었다. 그 전에는 정밀도 조건만 두었고, 커밋의 코드 주석에 따르면 이때 10 Hz 첫 스텝에서 약 1.4 m 밖에서 낙하했다. 구 seed 평가(`paper/data/r1_ext/final/BD*`)가 이 수정 뒤 코드로 돌았는지는 JSON meta에 커밋이 없어 **확인하지 못했다**.
- 유도 목표점 이동과 잔차 채널 출력은 바람 인지 등속 통과와 같다(`steer_xy = aim − residual × scale`).
- 소거 인자 `--bd_no_wind_profile`(균일 바람)이 구현되어 있으나 평가 기록은 없다.
- **통과 속도.** 1.0 / 1.5 / 2.5 m/s(확인용 seed는 세 속도, 쌍 시나리오 exp_070은 1.0만). 이 값은 등속 통과 기준선의 속도 집합과 같고, 이 팔을 위해 고른 기록은 **찾지 못했다**(26번 행 36의 질문).

## 3. 바람 보정 정지 낙하 (`--arm hoverwind`)

**원 방법과 출처.** 목표 위에서 정지해 기울기로 바람을 추정한 뒤 낙하 위치를 바람 쪽으로 옮기는 쿼드로터 모의 연구(Liuswanto & Jenie 2021, `liuswanto2021airdrop`; 후보 조사에서 본문 수치는 미확인으로 표시). 이 팔은 정지 낙하 기준선 T0(`hover`)의 바람 보정판이다.

**동작(코드 확인).**
- 접근은 P 제어(`pass_speed` = 0, 감속하며 접근)이며, 접근점 = 지각 목표 − (현재 고도에서 **정지 상태로 낙하할 때**의 추정 바람 표류). 표류는 `wind_ccip_impact`를 속도 0, 수직 속도 0으로 부른 값이다.
- 규칙 판정: 이동된 접근점과의 수평 거리 ≤ `hover_radius`, 수평 속도 ≤ `hover_speed`, |수직 속도| ≤ 1.0 m/s.
- 이 팔도 `WindArm.step`이 계산한 보정(현재 속도로 계산한 추정 바람 예측 착지점 − 공칭 예측 착지점)을 잔차 채널로 내보낸다. 따라서 환경의 100 Hz 낙하 판정이 보는 예측 착지점에도 바람 보정이 들어간다. 즉 **"판정 함수는 같고 판정 기준점만 옮긴다"는 설명은 규칙 판정에 대해서만 맞고, 환경 판정에는 보정된 예측이 쓰인다**(원고 05_experiments.tex:42 주석의 서술과 다른 점, 아래 7절).

**조정 (exp_066 2절, 기록 확인).** 원래 문턱(0.8 m, 0.6 m/s; `baseline_drop.py` 기본값)에서는 낙하 순간 수평 속도 중앙값이 0.54 m/s여서 실제로 정지하지 않았다. 검증 seed 1000에서 격자 반경 {0.3, 0.5} m × 수평 속도 {0.1, 0.2, 0.3} m/s, 규칙 "배달률 하락 < 2.0 %p인 조합 중 착지 오차 중앙값 최소"(결과 보기 전 결정, 11번 4.2절)로 **0.5 m, 0.1 m/s**를 골랐다(배달 88.0%, 중앙값 0.279 m, 낙하 속도 중앙값 0.09 m/s → "정지" 이름 유지). 하락 정확히 2.0 %p를 허용으로 읽었다면 0.3 m, 0.3 m/s가 선택되었을 것이다(평가 안 함). 격자 6개와 원래 문턱, 모두 7개 설정의 평가 JSON(추정 오차 기록 `*.windest.json` 포함 14개 파일)이 `paper/data/r1_ext/r1exp/eval/VAL_hoverwind_r*_v*_s1000.json`에 있고, meta의 `hover_radius`·`hover_speed`가 파일 이름과 같음을 확인했다. 26번 행 36의 질문("문턱을 seed 1000에서 골랐는가")에 대한 답은 **예**이다.

## 4. 참 바람 참조판 (`--wind_source true`)

`WindArm._wind_for_control`이 추정값 대신 환경의 매 스텝 참 바람(`u._wind_xy`, 평균풍 + 돌풍)을 돌려준다. 추정기는 진단용으로 계속 돈다. 바람 인지 등속 통과·정지 낙하판에서는 첫 호출 때 보정이 환경의 바람만 오라클(`oracle_impact_residual(wind_only=True)`)과 같은지 단언한다(`atol` 1e-5). meta에 `privileged: true`가 기록된다. 평가 파일: `WCTRUEv1.0/2.5`, `HWTRUE`(구·새 seed).

## 5. 축소 모델 MPC + 외란 관측기 (`--arm nmpc`)

**원 방법과 출처.** AeroThrow(`li2026aerothrow`; 코드 주석은 arXiv:2507.13903): NMPC 궤적 추종(식 11), 외란 관측기(식 13), 예측 상태열 위의 낙하 시점 재평가(Alg. 1). 원문에는 예측 구간·가중치·관측기 이득의 수치가 없고 원 구현 코드도 공개되지 않았다(후보 조사 2절). 따라서 아래 수치는 모두 이 저장소에서 정한 것이다.

| 옮긴 것 | 옮기지 않은 것(이유) |
|---|---|
| 참조 추종 MPC의 비용 형태(상태 오차, 입력 오차, 종단 상태 오차; 입력 상한) + 환경의 명령 변화율 한계를 제약으로 추가 | 강체 쿼드로터 모형(식 2–3)과 집합 추력·각속도 입력 → 공용 플랜트 인터페이스(10 Hz 속도 명령 → PX4형 캐스케이드)를 지키려고 **폐루프 속도 응답 축소 모형**으로 대체 |
| 관측기 식 13의 1차 갱신 형태: $\hat d \leftarrow \hat d + c\,(a_{meas} - a_{model} - \hat d)\,\Delta t$ | 관측기 대상: 기체에 걸린 외력 → 폐루프의 가속도 잔차. IMU 주기의 50 Hz 버터워스 필터 → 10 Hz에서 재현 불가(나이퀴스트 5 Hz), 1차 갱신 자체가 유일한 필터 |
| Alg. 1을 MPC 예측 상태열에서 평가, 재평가 창 `while t_r − h ≤ t ≤ t_r + h`(경로 좌표의 창으로 구현, `alg1_window` = 1) | 델타 팔 보상, INDI 각속도 루프, MINCO 계획기(→ 등속 직선 경로 참조), ACADO RTI + qpOASES(→ 배치 SQP + ADMM, torch) |
| — | AeroThrow의 탄도는 중력만; 이 팔은 환경의 공칭 예측기(항력·공칭 지연 포함)를 씀(기준선에 유리한 쪽) |

**모형.** $\dot p = v$, $\dot v = \mathrm{sat}(k_p(v_f - v)) + d$, $\dot v_f = (u - v_f)/\tau_f$. 수평 가속도는 노름으로 $g\tan 35°$ = 6.87 m/s²에서 포화(`cfg.asset.tilt_clamp_deg`에서 계산), 수직은 포화 없음. 물리 스텝(10 ms) 명시적 오일러, 정책 스텝 0.1 s.

**상태 입력(코드 확인).** 참 위치·참 속도(`root_pos_w`, `root_lin_vel_w`), 지각 목표, 환경의 공칭 예측기. 바람, 에피소드별 화물 계수, 낙하 지연, 환경 내부 명령 필터 상태, 교란된 이전 행동은 읽지 않는다(클래스 설명). 자세는 쓰지 않는다. 관측기는 측정 속도와 외란 없는 모형의 한 스텝 예측의 차를 한 스텝 이득으로 나눠 가속도 잔차로 쓴다. `--state_source observed`는 이 팔에서 거부된다.

**동결값**(`NmpcParams`, 모든 평가 JSON meta `nmpc`와 일치 확인):

| 묶음 | 값 | 정한 방법 |
|---|---|---|
| 예측 모형 | $k_{p,xy}$ 2.52, $k_{p,z}$ 5.35, $\tau_{f,xy}$ 0.337 s, $\tau_{f,z}$ 0.157 s | `_nmpc_ident.py --mode fit`: 무작위 계단 속도 명령 비행(식별 seed 900, DR 0)에서 12 스텝 개루프 속도 예측의 최소제곱. 설정 파일의 문자 그대로의 값(1.8 / 4.0, 0.098 s)은 예측이 40% 나쁘다는 코드 주석 |
| 구간 | 12 스텝 × 0.1 s = 1.2 s, 부분 스텝 10 | 후보 조사 2절 A안의 값 |
| 가중치 | $q_{p}$ 8(수평·수직), $q_v$ 1, $q_u$ 1, 종단 = 1 × 단계 가중치 | 아래 조정 |
| 관측기 | $c$ = 0.5 s⁻¹ | 아래 조정 |
| 풀이기 | SQP 2회, 반복마다 상자·변화율 제약 QP를 배치 ADMM(최대 300회)로 풂, 직전 해를 한 칸 밀어 웜 스타트 | 코드 |
| 입력 한계 | 하한 (−4, −3, −1.5), 상한 (4, 3, 3) m/s, 변화율 (0.8, 0.6, 0.6) m/s/스텝 | 환경 행동 한계에서 계산(검증 diag 기록) |
| 낙하 규칙 | Alg. 1을 MPC 예측열에서, 재평가 창 사용; 목표를 판정 반경 이상 지나치면 그 자리에서 새 직선 경로를 잡음 | 코드 |

**조정(코드 주석과 커밋 메시지).** "FROZEN 2026-12-07 (PM): 선택 기준 = 낙하 순간 횡 오차가 가장 작은 설정(검증 seed 1000의 64 에피소드 격자 g1/g2에서 배달률 ≥ 90%인 설정 가운데). 착지 오차는 같은 표에 출력되었으나 선택에 쓰지 않음. 선택: g2_5 = `dob_c` 0.5, `q_u` 1, `q_p` 8." 커밋 `6e48a4f` 제목도 "parameters frozen on validation seed 1000"이다. **격자 g1/g2의 후보 값과 각 설정의 결과표는 저장소에서 찾지 못했다.** 식별 스크립트의 관측기 이득 기본 후보는 {0, 0.5, 1, 2, 4, 10}이다(`_nmpc_ident.py --dob_c`, 개루프 예측 검증용).

**검증 seed 1000 진단**(`paper/data/r1_ext/nmpc/val/nmpc_v{1.0,2.5}.diag.json`, `--pass_diag`):

| 항목 | 1.0 m/s | 2.5 m/s |
|---|---|---|
| 1회 풀이 시간(배치 한 번의 벽시계, 평균 / 중앙값 / 최대) | 67.6 / 77.1 / 139.4 ms | 59.6 / 32.8 / 139.5 ms |
| 한 번에 푼 환경 수(평균 / 최대) | 95.6 / 179 | 70.2 / 155 |
| 위치 예측 RMSE 12 스텝 뒤(MPC 예측열 / 등속 외삽) | 0.18 / 1.37 m | 0.25 / 1.73 m |
| 낙하 순간 횡 오차(중앙값) | 0.018 m | 0.40 m |
| ADMM 반복(평균 / 최대) | 200 / 600 | 219 / 600 |

풀이 시간은 GPU 배치(환경 약 70–96개 동시) 한 번의 시간이며 환경 하나의 실시간 계산 시간이 아니다. 실행 장치는 diag 파일에 기록되지 않았다(평가는 exp_069 기준 로컬 GPU). 확인용 seed 평가는 `--pass_diag` 없이 돌아 풀이 시간 기록이 없다.

## 6. 같은 정책 위 추정 바람 보정 (`play.py --wind_residual wind_gi.pt --wind_gain g`)

**원 방법과 출처.** 시뮬레이션의 참 바람을 정답으로 한 기체 운동 기반 바람 회귀(Allison 외 2020, `allison2020wind`; 원고 02_related_work.tex:22에 인용) + 추정 바람의 해석적 표류 변환. 후보 조사 3.2절 C7(Neural-Fly 계열로도 분류)에 해당한다. 구현 커밋 `589b9a0`.

**추정기 입력 채널(코드 확인, 파일 자체는 확인 못함).** `play.py`의 `_SLResidual`이 `wind_gi.pt`를 잔차 MLP와 같은 특징 경로로 읽는다. 내보낸 모듈의 입력 크기에서 관측 크기를 빼 12이면 "gi" 판으로 처리하므로, 파일 이름(`_gi`)과 RMR(`mlp_gi.pt`)과의 대응으로 보아 입력은 다음 38채널로 **추정된다**:
- 정책 관측 26채널(잡음·지연이 들어간 관측; 목표 상대 위치, 예측 착지 오차, 고도, 속도, 자세, 요 사인·코사인, 각속도, 체공 시간, 이전 행동 등),
- 에피소드 누적 평균 10채널(`math_utils.tilt_channels`: 롤, 피치, 롤·피치 × 요 코사인·사인 4개, 실제 속도 $v_x, v_y$, 명령 속도 2개),
- 접두 평균 가속도 2채널 $(\mathbf v_t - \mathbf v_0)/t$.
출력은 바람 벡터(m/s)이다. 시간 평활(`--sl_ema`)은 기본값 1.0(꺼짐)이며 평가 스크립트에서 바꾸지 않았다.

**학습 자료와 정답(코드 확인).** `_fit_sl_residual.py --label wind`: `--label miss`(RMR)와 **같은 프레임·같은 에피소드 분할(에피소드의 1/3을 시험용으로 무작위 분리)·같은 망**(MLP 128 × 2, ELU, Adam 1e-3, 코사인 학습률, 300 epoch)이고 정답 공간만 다르다. 정답은 에피소드마다 하나: **낙하 프레임(페이로드를 단 마지막 프레임)의 참 바람 벡터**를 그 에피소드의 모든 프레임에 붙인다. 착지한 에피소드만 쓴다(`miss`와 같은 에피소드 집합). 자료는 `play.py --dump_sl`로 동결 정책 단독 비행을 기록한 덤프이다. 어느 덤프(평가 seed, 에피소드 수)와 어떤 인자(`--mask`, `--seed`, `--gi`, `--export_arm`)로 적합했는지는 저장소·노트에 **기록이 없다**(정책 seed마다 `out/windreg/fit/<s>/wind_gi.pt` 하나씩이라는 경로만 meta에 있음).

**변환과 주입 경로(코드 확인).** 매 정책 스텝:
1. 추정 바람 $\hat{\mathbf w}$ → `oracle_impact_residual(wind_only=True, wind_xy=ŵ)`: 참 기체 위치·속도에서 출발해 추정 바람, **공칭** 화물 계수, **공칭** 낙하 지연으로 낙하를 적분한 착지점 − 공칭 예측 착지점(m, 포화 전). 에피소드별 참 계수·지연은 읽지 않는다(`test_estimate_path_reads_nothing_privileged`).
2. × 이득 $g$ → ÷ `residual.scale`(= `oracle_scale` 2.0 m) → ±1 포화 → 행동 `a[:, 5:7]`. RMR(`--sl_residual`)과 같은 채널·같은 배율·같은 포화.
3. 환경의 `residual.path` 기본값 `both` → 보정된 예측 착지점이 **정책 관측의 예측 착지 오차 채널과 100 Hz 낙하 판정 두 경로 모두**에 들어간다. 평가 스크립트(`_windreg_chain.sh`, `paper/data/m1fresh/m1_run.sh`의 `wind`·`truew` 함수)는 `--residual_path`를 주지 않으므로 **두 경로**이다. 단, `--wind_residual` 실행의 JSON meta에는 `residual_path`가 기록되지 않으므로(상수 편향 팔에만 기록) 이 결론은 기본값과 실행 스크립트에서 추론한 것이다. 26번 행 36의 질문("잔차와 같은 두 경로인가")에 대한 답은 **예(추론, 스크립트로 확인)**이다.
4. 정책의 비행 명령(행동 0:5)은 바꾸지 않는다. 기반 정책은 이 채널을 끈 채 학습되었으므로 주입 인자가 있으면 `residual.enabled`를 켠다.

참 바람 참조(`--wind_residual_true`)는 1단계의 $\hat{\mathbf w}$ 대신 매 스텝의 참 바람(`u._wind_xy`)을 넣고 나머지는 같다(meta `privileged: true`, `wind_residual: "TRUE_WIND"`).

**이득 선택(기록 확인).** `paper/data/r1_ext/windreg/val_tables.md`: 검증 seed 1000, 정책마다 200 에피소드, 격자 $g \in$ {0.25, 0.5, 0.75, 1.0}, 규칙 = 정책별 착지 오차 중앙값 최소.

| 정책 seed | 추정 바람(`WIND`) 선택 | 참 바람(`TRUEW`) 선택 |
|---|---|---|
| 1 | 0.5 (0.279 m) | 0.5 (0.279 m) |
| 2 | 0.75 (0.234 m; 0.5는 0.240) | 0.5 (0.238 m) |
| 4 | 0.5 (0.261 m) | 0.75 (0.261 m; 0.5는 0.272) |

공통 이득 0.5도 연속성 행으로 평가했다. 이 규칙이 결과를 보기 전에 정해졌다는 기록은 exp_069의 "사전 규칙대로"라는 서술뿐이며 원 기록은 **찾지 못했다**. `windreg/pre_edit/`의 L0·RMR 파일은 `play.py` 수정 전 회귀 확인용으로 보인다(목적 기록은 찾지 못함).

**보조 스크립트.** `_windreg_offline.py`(커밋 `f7fa46f`): 적합 분할의 시험 에피소드, 낙하 프레임에서 RMS(착지 오차 − 보정)로 후보 보정의 개루프 잔여 오차를 비교(설명용, 폐루프 수치가 증거). `_windreg_agg.py`(커밋 `589b9a0`, 시나리오 식별값 정렬 수정 `4023153`): 정책별·합산 표와 쌍 차이(기본 재표집 5000회). `_windreg_chain.sh`: 팔 L0 / RMR / WIND_g / TRUEW_g를 정책 seed 1·2·4 × 평가 seed로 실행. `_wind_bin_gain.py`는 이 팔과 무관하다(커밋 `d701146`, 2026-10-03; 풍속 구간별 이득과 실외 시험의 검출 확률 계산).

## 7. 구현 커밋, 단위시험, 평가 인자, 결과 위치

| 팔 | 구현 커밋 | 단위시험(개수) | 평가 인자(확인용 seed) | 결과 |
|---|---|---|---|---|
| 추정기 + 규칙 팔 세 개 + 참조판 | `bf54d72`(동일 내용 재커밋 `d85c26b`; 이후 `72456c3`는 이름 변경만), `7ff68e2`(PX4 재현의 미래 거리 시험) | `tests/test_baseline_wind.py` (10): 자세 → 몸체 축, 항력 비력 복원, 적합·역산 왕복, 음수 계수 대체, 합성 질점에서 추정 수렴, 새 에피소드 초기화, 맞바람에서 PX4 스칼라 루프와 일치, 회전 등변, 분포 없을 때 플랜트 ODE와 근접, 바람 예측 착지점의 하류 이동·무풍 환원 | `baseline_drop.py --arm {windccip, bottledrop} --pass_speed {1.0, 1.5, 2.5}`, `--arm hoverwind [--hover_radius 0.5 --hover_speed 0.1]`, `--wind_source true`; 공통 `--release_alt 5.3`(고도 맞춤 6.1) `--dr_scale s --marker_dist 18 22 --seed {6000, 7000, 8000} --episodes 200 --num_envs 200`; 조건 플래그 `--wind_tau`, `--wind_gust`, `--model_err_set`(exp_069 조건 절) | exp_069(새 seed, 비쌍), exp_070(쌍 시나리오 `--scenario_sync`, 관측판 `--state_source observed`), exp_066(정지 낙하 문턱); 자료 `paper/data/m1fresh/eval/`, `paper/data/r1_ext/final/`(구 seed), `paper/data/r1_ext/r1exp/eval/` |
| 축소 모델 MPC | `1aad493`(WIP), `6e48a4f`(동결, 병합 `ea51099`) | `tests/test_baseline_nmpc.py` (21): 1차 닫힌 꼴과 롤아웃 일치, 노름 포화, 일정 외란의 정상 상태, 야코비안 수치 미분 일치, QP의 KKT·상자·변화율, MPC의 경로·속도 수렴, 포화 롤아웃, 관측기 수렴·이득 상한·오프셋 제거, 직선 참조 기하, 등속 예측이 `argmin`과 같음, 파라미터 문자열 | `--arm nmpc --pass_speed {1.0, 2.5}`, 나머지 같음 | exp_069, exp_070; 검증 진단 `paper/data/r1_ext/nmpc/val/` |
| 같은 정책 위 보정 | `589b9a0`, `f7fa46f`, `4023153` | `tests/test_wind_residual.py` (4): 참 바람이면 바람만 오라클과 같음, 추정 경로가 특권 값을 읽지 않음, 무풍 추정이면 보정 없음, 보정이 바람 하류로 커짐 | `play.py --policy <s> --paired_eval --dr_scale s --marker_dist 18 22 --seed S --episodes 200 --num_envs 200 --wind_residual out/windreg/fit/<s>/wind_gi.pt --wind_gain g` (참조: `--wind_residual_true --wind_gain g`) | exp_069 E1·E9, exp_066(참 바람 참조); 자료 `paper/data/m1fresh/eval/WIND_*`, `TRUEW_*`, `paper/data/r1_ext/windreg/val/` |

- 단위시험은 이 세션에서 실행하지 않았다. exp_070이 전체 묶음 164개 통과를 기록했다.
- 평가 JSON meta로 확인한 동결값: 모든 규칙 팔 `wind_drag_M` 0.00195, `wind_drag_c` 0.03084, `wind_lpf_tau` 1.0, `wind_lpf_domain` "wind", `bd_wind_profile` true(구 seed `r1_ext/final`, 새 seed `m1fresh/eval`, 검증 `r1exp/eval/VAL_hoverwind_*` 모두 같음). MPC는 `nmpc` 묶음이 검증·구 seed·새 seed에서 같음.
- 이 팔들의 결과 수치와 판정(P-갑, U-1/U-2, G-1)은 [[experiments/exp_069_m1fresh_external_baselines_fresh_seeds]]와 [[research/external_baselines_fresh_seed_verdict]]에 있으며 이 노트에서 다시 계산하지 않았다.

## 8. 확인한 것과 확인하지 못한 것

| 항목 | 이 세션이 코드·자료에서 확인한 것 | 확인하지 못한 것(다른 작업 흐름의 기록 필요) |
|---|---|---|
| 추정기 상태 입력 | 참 속도·참 자세, 가속도는 참 속도의 10 Hz 차분, 잡음·지연 없음, 참 바람은 제어에 안 씀 | — |
| 항력 계수 | 상수 0.00195 / 0.03084, 저역 통과 1.0 s `wind`, 모든 평가 meta와 일치 | 식별 덤프와 `--fit` 출력(156,758 표본, 잔차 RMS 0.031 m/s²는 **코드 주석으로만** 일치 확인), 식별 비행에 쓴 팔, 설정 파일의 기체 항력과의 차이 |
| 저역 통과 $\tau$·영역 선택 | 두 영역이 구현되어 있고 `wind`가 기본 | $\tau$ = 1.0 s와 `wind` 영역을 어떤 seed·격자로 골랐는지 |
| 바람 인지 등속 통과 | 탄도 적분, 공칭 계수·지연, ±2.0 m 보정 권한, T2 낙하 규칙, 유도 목표점 이동 | 통과 속도·낙하 고도를 이 팔을 위해 seed 1000에서 골랐는지(T2 값 재사용으로 보임) |
| PX4 재현 | 원 상수, 2차원 일반화, 미래 거리 시험(`7ff68e2`), 판정 반경 통일, `BD_WIND_MIN` 미사용 | 통과 속도 선택 근거, 구 seed 평가가 `7ff68e2` 이후 코드인지 |
| 바람 보정 정지 낙하 | 정지 낙하 표류만큼 접근점 이동, 잔차 채널로 환경 판정에도 보정 전달, 문턱 0.5 m·0.1 m/s를 seed 1000 격자 6개(+ 원래 문턱)에서 사전 규칙으로 선택(exp_066, 격자 JSON 확인) | — |
| MPC | 모형·식별 경로(seed 900, DR 0)·가중치·관측기·풀이기·입력 한계, 선택 기준(횡 오차, 배달 ≥ 90%), 검증 seed 1000 diag의 풀이 시간 | 격자 g1/g2의 후보 값·결과표, 식별 적합 출력(`fit.json`), 풀이 시간을 잰 장치 |
| 같은 정책 위 보정 | 정답 = 낙하 프레임 참 바람, RMR과 같은 프레임·분할·망, 해석 변환(공칭 계수·지연, 참 기체 상태), 채널·배율·포화, 기본 두 경로(실행 스크립트에 `--residual_path` 없음), 이득 격자와 정책별 선택값 | `wind_gi.pt` 파일 자체(입력 38채널은 코드와 파일명으로 추론), 학습 덤프(평가 seed·에피소드 수)와 적합 인자, 이득 규칙의 사전 등록 원 기록, meta에 주입 경로가 기록되지 않음 |
| 출처 문헌 | refs.bib 키: `mathisen2020ballistic`, `mathisen2017approach`, `liuswanto2021airdrop`, `li2026aerothrow`, `allison2020wind`, `meier2022wind`, `yu2024dobwind`, `meier2015px4` | Neumann & Bartholmai 2015와 PX4 `bottle_drop` 예제는 refs.bib 키 없음 |

## 9. 원고 서술과 다른 점 (원고는 고치지 않음)

1. **`paper/sections/05_experiments.tex:42` 주석** "바람 보정 정지 낙하(같은 판정 함수, 판정 기준점만 추정 표류만큼 이동)": 코드에서는 규칙 판정의 기준점 이동에 더해, 현재 속도로 계산한 추정 바람 보정이 잔차 채널로 나가 환경의 100 Hz 판정이 보는 예측 착지점도 바뀐다. 본문에 넣을 때 "접근점을 정지 낙하 표류만큼 옮기고, 낙하 판정의 예측 착지점도 추정 바람으로 보정한다"로 써야 정확하다.
2. **`05_experiments.tex:56`·`:121` 주석** "기반 정책 + 추정 바람 선형 보정": 이득은 바람이 아니라 추정 바람으로 **적분한 표류**(바람에 대해 비선형)에 곱해진다. "추정 바람으로 계산한 표류 × 이득"이 정확하다.
3. **`02_related_work.tex` 주석**(커밋 `046598d`의 9행; 작업 트리에서는 다른 작업 흐름이 "출처로 새로 묶지 않는다"로 고치는 중)의 대응 "바람 인지 규칙 → `mathisen2020ballistic`·`meier2022wind`·`yu2024dobwind`": 이 대응을 다시 쓸 경우를 위해 적는다. 규칙 팔의 추정기는 기울기·항력 비력 역산(PX4 항력 융합 모형)이며 외란 관측기가 아니다. 외란 관측기 형태는 MPC 팔(AeroThrow 식 13)에 있다. `yu2024dobwind`를 규칙 팔 추정기의 출처로 쓰면 맞지 않는다. 코드가 인용하는 Neumann & Bartholmai 2015와 PX4 `bottle_drop` 예제는 refs.bib에 없다.
4. **표 `tab:methods`(`05_experiments.tex:66–80`)와 `:52` 문장** "기준선의 낙하 고도, 통과 속도, … 는 모델 선택용 seed 1000에서 정했다": 외부 규칙 팔 행을 추가할 때 이 문장을 그대로 넓히면 근거가 없다. 바람 인지 등속 통과·PX4 재현의 통과 속도와 추정기 $\tau$의 seed 1000 선택 기록은 찾지 못했고(등속 통과 기준선 값 재사용), seed 1000 조정 기록이 있는 것은 바람 보정 정지 낙하 문턱, MPC 가중치·관측기 이득, 같은 정책 위 보정의 이득뿐이다. 또 "상태" 열은 규칙 팔에 대해 "참(자세 포함, 가속도는 참 속도 차분)"으로 적어야 한다.
5. 15번 F항의 "무풍 비행 4회 156,758 표본 최소제곱"은 코드 주석과 일치하지만 원자료가 저장소에 없다. 부록에 쓸 때는 "식별 기록은 코드 주석에 남은 값"이라는 범위를 밝히거나, 다른 작업 흐름의 덤프·적합 출력을 저장소로 옮겨야 한다.
6. `05_experiments.tex:209`의 참 바람 참조 서술("매 스텝의 참 바람", "같은 두 경로", 이득 0.5/0.5/0.75)은 코드·기록과 일치한다.
