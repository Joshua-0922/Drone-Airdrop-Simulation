---
date: 2026-12-10
tags: [experiment, residual, label, predictor-error, rmr, supervised, pre-registration, local, r6, E-A]
status: preregistered
type: experiment
wandb_run: none
---

# exp_079 — E-A: 예측기 오차를 정답으로 쓴 잔차

관련: [[research/paper_revision/46d_reframe_experiments]] (설계, E-A 소절) · [[research/paper_revision/46_reframe_plan]] (저자 보고서, 구성 C) · [[research/paper_revision/46c_reframe_outline_detail]] (표 X′ 뼈대) · [[research/l1_sl_pipeline]] · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] (새 평가 seed 로컬 기준값) · [[experiments/exp_075_localrepro_server_results_on_local]] (로컬 재실행 규칙) · [[experiments/training_history]] · [[research/rl_rules]] · [[00_index]]

## 0. 사전 등록 (결과를 보기 전, 2026-12-10 작성)

이 절은 코드 수정·덤프·적합·평가를 하기 **전에** 썼다. 이 파일만 먼저 커밋해 고정한다. 결과를 본 뒤 팔·설정·판정 기준·결과 갈래를 바꾸지 않는다. 결과의 방향과 무관하게 모든 팔과 지표를 보고한다.

이 시점에 본 것: 46d 설계, 기존 코드(`play.py`, `_fit_sl_residual.py`, `task_env.py`, `drone_airdrop_env.py`), 기존 덤프의 메타 정보와 적합 기록, exp_065의 새 평가 seed 로컬 결과(L0 0.347 m, L0 + RMR 0.213 m). 예측기 오차 정답으로 적합하거나 평가한 결과는 아직 없다.

### 0.1 질문

정답을 "예측기 오차"(실제 착지점 − 낙하 순간 공칭 예측 착지점)로 바꿔 학습한 잔차가, 제안 정답(기반 정책 단독 비행의 실제 착지점 − 목표 지점)으로 학습한 잔차보다 나쁜가. 구성 C("정답 중심")의 성패가 이 비교에 달려 있다(48번 5.3절, 46d E-A).

기호(46d E-0과 같음). 착지한 에피소드 $j$에 대해

- $\mathbf{e}_j = \mathbf{p}^{\mathrm{land}}_j - \mathbf{p}^{\mathrm{tgt}}_j$ (제안 정답, 코드의 `miss`)
- $\mathbf{a}_j = \hat{\mathbf{p}}_{\mathrm{nom}}(t_r) - \mathbf{p}^{\mathrm{tgt}}_j$ (낙하 순간 공칭 예측 착지점 − 목표 지점, 정책이 남긴 몫)
- $\mathbf{m}_j = \mathbf{p}^{\mathrm{land}}_j - \hat{\mathbf{p}}_{\mathrm{nom}}(t_r) = \mathbf{e}_j - \mathbf{a}_j$ (예측기 오차 정답, 코드의 `prederr`)

### 0.2 팔

모든 팔은 같은 기반 정책(seed 1·2·4)을 쓰고, 정책 가중치는 바꾸지 않는다.

| 팔 | 잔차 정답 | 주입 경로 | `play.py` 인자 |
|---|---|---|---|
| L0 | 없음 | — | `--no_residual` |
| A0 | 제안 정답 $\mathbf{e}$, **새 덤프로 다시 적합** | 두 경로(낙하 판정 + 정책 관측) | `--sl_residual <A0.pt>` |
| A1 | 예측기 오차 $\mathbf{m}$, 새 덤프 | 두 경로 | `--sl_residual <A1.pt>` |
| A2 | 예측기 오차 $\mathbf{m}$, 새 덤프(A1과 같은 모형 파일) | 낙하 판정 경로만 | `--sl_residual <A1.pt> --residual_path gate` |
| R(참조) | 제안 정답, 기존 모형(`abl9/fit/s*/mlp_gi.pt`, 서버 적합) | 두 경로 | `--sl_residual abl9/fit/<s>/mlp_gi.pt` |

