# 논문 그림·표 원자료

컨테이너 `isaac-verify:/tmp`에 있던 평가 결과 중 논문 그림 5장과 표에 실제로 쓰인 파일만 같은 폴더 구조로 옮긴 것이다(473개, 약 30 MB).

| 폴더 | 내용 |
|------|------|
| `stat10/stats.json` | 모든 점추정값과 95% 부트스트랩 구간. 그림 4장(CDF 제외)과 표가 이 파일만 읽는다 |
| `stat10/tables_v7_body.md` | 표의 마크다운 원본 |
| `grus8/pool`, `wind9/eval`, `base9/eval` | L0 단독과 기준선(T0·T2) 에피소드별 평가 JSON |
| `hand9/eval` | L0 + RMR |
| `gru10/eval` | L0 + GRU |
| `a9x/eval` | 교차 주입 3×3 |
| `m4_fresh/` | 개정 r1 주 비교(표 II 쌍 묶음, 그림 4 학습 팔, 초록 수치): 새 평가 seed 6000–8000(로컬) 평가 JSON `eval/`, 집계 `agg_final.md`·`m4_stats.json`(부트스트랩 5000회, 2단계 2000회)·`agg_table1_m4.md`, 스크립트 `m4_agg.py`. exp_065 |
| `r2exp/` | 재심 조건 실험(exp_068): 그림 6 전 조건 L0·L0 + RMR, 규칙 기준선 외란 세기 스윕, 잔차 적합 seed 1–4(`FS*`), 규칙 기준선 낙하 고도 6.1 m(`*_alt6.1_*`), 새 평가 seed 6000–8000(로컬) 평가 JSON `eval/`, 로컬 적합 가중치·로그 `fit/`, 집계 `r2_agg.py` → `r2_stats.json`·`agg_r2.md`(부트스트랩 10,000회), 실행 `r2_run.sh` |
| `pair/` | 규칙 팔과 학습 팔의 쌍 시나리오(exp_070, E5·E6·E11): `--scenario_sync`로 같은 시나리오를 비행한 L0·L0 + RMR(정책 1·2·4)과 규칙 팔 13개(근접 저속 낙하 2, 등속 통과 3, 바람 인지 등속 3, PX4 낙하 재현, 바람 보정 정지 낙하 2, NMPC 2; `SY_*`), 관측 경로 규칙 팔(`SYOB_*`, E6), 부호 있는 착지 오차 팔($s=0$·1의 관측 경로만·낙하 판정만·참 바람 보정, `SY0_*`·`SY_GATE`·`SY_OBSPATH`·`SY_TRUEW`), 회귀(`REGR_*`)·dry(`DRY_*`). 새 평가 seed 6000–8000(로컬). JSON은 압축하고 첫 관측 `scn_obs0`을 뺐다(점검 결과 `obs0_check.json`). 집계 `pair_agg.py` → `agg_pair.md`·`pair_stats.json`(쌍 시나리오 재표집·2단계 10,000회), 실행 `pair_run.sh`, 점검 `pair_check.py`, 복사 `pair_copy.py` |
| `m1fresh/` | M1 외부 비교 방법의 새 평가 seed 6000–8000(로컬, exp_069): 같은 정책 위 추정 바람 보정 `WIND_g<이득>_<정책>`·참 바람 참조 `TRUEW_*`(정책별 이득과 0.5; 구 seed 3000–5000의 `WIND_g0.75_s2`·`TRUEW_g0.75_s4` 포함), 규칙 팔 `WC*`(바람 인지 등속 통과)·`BD*`(PX4 낙하 기능 재현)·`HW`(바람 보정 정지 낙하)·`NMPC*`·참 바람판 `WCTRUE*`·`HWTRUE`, 낙하 고도 6.1 m(`*_alt6.1_*`), 12조건 스윕(`_dr*`, `_steady`, `_realA/B`, `_tau*`). 평가 JSON·`.windest.json` `eval/`, 집계 `m1_agg.py`(→ `m1_stats.json`, `agg_m1.md`; 부트스트랩 10,000회, 2단계 10,000회, `r1_ext/agg_r1_ext.py` 헬퍼 사용), 실행 `m1_run.sh`. 기반 정책·잔차·우리 기준선은 `m4_fresh`·`r1_ext/r1exp`·`r2exp`를 읽는다 |
| `e20/` | 횡 조향 규칙 팔(E20)과 고도 6.1 m 규칙 팔의 동기 표본(E4p), exp_071. `baseline_drop.py --lat_steer_gain k`(예측 착지 오차의 횡 성분으로 조향, 기본 0 = 기존과 비트 동일): $k$ 선택 격자 seed 1000(`K_*`), 본 평가 `E20_{T2,WC}v{1.0,1.5,2.5}_k{k}_alt{5.3,6.1}_s*`, 6.1 m의 $k=0$ 짝 `SY_{T2,WC}v*_alt6.1_s*`, E4p `SY_{BDv1.0,HWfix_r0.5_v0.1,NMPCv1.0}_alt6.1_s*`, 회귀 `REGR_*`(→ `regr_check.json`). 새 평가 seed 6000–8000(로컬), 모두 `--scenario_sync`; 학습 팔·5.3 m 기존 규칙 팔은 `pair/eval`을 읽는다. JSON 압축·`scn_obs0` 제외. 선택 `e20_check.py ksel` → `k_selected.json`, 집계 `e20_agg.py` → `agg_e20.md`·`e20_stats.json`(쌍·2단계 10,000회), 실행 `e20_run.sh`, 복사 `e20_copy.sh` |
| `e20o/` | 횡 조향 바람 인지 팔을 정책과 같은 관측에서 재조정한 판(E20o), exp_073. `baseline_drop.py --state_source observed --wind_est_state observed`(바람 추정기도 관측 속도 [6:9]·관측 자세 [9:13]을 읽음, 기본 `true` = 기존과 비트 동일): $k$ × 저역 통과 시정수 선택 격자 seed 1000(`K_WCv{1.0,2.5}_k*_t*_s1000`), 본 평가 `E20o_WCv{1.0,2.5}_k{k}_t{tau}_alt{5.3,6.1}_s*`, 회귀 `REGR_*`(→ `regr_check.json`). 새 평가 seed 6000–8000(로컬), `--scenario_sync`; 학습 팔은 `pair/eval`, 참 상태판은 `e20/eval`을 읽는다. JSON 압축·`scn_obs0` 제외, 바람 추정 진단 `.windest.json`. 선택 `e20o_check.py ksel` → `kt_selected.json`, 집계 `e20o_agg.py` → `agg_e20o.md`·`e20o_stats.json`(쌍·2단계 10,000회, D-5 공통 배달, 갈래 판정), 실행 `e20o_run.sh`, 복사 `e20o_copy.sh` |
| `m1r4/` | 리뷰어 r4 M1·M2 추가 평가(E20o-x, exp_076; 사전 규칙 `notes/research/paper_revision/35_advisor_decision_r4.md` 11.2·11.3, 커밋 3cc090b). x1: 1.0 m/s 관측판 시정수 격자 확장 `K_WCv1.0_k{0.5,1,2}_t{4.0,8.0}_s1000`(기존 9개·기준은 `e20o/eval`) → 선택 `m1r4_check.py ksel` → `kt_selected_x1.json`($k$ 1, $\tau$ 4 s), 본 평가 `E20o_WCv1.0_k1_t4.0_alt{5.3,6.1}_s*`. x2: 2.5 m/s 입력 분해(접근·낙하만 관측, 바람 추정 참) `E20oA_WCv2.5_k0.5_t1.0_alt{5.3,6.1}_s*`. 회귀 `REGR_K_WCv1.0_k1_t2.0_s1000`(→ `regr_check.json`, `e20o/eval`과 동일). 새 평가 seed 6000–8000(로컬), `--scenario_sync`; 학습 팔 `pair/eval`, 참 상태판 `e20/eval`, 기존 관측판 `e20o/eval`을 읽는다. JSON 압축·`scn_obs0` 제외, `.windest.json` 포함. 집계 `m1r4_agg.py`(`e20o/e20o_agg.py`를 모듈로 불러 같은 rng·IDX, 쌍·2단계 10,000회, exp_073 행 재현 단언, 갈래 M1·D 판정) → `agg_m1r4.md`·`m1r4_stats.json`, 실행 `m1r4_run.sh`, 복사 `m1r4_copy.sh`, 명령 `commands.txt`, 진행 `status`(변수 덮어쓰기로 무효가 된 `t16303` 5회 기록 포함, 해당 JSON은 넣지 않음) |
| `abl_ci/` | 표 III 구간 `ablation_ci.json`·`ablation_ci_tables.md`(10,000회)와 스크립트. 23_ablation_intervals.md |
| `abl10/eval` | 표 III 제거 실험 평가 JSON(평가 seed 3000–5000, 서버). exp_058 |
| `var10/` | 학습 환경 변형 8개(C0, C05, C15, B1, B2, B3, B4a, B4b)의 평가 JSON. exp_060 |
| `selfcomp/rows_s{1,2,4}.npz` | 그림 3(자체 보정)의 에피소드별 값(착지 오차, 낙하 전 평균풍, 낙하 프레임의 표류와 바람). 덤프(수집 seed 1000·2000, 서버)에서 `paper/figures/make_fig_selfcomp.py --from_dumps`로 추출 |
| `sitl/` | 표 tab:sitl과 부록 A의 두 번째 시뮬레이터 수치를 이 컴퓨터에서 다시 만든 것(exp_074): PX4 v1.16.2 SITL + Gazebo Harmonic(gz sim 8.15.0) + ROS 2 Jazzy, 저장소 파일로 구축(`scripts/sitl/build_sitl.sh`). 에피소드별 결과 JSON(압축, 10 Hz 기록 포함) `runs/<단계>/`: 정합 플랜트(회전자 항력 0) `gz_ft_data`(미세조정 기록 seed 7, 100회)·`gz_rand_{L0,RMR,ft20,ft100}`(seed 8, 50개), 기본 회전자 항력 `gzd_data`·`gzd_rand_{L0,RMR,ft20,ft50,ft100}`, 고정 6개 × 5회 `gz_eval_exp063b`, 순항 피치 `pitch_{match,drag}`, CPU 부하 시험 `lockstep`·`lockstep_oneshot_wind`; 미세조정 로그 `runs/gz{,d}_ft/finetune.log`(가중치는 넣지 않음). 집계 `scripts/agg_sitl.py` → `agg_sitl.md`·`sitl_stats.json`(시나리오 쌍 재표집 5000회, 원 서버 값 병기), 실행 `scripts/run_sitl_batch.sh`, 복사 `scripts/copy_to_paper.sh`(원본은 저장소 `scripts/sitl/`). 이전 실행(PX4 v1.15.4 + ROS 2 Humble, exp_063·064)은 무작위·고정 시나리오 평가의 원자료가 없고(집계값만, `agg_sitl.py` 상수), 미세조정 기록(seed 7 기반 정책 100회 × 두 플랜트)만 `prev_px4_1154/{gz_ft_data,gzd_data}`에 있다(옛 이름 치환, r4.3). V-E의 착지점 이동(진행 +0.24·+0.25, 횡 +0.14·+0.12 m)은 `scripts/prev_shift.py`, 중앙값 비교는 `agg_sitl.py runs --server_data prev_px4_1154`로 다시 만든다 |
| `ea/` | 잔차 정답 비교 E-A(exp_079): 같은 덤프(`play.py` 덤프 + 낙하 순간 공칭 예측·보정량·낙하 여부, 수집 seed 1000·2000, 로컬)로 제안 정답(A0)과 예측기 오차 정답(A1, `--label prederr`)을 다시 적합, 두 경로(A0·A1)·낙하 판정 경로만(A2) 평가. 새 평가 seed 6000–8000 × 200 × 정책 1·2·4 평가 JSON `eval/`, 적합 로그·가중치 `fit/<정책>/`, dry-run `dry/`, 회귀 `regr/`. 집계 `ea_agg.py` → `agg_ea.md`·`ea_stats.json`(시나리오 군집 재표집 10,000회, A1 − R·A2 − R은 검토 후 추가), 점검 `ea_check.py`, 실행 `ea_run.sh`. 덤프는 크기 때문에 넣지 않았다(`~/yoonho_ws/isaac_verify_restore/out/ea/dump/`) |
| `e0/` | 자체 보정 기울기와 관측 경로 재비행 E-0(exp_080): `--scenario_sync` 평가 L0·OBS(관측 경로만)·GATE(낙하 판정 경로만)·HAND(두 경로)·A0·A1 × 새 평가 seed 6000–8000 × 정책 1·2·4(54개, `eval/`), 낙하 순간 보정량 필드 `resid_rel_*`·`pred_nom_x/y` 포함. 회귀 `regr/`(고치기 전·후 코드), dry-run `dry/`, `SY_*` 대조 `pair_check.jsonl`. JSON 압축·`scn_obs0` 제외. 집계 `e0_agg.py` → `agg_e0.md`·`e0_stats.json`(시나리오 군집 재표집 10,000회, 두 단계 재적합; 분산 부등식·덤프 보조 회귀는 `ea/`의 덤프를 읽음), 점검 `e0_check.py`, 실행 `e0_run.sh`. 사후 분석(지도교수 지시, 사전 등록 아님) `e0_posthoc.py` → `agg_e0_posthoc.md`·`e0_posthoc.json`(바람 보정 없는 CCIP 규칙 팔의 $k$, 낙하 순간 속도 방향 축 민감도; `pair/eval/SY_T2v*`를 읽음) |
| `a3/` | 예측기 오차 정답 × 배율 A3(exp_081): 검증 seed 1000 × 200의 배율 격자 `val/`(L0, R, A0·A1 × {0.25, 0.5, 0.75, 1}) → 선택 `a3_select.py` → `g_selected.json`·`val_table.md`; exp_079 덤프의 성분별 상쇄 비율 `a3_kdump.py` → `k_dump.json`(A3C 배율 $1-\hat k$, `play.py --sl_gain_app`). 본 평가 `eval/`(`--scenario_sync`, 새 평가 seed 6000–8000 × 정책 1·2·4: L0, A0, A1, R, A2, A3, A3C, A0S, A0G; L0·A0·A1·R은 `e0/eval`과 에피소드 단위 동일), E-A 표본 보조 `evaln/`(A3, A3C; `ea/eval`과 함께 집계), dry-run `dry/`. JSON 압축·`scn_obs0` 제외. 집계 `a3_agg.py` → `agg_a3.md`·`a3_stats.json`(쌍·2단계, rng 20261128, 기울기 $s^X$), 실행 `a3_run.sh`, 진행 `status`. **사후 추가(지도교수 49번 A3 절 지시 1–3)**: 구간별 차이·보정량 회귀 `a3_posthoc_src.py` → `posthoc_src.md/json`, 정답별 보류 $R^2$ `a3_labelr2.py` → `posthoc_label_r2.md/json`(덤프 사본은 `out/a3/posthoc_r2`), 표 X′ 통일 집계 `xprime_agg.py` → `xprime_table.md`·`xprime_stats.json`, 배율 상한 `evaln/A1g*`(`a3_run.sh upper`) → `a3_upper.py` → `upper_table.md`·`upper_stats.json` |
| `ee/` | 오차원 분해 E-E(exp_082): $s=1$에서 요인 하나만 켜는 배율 키(`--model_err_set wind_err_scale=0 …`, 난수 소비 유지). 조건 F 전체·W 바람만·B 화물만·D 지연만·N 외란 없음·NW 바람 끔. 팔은 L0·R(abl9)·A1(exp_079), F에 A0, NW·W에 그 조건 덤프로 재적합한 A0·A1(`fit/*/*.log.tail`), W에 A3C(`ee_kdump.py` → `k_dump_W.json`). 본 평가 `eval/`(216, `--scenario_sync`, seed 6000–8000 × 정책 1·2·4; F의 L0·R·A1·A0는 `e0/eval`·`a3/eval`과 에피소드 단위 동일, `ee_regr.py` → `regr.json`), dry-run `dry/`(`ee_check.py` → `dry_check.txt`), 덤프 분산 `ee_dumpvar.py` → `dump_var.json`. 집계 `ee_agg.py` → `agg_ee.md`·`ee_stats.json`(B = 10,000, rng 20261212). 실행 `ee_run.sh`, 진행 `status`. JSON 압축·`scn_obs0` 제외 |
| `ec/` | 같은 입력 미세조정 E-C(exp_083): 기반 정책(1000회)의 첫 층에 0 열 12개를 붙여(`residual_actor.pad_obs_columns`, `train.py --resume_pad_obs`) 관측 26 + 누적 평균 12로 미세조정. dry-run `dry/`(`ec_dry.sh`), 보상 선택 `rsel/val/`(`ec_rsel.sh`, `ec_select.py reward` → `reward_selected.json`·`reward_table.md`), 본 학습 3 × 500회와 seed 1000 검증 `main/val/`(`ec_main.sh`, `ec_select.py ckpt` → `ckpt_selected.json`·`ckpt_table.md`, 학습 곡선 `main/train_s*.curve.tsv`, 진행 `main_status`). 평가 `ec_eval.sh`: 회귀 `regr/`(`ec_regr.py` → `regr_check.txt`), FT·A0FT·A1FT 비동기 `evaln/`·동기 `eval/`(새 평가 seed 6000–8000 × 정책 1·2·4), FT 덤프 메타 `dump/`(덤프 자체는 `~/yoonho_ws/isaac_verify_restore/out/ec/dump/`), 누적 평균 열 확인 `accum_check.txt`(`ec_accum_check.py`), 적합 로그 `fit/*/*.log.tail`, 진행 `status`. 집계 `ec_agg.py` → `agg_ec.md`·`ec_stats.json`(비동기 rng 20261128·동기 rng 20261210, B = 10,000; $k$·평균 상쇄 B = 2,000). 체크포인트는 넣지 않았다(`out/ec/main/logs/drone_airdrop_ppo/*_ec_main_s{1,2,4}/model_{1400,1500,1400}.pt`). JSON 압축·`scn_obs0` 제외 |
| `ed/` | 강화학습 착지점 잔차 E-D1(exp_084): 스크립트 `ed_*.sh`, 선택 `std_table.md`·`ckpt_table.md`, 집계 `ed_agg.py` → `agg_ed.md`·`ed_stats.json`·`curve_ed.json`, 회귀 `regr_check.txt`. 평가 JSON은 `out/ed/`(로컬) |
| `g1/` | 외생 상수 보정 주입 G-1(exp_085): `g1_run.sh`·`g1_run2.sh`, 틀 확인 `g1_mbv.py` → `mbv.json`, 집계 `g1_agg.py` → `agg_g1.md`·`g1_stats.json`, 평가 JSON `eval/`(63개); G-1b `g1b_run.sh` → `g1b_agg.py` → `agg_g1b.md`·`g1b_stats.json`, 평가 `eval_b/`(54개) |
| `abl_sc/` | 절제 조건의 착지점 분포(exp_088, 맞춤 표본): 실행 `run.sh`, 집계·그림 초안 `abl_sc_agg.py` → `agg_abl_sc.md`·`abl_sc_stats.json`·`abl_sc_draft.png`, 평가 JSON `eval/`(`scn_obs0` 제외). `RL_*`은 exp_084의 맞춤 표본 평가를 옮긴 것 |
| `localrepro/` | 서버(NVIDIA L4)에서 나온 원고의 평가 수치를 이 컴퓨터(RTX 5070 Ti, Isaac Lab 2.3.2)에서 같은 체크포인트·가중치·인자·평가 seed로 다시 실행한 것(exp_075, 커밋 4507d2f, 평가 JSON 877개(`sel` 776, `conf` 96, `regr` 3, `dry` 2) + 확인용 seed 복사 18개). `sel/`은 서버 폴더와 같은 구조·이름(`grus8/pool`, `hand9/eval`, `gru10/eval`, `wind9/eval`, `base9/eval`, `a9x/eval`, `abl9/pool`(출력 평활 α), `abl10/eval`, `xfer/eval`, `var10/*/eval`, `train_curves/val`), `conf/`는 교차 주입·변형·공동·제외·미세조정의 확인용 seed 6000–8000 평가(`grus8/pool`·`hand9/eval`은 `m4_fresh/eval`의 복사), `regr/`·`dry/`는 회귀·예비 실행, `progress.md`는 평가마다 한 줄(seed 3의 "FAILED" 8줄은 착지 0개라 진행 기록 요약이 빈 목록에서 실패한 것으로, JSON은 정상이고 서버와 같이 200/200 추락). 집계 `agg/`: 스크립트 `stat10_boot_local.py`(PAPER_DATA, STAT_OUT), `ablation_ci_local.py`(ABL_ROOT), `xfer_ci_local.py`(XFER_EVAL, XFER_OUT, EVAL_SEEDS), `conf_cross_var.py`, `b1_heldout_r2.py`, `localrepro_compare.py` → `stat10/`, `abl_ci/`, `xfer_ci.json`, `conf_xfer_ci.json`, `conf_cross_var.json`, `b1_heldout_r2.json`, 서버 대 로컬 비교와 선택 재확인 판정 `compare.md`·`compare.json`. 실행 스크립트 `localrepro_run.sh`(초안)·`driver.sh`·`gpu_exec.sh`. 옛 과제 이름 문자열은 airdrop으로 바꿔 복사. **주의(36번 m5):** `agg/conf_xfer_ci.json`의 meta `eval` 표기("seeds 3000-5000")는 잘못이며 자료는 확인용 seed 6000–8000이다(기본 환경 문자열 `XFER_SEEDS_NOTE`에서 생김; 재현 확인을 위해 파일은 바이트 그대로 둔다) |

