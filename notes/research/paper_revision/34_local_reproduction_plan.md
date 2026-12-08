---
date: 2026-12-08
tags: [research, paper, revision, reproduction, local, evaluation, seeds, selection-bias, sitl]
status: active
type: research
---

# 34 — 원고의 서버 수치를 이 컴퓨터에서 다시 만드는 계획

관련: [[research/paper_revision/00_process]] · [[sessions/session_2026-12-07]] · [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] · [[experiments/exp_063_sitl_rmr_gazebo_px4_matrix]] · [[experiments/exp_064_sitl_rmr_finetune_drag_mismatch]] · [[research/final_tables_v7]]

사용자 목표: 원고에서 "서버"와 "로컬"을 나눠 말하지 않는다. 그러려면 원고의 평가 수치가 모두 한 컴퓨터(RTX 5070 Ti, Isaac Sim 5.1.0, Isaac Lab 2.3.2)에서 나와야 한다. 이 문서는 계획만 담는다. GPU·Isaac은 실행하지 않았고, 원고·코드는 고치지 않았다. 배치 스크립트 초안은 `paper/data/localrepro/`에 있다(실행하지 않음).

## 0. 요약

| 분류 | 항목 수 | 평가 횟수 | GPU 시간(평가 1회 35 s 기준*) |
|---|---|---|---|
| A. 평가만 다시 | 13 | 362 (필수) | **약 3.4 h** |
| A 조건부(회귀 확인 실패 시) | — | +27 | +0.3 h |
| A 권장 추가(Tier 2: 기존 집계 스크립트를 그대로 쓰기 위한 나머지 칸) | — | +354 | +3.3 h |
| A 선택(선택 재확인 평활 27, 확인용 seed 교차 주입·변형 96) | — | +123 | +1.2 h |
| B. 적합 결과의 재계산 | 2 | 0 | CPU 1분 내외(재적합 경로를 쓰면 GPU 2분) |
| C. 학습 결과(다시 학습하지 않음) | 5 | 0 | 0 |
| D. 로컬 재현 불가(현재 상태) | 2 | SITL 비행 772회 | GPU 수 분, 실시간 약 10 h(CPU) + 준비 0.5–1일 |
| 서술만 바꿀 곳 | 9 | 0 | 0 |

\* exp_065 실측은 200 에피소드 평가 1회가 시작·종료를 포함해 28–44 s, 규칙 기준선은 약 16–20 s. 사용자 기준(15–30 s)으로 보면 필수분은 1.5–3.0 h.

- **필수(Tier 1) 3.4 h, 권장(Tier 1 + 2 + 선택 재확인) 약 7.0 h, 전부 약 7.9 h.** 다른 실험이 GPU를 쓰는 동안에도 스크립트가 여유 메모리 4.5 GiB를 기다리며 한 번에 하나씩 돈다.
- **이미 로컬인 것:** 초록·서론·결론의 수치, 표 tab:main·tab:rules·tab:ablation·tab:extcond·tab:altmatch, 그림 fig:time·fig:when, 실패 사례 절, 적합 seed 변동, 동기 표본, 같은 정책 위 보정, 외부 비교 방법, \Esel의 로컬 재실행(`m4_fresh/eval`의 구 seed L0·잔차·GRU 27개). 모든 평가 JSON meta의 `policy` 경로로 기계를 확인했다(`/tmp/...` = 서버 컨테이너, `/home/hoyaaa04/...` = 로컬; 규칙 기준선은 정책 경로가 없어 폴더 출처로 판단).
- **서버 평가 JSON 폴더:** `paper/data/` 의 `grus8/pool`(45), `hand9/eval`(126), `gru10/eval`(126), `wind9/eval`(63), `base9/eval`(84), `a9x/eval`(27), `abl10/eval`(172), `xfer/eval`(30), `var10/*/eval`(207), `train_curves/val`(28). 집계 `stat10/stats.json`, `abl_ci/ablation_ci.json`, `xfer/xfer_ci.json`, `train_curves/train_curves.json`이 이것을 읽는다.
- **로컬에 모델 파일이 모두 있다**(아래 A의 "모델" 열; `~/yoonho_ws/isaac_verify_restore/tmp/` 목록으로 확인). 따라서 원고의 Isaac 평가 수치는 전부 평가만 다시 돌리면 된다. 재현이 막힌 것은 두 번째 시뮬레이터(SITL)뿐이다.

## 1. Isaac Lab 판 확인

| 근거 | 내용 |
|---|---|
| `drone_drop_system/docker/Dockerfile:14–15` | `git clone --depth 1 -b v2.3.2 .../IsaacLab.git` — Isaac Lab **v2.3.2 고정**(커밋 a5b69b4, 2026-05-30) |
| `notes/research/isaac_lab_architecture.md:23` | 이 Dockerfile 폴더가 "컨테이너 isaac-verify의 출처"(표기는 "Isaac Lab 2.3") |
| `notes/sessions/migration_to_local_2026-12-03.md:33` | 컨테이너 재구성 절차도 이 Dockerfile로 `isaac-lab-local:580`을 빌드해 `isaac-verify`로 이름 붙임 |
| `notes/experiments/legacy/exp_012_isaac_migration_phase2.md:107` | 2026-07-03 컨테이너에 Isaac Lab v2.3.2 + rsl_rl 설치·실행 확인 |
| `notes/sessions/session_2026-12-07.md:18` | 서버 "5.1.0 / 2.3", 로컬 "5.1.0.0 / 2.3.2" — 서버 쪽 "2.3"의 측정 근거는 적혀 있지 않음 |
| 로컬 `~/yoonho_ws/IsaacLab` | `VERSION` = 2.3.2, `git describe` = v2.3.2, `isaaclab` 확장 0.54.2, rsl-rl-lib 3.1.2 |