- R은 46d에 없는 참조 팔이다. A0이 원래 적합을 재현하는지(덤프·GPU 차이의 크기)를 보는 용도이며 판정에 쓰지 않는다.
- L0도 로컬에서 다시 돌린다(학습 팔끼리는 로컬 재실행 값끼리만 비교, exp_075 규칙).

### 0.3 덤프 (기록 재수집)

- 원래 RMR 덤프와 같은 설정: `play.py --policy <L0> --no_residual --paired_eval --unpaired --headless --num_envs 256 --episodes 1500 --marker_dist 18 22 --dr_scale 1.0 --seed {1000, 2000} --dump_sl <npz>`. 정책 seed 1·2·4 × 수집 seed 1000·2000 = 덤프 6개(정책당 비행 3000회).
- 기반 정책 체크포인트: seed 1 `tmp/l0_s2r7/logs/drone_airdrop_ppo/2026-11-23_12-11-18_l0_s2r7_s1/model_1000.pt`, seed 2 `.../2026-11-23_12-12-19_l0_s2r7_s2/model_1000.pt`, seed 4 `tmp/l0_s2r7b/logs/drone_airdrop_ppo/2026-11-26_13-39-07_l0_s2r7b_s4/model_final.pt`(exp_065 `m4_run.sh`와 같음; `tmp/` = `~/yoonho_ws/isaac_verify_restore/tmp/`).
- 덤프에 더하는 필드(`_sl_row`): 낙하 순간 공칭 예측 착지점 − 목표 지점 2채널(`pred_nom_rel`, 세계 좌표 x·y), 낙하 순간 보정량 = 판정에 쓴 예측 착지점 − 공칭 예측 착지점 2채널(`resid_rel`, G-3·E-0용; 이번 덤프는 잔차가 꺼져 있어 0), 낙하 명령이 실행되었는지 1채널(`released`). 낙하 전 프레임의 앞 네 채널은 0.
  - `released`는 46d의 4채널에 더한 것이다. 정답을 뽑을 프레임이 낙하 뒤인지 확인하는 용도이다.
- 출력: `~/yoonho_ws/isaac_verify_restore/out/ea/dump/<s>/v3_s1{a,b}.npz`.
- G-5(기록 수 약 3900개)용 추가 덤프는 이번에 모으지 않는다. 46d의 "비행 6000회를 seed 1000·2000으로"를 어떻게 나눌지(수집 seed별 3000회로 늘리면 E-A의 1500회 덤프와 앞부분이 겹침) 정해야 하므로, G-5 배정 때 정한다.

### 0.4 적합

- A0: `_fit_sl_residual.py v3_s1a.npz v3_s1b.npz --label miss --gi --export_arm tilt --export <A0.pt>` (기존 RMR 명령과 같음; 적합 seed 0, 300 에폭, 배치 4096, 에피소드 단위 2:1 분할).
- A1: 같은 명령에서 `--label prederr`만 바꾼다.
- `--label prederr`의 정의: 에피소드마다 하나의 정답 $\mathbf{m}_j = \mathbf{e}_j - \mathbf{a}_j$. $\mathbf{e}_j$는 `--label miss`와 같이 다음 에피소드 첫 프레임의 `miss`에서, $\mathbf{a}_j$는 그 에피소드 마지막 프레임의 `pred_nom_rel`에서 읽는다(마지막 프레임은 착지가 일어나는 스텝 직전이라 낙하 뒤이고, 래치된 값이 리셋되기 전이다).
- **에피소드 집합과 분할은 A0과 같아야 한다.** `prederr`는 `miss`와 같은 착지 에피소드 집합을 쓰고, 마지막 프레임의 `released`가 거짓인 착지 에피소드가 있으면 적합을 중단한다(빼지 않는다). 그래서 두 적합의 학습·보류 분할이 같다.
- 조정·선택 없음. 적합은 정책당 A0·A1 한 번씩(합계 6회)이고 결과를 보고 다시 적합하지 않는다.

### 0.5 평가