r1.1(2026-12-07): `abl_ci/ablation_ci.py`는 기본으로 이 폴더(abl10, grus8, hand9, gru10, var10)를 읽는다. 이 폴더만으로 다시 계산한 `ablation_ci.json`이 기존 파일과 같음을 확인했다(서버 컨테이너 파일과의 대조 점검 한 줄만 빠짐; `ABL_ROOT=~/yoonho_ws/isaac_verify_restore/tmp`로 돌리면 그 점검도 한다). `m4_fresh/m4_agg.py`도 저장소 상대 경로로 바꿨다. `abl_ci/abl10_paired_ci.py`(21번 Q20의 이전 계산, 원고 수치의 출처 아님)는 아직 서버 백업 복원본 경로를 가리킨다.

평가 JSON 하나는 평가 시드 하나(200 에피소드)이고, 파일 이름은 `{팔}_{L0 시드}_{조건}_s{평가 시드}.json`이다.

## 다른 컴퓨터에서 그림 고치기

필요한 것은 Python과 `numpy`, `matplotlib`뿐이다(Isaac 불필요). 저장소 최상위에서:

```bash
pip install numpy matplotlib
PAPER_DATA=paper/data python isaac_lab/_fig_final_v7.py --out paper/figures
```

그림의 색·글꼴·축·범례는 `isaac_lab/_fig_final_v7.py`에서 고친다. 통계를 다시 계산하려면(약 1분) 먼저
`PAPER_DATA=paper/data python isaac_lab/_stat10_boot.py`를 실행한다. 난수 시드가 고정이라 `stats.json`이 그대로 재현된다.

