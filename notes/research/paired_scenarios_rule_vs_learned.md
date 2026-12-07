---
date: 2026-12-08
tags: [evaluation, pairing, rng, scenario, baselines, eval-harness, signed-error, observation-path, research]
status: active
type: research
---

# 규칙 팔과 학습 팔의 쌍 시나리오: 원인, 설계, 적용 규칙

관련: [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]] · [[research/paper_revision/27_r1_results_and_next_experiments]] (3.2절 E5·E6·E11) · [[research/paper_revision/30_review_r1]] ("비교의 공정성" 축) · [[research/rl_rules]] (Rule 54) · [[00_index]]

## 1. 문제

같은 `--seed`, 같은 `--num_envs 200`, 같은 조건으로 돌려도 `play.py --paired_eval`(학습 팔)과 `baseline_drop.py`(규칙 팔)가 비행한 시나리오가 하나도 겹치지 않았다(시나리오 식별값 = (평가 seed, 화물 탄도 계수 배율, 낙하 지연) 기준 공유 0개, 구·새 seed 모두). `eval_harness.py`의 설계 의도("슬롯마다 첫 에피소드만 채점하면 모든 팔이 같은 초기 조건을 본다")는 같은 스크립트 안에서만 성립했다. 그래서 원고 표 V의 규칙 팔 대 학습 팔은 비쌍 비교였고 구간이 넓었다(예: 바람 인지 등속 1.0 m/s − 잔차 −0.9% [−9.4, +7.7], 구 seed).

## 2. 원인 (코드 추적 + 가짜 환경 재현 + 실측)

시나리오는 `_reset_idx`(기반 환경 `drone_airdrop_env.py`의 A 묶음·동역학 무작위화, 과제 환경 `task_env.py`의 인계 조건·목표 지점)에서 **전역 torch(CUDA) 난수**로 뽑는다. 크기는 `num_envs`와 설정에만 달려 있고 정책과 무관하다. 차이는 **채점 리셋 이전에 난수를 꺼낸 횟수**였다.

| 경로 | 환경 생성(seed 설정) 뒤 채점 리셋 전까지 | 채점되는 시나리오 |
|---|---|---|
| `baseline_drop.py` | 원시 환경을 그대로 씀. 하네스의 `env.reset()` 한 번 | seed 직후 첫 추출 |
| `play.py` | `RslRlVecEnvWrapper.__init__`가 `env.reset()`을 한 번 부름(리셋 추출 + 관측 잡음 추출) → `OnPolicyRunner.__init__`가 `get_observations()`(관측 잡음·주행 거리계 지연 추출) → 하네스의 `env.reset()` | 앞의 추출이 끝난 뒤의 두 번째 추출 |

- 확인: IsaacLab `isaaclab_rl/rsl_rl/vecenv_wrapper.py:65–66`("reset at the start since the RSL-RL runner does not call reset"), rsl_rl `on_policy_runner.py:41`. 기반 환경의 관측 계산(`_perturb_obs`의 `randn_like`, `_kinematics`의 `rand_like`)도 같은 전역 난수를 쓴다.
- 가짜 환경(같은 추출 구조)으로 재현: 원시 경로와 래퍼 경로의 공유 시나리오 0개(`tests/test_scenario_sync.py::test_default_reproduces_the_bug_and_keeps_the_schema`).
- 실측: 새 옵션을 켠 `baseline_drop.py`의 시나리오 식별값이 기존 규칙 팔 JSON(옵션 없음)의 식별값과 200/200 같다(seed 6000). 환경 생성 뒤 첫 리셋 전에는 난수를 쓰지 않으며, 어긋난 쪽은 학습 팔이다(새 옵션의 L0와 기존 L0 JSON의 공유 0/200).