- 평가 seed 6000·7000·8000 × 200 에피소드 × 정책 seed 1·2·4, 팔 5개(L0, A0, A1, A2, R) = 45회. 인자: `--paired_eval --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale 1.0 --seed S`(exp_065와 같음, `--scenario_sync` 없음).
- 쌍: 시나리오 식별값(`payload_bc_scale`, `release_delay`)으로 정렬하고, 모든 팔·정책 seed의 식별값 목록이 같음을 단언한다. 평가 seed 집합이 {6000, 7000, 8000}, 정책 seed 집합이 {s1, s2, s4}, 파일마다 200 에피소드임을 단언한다(시드셋 assert).
- 지표(`_stat10_boot.py`의 `stats`/`diff`를 그대로 가져와 쓴다): 배달률(전 에피소드 중 착지 비율), 배달 시간(배달 에피소드 평균), 착지 오차 중앙값(CEP50)·90 백분위(CEP90, 배달 에피소드), 0.5 m 이내 비율.
- 통계: 시나리오 군집 쌍 부트스트랩, 600 시나리오 재표집(세 정책 seed를 묶어서), 백분위 95% 구간, **B = 10,000**, rng 20261128, 모든 팔이 같은 재표집 인덱스를 쓴다. 정책 seed는 고정으로 본다. 보조: 2단계 부트스트랩(정책 seed → 시나리오, 2,000회), 정책 seed별 차이.
  - `_stat10_boot.py`와 exp_065는 B = 5,000이다. 46d 1.2절이 10,000회를 정했으므로 10,000을 쓴다.
- 비교: **A1 − A0(주, 탐색적)**, A2 − A0, A1 − A2, 각 팔 − L0, A0 − R(참조). 상대 변화는 $100\,(\mathrm{CEP50}_X/\mathrm{CEP50}_Y - 1)$ %.
- 오프라인 보조 지표: 적합 로그의 보류 결정계수($R^2$, 전 프레임과 낙하 프레임), 정답 크기($|\mathbf{e}|$, $|\mathbf{m}|$, $|\mathbf{a}|$의 중앙값).

### 0.6 판정 기준과 결과 갈래 (46d E-A (e) 그대로)

판정 값: A1 − A0 착지 오차 중앙값 변화(A0 기준 %)의 쌍 95% 구간. 탐색적 비교로 표기하고 다중 비교 보정은 하지 않는다(46d 1.2절). "같은 정확도"라고 쓰지 않는다(46d 1.4절).

| 결과 | 구성 B | 구성 C |
|---|---|---|
| A1이 A0보다 나쁘다(구간 > 0, 즉 하한 > 0) | 정답이 새로움의 한 축으로 선다 | **C가 선다.** 표 X′에 행 추가, 제목 T-C′ 가능 |
| 구별되지 않는다(구간이 0을 포함) | 새로움은 자리와 학습 방식만 남는다 | **C의 일반화가 무너진다.** 바람 사례만으로 쓰는 A′로 돌아간다 |
| A1이 더 좋다(상한 < 0) | 정답 설계를 다시 검토(지도교수 논의) | 같다. 원고의 핵심 설계가 바뀐다 |

- A2 − A0, 각 팔 − L0은 해석 보조이며 위 갈래를 바꾸지 않는다.
- 46d는 결과가 바람 표류 정답 전량 행(표 VII: +0.4% [−6.6, +6.7] 대 기반 정책)과 비슷할 것으로 예상하지만, 예상으로 쓰지 않는다.

### 0.7 실행 절차와 중단 조건