**판단:** 기록상 서버 컨테이너도 Isaac Lab **v2.3.2**로 보인다. "2.3"은 근거 없이 줄여 쓴 표기로 판단된다(원고 09절의 "2.3(서버)과 2.3.2(로컬)"은 실제 판 차이가 아닐 가능성이 크다). **확정하려면** 복원본의 `backup_2026-12-02/env/isaac_verify_pip_freeze.txt`(서버 컨테이너 pip freeze)에서 `isaaclab` 줄 하나만 보면 된다(로컬과 같으면 `isaaclab==0.54.2` 또는 v2.3.2 작업본 경로). 이 파일은 이번 작업의 열람 허용 범위(목록·가중치 존재 확인) 밖이라 읽지 않았다 — 사용자 허락 후 한 줄 확인.

함께 찾은 것: 원고 09절은 두 번째 시뮬레이터의 numpy 탑재 노드를 "ROS 2 Jazzy"로 적었으나, 서버 SITL 체인(`ros2_ws/src/drop_policy/scripts/run_drag_mismatch_finetune.sh:9`)은 컨테이너에서 `/opt/ros/humble`을 source했다. Jazzy는 실기 컴패니언(`sim2real_hardware_f450.md:31`)의 판이다. SITL을 이 컴퓨터(Jazzy)에서 다시 하면 이 불일치도 없어진다(D-가).

## 2. 항목 표

### A. 평가만 다시 돌리면 되는 것

모든 평가: `play.py --paired_eval --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale <s> --seed <평가 seed>` (+ 팔 인자). 정책 체크포인트 `CK[s1]=l0_s2r7/*_s1/model_1000.pt`, `CK[s2]=l0_s2r7/*_s2/model_1000.pt`, `CK[s4]=l0_s2r7b/*_s4/model_final.pt`(s4에는 `model_1000.pt`가 없고 학습 1000회의 끝이 `model_final.pt`; 기존 로컬 평가도 이것을 씀). 경로는 모두 `~/yoonho_ws/isaac_verify_restore/tmp/` 아래.

