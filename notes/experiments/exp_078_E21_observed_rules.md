---
date: 2026-12-08
tags: [experiment, evaluation, rule-baselines, observed-state, wind-estimator, nmpc, pairing, scenario, rmr, payload-drop, local, pre-registration]
status: pre-registered
type: experiment
wandb_run: "none (local eval)"
---

# exp_078 — E21: 원고의 모든 규칙 기반 비교 방법을 정책과 같은 잡음 관측으로 다시 조정해 평가

관련: [[experiments/exp_073_e20o_lateral_steer_observed_retuned]] (E20o, 관측 조건 선례) · [[experiments/exp_076_m1m2_rule_grid_extension_decomposition]] (시정수 격자 확장) · [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]] (E5·E6, 시나리오 맞춤 표본) · [[experiments/exp_072_d1_external_baselines_implementation]] (방법 구현) · [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] (정지 후 낙하 문턱 선택) · [[research/rule_arm_observed_state_gap]] · [[experiments/training_history]] · [[00_index]]

## 0. 사전 등록 (결과를 보기 전, 2026-12-08 작성)

아래는 seed 1000 조정 격자와 본 평가를 돌리기 **전에** 적었다. 이 파일만 커밋해 고정한다. 결과를 본 뒤 규칙·격자·갈래·방법·시나리오를 바꾸지 않는다. **결과 방향과 무관하게 모든 방법·고도·지표를 전부 보고한다.** 불리한 방법이나 시나리오를 빼거나 다시 고르지 않는다.

이 시점에 이미 본 것: 회귀 실행(새 인자 없음)과 20 에피소드 dry-run(동작 확인용, 수치는 선택·판정에 쓰지 않음). 사전 지식: 참 상태판 결과(표 rules, `paper/data/pair/agg_pair.md`), E6 관측판(바람 추정만 참 상태), E20o·exp_076(횡 조향 팔, 이번 대상 아님), 참 상태 NMPC 고정 설정의 seed 1000 200 에피소드 배달률 87.5%·88.5%(`paper/data/r1_ext/nmpc/val/nmpc_v{1.0,2.5}.json`).

### 0.1 대상 방법과 코드 대응

원고 표 rules(`paper/sections/05_experiments.tex`)의 규칙 기반 행 11개 전부. 대응은 표의 출처 JSON(`paper/data/pair/eval/SY_*`, `pair_run.sh`)과 44번 노트의 이름 대응으로 확인했다.

| 원고 이름 | 코드 | 참 상태판 자료 (5.3 m / 6.1 m) |
|---|---|---|
| CCIP 1.0 / 1.5 / 2.5 | `--arm argmin --pass_speed v` (구 이름 "등속 통과", `SY_T2v*`) | `pair/eval/SY_T2v{v}` / `e20/eval/SY_T2v{v}_alt6.1` |
| 바람 보정 CCIP 1.0 / 1.5 / 2.5 | `--arm windccip --pass_speed v` | `SY_WCv{v}` / `SY_WCv{v}_alt6.1` |
| PX4 bottle_drop 1.0 | `--arm bottledrop --pass_speed 1.0` | `SY_BDv1.0` / `SY_BDv1.0_alt6.1` |
| 정지 후 낙하 | `--arm hoverwind --hover_radius 0.5 --hover_speed 0.1` | `SY_HWfix_r0.5_v0.1` / `..._alt6.1` |
| NMPC 낙하 1.0 / 2.5 | `--arm nmpc --pass_speed v` | `SY_NMPCv{v}` / `SY_NMPCv1.0_alt6.1` (2.5 m/s 6.1 m는 없음 → 이번에 참 상태로 3회 실행, 참조용) |

주의: 원고의 "CCIP" 행은 코드의 `--arm ccip`(첫 허용 시점 낙하)가 아니라 `--arm argmin`(예측 착지점 지평 최소 시점 낙하)으로 만든 값이다. 이 실험은 표의 값을 만든 코드(`argmin`)를 쓴다.

### 0.2 관측 조건의 정의