1. 코드: `play.py`(`_sl_row`, `_sl_save`), `_fit_sl_residual.py`(`--label prederr`). 단위 테스트를 `isaac_lab/tests/`에 추가하고 기존 테스트 전체 통과를 확인한다.
2. 회귀 확인(기존 동작 비트 불변):
   - 고치기 전 코드(커밋 사본)와 고친 코드로 같은 소규모 덤프를 만들어 기존 키(`obs`, `drift`, `wind`, `ep_len`, `attached`, `detected`, `state`, `miss`, `miss_n`, `consts`, `dr_scale`, `seed`)가 비트 단위로 같은지 본다.
   - 기존 덤프(`tmp/grus8/s1/v2_s1{a,b}.npz`)로 고치기 전·후 `_fit_sl_residual.py --label miss --gi --export_arm tilt`의 출력과 내보낸 가중치가 같은지 본다(같은 장치에서; 장치 비결정성이 있으면 고치기 전 코드끼리 두 번 돌려 먼저 확인한다).
   - 평가 JSON: 고친 코드의 L0 seed 1 × seed 6000 평가가 exp_065의 같은 파일(`paper/data/m4_fresh/eval/L0_s1_dr1.0_s6000.json`)과 에피소드 단위로 같은지 본다(참고용; 다르면 이유를 적고, 판정은 이번 재실행 L0끼리 한다).
3. dry-run: 정책 seed 1로 작은 덤프(수십 에피소드)를 모아, 착지 에피소드마다 $\mathbf{m} + \mathbf{a} = \mathbf{e}$(부동소수 오차 안)와 `released` 조건을 확인하고, 각 슬롯 첫 에피소드의 `pred_nom_rel`이 같은 실행의 평가 JSON `pred_nom_along/left`(진행·옆 좌표)와 맞는지 대조한다. 짧은 적합(에폭 소수)과 20–50 에피소드 평가로 경로가 도는지만 본다. dry-run 수치는 판정에 쓰지 않는다.
4. 본 실행: 덤프 6개 → 적합 6회 → 평가 45회 → 집계.
- 중단 조건: 회귀 확인에서 기존 키·기존 적합 출력이 다르면 원인을 고치기 전에는 본 실행을 하지 않는다. 덤프에서 위 항등식이 깨지면 중단한다. 다른 프로세스가 GPU를 쓰면 기다리고 건드리지 않는다.

### 0.8 실행 전 확인한 사실 (코드 읽기)

- 공칭 예측 착지점은 `task_env._ccip`의 `nominal`(목표 지점과 무관한 세계 좌표 점)이다. 낙하 명령이 실행되는 하위 스텝에서 `_resolve_release`가 `_release_nom_xy`(공칭)와 `_release_gate_xy`(판정에 쓴 보정 예측)를 래치한다(`task_env.py:900–903`). 두 값은 리셋 때 0이 된다(`drone_airdrop_env.py:2407–2408`).
- 제안 정답 `miss`는 착지 순간 `_last_miss_xy = 착지점 − 참 목표 지점`(`drone_airdrop_env.py:1638`)이고, 착지와 리셋이 같은 스텝이라 다음 에피소드 첫 프레임에서 읽는다(`_fit_sl_residual.py`의 `--label miss`). 목표 지점은 참 목표 지점 `_target_xy`이다(정책이 인지한 목표 지점이 아님). `pred_nom_rel`도 같은 참 목표 지점 기준으로 기록한다.
- 덤프 행은 `act()` 안에서, 그 스텝의 `env.step` 전에 기록된다. 따라서 착지 에피소드의 마지막 프레임은 낙하(약 0.85 s + 지연 전) 뒤이고 리셋 전이다.
- 평가 JSON의 `pred_nom_along/left`는 `release_nom_xy − target_xy`를 접근 방향 좌표로 돌린 값이다(`eval_harness.signed_fields`). 덤프와 대조할 수 있다.
- 기존 RMR(`abl9/fit/s*/mlp_gi.pt`)은 서버에서 `grus8/s*/v2_s1{a,b}.npz`(수집 seed 1000·2000, 1500 에피소드, 256 env, $s=1$)로 적합했다. 착지 약 2900개, 학습 에피소드 1934 / 1975 / 1963(seed 1 / 2 / 4).
- 낙하 판정 경로만 주입은 `--residual_path gate`(`task_env._ccip`의 `rescfg.path`)로 이미 있다.
- 2026-12-10 시작 시 `nvidia-smi`에 다른 계산 프로세스가 없었다.

## 1. 진행 기록

- 2026-12-10: 사전 등록 작성(이 파일).

## 2. 계획과 달라진 점

(실행 후 기록)

## 3. 결과

(실행 후 기록)