| ID | 원고 위치 | 수치 | 현재 출처 | 서버 근거 | 모델(로컬 존재) | 단계·인자 | 횟수 |
|---|---|---|---|---|---|---|---|
| A1 | `03_problem_system.tex:223` | 낙하 수직 속도 seed 1 −0.35, seed 2·4 +0.38/+0.35 m/s, 34–41%가 \|v_z\|>0.45 | 21번 Q2, `grus8/pool`(구 seed) | meta `/tmp/l0_s2r7/...` | 평가 불필요: `m4_fresh/eval/L0_s*_dr1.0_s{3000,4000,5000}.json`(로컬)에 `release_vz`가 있음 | CPU 재집계(또는 문장을 \Econf로 바꾸고 같은 폴더의 6000–8000으로) | 0 |
| A2 | `03_problem_system.tex:216–217` | 체크포인트 규칙 근거: seed 1·2의 모델 선택용 seed 1000 중앙값이 750–1000회에서 가장 작음(수치는 주석, `train_curves.json` val) | `train_curves/val`(28) | meta `/tmp/l0_s2r7/...`, `extract_train_curves.py:69` "서버(L4)" | `model_{250..1750}.pt`, `model_1000.pt`, `model_final.pt`(s1·s2·s3 각 82개, s4 42개) 있음 | `ckpt`: `--no_residual --seed 1000`, i2000·s4 i1000 = `model_final.pt` | 28 |
| A3 | `05_experiments.tex:200` | "\Esel을 로컬 컴퓨터에서 다시 실행한 감소(38.3%; 서버 값 38.7%는 표 cross)", 차이 −0.3%p | `m4_fresh/agg_final.md` | 38.7 = `hand9`·`grus8` | 이미 로컬(38.3) | A12 뒤 표 cross의 대각선이 38.3이 되므로 서술만 | 0 |
| A4 | `05:202` | 목표 거리 26–30 m에서 33.9% [−37.3, −29.4] (\Esel) | `stat10`, final_tables_v7 | `grus8`·`hand9` R26-30 | `abl9/fit/s*/mlp_gi.pt` | `selcond`: `--marker_dist 26 30`, L0·잔차 | 18 |
| A5 | `05:294` | $s=0$에서 \Esel 16.9% | `stat10` | `grus8`·`hand9` dr0 | 같음 | `selcond`: `--dr_scale 0` | 18 |
| A6 | `05:319`, `05:321` | 학습 에피소드 100개 \Esel −3.4% [−8.6, +1.9]; "네 묶음 안의 순서는 \Esel과 같다", 관측 경로만 +5.7%, 바람 표류 전량 90 백분위 −11.6% | `abl_ci/ablation_ci.json`, 23번 | `abl10/eval` meta `/tmp/...` | `abl10/fit/s*/{drift,N100_k0,N100_k1,N100_k2,N300,N1000}.pt`, `abl9/fit/s*/{mlp_gi,mlp_obs}.pt` 있음 | `selabl`: GATE·OBSPATH = `mlp_gi` + `--residual_path gate/obs`, DRIFT_g1/g0.5 = `drift.pt` (+`--sl_gain 0.5`), OBS = `mlp_obs.pt`, N100_k0–2, N300, N1000 (`_abl10_chain.sh`와 같음) | 90 |
| A7 | `05:318` | \Esel에서 제안 방법 − GRU −15.8%("로컬 컴퓨터에서 다시 실행하면") | `m4_fresh/agg_final.md` | — | 이미 로컬 | 서술만 | 0 |
| A8 | `05:345` | 풍속 구간 \Esel 21.2, 42.1, 53.1% | `stat10/tables_v7_body.md` | `grus8`·`hand9` dr1.0 | 이미 로컬 JSON 있음(`m4_fresh` 구 seed, `wind_speed` 필드) | CPU 재집계 | 0 |
| A9 | `05:351` | 돌풍만 τ 1·0.3 s의 변화가 \Esel에서 0과 구별되지 않음 | `stat10`(주석 +4.3, +2.7) | `wind9`·`hand9` | `mlp_gi.pt` | `selcond`: `r2_run.sh`의 W[tau1], W[tau0.3] | 36 |
| A10 | `05:366` | \Esel의 $s=1.5$→2.5 감소율 하락 42.1 → 33.8% | `stat10` "DR 세기별" | `grus8` dr1.5, `base9` L0 dr2.5, `hand9` | `mlp_gi.pt` | `selcond`: `--dr_scale 1.5`, `2.5` | 36 |
| A11 | `05:369` | 규칙 기준선의 중앙값이 \Econf에서도 \Esel과 비슷 | `stat10`, `base9` | 서버 컨테이너(정책 없음) | — | `selrule`: `baseline_drop.py --arm hover` / `--arm argmin --pass_speed 1.0`, `--release_alt 5.3`, $s$ 6개 | 36(규칙) |
| A12 | 표 tab:cross(`05:383–405`), `05:411–414`(+2.0% [−2.9, +6.0], 미세조정 11–34%, 자신 36–41%), `08` Q4, `07` (d) | 3×3 교차 주입, 공동·제외 행, 미세조정 100회 | `stat10` cross, `xfer/xfer_ci.json`, exp_057·059 | `a9x`·`xfer`·`hand9`·`grus8` meta `/tmp/...` | `abl9/fit/s*/mlp_gi.pt`, `gru10/fit/{pool,loo_s1,loo_s2,loo_s4}.pt`, `gru10/cal/P{s1,s2,s4}_R*_ft100.pt`(9개 전부) 있음 | `cross`: 대각선 밖 6칸, POOL, LOO, CAL ft100 4쌍. 대각선·잔차 없음 열은 `m4_fresh` 구 seed 재사용(`link`) | 48 |
| A13 | 부록 표 tab:variants(`10_appendix.tex:46–69`), `05:415`(31–51%) | 학습 환경 변형 8개의 기반 정책·잔차 | `abl_ci` "variants", exp_060 | `var10/*/eval` meta `/tmp/var10/...` | 변형 정책 `var10/logs/*/<run>/model_final.pt` 8개(C05는 seed 2; seed 1은 학습 실패로 없음), 잔차 `var10/<V>/rmr.pt` 8개 있음 | `var`: 전체 모형, $s=1$, L0·잔차(`_var10_chain.sh` B 인자) | 48 |

공통 단계: `regr`(학습 팔 1회 + 규칙 팔 1회), `dry`(50 에피소드 2회), `link`(복사, 평가 아님). 합계 362회.

**권장 추가(Tier 2, 354회, 3.3 h):** 원고가 인용하지 않는 칸(구 seed의 나머지 바람 조건·외란 세기, GRU 14조건, 규칙 기준선 T2v1.5·T2v2.5·26–30 m, 제거 실험의 NOGI·H64·H256·SEED1·SEED2·N30·N100u)까지 채우면 `_stat10_boot.py`(PAPER_DATA)와 `ablation_ci.py`(ABL_ROOT)를 입력 경로만 바꿔 그대로 쓸 수 있다. 이 두 스크립트는 25b·25c 감사를 거쳤으므로, 인용 수치만을 위한 새 집계 스크립트를 쓰는 것보다 오류 위험이 작다. 단 두 곳의 작은 수정이 필요하다(코드 수정, 사용자 승인 후): `_stat10_boot.py`의 서버 값 대조 assert(`want` = 0.345/0.249/0.212/0.489/0.401)를 환경변수로 끄기, `ablation_ci.py`의 L0 경로(저장소 `grus8/pool` 고정)를 ABL_ROOT로.

**선택:** `ema`(선택 재확인, 27회, 아래 4절), `conf`(교차 주입 48 + 변형 48을 확인용 seed에서; 07 (d)가 "후속 과제"로 적은 것을 해소하고 표 cross의 \Esel 한정을 없앨 수 있음, 0.9 h).

### B. 적합 결과의 재계산