- **CCIP**(바람 추정 없음): `--scenario_sync --state_source observed`. 접근 제어·낙하 요청이 정책 관측을 읽는다(`_observed_state`: 속도 [6:9] × 10 m/s, 고도 [18] × 20 m, 수평 위치 = 목표 지점 탐지 뒤 관측 상대 위치 [0:2] × 20 m로부터; 탐지 전에는 맹목 순항이라 참 위치). 이 팔에는 바람 추정기가 없으므로 이것이 전체 관측 조건이다.
- **바람 보정 CCIP, PX4 bottle_drop, 정지 후 낙하**: 위에 더해 `--wind_est_state observed`(E20o 경로: 바람 추정기가 관측 속도·관측 자세를 읽음, 가속도는 관측 속도 차분).
- **NMPC 낙하**(새 구현, 1절): `--state_source observed`이면 MPC 초기 상태·경로 참조·맹목 순항·낙하 재평가가 `_observed_state`를 읽고, `--wind_est_state observed`이면 외란 관측기가 `_observed_wind_meas`의 관측 속도를 읽는다. 본 평가는 둘 다 켠다.
- 환경의 100 Hz 낙하 판정(판정 반경·고도 띠·속도·자세 한계)과 채점(참 표적, 참 착지점)은 모든 방법에서 참 상태 그대로이다. 바꾸지 않는다.
- 학습 정책(기반 정책, 잔차)은 원래부터 이 관측을 읽는다. 재실행하지 않고 `paper/data/pair/eval/SY_L0_*`, `SY_HAND_*`를 쓴다(E20o와 같음).

### 0.3 조정 격자 (검증 seed 1000)

공통 자료: seed 1000, `--scenario_sync`, $s=1$(`--dr_scale 1.0`), 목표 지점 거리 18–22 m, `--release_alt 5.3`, 200 에피소드, 0.2의 관측 플래그. CEP50 = 배달 에피소드의 착지 오차 중앙값, 배달률 = 착지 에피소드 / 200.

| 방법 | 후보 | 배달률 기준 설정(참 상태판에서 쓰는 설정, 관측 조건) |
|---|---|---|
| 바람 보정 CCIP 1.0 / 1.5 / 2.5 | 시정수 $\tau \in \{0.5, 1, 2, 4, 8\}$ s (`--wind_lpf_tau`) — 속도별 5개 | $\tau = 1$ s (후보에 포함) |
| PX4 bottle_drop 1.0 | $\tau \in \{0.5, 1, 2, 4, 8\}$ s | $\tau = 1$ s (후보에 포함) |
| 정지 후 낙하 | 반경 $\{0.3, 0.5\}$ m × 속도 문턱 $\{0.1, 0.2, 0.3\}$ m/s (exp_066 격자) × $\tau \in \{0.5, 1, 2, 4, 8\}$ s = 30개 | 원래 문턱 (0.8 m, 0.6 m/s), $\tau = 1$ s — 후보 아님 (exp_066과 같은 구조) |
| NMPC 낙하 1.0 / 2.5 | 위치 가중치 $q_p \in \{4, 8\}$ (수평·수직 같이) × 입력 가중치 $q_u \in \{0.1, 1\}$ × 관측기 이득 $c \in \{0.125, 0.25, 0.5, 1, 2\}$ s$^{-1}$ — 속도별 20개 | 고정 설정 $q_p$ 8, $q_u$ 1, $c$ 0.5 (후보에 포함) |
| CCIP 1.0 / 1.5 / 2.5 | 조정 없음 | — |

- **NMPC 격자의 근거**: 원 격자 g1/g2의 후보 값과 결과표는 저장소에 없다(exp_072). 기록에 남은 두 설정(초기 구현값 $q_p$ 4, $q_u$ 0.1, $c$ 2 — 커밋 `1aad493`; 고정값 $q_p$ 8, $q_u$ 1, $c$ 0.5)의 각 값을 가중치 축으로 쓰고, 관측기 이득은 바람 추정 시정수 축과 같은 범위가 되도록 $c = 1/\tau$로 둔다(1차 갱신의 시정수 = $1/c$). 나머지 값(속도 가중치 1, 종단 1, 지평 12, 모형 계수)은 고정이다.
- **CCIP**: 방법 정의에 조정 인자가 없다(통과 속도는 행의 정체, 예측 지평 12는 참 상태판에서도 조정하지 않음). 그대로 평가한다.
- 6.1 m에서는 다시 고르지 않고 5.3 m의 선택을 쓴다(E20o와 같음).

### 0.4 선택 규칙 (원고 부록 B·exp_066·exp_073의 기존 규칙: 배달률 조건 + 중앙값 최소)

1. **허용 조건**
   - 시정수만 고르는 방법(바람 보정 CCIP, PX4 bottle_drop)과 NMPC 낙하: 배달률 ≥ 기준 설정의 배달률 − 2.0%p (등호 허용; exp_073 0.2절 해석).
   - 정지 후 낙하: 기준 (0.8 m, 0.6 m/s) 대비 하락폭 **< 2.0%p** (등호 불허; exp_066 2절 해석).
   - NMPC는 부록 B의 "배달률 90% 이상"을 쓰지 않는다. 그 문턱은 64 에피소드 격자용이었고, 참 상태 고정 설정이 seed 1000 200 에피소드에서 87.5%·88.5%였으므로 이번 자료에서는 고정 설정 자체를 탈락시킨다. 대신 위의 상대 조건을 쓴다.
   - 각 방법에서 다른 해석(등호 허용 ↔ 불허)을 적용했을 때 선택이 바뀌는지도 적는다(평가는 하지 않음).