2026-12-02 확인: 이 폴더만으로 `stats.json`이 동일하게, 그림 5장이 `paper/figures/`와 바이트 단위로 동일하게 재생성된다(컨테이너의 matplotlib 기준. 버전이 다르면 픽셀은 조금 달라질 수 있다).

### r2(2026-12-07) 추가 폴더 — 모두 CPU, `~/yoonho_ws/env_isaaclab/bin/python <스크립트>`

| 폴더 | 내용 | 원고 위치 |
|---|---|---|
| `train_curves/` | `extract_train_curves.py`: 기반 정책 학습 로그(복원본 `l0_s2r7`, `l0_s2r7b`)의 반복별 보상·경과 시간과 모델 선택용 seed 1000 평가 JSON(`val/`, 28개) → `train_curves.json` | 그림 4, 재현성 절 |
| `fail/` | `fail_paired.py`: `m4_fresh/eval`의 종료 원인 집계와 쌍 차이 → `fail_paired.json`, `paired_rows.npz` | 표 IX, 그림 7 |
| `fail/` (r2 2부) | `fail_baselines.py`: `r1_ext/r1exp/eval`의 규칙 기준선 5팔(새 seed 6000–8000, 로컬) 종료 원인과 공통 미배달 시나리오 → `fail_baselines.json` | 표 IX 기준선 행, V-B |
| `r1_ext/r1exp/` (r2 2부) | `baseline_extra.py`: 근접 저속 낙하 두 문턱의 낙하 순간 속도·운반 거리, 등속 2.5 m/s 최소 거리(새 seed) → `baseline_extra.json`. 표 VI·표 II 기준선·그림 4의 값은 `r1_ext/agg_r1_ext.py` → `r1_ext_stats.json`, `agg_r1_ext.md` | V-A, V-B, 표 II, 표 VI, 그림 4(`figures/make_figs_r1.py`) |
| `xfer/` | `eval/`(gru10 평가 30개: 공동·대상 제외·미세조정 100회) + `xfer_ci.py`(`_stat10_boot`와 같은 쌍 군집 부트스트랩) → `xfer_ci.json` | 표 VII 아래 묶음 |