| ID | 원고 위치 | 수치 | 출처 | 서버 근거 | 방법 | 비용 |
|---|---|---|---|---|---|---|
| B1 | `04_method.tex:112` | 보류 결정계수 0.25–0.38(순간 관측)·0.47–0.59(누적 평균 추가), 참 바람과의 상관 0.79–0.86 | exp_056 | 적합을 서버(isaac-verify, 11월)에서 함; 출력 로그가 결과 | (가) **권장:** 배포 가중치(`abl9/fit/s*/mlp_gi.pt`, `mlp_obs.pt`)를 같은 기록(`grus8/s*/v2_s1a.npz`, `v2_s1b.npz`)의 같은 보류 분할(분할 seed 0)에서 평가만 하는 짧은 스크립트(새로 써야 함, CPU 1분 내외). 원고 문장은 배포 모델에 대한 것이므로 이 경로가 맞다. (나) 같은 인자로 재적합(`_fit_sl_residual.py ... --label miss --gi --export_arm tilt --seed 0`, 6회 × 약 12 s GPU)해 출력 R²를 읽기 — 가중치가 바뀌므로 배포 모델의 값이 아님 | CPU 약 1분(가) / GPU 약 2분(나) |
| B2 | 부록 표 tab:hyper(`10_appendix.tex:34`), `06_discussion.tex` VI-A | 학습 프레임 9.4만–9.8만, 정책 seed 1 학습 1934 에피소드 | exp_058:43, `mlp_gi.log` | 서버 적합 로그 | 에피소드 수 1934/1975/1963은 로컬 적합 로그(exp_068:117–122, 적합 seed 3·4)에서 이미 같음. 프레임 범위는 분할 seed에 따라 다르므로 seed 0 분할을 B1 (가)에서 함께 출력 | 0(B1에 포함) |

### C. 정책 학습 결과(다시 학습하지 않음)

다시 학습하지 않는 것이 맞다. 정책·잔차 가중치가 바뀌면 \Econf의 모든 표가 무효가 되고(약 1,000회 이상 재평가), 결과도 같은 정책에 대한 것이 아니게 된다. 학습은 사실대로 하드웨어 이름으로 적는다.

| ID | 원고 위치 | 내용 | 출처 |
|---|---|---|---|
| C1 | `09_reproducibility.tex:13` | 학습 1회 5.4 h(단독), seed 1–3 동시 11–12 h, NVIDIA L4 | `train_curves/train_curves.json`(학습 로그 경과 시간) |
| C2 | `03_problem_system.tex:215–219` | seed 3 학습 실패·제외, 1000회 사후 결정, 학습 보상이 약 500회 이후 평평 | 21번 Q4·Q5, exp_049, 학습 로그 |
| C3 | 표 tab:hyper·tab:policy, `07` (d), `08` | PPO 설정, 학습 환경 변형 학습 9회 중 1회 실패 | `rsl_rl_ppo_cfg.py`, exp_060 |
| C4 | 그림 fig:selfcomp(`04_method.tex:54–64`)과 각주 | 자체 보정 비율 0.45/0.33/0.33, 기울기 0.19–0.20 / 0.10–0.14, 각주 0.44/0.31/0.31, 0.38/0.31/0.31; 착지 2900/2962/2944, 약 2935, 약 1950 | `selfcomp/rows_s*.npz`(서버 덤프 `grus8/s*/v2_s1{a,b}.npz`에서 CPU로 추출), exp_053 |
| C5 | (원고 전반의 가중치) | 잔차·GRU·제거 실험 변형·공동·제외·미세조정·변형별 잔차의 적합은 L4에서 함(예외: 적합 seed 3·4, 같은 정책 위 바람 추정기, 상수 편향 벡터는 RTX 5070 Ti) | exp_053–060, exp_067–069 |

C4는 잔차의 학습 자료 자체를 그린 것이다. 이 컴퓨터에서 기록을 다시 모으면(6회, 약 20분 GPU) 그림의 자료가 배포한 잔차의 학습 자료와 달라져 캡션("잔차의 학습에 쓴 단독 비행 기록")이 거짓이 되고, 그 기록으로 잔차를 다시 적합하면 C와 같은 이유로 모든 평가가 무효가 된다. 따라서 **기록 수집을 학습 단계에 포함해 하드웨어 사실로 적는 것**을 권한다. 수치 계산 자체(`make_fig_selfcomp.py --from_dumps`)는 CPU 산술이라 기계와 무관하다.

**정직한 서술 제안(09절):** "기반 정책의 학습과 잔차 학습 기록의 수집, 잔차와 그 변형의 적합은 NVIDIA L4 한 장에서 했고(적합 seed 3·4와 같은 정책 위 바람 추정기는 RTX 5070 Ti), 학습한 가중치를 파일로 고정한 뒤 표와 그림의 모든 평가는 RTX 5070 Ti 한 대에서 했다. 두 컴퓨터는 Isaac Sim 5.1.0, Isaac Lab 2.3.2, PyTorch 2.7.0, rsl\_rl 3.1.2로 같다." — 마지막 문장은 1절의 판 확인 뒤에만 쓴다. 확인 전에는 "평가 컴퓨터는 Isaac Lab 2.3.2"만 적는다.

### D. 로컬 재현 불가(현재 상태)