2. **선택**: 허용 후보 가운데 CEP50이 가장 작은 설정. 모든 방법에 같은 기준을 쓴다. NMPC의 원래 기준(낙하 순간 횡 오차)은 원 격자와 결과표가 남아 있지 않아 재현할 수 없으므로 쓰지 않는다.
3. **동률**(CEP50이 1e-9 안에서 같음): 기준 설정에 가까운 쪽 — 시정수는 $|\log_2(\tau/1)|$가 작은 쪽, 그다음 작은 $\tau$; 정지 후 낙하는 그다음 반경 0.5 쪽, 작은 속도 문턱; NMPC는 고정값과 다른 인자 수가 적은 쪽, 그다음 $|\log_2(c/0.5)|$가 작은 쪽, 그다음 작은 $c$.
4. **허용 후보가 없으면**: 배달률이 가장 높은 후보(같으면 CEP50이 작은 후보)를 쓰고 노트에 표시한다.
5. **격자 끝 확장(한 번)**: 선택된 $\tau$가 격자 끝(0.5 s 또는 8 s)이면 그 바깥 한 점(0.25 s 또는 16 s)을 그 방법에 더한다 — 정지 후 낙하는 6개 (반경, 속도) 조합 모두, 해당 속도의 방법만. NMPC의 $c$가 끝(2 또는 0.125)이면 4 또는 0.0625를 그 속도의 네 (가중치) 조합 모두에 더한다. 합친 격자에 같은 규칙을 다시 적용하고, 그 선택을 최종으로 쓴다. 다시 끝에 걸려도 더 넓히지 않고 "확장 뒤에도 격자 끝"으로 표시한다. 정지 후 낙하의 반경·속도 문턱과 NMPC 가중치 축은 넓히지 않는다(끝에 걸리면 표시만).
6. 정지 후 낙하의 낙하 순간 수평 속도 중앙값이 0.15 m/s를 넘으면 exp_066 규칙대로 "정지" 이름에 단서를 단다(선택은 바꾸지 않음).
7. 선택된 설정이 seed 1000에서 기준 설정보다 나빠도 그대로 쓴다.

### 0.5 본 평가와 비교

- **동기 표본**: seed 6000·7000·8000 × 200, `--scenario_sync`, $s=1$, `--marker_dist 18 22`, 고도 5.3·6.1 m, 11개 방법 → 66회.
- **비교 대상**: 잔차(RMR)와 기반 정책(L0), 정책 seed 1·2·4 × 600 시나리오(`pair/eval`). 참 상태판 규칙 방법(0.1 표). 모든 팔의 시나리오 필드 12종이 같음을 단언하고, 하나라도 다르면 쌍 비교를 하지 않는다.
- **통계**: `paper/data/e20o/e20o_agg.py`와 같은 함수·rng(20261207)·같은 쌍 인덱스 IDX, 쌍 부트스트랩 10,000회(시나리오 재표집, 정책 seed 고정). 2단계 구간(정책 seed → 시나리오, 10,000회)을 함께 적는다. 판정은 쌍 구간.
- **지표**(방법 × 고도마다): 배달률, 배달 시간(배달 에피소드 평균), CEP50, CEP90, 0.5 m 이내 비율(분모 전 에피소드); 잔차 대비 Δ(중앙값 상대 변화 %, CEP90 %, 배달률 %p, 시간 s, ≤0.5 m %p, 모두 쌍 구간); 공통 배달 부분집합(규칙 방법과 세 정책 seed의 잔차가 모두 배달한 시나리오)의 중앙값 변화; 같은 방법의 참 상태판 대비 Δ(규칙끼리 쌍); 기반 정책 대비 Δ중앙값(서술용); 바람 추정 RMSE와 속력 편향(낙하 시점, `*.windest.json`; 바람 추정기가 있는 방법만 — CCIP와 NMPC에는 바람 추정값이 없어 "해당 없음").

### 0.6 판정 갈래

단위 = (방법, 고도) 22개, 값 = "관측판 − 잔차" 중앙값 변화의 쌍 95% 구간. "유의하게 크다" = 하한 > 0, "작다" = 상한 < 0, 그 밖은 "구별 안 됨".