복사한 JSON의 `meta`에 남아 있던 이전 과제 이름은 바꿔 두었다. 그림은 `paper/figures/make_figs_r2.py`가 이 폴더에서 만든다.

## 집계 파일 메타 표기 오류 (r6.1, 2026-12-10; 51번 R14로 원고 부록 D 각주에서 옮김)

- `localrepro/agg/conf_xfer_ci.json`의 `meta.eval` 문자열 "seeds 3000-5000"은 `xfer_ci_local.py`의 `XFER_SEEDS_NOTE` 표기 오류이다.
- 이 집계가 실제로 읽은 평가 파일 `localrepro/conf/xfer/eval/CAL_*_ft100_s{6000,7000,8000}.json`의 `meta.seed`는 6000–8000(최종 평가)이다.
- 부록 D "다른 정책 잔차의 이어서 학습"(15.0–34.1%, 16.3–30.8%)은 최종 평가의 값이다.
- `ed/r_l0_983.py` → `ed/r_l0_983.txt`: 표 main "Δ 기반 정책" 행의 98.3% 구간 [−43.7, −34.8](기본 표본, rng 20261128, 10,000회). torch 없이 돌도록 torch를 빈 모듈로 대신한다.
- `e0/e0_a1shift.py` → `e0/a1shift.json`, `a1shift.md` (r6.2): E-0 맞춤 표본 전체 조건에서 기반 정책의 예측기 오차 평균(진행 방향 −0.16/−0.21/−0.24 m)과 평균 상쇄 비율(0.81/0.93/1.00), 예측기의 오차로 학습한 잔차의 착지점 평균 이동(−0.82/−0.85/−0.82배). 기존 평가 파일 `e0/eval/`의 집계이며 새 실험이 아니다.

- `fig4/`: 그림 4의 착지점 좌표. 기본 표본의 기반 정책과 제안을 다시 평가(18회, `run.sh`, `log_miss.py`). 중앙값·90 백분위가 표 main과 같음.