**두 번째 문제(시간 난수).** 시나리오 매개변수가 같아도 에피소드 중의 난수는 같지 않다. 매 스텝 크기가 고정된 추출(조종 잡음, 주행 거리계 지연, Dryden 돌풍, 관측 잡음)은 두 팔에서 같은 순서로 나오지만, **어느 슬롯이든 에피소드가 끝나면** 그 슬롯의 다음 에피소드 리셋이 끝난 슬롯 수만큼 난수를 꺼내므로, 그 뒤로는 모든 슬롯의 스텝 난수가 팔마다 달라진다. 끝나는 시점은 팔(정책)마다 다르므로, 기본값(돌풍 켜짐, $s=1$)에서는 첫 배달 이후 모든 슬롯의 돌풍 시계열과 센서 잡음이 팔마다 다르다. 학습 팔끼리(L0 대 RMR)의 기존 쌍 비교도 같은 성질이다.

## 3. 설계 (가장 작은 변경, 기본 동작 비트 불변)

새 인자 **`--scenario_sync`**(두 스크립트 모두, `store_true`)만 새 동작을 켠다.

1. **채점 리셋 직전 재시드** (`eval_harness.collect(..., scenario_seed=seed)`): `u.seed(seed)`(IsaacLab `configure_seed`: random·numpy·torch·CUDA·warp) 직후 `env.reset()`. 앞에서 무엇을 했든 채점 리셋의 추출이 같아진다. 시나리오 목록 파일을 따로 만드는 설계(제안된 예)보다 작다: 환경이 뽑는 모든 것(인계 방위·속도·고도, 목표 지점, 바람, 화물 계수, 지연, 제어기 질량 믿음, 이득, 편향, 모터 시정수, 명령 지연 등)을 열거·직렬화할 필요가 없고 빠뜨릴 위험도 없다.
2. **스텝 난수의 슬롯 고정** (`DroneAirdropTaskCfg.noise_sync_seed`, 기본 `None`): 값이 있으면 `_pre_physics_step` 맨 앞과 `_get_observations` 맨 앞에서 `torch.manual_seed(seed·1,000,003 + 2·common_step_counter + phase)`. 한 스텝 안의 추출 순서(조종 잡음 → 물리 스텝마다 지연·돌풍 → 종료·보상의 지연 → [다른 슬롯 리셋] → 관측 잡음)에서 크기가 팔에 따라 달라지는 것은 다른 슬롯의 리셋뿐이고, 그 직후 관측 전에 다시 시드하므로 슬롯 k의 스텝 t 난수가 모든 팔에서 같다. 정책·규칙 제어기가 행동 계산 중 난수를 써도(또는 `_kinematics`를 불러도) 다음 `_pre_physics_step`에서 지워진다.
3. **식별·점검 필드**(옵션을 켤 때만 JSON에 추가, 기존 필드와 순서는 그대로): `slot`, 리셋 직후의 시나리오 필드 `scn_*`(목표 지점, 출발 위치·속도, 접근 방위, 평균풍, 화물 계수, 지연, 첫 관측 26채널), 3 s 시점의 바람 벡터 `chk_wind_x/y`(스텝 난수 고정의 교차 확인).
4. **E11 부호 있는 착지 오차**(같은 옵션에 함께): 환경이 낙하 명령 순간의 수평 속도 벡터와 낙하 판정이 본 두 예측(공칭 CCIP, 보정 포함)을 래치하고 종료 스냅숏에 넣는다(난수·동역학 무관). 하네스가 `miss_x/y`, 진행·왼쪽 성분(진행 = 낙하 명령 순간 수평 속도 방향, 0.5 m/s 미만이면 접근 축; `play.py _track_to_world`와 같은 규약), 접근 축 성분(`*_app`), 평균풍의 진행·왼쪽 성분, 예측 오차(`pred_nom_*`, `pred_gate_*`)를 쓴다.
5. **E6 관측 경로**(`baseline_drop.py --state_source observed`, 기본 `true`): 규칙 제어기가 시뮬레이터 상태 대신 정책 관측 채널에서 상태를 읽는다 — 속도 `obs[6:9]·10`, 고도 `obs[18]·20`(지연·잡음·편향 포함), 수평 위치는 목표 지점 탐지 후 `인지 목표 − obs[0:2]·20`, 탐지 전에는 참 위치(규칙은 이때 맹목 순항). NMPC 팔은 상태 경로가 따로라 제외. 바람 추정기(`baseline_wind`)는 위치·속도 인자를 관측판으로 받지만 자세는 여전히 참값이다.