- **E21-A**: 22개 단위 모두 관측판이 잔차보다 유의하게 크다.
- **E21-B**: 유의하게 작은 단위는 없고, 구별되지 않는 단위가 하나 이상 있다.
- **E21-C**: 유의하게 작은 단위가 하나 이상 있다(어느 방법·고도인지 모두 적는다).
- 보조(갈래를 바꾸지 않음): 2단계 구간과 공통 배달 부분집합으로 같은 분류를 다시 적고, 다르면 둘 다 적는다. 방법별 "관측판 − 참 상태판" 중앙값 변화의 부호(커짐 / 구별 안 됨 / 작아짐)를 적는다.
- 원고 처리는 원고 담당의 몫이다. 이 노트는 원고와 PDF를 고치지 않는다.

### 0.7 검증 절차

- 단위테스트 `isaac_lab/tests` 전부 통과(기존 182 + 새 `test_nmpc_observed.py` 7).
- 회귀(새 인자 없음, 새 실행 사본): NMPC 1.0·2.5(5.3 m, seed 6000) ↔ `pair/eval/SY_NMPCv{v}_s6000.json`, NMPC 1.0 6.1 m ↔ `e20/eval/SY_NMPCv1.0_alt6.1_s6000.json`, 관측 CCIP 1.0 ↔ `pair/eval/SYOB_T2v1.0_s6000.json`, 관측 바람 추정 경로 ↔ `e20o/eval/K_WCv2.5_k0.5_t1.0_s1000.json`. 에피소드 필드·요약·meta가 모두 같아야 한다. 또 HEAD(`939e118`)의 `baseline_nmpc.py`와 새 파일의 기본 경로가 장난감 폐루프에서 비트 단위로 같아야 한다.
- dry-run: 모든 방법을 관측 조건에서 20 에피소드씩(seed 1000).
- **사전 등록 시점의 확인(커밋 전)**: 단위테스트 189개 통과. 회귀 5회 모두 에피소드 필드 46개·요약·meta 동일(`scn_obs0`은 저장소 사본에서 뺀 필드라 비교 제외). HEAD 대비 장난감 폐루프 6조건 비트 동일. dry-run 6회 정상 종료, meta 플래그 확인(수치는 쓰지 않음).
- 실행: 로컬 RTX 5070 Ti, `flock out/gpu.lock`, GPU 여유 ≥ 4.5 GB 대기, 실행 사본 `~/yoonho_ws/isaac_verify_restore/tmp/rebuild_e21`(repo `isaac_lab/` rsync), 스크립트 `out/e21/e21_run.sh`(단계 `regr`, `dry`, `grid`, `ext`, `main`, `true61`), 선택 `e21_check.py sel`, 집계 `e21_agg.py`. 본 평가 파일마다 meta(관측 플래그, $\tau$, 문턱, NMPC 인자, 고도)를 단언한다.

## 1. 구현 (NMPC 낙하의 관측 입력)

- `isaac_lab/baseline_nmpc.py` `NmpcDropController.__init__(..., observed_fn=None, dob_meas_fn=None)`. `observed_fn`이 있으면 `__call__`에서 `aim_xy`를 구한 직후 `(pos_xy, alt, vel_xy, vz)`와 3차원 `pos`, `vel`을 그 값으로 바꾼다. 외란 관측기는 `v_dob`를 읽는데, 기본은 시뮬레이터 속도(기존과 같음)이고 `dob_meas_fn`이 있으면 그 반환값의 속도이다. 둘 다 없으면 기존 코드와 같은 연산이다.
- `isaac_lab/baseline_drop.py`: `--arm nmpc`의 "not implemented" 종료를 없애고, 플래그가 켜졌을 때만 `observed_fn=_observed_state`, `dob_meas_fn=_observed_wind_meas`를 넘긴다(기본은 빈 kwargs). `--wind_est_state observed`를 `nmpc`에도 허용하고, 그때만 meta에 `wind_est_state`를 적는다.
- 단위테스트 `isaac_lab/tests/test_nmpc_observed.py`(7개): 참 상태를 돌려주는 hook이 기본 경로와 비트 동일(재설정 포함 폐루프), 기본 생성자에 hook 없음, MPC 초기 상태가 해독된 관측(탐지 뒤 관측 상대 위치·속도·고도), 관측기는 `dob_meas_fn` 없이는 참 속도·있으면 관측 속도, 잡음 관측에서 행동이 달라짐, `baseline_drop.py`의 기본 호출·플래그 위치·가드·meta. `test_wind_est_state.py`의 가드 문자열 단언 한 줄을 새 가드에 맞췄다.

## 2. 결과

(본 평가 뒤 작성)