| ID | 원고 위치 | 내용 | 원자료 위치 |
|---|---|---|---|
| D1 | 표 tab:sitl(`05:422–446`), `05:448–453`(고정 시나리오 0.228/0.234/0.287/0.303 m 포함), `05:468`, `04_method.tex` 알고리즘의 플랜트 변경 절차(미세조정 20회 주석), `06_discussion.tex:47`, `07` (d), `08` Q4 | 두 번째 시뮬레이터(Gazebo Harmonic + PX4 v1.15.4 SITL)의 정합·불일치 플랜트 짝 비교, 미세조정 20/50/100회 | exp_063 재실행 절·exp_064. 평가 원자료(`gz_eval_exp063b`, `gz_rand_*`, `gzd_rand_*`)는 서버 호스트 `/opt/drone-airdrop/`에만 있었다. 복원본에는 미세조정 기록(`tmp/gz_ft_data`, `tmp/gzd_data` 각 100회)·미세조정 가중치(`tmp/gz_ft`, `tmp/gzd_ft`)·첫 실행(`tmp/gz_eval_exp062`, 120회)만 있다 |
| D2 | 부록 A "두 번째 시뮬레이터의 정합"(`10_appendix.tex:89`), `09:12` | 순항 피치 5.97°/약 2.9°/3.15°, 미세조정 기록에 대한 결정계수 0.351/−0.064, PX4 v1.15.4, 탑재 노드 대조(55 에피소드, 최대 2.1e−6 m) | exp_062·063·064 |

대안:

- **D-가. 이 컴퓨터에서 SITL 재구축(권장, 비용 수용 시).** 이 컴퓨터에 Gazebo Harmonic(gz sim 8.15.0), ROS 2 Jazzy, `~/yoonho_ws/PX4-Autopilot`(v1.16.2, `px4_sitl_default` 빌드 있음)이 있다. 필요한 일: (1) PX4 판 결정 — v1.15.4로 별도 작업본을 빌드(CPU 30–60분)하거나, v1.16.2를 쓰고 원고의 판을 바꾼다(`sim2real_hardware_f450.md:30`: "제어기 기본값은 v1.15.4와 같고 `MC_YAW_TQ_CUTOFF`만 루프에 영향" — 실기 펌웨어와도 같아짐), (2) `run_gazebo_eval.py`의 컨테이너 경로(`/workspace/...`)를 환경변수로 받게 고치고 `px4_msgs`를 PX4 판에 맞춰 빌드(코드 수정), (3) 1개 시나리오 dry-run, (4) 실행: 고정 6×5×4팔 120 + 정합(기록 100 + 평가 4팔×50) 300 + 불일치(기록 100 + 평가 5팔×50) 350 + 피치 2 = **772회 × 약 47 s ≈ 10 h(실시간, CPU)**, GPU는 미세조정·배포 변환 몇 분. 시나리오는 Python `random.Random(seed)`로 정해지므로(seed 7, 8) 같은 시나리오를 다시 만든다. 초안 `paper/data/localrepro/localrepro_sitl.sh`. 결과는 실행마다 타이밍에 따라 달라지므로 **표의 수치는 바뀐다**. 사전 규칙: 표 구조는 그대로 두고 수치를 바꾸며, 다음 네 판정이 뒤집히면 해당 문장을 결과대로 다시 쓴다 — ① 정합 플랜트에서 재학습하지 않은 잔차의 감소 구간이 0을 포함하지 않음, ② 기본 회전자 항력에서는 포함함, ③ 미세조정 100회가 기본 회전자 항력에서 0을 포함하지 않는 감소, ④ 정합 플랜트의 미세조정 20회가 재학습하지 않은 잔차보다 나쁨. 탑재 노드가 Jazzy가 되어 09절의 "ROS 2 Jazzy" 표기도 맞게 된다.
- **D-나. 표와 관련 문장 삭제.** 표 tab:sitl, V-E의 두 번째 시뮬레이터 문단(4문장), 부록 A의 정합 문단, 09절 첫 문단의 SITL·탑재 노드 문장, Q4의 플랜트 결합 구절, 07 (d)의 "두 번째 시뮬레이터 확인은 정책 1개와 시나리오 50개", 06 VI-C의 표 참조, 05:468의 실패 목록 항목, 알고리즘의 "플랜트가 바뀔 때" 줄. 약 0.4–0.5쪽이 줄어든다. 손실: 플랜트 결합의 유일한 근거가 사라지므로 Q4는 "정책에 결합"만 남는다. 3차 심사(33번)가 통과시킨 원고의 범위가 바뀌므로 지도교수 판단 사항.
- **D-다. 집계값으로 유지(비권장).** 지금처럼 "실험 기록에 남은 집계값"으로 두되 "두 번째 시뮬레이터 확인은 정책 학습에 쓴 컴퓨터에서 했다"고 하드웨어로 적는다. 컴퓨터 구분이 한 곳 남아 사용자 목표와 어긋난다.

권장: 사용자가 CPU 약 10 h와 준비 0.5–1일(코드 경로 수정 포함)을 받아들이면 D-가, 아니면 D-나.

### 서술만 바꿀 곳(평가 없음)