**무엇이 일치하지 않는가.** 초기 관측의 자세·각속도 채널이 `play.py`와 `baseline_drop.py` 사이에서 (채널 9–15) 최대 $8.9\times10^{-8}$ 다르다(600 슬롯 중 391개; 래퍼의 이중 리셋에서 자세 쿼터니언을 두 번 쓰는 데서 오는 부동소수점 반올림). 시나리오 매개변수·목표·바람·출발 위치·속도는 비트 단위로 같고, 학습 팔끼리는 첫 관측까지 같다. 또한 같은 GPU 물리 장면 안의 다른 슬롯 상태가 접촉·광역 판정 순서를 통해 수치적으로 영향을 줄 가능성은 배제하지 못했다(같은 성질이 기존 학습 팔끼리의 쌍에도 있음).

## 3.5 결과 해석의 정정 (2026-12-08)

exp_070에서 바람 인지 등속 1.0 m/s·PX4 재현 1.0 m/s 대 잔차의 시나리오별 승률을 "반반"으로 적었으나 틀렸다. 둘 다 배달한 시나리오 가운데 잔차의 오차가 더 작은 비율은 **46.4% [43.0, 49.8]**(바람 인지 1.0), **46.0% [42.7, 49.5]**(PX4 재현 1.0)로 구간이 50%를 포함하지 않는다(`paper/data/pair/agg_pair.md`, 지도교수 확인 [[research/paper_revision/15_advisor_decision_r3]] 1.2-①). 중앙값 차이는 0과 구별되지 않지만 시나리오 단위 부호로는 규칙 팔이 근소하게 자주 이긴다. 쌍 비교를 쓸 때 "구별되지 않는다"는 중앙값에만 붙이고, 승률은 숫자와 구간 그대로 쓴다. 횡 조향을 더한 규칙 팔(E20)은 [[experiments/exp_071_e20_lateral_steer_rule_arm]].

## 4. 적용 규칙 (Rule 54)

- 서로 다른 스크립트의 팔을 쌍으로 비교할 때는 두 스크립트 모두 `--scenario_sync`로 돌리고, 집계는 시나리오 식별값을 (평가 seed, 슬롯)으로 두며, **집계 전에 모든 팔의 `scn_*` 필드가 같은지 단언**한다(`paper/data/pair/pair_agg.py`가 함). 같은 seed라는 사실만으로 쌍이라고 쓰지 않는다.
- `--scenario_sync` 결과는 옵션 없이 만든 기존 JSON과 같은 표·같은 부트스트랩 묶음에 섞지 않는다(시나리오는 같아도 스텝 난수가 다르다).
- 새 스크립트가 `RslRlVecEnvWrapper`나 rsl_rl 러너를 거치면 그 생성자가 리셋·관측 계산을 한다는 점을 기억한다(난수 소비).
- $s=0$에서는 화물 계수·지연이 상수라 기존 식별값으로는 쌍을 만들 수 없었지만, (seed, 슬롯) 식별값과 `scn_*` 점검으로는 쌍이 된다.

## 5. 향후 조건

- 기존 규칙 팔·학습 팔 JSON을 이 방식으로 바꾸려면 다시 돌려야 한다(학습 팔은 래퍼 때문에 시나리오 자체가 다름). 표 V의 비쌍 묶음을 쌍 묶음으로 바꿀지는 원고 결정.
- 다른 세션의 외부 비교 팔(바람 인지 규칙, NMPC 등)은 같은 옵션으로 이 세션이 돌린 값이 exp_070에 있다. 다른 세션 최종 노트(D1)와 추정기 설정이 같은지 확인 필요.