| ID | 위치 | 지금 | 바꿀 방향 |
|---|---|---|---|
| T1 | 표 tab:methods seed 용도 행(`05:94`) | "\Esel, 서버", "\Econf, 로컬" | 컴퓨터 표기 삭제 |
| T2 | `05:101–103` | "\Econf는 로컬 컴퓨터, \Esel은 서버에서 평가했고 … 두 컴퓨터 사이의 차이는 부록 A" | 4절 문안 |
| T3 | `05:200`, `05:318` | "로컬 컴퓨터에서 다시 실행한", "서버 값 38.7%" | "\Esel의 감소(38.3%, 표 cross)와 \Econf의 차이는 …", "\Esel에서는 제안 방법과 GRU의 차이가 −15.8%로" |
| T4 | `09:12–14` | "Isaac Lab 2.3(서버)과 2.3.2(로컬)", "로컬 컴퓨터(RTX 5070 Ti)" | C절 끝의 문안 |
| T5 | 부록 A `10_appendix.tex:84` | "같은 시나리오를 두 컴퓨터에서 비행하면 …" | 4절의 선택 서술을 받치는 GPU 간 차이 문장으로 바꾸거나 삭제 |
| T6 | `04_method.tex:63` 그림 캡션 | "(…, 수집 seed 1000·2000, 서버)" | "서버" 삭제(하드웨어는 09절) |
| T7 | `main.tex:55–56` 매크로 주석, 각 절의 `% 출처` 주석 | "서버", "로컬" | 새 출처(`paper/data/localrepro/sel/...`)로 |
| T8 | `07` (d), `05:103`, 표 tab:cross 캡션 | 교차 주입 = 선택용 seed의 값 | `conf`를 돌리면 \Econf 값으로 바꾸고 07 (d)의 "교차 주입을 새 seed로 다시 평가하는 것이 후속 과제" 삭제 |
| T9 | `10_appendix.tex:79` 재표집 횟수 목록 | "\Esel 재실행과의 차이(−0.3%p)" | "\Esel과 \Econf의 차이"로 |

## 3. 실행 순서

초안: `paper/data/localrepro/localrepro_run.sh`(Isaac 평가, 단계별), `paper/data/localrepro/localrepro_sitl.sh`(D-가). 둘 다 실행하지 않았다. 출력은 `~/yoonho_ws/isaac_verify_restore/out/localrepro/sel/`에 서버 `paper/data`와 같은 폴더 구조·파일 이름으로 쌓인다.

0. 사전: 사용자 승인(GPU 시간, 실험 노트 번호 — 초안은 `exp_074_localrepro_sel_seed_rerun.md`로 가정), 1절의 판 확인 한 줄, `rsync -a isaac_lab/ ~/yoonho_ws/isaac_verify_restore/tmp/rebuild/`, 단위테스트(`il.sh -p -m pytest tests -q`).
1. `regr` — 학습 팔 1회가 exp_065의 로컬 JSON과 비트 단위로 같은지, 규칙 팔 1회가 서버 `base9`와 1 mm 안인지. 학습 팔이 다르면 실행 사본이 12-07 이후 바뀐 것이므로 `m4sel`(27회)로 구 seed 학습 팔 세 개를 다시 만들고, A1·A3·A7·A8도 그 파일로 계산.
2. `dry` — 50 에피소드 2회(경로 인자 `--residual_path obs`, 변형 정책 적재 확인).
3. `link` — exp_065의 구 seed L0·잔차·GRU JSON을 서버 배치 이름으로 복사(평가 아님).
4. `ckpt`(28) — 첫 파일의 시나리오 식별값을 서버 `train_curves/val`과 대조(서버 검증 명령의 `--marker_dist` 인자가 기록에 없음). 4절 S1 판정.
5. `selabl`(90) → 4절 S2·S3 판정. 6. `ema`(27, 권장) → S4 판정.
7. `cross`(48) → 8. `var`(48) → 9. `selcond`(108) → 10. `selrule`(36).
11. `full`(354, 권장) → 12. `conf`(96, 선택).
13. 집계(CPU): `_stat10_boot.py`(PAPER_DATA), `ablation_ci.py`(ABL_ROOT), `xfer_ci.py`, `extract_train_curves.py`(val만) — 2절 A의 두 가지 작은 수정 뒤. B1 스크립트. 결과를 `paper/data/localrepro/sel/`로 복사.
14. 기록: 실험 노트 1개 + 허브 3곳(`training_history`, `rl_rules`(규칙화될 때), `00_index`), 25번 계열 수치 감사(바뀐 수치만).
15. 원고 수정(한 번에 한 에이전트): T1–T9, 4절 문안, 바뀐 수치, D 갈래.
16. SITL(D-가)은 GPU를 거의 쓰지 않으므로 GPU 단계와 겹쳐 돌릴 수 있으나, Isaac 평가와 CPU를 나눠 쓰면 실시간 비율이 떨어진다(PX4–Gazebo는 lockstep이라 결과에는 영향이 작을 것으로 예상, 확인 안 함). 밤에 따로 돌리기를 권한다.

수치가 바뀔 때의 사전 규칙(Tier 1): 학습 팔의 에피소드별 착지 오차는 GPU에 따라 조금 다르다(같은 시나리오에서 차이의 중앙값 약 0.02 m, 팔 중앙값 차이 0.002 m 이내; `m4_fresh/agg_final.md` "로컬 대 서버"). 규칙 기준선은 에피소드 단위로 같다(최대 0.3 mm). 따라서 다음 문장은 판정이 뒤집힐 수 있고, 뒤집히면 결과대로 고친다(모두 탐색적 서술이라 주장은 바뀌지 않는다).

| 문장 | 지금(서버) | 뒤집히면 |
|---|---|---|
| `05:321` 관측 경로만 +5.7%(유의), 표류 전량 P90 −11.6%(유의) → \Econf에서 0과 구별 안 됨 | 구간 [+1.4, +9.6], [−20.5, −2.0] | 로컬 \Esel에서도 0을 포함하면 "다만 …" 문장 삭제 |
| `05:319` 100개 \Esel −3.4% [−8.6, +1.9] | 0 포함 | 0을 포함하지 않으면 "100개에서는 0과 구별되지 않았다"를 \Econf 값만으로 |
| `05:351` τ 1·0.3 s가 \Esel에서 0과 구별 안 됨 | — | 구별되면 "\Esel에서도 같은 방향" |
| `05:366` \Esel의 1.5 → 2.5 하락(42.1 → 33.8%)이 \Econf에서 재현 안 됨 | — | 로컬 \Esel에서도 하락이 없으면 문장 삭제(외란 세기 추세 서술은 이미 $s \le 1$로 한정) |
| `05:345` 풍속 구간 모양이 \Esel과 같음 | 21.2/42.1/53.1 | 수치만 교체 |
| 표 tab:cross 캡션 "대각선 밖의 칸과 seed 1·2의 제외 행은 자신의 잔차보다 유의하게 나쁘다" | — | 칸별로 다시 판정 |

## 4. 방법 선택에 쓴 \Esel 값의 서술

사실: 세 결정(학습 목표, 추정기 구조, 출력 평활 없음)과 체크포인트 규칙은 L4에서 계산한 \Esel 값(과 seed 1000의 검증 곡선)을 보고 정했다. 원고에 \Esel 값을 모두 이 컴퓨터의 재실행 값으로 넣으면, 원고의 \Esel 수치는 "결정할 때 본 값"과 같은 평가이지만 같은 숫자는 아니다. 이 차이를 숨기지 않으면서 컴퓨터 이름의 이분법을 피하는 방법:

**(1) 재확인 판정을 실행 전에 정한다**(이 문서가 사전 기록). 로컬 재실행에서 다음이 모두 성립하면 "같은 선택이 나왔다"고 쓴다.

| 결정 | 당시 근거 | 판정(로컬 \Esel 또는 seed 1000) | 단계 |
|---|---|---|---|
| S1 체크포인트 1000회 | seed 1·2의 검증 중앙값이 750–1000회에서 최소, 그 뒤 커짐 | seed 1·2 모두 250회 간격 8점의 최소가 750 또는 1000회 | `ckpt` |
| S2 학습 목표 = 정책이 남긴 착지 오차 | 중앙값 순서 잔차 < 표류×0.5 < 표류×1 | 같은 순서, 잔차 − 표류×0.5의 구간이 0 미포함 | `selabl` |
| S3 추정기 = 누적 평균 + MLP | 잔차 < GRU < 순간 관측 | 같은 순서, 잔차 − GRU 구간이 0 미포함(이미 로컬: −15.8%) | `selabl`, `link` |
| S4 출력 평활 없음 | exp_053: GRU-S의 α 0.1–1.0이 0.243–0.253 m로 영향 없음 | α 0.1/0.2/0.3 어느 것도 α=1.0보다 중앙값이 유의하게 작지 않음 | `ema` |

**(2) 원고 문안(05:101–102 대체, 권장):** "이하 평가 seed 3000–5000을 선택용 평가 집합 \Esel, 6000–8000을 확인용 평가 집합 \Econf라 부른다. 방법의 세 결정과 체크포인트 규칙은 \Esel(체크포인트는 모델 선택용 seed 1000)의 결과를 본 뒤 정했다. 원고의 모든 평가 수치는 한 컴퓨터에서 다시 계산한 값이며, 선택할 때 본 값은 정책을 학습한 GPU에서 계산한 같은 평가였다. 두 GPU에서 같은 시나리오의 에피소드별 착지 오차는 부동소수점 차이로 조금 다르지만(차이의 중앙값 약 0.02 m), 다시 계산한 값에서도 네 선택은 같았다(부록 A)." — (1)이 모두 성립할 때만 마지막 구절을 쓴다. 하나라도 다르면 "다시 계산한 값에서는 ○○의 순서가 달랐으나, 선택은 당시 값으로 이미 정했으므로 바꾸지 않았다"처럼 사실대로.

이 문안은 "서버/로컬"이 아니라 "정책을 학습한 GPU"라는 하드웨어 사실로 말하므로 09절의 학습 하드웨어 문장(C절 끝)과 맞물린다. 컴퓨터 이야기를 아예 빼는 문안("선택은 \Esel의 결과를 본 뒤 정했다"만 남김)도 가능하지만, 원고의 \Esel 값이 선택 때 본 숫자와 다르다는 사실을 독자가 알 수 없으므로 권하지 않는다.

**(3) 부록 A(T5) 문안:** "같은 시나리오를 다른 GPU에서 비행하면 학습 팔의 에피소드별 착지 오차가 조금 다르다(차이의 중앙값 약 0.02 m; 기반 정책과 잔차의 중앙값 차이는 0.002 m 이내). 규칙 기준선은 에피소드 단위로 같았다(최대 0.3 mm)." 출처는 `m4_fresh/agg_final.md` "로컬 대 서버"와 `session_2026-12-07.md` 2절 — 두 출처는 서버 값과의 대조이므로, 문장 자체가 비교 대상(학습 GPU)을 말해야 한다. 이것은 선택 서술의 근거이므로 남긴다.

## 5. 확인하지 못한 것

- 서버 검증 곡선(`train_curves/val`) 평가의 정확한 명령(특히 `--marker_dist`) — `ckpt` 첫 파일로 대조.
- B1의 보류 분할을 재현하는 정확한 방식(`_fit_sl_residual.py`의 분할 코드를 따라야 함) — 스크립트를 쓸 때 확인.
- 학습 팔 결과가 실행 사본의 12-07 이후 변경(예: `--scenario_sync`, 횡 조향 인자 추가)에 영향받지 않는지 — `regr`가 판정. exp_068 `regr`(12-07)는 비트 일치였다.
- SITL 체인의 이 컴퓨터 이식 가능성(D-가의 (2)) — 실행 경로·launch 파일을 고친 뒤 dry-run으로만 알 수 있다.
- 서버 Isaac Lab 판(1절) — pip freeze 한 줄.
- 2026-12-08 현재 다른 세션이 `isaac_lab/baseline_drop.py`, `baseline_wind.py`를 고치는 중이다(커밋 전, E20o 관련). 규칙 기준선 단계(`selrule`, Tier 2의 규칙 칸)는 그 작업이 끝나고 `regr`의 규칙 팔 대조(서버 `base9`와 1 mm 안)를 통과한 뒤에 돌린다.

## 추가 확인 (PM, 2026-12-08)

- Isaac Lab 판 확정: 서버 컨테이너 pip freeze(`isaac_verify_restore/backup_2026-12-02/env/isaac_verify_pip_freeze.txt`)의 `isaaclab==0.54.2`와 로컬 `~/yoonho_ws/IsaacLab/source/isaaclab/config/extension.toml`의 `version = "0.54.2"`(git 태그 v2.3.2)가 같다. **두 컴퓨터 모두 Isaac Lab 2.3.2**이고, 원고 09절의 "2.3(서버)과 2.3.2(로컬)"는 틀린 서술이다. 남은 차이는 GPU(NVIDIA L4 대 RTX 5070 Ti)와 실행 형태(컨테이너 대 네이티브)다.

## 6. 결과 (2026-12-08, exp_075)

실행·집계 기록: [[experiments/exp_075_localrepro_server_results_on_local]] · 발견: [[research/cross_gpu_reproduction_verdict]]. 배치는 Tier 1 + Tier 2 + 선택(`ema`, `conf`)까지 모두 돌았다(08:19–11:36, 평가 JSON 877개). 결과 사본 `paper/data/localrepro/`, 비교표 `paper/data/localrepro/agg/compare.md`.

- **실패 8건**(`train_curves/val/L0_s3_*`): 평가는 정상이고 정책 seed 3이 8개 체크포인트 모두 200/200 추락(서버와 같음). 진행 기록 요약이 착지 0개에서 빈 목록 분위수를 계산하다 난 오류다. 원고는 seed 3의 곡선 수치를 쓰지 않으므로 재실행·서술 변경 없음.
- **4절 선택 재확인: S1–S4 모두 성립.** S1 최소 750·1000회(서버와 같음), S2 +30.3% [+23.9, +37.0], S3 +18.8% [+13.0, +25.2], S4 α 0.1/0.2/0.3 모두 α=1.0과 구별 안 됨(+0.8, −0.7, −1.3%). 4절 (2) 문안의 마지막 구절을 쓸 수 있다.
- **3절 사전 규칙:** 관측 경로만(+6.6%)·표류 전량 P90(−13.9%)은 여전히 유의, 100개(−2.7%)는 0 포함, 1.5 → 2.5 하락은 42.1 → 30.6%로 있음, 풍속 구간 25.7/40.5/53.5%로 모양 같음 — 수치만 교체. **뒤집힌 것 두 개:** 돌풍만 τ 1 s가 \Esel에서 유의(+5.9% [+1.1, +11.7]; τ 0.3 s는 아님) → `05:351`을 "\Esel에서도 1 s는 같은 방향"으로; 표 cross 캡션의 제외 행은 seed 1만 유의(seed 2 +7.0% [−0.7, +16.8]) → 캡션과 `05:412` 수정.
- **conf(\Econf):** 대각선 밖 6칸과 세 정책의 제외 행이 모두 자신보다 유의하게 나쁘고, 공동은 −3.1% [−7.2, +1.2], 미세조정 15–34%, 변형 이득 33–49%. T8 갈래를 고르면 표 cross와 07 (d)의 "후속 과제"를 \Econf 값으로 바꿀 수 있다.
- **4절 (3) 부록 문안 수정 필요:** 규칙 기준선의 "에피소드 단위로 같음(최대 0.3 mm)"은 $s=1$ 회귀에만 맞다. 전체로는 $s \le 1$ 99.7%가 1 mm 안, $s \ge 1.5$ 3.8%가 다름(최대 1.17 m). 문안은 exp_075 7절.
- B1·B2는 서버 적합 로그와 같다(학습 프레임 95,208–97,320; 원고의 "9.4만–9.8만"은 기계와 무관하게 넓은 표기).
- 원고 수치 변경 표(위치 / 원고 값 / 로컬 값 / 결론 변화)와 서버/로컬 서술 위치 목록: exp_075 6·7절. 원고는 고치지 않았다.
