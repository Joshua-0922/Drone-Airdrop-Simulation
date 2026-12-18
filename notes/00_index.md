---
date: 2026-04-14
updated: 2026-09-25
tags: [index, dashboard]
status: active
type: index
---

# 드론 정밀 투하 연구 — Obsidian 대시보드

> **프로젝트:** 바람 속 정밀 투하 — 비행은 강화학습(L0), 조준 보정은 착탄점 공간의 잔차 지도학습(GRU-S + EMA)
> **스택:** Isaac Sim 5.1 · Isaac Lab 2.3 · rsl_rl PPO · GCP L4 · 컨테이너 `isaac-verify` · Obsidian + graphify
> **구식 노트**는 각 폴더의 `legacy/`에 있다(§legacy). 이 페이지는 현행 문서만 가리킨다.

---

## 현재 상태 (2026-09-25)

**본 방법 확정: L0 + GRU-S + EMA α=0.3.** 단일 방법 원칙 — 동률이거나 열세인 변형(잔차 RL, OU 학습, 실현 라벨, 분산 헤드, 시간 일관성 손실, 게이트 손실)은 논문·코드에서 제외하고 실험 노트에만 남겼다.

| 조건 (n=600) | L0 | **본 방법** | 오라클 |
|---|---|---|---|
| 정상 바람 DR 1.5 — CEP50 / CEP90 / succ@0.5 | 0.305 / 0.596 / 78.8% | **0.204 / 0.403 / 90.8%** | 0.188 |
| 현실 돌풍 A(20%, τ10) / B(30%, τ3) — CEP50 | 0.301 / 0.305 | **0.201 / 0.219** | 0.193 / 0.198 |
| DR 0 → 2.5 — 본 방법 vs L0 | | +8.8% → −39.4% | |

- 표·그림 완료: [[research/final_tables_v6]] · `notes/figures/fig{1,2,3}.png`
- EMA α=0.3: 오프라인 기준(예측 스텝 변화 ≈ 정답 변화)으로 정하고, 닫힌 루프 [0.1, 0.4]는 정상·현실 돌풍 3조건 모두 둔감(무필터만 +17%/+92%): [[experiments/exp_041_ema_alpha_sweep]] §5
- **다음 (10-03 확정):** 트랙 A sim2real — [[research/sim2real_strategy]]. −1단계(법규 서면 질의, 풍속 구간별 이득 계산, 후보지 풍황) → 구매 → SysID → 재학습 → SITL → 실기. YOLO는 트랙 B(다른 담당)로 병렬
- **하드웨어 (10-25):** F450 조립·점검 중(이륙 실측 1,658 g + 미측정 약 60 g, 추정 T/W 2.1–2.3). Pixhawk·GPS(GPS2 포트, 3D fix)·텔레메트리(TELEM1, 양방향) 정상. 모터 스텝 응답 측정 → [[experiments/exp_044_f450_motor_step_response]]

- **(12-07) 외부 비교 방법 후보군:** [[research/external_baseline_candidates]] — 후보 13개(바람 인지 CCIP, PX4 bottle_drop, NMPC 투하 팔, RMA식, E2E 등), T2는 AeroThrow 판정 규칙만 반영. 비교 대상 결정 대기. 로컬 실행 환경 복원·재현 확인: [[sessions/session_2026-12-07]] · [[sessions/session_2026-12-08]]
- **(12-08) M1 외부 비교 판정(새 seed):** [[experiments/exp_069_m1fresh_external_baselines_fresh_seeds]] — 같은 정책 위 추정 바람 보정 대비 잔차 −22.6% [−26.5, −18.6](정책별 이득, 2단계·정책별 모두 유의) → **P-갑**. 규칙 팔은 5.3 m에서 U-1, 고도 6.1 m에서 U-2, 돌풍만 조건에서 G-1(느린 규칙 팔이 작음).
- **(12-08) E20 횡 조향 규칙 팔·E4p:** [[experiments/exp_071_e20_lateral_steer_rule_arm]] — 예측 착지 오차의 횡 성분으로 조향하면 바람 인지 등속 통과가 잔차보다 유의하게 작아짐(1.0 m/s −53.8%, +2.65 s; 2.5 m/s −10.7%, +0.13 s, 고도 5.3 m) → 축 U **U-3**(U-4 없음, 2.5 m/s가 경계). 고도 6.1 m 쌍(E4p)에서는 비쌍의 U-2 경계가 U-1로. 원고 2.6절·초록 A-1 문장 교체 필요(15번 8.3절)
- **(12-08) E20o 관측 조건 재조정 횡 조향 규칙 팔:** [[experiments/exp_073_e20o_lateral_steer_observed_retuned]] — 바람 추정기까지 정책 관측으로 바꾸고 $k$·$\tau$를 seed 1000에서 재선택하면 2.5 m/s 팔이 잔차보다 +57.9%(5.3 m)·+90.6%(6.1 m) 크다 → 사전 갈래 **O-1**. 원고는 "같은 관측 조건, 재조정한 규칙 기준선 대비"로 한정해 서술(16번 11.5절)
- **(12-08) SITL 로컬 재구축 완료:** [[experiments/exp_074_sitl_local_rebuild_px4_1162]] — PX4 v1.16.2 + Jazzy에서 표 tab:sitl 원 프로토콜 772회(전부 착지). 사전 판정 **S-불일치(J1, J4)**: 정합 플랜트의 재학습하지 않은 잔차 −17.8% [−37.8, +26.2](유의하지 않음), 20회 미세조정이 잔차보다 나쁘지 않음; J2·J3·J5–J7 성립. 발견: 바람 1회 발행 손실 → [[research/sitl_wind_publish_and_lockstep]] (Rule 58), 비행 스택에 의한 낙하 순간 상태 이동 → [[research/sitl_flight_stack_release_shift]]
- **(12-08) 서버 평가 수치의 로컬 재실행:** [[experiments/exp_075_localrepro_server_results_on_local]] — 같은 체크포인트·가중치·평가 seed로 \Esel 전부를 RTX 5070 Ti에서 다시 계산(평가 877회). 선택 재확인 S1–S4 모두 성립, 사전 규칙상 뒤집힌 판정 2개(돌풍만 τ 1 s가 \Esel에서 유의, 표 cross 제외 행 seed 2가 비유의), 확인용 seed에서는 제외 행 세 정책 모두 유의. 원고 수치 변경 표는 노트 6절(원고 미수정). 계획: [[research/paper_revision/34_local_reproduction_plan]]
- **(12-08) E20o-x 리뷰어 r4 M1·M2:** [[experiments/exp_076_m1m2_rule_grid_extension_decomposition]] — 1.0 m/s 시정수 격자를 4·8 s로 넓혀 다시 고르면 $\tau=4$ s(격자 안쪽), 관측판 − 잔차 +30.1% / +56.6%로 여전히 큼(M1-가). 2.5 m/s에서 접근·낙하만 관측으로 바꾸어도 +34.0%(바람 추정 RMSE 불변) → D1: 격차는 바람 추정 오차만의 몫이 아니다. [[research/rule_arm_observed_state_gap]] 5절
- **(12-09) E21 모든 규칙 기반 비교 방법의 관측 조건 재평가:** [[experiments/exp_078_E21_observed_rules]] — 표 rules의 10개 방법을 정책과 같은 관측(NMPC 관측 입력 신설)에서 seed 1000 사전 규칙으로 재조정하면 20단위 모두 잔차보다 유의하게 큼(E21-A, +17.3 ~ +313%); 참 상태에서 구별 안 되던 바람 보정 CCIP 1.0·1.5, PX4 1.0도 +54 ~ +101%. `paper/data/e21/`
- **(12-10) E-A 예측기 오차 정답(구성 C 첫 실험):** [[experiments/exp_079_EA_predictor_error_label]] — 정답만 "실제 착지점 − 낙하 순간 공칭 예측 착지점"으로 바꾼 잔차가 제안 정답 재적합보다 +59.4% [+51.2, +68.7] 나쁨(사전 등록 갈래 "A1이 나쁘다" → 구성 C가 선다). 다음: E-0 재분석, E-E 오차원 분해(같은 덤프·코드).

최근 일지: [[daily/daily_2026-11-28]] · [[daily/daily_2026-10-03]] · [[daily/daily_2026-09-25]] · [[daily/daily_2026-09-24]] · 세션: [[sessions/session_2026-09-24]]

---

## 빠른 참조

| 무엇 | 어디 |
|---|---|
| 논문 개요 | [[research/paper_outline_v6]] |
| **논문 초안(LaTeX, 12-01)** | `paper/main.tex` (IROS 양식, 한국어, [[sessions/session_2026-12-01]]) |
| **논문 4절 구조 개편(12-02)** | `paper/sections/04_experiments.tex` 소절 8 → 6개, 설정/결과 분리, 하드웨어 실험 골격 ([[sessions/session_2026-12-02]]) |
| 방법 설명 (5단계) | [[research/l1_sl_pipeline]] |
| 코드 위치 (함수·줄) | [[research/code_map]] |
| 파일별 역할·데이터 흐름 | [[research/isaac_lab_architecture]] |
| 실행 명령 | [[sessions/commands]] |
| **전체 노트 목차** | [[00_toc]] |
| 규칙 (Rule 1~46) | [[research/rl_rules]] |
| 실험 이력 허브 | [[experiments/training_history]] |
| 보상·MDP | [[research/reward_design]] |

---

## 폴더 구조

```
notes/
├── 00_index.md            이 문서 (대시보드)
├── 00_toc.md              전체 노트 목차 (python3 notes/_make_toc.py 로 재생성)
├── research/              연구 노트(현행)   ├── legacy/  Gazebo·이식·커리큘럼·팀원 트랙·구 계획서
├── experiments/           exp_025~ (논문 단계) ├── legacy/  exp_001~024
├── errors/                에러 해결 기록
├── daily/, sessions/      일지·세션 기록 (시간순, 이동하지 않음)
├── figures/               논문 그림
└── Environment/           VM·접속 가이드
```

---

## 노트 인덱스

### 연구 (research/)
- [[research/paper_revision/00_process]] — 📝 **(12-07) 논문 전면 개정(대학원생·지도교수·리뷰어 반복)** — 진행 절차와 문서 지도; 지도교수 진단 [[research/paper_revision/10_advisor_memo_r1]], 개정 계획 [[research/paper_revision/22_student_revision_plan_r1]], 연구 계획 [[research/paper_revision/20_research_plan]], 수치 감사 [[research/paper_revision/25_number_audit_r1]], 관련 연구 [[research/paper_revision/26_related_work_expansion]]
- [[research/paper_revision/57_paper_download_list]] — 📚 **(12-16) 읽은 논문 목록(내려받기용)**: 문체 지침용 30편, 사실 확인용 13편, 초록·서지만 본 11편의 arXiv/DOI 링크와 읽은 수준. 초록 재작성 전 원문 대조용
- [[research/paper_revision/60_full_outline]] — 📝 **(12-16) 전체 개요(12-17 정리: 그림·표 확정, `paper/assets/`에 모음, II–V 문단 승인, 새 원고 r7 전체 작성, 11쪽, 부록 없음)**: 제목·서론·그림 1 합의, 절별 내용과 근거 수치, 뺄 것, 쓰지 않는 주장, 사용자 결정 네 가지. 원고 작성 세션은 이 문서를 따른다
- [[research/paper_revision/61_annotation_response]] — 📝 **(12-18) 새 원고 r7의 주석 39건 처리**: 조사 [[research/paper_revision/61a_reporting_practice_method]] · [[research/paper_revision/61b_reporting_practice_experiments]] · [[research/paper_revision/61c_references_wind_reward]] · [[research/paper_revision/61e_sitl_cause]] · [[research/paper_revision/61f_label_scatter]]
- [[research/paper_revision/62_reference_verification]] — 📚 **(12-18) 참고문헌 대조**: 41편 모두 실재, 서지 2건과 인용 내용 4건 수정, 수치 1건 삭제
- [[research/paper_revision/63_review_r7]] — 🧾 **(12-18) 제출본 r7 심사**: Weak reject(IROS C 3.0), 치명 0·수치 불일치 0, 미방어 중대 M4(낙하 판정에 센서 잡음 없음, 두 번째 시뮬레이터의 참 상태)·M10·M11·M5·M2, 춘계 투고본의 통과 조건
- [[research/paper_revision/64_advisor_spring_proposal]] — 🧭 **(12-18) 지도교수의 춘계 투고 제안**: 실기 단계 0–6과 관문, 필수선·목표선(팔마다 20회)·도전선(30회 이상), 시뮬레이션 S0–S6, 12/19–2/28 주 단위 일정, 학회 후보, 저자 결정 네 가지
- [[experiments/exp_090_E90_same_condition_comparison]] — ✅ **(12-18)** 모델 기반 방법을 같은 잡음 조건에서 재평가: 제안 0.224 m가 모두보다 작음. 잡음이 없으면 정지 후 낙하가 더 정확함
- [[experiments/exp_091_abl_xy_table_flights_with_coordinates]] — ✅ **(12-18)** 표 V의 비행을 착지 좌표와 함께 재평가(기존 기록과 일치): 바람 방향 치우침 기반 정책 +0.32 m, 제안 +0.03 m. 그림 초안 `paper/data/abl_xy/`
- [[research/shared_controller_hides_baseline_failures]] — **(12-18)** 비교 방법의 공통 실패는 공통 제어기의 결함(Rule 68)
- [[experiments/exp_088_ablation_landing_scatter]] — ✅ **(12-17) 절제 실험의 착지점 분포**: 절제 조건별 착지점을 평균풍 방향으로 정렬(맞춤 표본, 탐색적). 바람 방향 치우침: 기반 정책 +0.35, 낙하 판정 경로만 +0.33, 누적 평균 없음 +0.18, 정답을 예측기의 오차로 −0.14, 전체 +0.03 m
- [[experiments/exp_089_ablation_fixed_condition]] — ✅ **(12-17)** 5 m/s 옆바람을 고정하고 반복 낙하(세 정책 600회씩): 중앙값 제안 0.288, 잔차 없음 0.581, 누적 평균 없음 0.349, 정답을 예측기의 오차로 0.500 m. 절제 그림 후보
- [[experiments/exp_086_G3_payload_noise_distance]] — ✅ (12-17) 화물 질량·관측 잡음·목표 거리(180회): 새 조건 10개 중 9개에서 잔차가 중앙값을 줄임(−7.1 ~ −46.9%), **0.2 kg에서는 +6.1% 증가** · [[experiments/exp_087_G4_domain_randomization_off]] — 보류: 기체·센서 랜덤화를 끈 정책 3개
- [[research/paper_revision/59_outline_task_centred]] — 📝 **(12-16) 개요 다시 정하기(합의 진행 중)**: 본보기 논문(Learning to Throw)과의 문단 대응, 있는 결과와 부족한 결과, 결과가 허락하지 않는 주장, 제안 절 구성
- [[research/paper_revision/58_paper_writing_guide]] — 📝 **(12-16) 논문 쓰는 법**: KCI 29편·영문 20편 정독에서 찾은 구성, 초록·서론·방법·결과·결론의 문단과 문장 문형, 용어 정의법, 문장 통계와 원고 r6.6의 차이, 기존 작성 원칙과의 충돌(사용자 결정 대기)
- [[research/paper_revision/46_reframe_plan]] — 📝 **(12-09) 논문 뼈대 개편 저자 보고서(r6, 결정 대기)**: 현재 원고는 바람 중심. 구성 세 가지 비교(A′ 다듬은 바람 중심 / B 기법 중심 / C 정답 중심), 추천 C(새로움은 정답 = 정책이 남긴 착지 오차). 지도교수 진단 [[research/paper_revision/46a_advisor_framing_judgment]], 비판 [[research/paper_revision/46b_advisor_critique]], 절별 개요 [[research/paper_revision/46c_reframe_outline_detail]], 실험 설계 [[research/paper_revision/46d_reframe_experiments]], 잔차 학습 문헌 [[research/paper_revision/47_residual_learning_literature]], 독립 제2의견 [[research/paper_revision/48_framing_novelty_comparison]]. **(12-10) 구성 C 결정**, 실험별 지도교수 검토 [[research/paper_revision/49_advisor_experiment_reviews]]. **(12-10) 원고 r6.0 재작성 완료** — 46c와 다르게 쓴 곳과 남은 결정 [[research/paper_revision/50_r6_rewrite_log]]. **(12-10) r6.0 검토 세 건** — 외부 심사 [[research/paper_revision/51_review_r6]], 처음 읽는 독자 점검 [[research/paper_revision/52_reader_check_r6]], 관련 연구 보강 문헌 [[research/paper_revision/53_r6_related_work_additions]] → **원고 r6.1**(용어 정리, 13쪽; 기록은 50번 6절). **(12-10) r6.1 검토** — 처음 읽는 독자 점검 [[research/paper_revision/54_reader_check_r6_1]], 지도교수 r6.2 문장 확정(49번) → **원고 r6.2**(상쇄 이유·$\mathbf a$ 이름·그림 1(b) 분해, 14쪽; 기록은 50번 7절). r6.2 검토: 외부 확인(51번 "r6.2 확인", 통과 유지), 세 번째 독자 점검 [[research/paper_revision/55_reader_check_r6_2]](상 0·중 8·하 20), 지도교수 r6.3 문장 확정(49번) → **원고 r6.3**(어긋남의 후보 둘과 확인 범위, "상쇄 비율"은 회귀 기울기에만, 예측기 오차로 학습한 잔차의 평균 이동 수치, 초록 620자; 14쪽; 기록은 50번 8절)
- [[research/fresh_eval_seed_selection_bias]] — **(12-07) 방법 선택 seed와 보고 seed 분리**: 새 seed에서 RMR − L0 이득은 그대로(−38.6%), 후보 간 차이 RMR − GRU는 5 pp 축소; 같은 기계 비트 재현, 기계 간 에피소드 불일치 (Rule 51, [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]])
- [[research/paired_scenarios_rule_vs_learned]] — **(12-08) 규칙 팔과 학습 팔의 쌍 시나리오**: 공유 0의 원인은 `play.py`의 rsl_rl 래퍼 생성자 리셋(난수 소비). `--scenario_sync`(재시드 + 스텝 난수 슬롯 고정)로 시나리오·돌풍 시계열 일치, 기본 동작 비트 불변. 쌍으로도 CEP50 구간은 거의 안 좁아짐 (Rule 54, [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]])
- [[research/lateral_steer_rule_arm]] — **(12-08) 횡 조향을 갖춘 규칙 기준선**: 바람 인지 팔의 남은 오차(거의 횡)를 비례 횡 조향으로 줄이면 CEP50 −46 ~ −67%($k=0$ 대비), 잔차보다 작지만 느림(U-3). 규칙 기준선은 남은 오차를 진행·횡으로 나눠 보고 비교 (Rule 56, [[experiments/exp_071_e20_lateral_steer_rule_arm]])
- [[research/rule_arm_observed_state_gap]] — **(12-08) 규칙 기준선의 정확도 우위는 참 상태에서 왔다**: 추정기까지 정책 관측으로 바꾸고 재조정하면 횡 조향 바람 인지 팔이 잔차보다 25–91% 큼(바람 추정 RMSE 약 5배). 관측 조건 비교는 모든 상태 경로를 확인 (Rule 57, [[experiments/exp_073_e20o_lateral_steer_observed_retuned]])
- [[research/all_rule_baselines_observed]] — **(12-09) 모든 규칙 기반 비교 방법이 관측 조건에서 재조정해도 잔차보다 크다**: 바람 추정 방법 +16 ~ +74% 악화(추정 RMSE 약 5배), 정지 후 낙하는 둔감, NMPC 2.5는 재조정 설정 차이로 참 상태보다 작아짐(exp_078)
- [[research/label_policy_miss_vs_predictor_error]] — **(12-10) 잔차 정답은 정책의 실제 착지 오차여야 한다**: 예측기 오차 정답은 보류 $R^2$가 더 높지만(0.78–0.81 대 0.44–0.57) 닫힌 루프 이득이 거의 없음(A1 − A0 +59.4%), 닫힌 루프 상쇄와의 이중 보정 가설(E-0에서 검증), Rule 61 (exp_079) · (12-10 추가) 배율을 맞춰도 제안 정답보다 +28–30% 큼(exp_081) · (12-10 추가) 바람 끔 재적합에서도 제안 정답이 −33.5%(4절, exp_082) · (12-10 추가) 미세조정 정책 위에서도 −44.9%(5절, exp_083)
- [[research/self_compensation_exogenous_and_obs_refly]] — **(12-10) 닫힌 루프의 상쇄 비율은 외생 변수 회귀로 잰다**: $k_\parallel$ 0.42, $k_\perp$ 0.25(사실상 바람, 의도가 아닌 닫힌 루프의 상쇄; 규칙 비행에서도 일부 나타남), 관측 경로 보정의 약 3/4이 비행 경로에 반영, E-A 과보정 탐색적 지지, Rule 62 (exp_080)
- [[research/sitl_wind_publish_and_lockstep]] — **(12-08) SITL 일정풍 1회 발행은 가끔 사라진다**(부하 시 맞바람 2/3, 서버 원 실행 1건); 구독 확인 + 반복 발행 + 비행별 기록. PX4만 Gazebo 시계에 lockstep (Rule 58, [[experiments/exp_074_sitl_local_rebuild_px4_1162]])
- [[research/sitl_flight_stack_release_shift]] — **(12-08) SITL의 정합 플랜트는 비행 스택 판까지 포함한다**: PX4 v1.16.2·Jazzy에서 같은 시나리오의 낙하 순간 상태가 일정하게 옮겨져(착지점 +0.24 / +0.13 m) 재학습하지 않은 잔차의 이득이 −38.6 → −17.8%(n.s.). 분리 뒤 낙하 물리는 같음 ([[experiments/exp_074_sitl_local_rebuild_px4_1162]])
- [[research/cross_gpu_reproduction_verdict]] — **(12-08) 다른 GPU에서 다시 계산한 \Esel**: 방법 선택 네 개는 같고, 구간 끝이 0 근처였던 유의 판정 두 개가 뒤집힘; 규칙 기준선도 $s \ge 1.5$에서 에피소드 3.8%가 GPU 간 다름
- [[research/external_baselines_fresh_seed_verdict]] — **(12-08) 외부 비교 방법의 확인용 seed 판정**: 같은 정책 위 추정 바람 보정 대비 P-갑(−22.6%), 규칙 팔은 고도를 맞추면 U-2(바람 인지 1.0 +14.4%), 빠른 돌풍에서는 느린 규칙 팔이 잔차보다 작음(원천은 바람 추정이 아님), 추정 바람 보정은 τ ≤ 3 s에서 기반 정책보다 나쁨 (Rule 55)
- [[research/fresh_seed_condition_sweep_and_fit_seed]] — **(12-07) 조건별 결과의 확인용 seed 재평가**: 조건별 감소율은 재현, 외란 세기 추세는 $s \ge 1$에서 42–45%로 평탄(구 seed의 정점 후 감소 재현 안 됨), 돌풍만 τ 1·0.3 s는 약간 해로움(+8.0·+7.4%), 잔차 적합 seed SD 0.8 pp, 규칙 기준선 고도 맞춤 시 +14–20% (Rule 53, [[experiments/exp_068_r2exp_fig6_fitseed_altitude]])
- [[research/time_accuracy_tradeoff_and_bias_check]] — **(12-07) 규칙 기준선은 정확도를 시간으로 산다, 잔차는 상수 편향 보정이 아니다**: 바람 인지 규칙 1.0 m/s ≈ 잔차 중앙값(비쌍, +2.4 s), 정지 낙하는 진짜 정지 시 개선·시간 증가, 상수 편향 행 = L0 (Rule 52, [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]]); 결과 종합·추가 실험 목록 [[research/paper_revision/27_r1_results_and_next_experiments]]
- [[research/external_baseline_candidates]] — 🔎 **(12-07) 외부 비교 방법 후보군** — 규칙·모델 기반 6, 비RL 학습 3, RL 4; T2와 AeroThrow 대조표, NMPC 재구현 설계, 현재 L0 보상과 E2E 보상 각색안
- [[research/paper_outline_v6]] — 📄 **논문 개요 v6** — 바람 속 투하: 비행 RL + 착탄점 잔차 지도학습, 단일 방법(GRU-S + EMA), 절별 표·ablation·한계
- [[research/final_tables_v6]] — 📊 **최종 표 5개 + 그림 3장** — Table 1 · DR 스윕 · 바람 조건 · 미지 사거리 · ablation
- [[research/research_architecture]] — ⭐ **연구 아키텍처 v6 요약 블록(09-25)** + v4/v5 설계 기록 — 주장·비교 팔·버린 것·다음 단계
- [[research/l1_sl_pipeline]] — 📘 **본 방법 파이프라인(GRU-S)** — 수집·입력·학습·내보내기·주입 5단계, 성능, 채택하지 않은 시도, 제어기 의존성
- [[research/code_map]] — 🗺 **코드 지도** — τ의 뜻, 바람 모델 함수·줄, L0 학습·GRU 학습·평가 코드 위치, 결과 JSON 경로
- [[research/isaac_lab_architecture]] — 🧩 **`isaac_lab/` 파일별 역할과 데이터 흐름(09-25)**
- [[research/reward_design]] — 현재 보상 함수 + MDP 정의(관측 26 · 행동 7 · 종료), `TaskRewardCfg` 기준
- [[research/rl_rules]] — RL·잔차 실험 규칙 Rule 1~46 (누적)
- [[research/release_gate_jitter]] — 첫 교차 게이트 앞에서 예측 요동은 계통 편향이 된다 → EMA (Rule 38), α 민감도(§3b)
- [[research/residual_observability]] — 관측이 바람을 담고 있는가 — 지도 회귀 $R^2$ 사다리, 제어기 의존성 (Rule 37)
- [[research/residual_ceiling]] — 잔차의 상한선(오라클) 실측과 왜 착탄점 공간·지도학습인가 (§7)
- [[research/residual_policy_coupling]] — 잔차가 기저 정책에 결합된다 → 게인 무관 특징으로 해소 (Rule 39)
- [[research/residual_label_efficiency]] — 라벨 1,000개면 이득의 96% (Rule 40)
- [[research/residual_wind_stationarity]] — 잔차는 바람의 준정상성을 전제한다, 경계 τ≈3 s (Rule 42)
- [[research/residual_rl_exploration_collapse]] — 결과 공간 잔차의 PPO 탐험은 스스로 소멸 (Rule 44, 잔차 RL 불채택 근거)
- [[research/l1_rl_preflight]] — 잔차 RL 파일럿 전 수정 6건 (exp_032·033의 전제, 미채택 경로)
- [[research/paper_metrics]] — 논문 지표 확정: CEP50·CEP90·succ@0.5·배달 시간·배달률
- [[research/training_seed_protocol]] — 학습 시드 vs 평가 시드, 몇 개를 돌리나
- [[research/error_budget_l0]] — L0 착지 오차는 어디서 오는가
- [[research/t3_oracle_entrainment]] — 오라클 재정의(즉시 엔트레인먼트 가정 폐기), 지배 오차는 자기속도 항력 (Rule 31)
- [[research/ccip_vz_omission]] — CCIP 수직속도 누락 수정 — 잔차가 배우던 것은 공식 결손이었다 (Rule 30)
- [[research/reward_operating_point]] — `w_time`이 정하는 운용점(정지 투하 vs 통과 투하 무차별점)
- [[research/handoff_generalization_p0]] — 고정 초기조건은 표현을 암기시킨다, 랜덤화 축 분류 (Rule 27)
- [[research/agility_ceiling]] — 급기동 천장 4중 구조(인지 기하가 순항 속도를 못박음)
- [[research/sim2real_strategy]] — 🛫 **(10-03) sim2real 전략(트랙 A) 최종본** — X500 V2(약 1.4 kg) + PX4 v1.15 offboard 속도 + RPi 5, 실외 자연풍 원 스케일, 실측 SysID → Isaac 재설정 → L0 미세조정·GRU 재적합 → Gazebo SITL → 실기. 법규·효과 관문 먼저
  - ✅ **결정(10-03): 실외 X500 + 자연풍 기록.** 효과 관문: 2–4 m/s −41%, 4–6 m/s −48%, 2 m/s 미만 −4% → 2 m/s 이상 팔당 40회 목표 ([[research/sim2real_indoor_vs_outdoor]] §6). 원 스케일 유지, 부지 약 65 × 40 m, RTK 필수, 페이로드 100 g Ø10×6 cm (§7)
  - 🔍 재학습 유발 요인 전수 점검: [[research/sim2real_retrain_audit]] — 17개 항목. 지금 1회(PID·수직 클램프·가드 3.8 rad/s·지연 DR·X500 추정 공칭+DR, 가능하면 서보 지연·페이로드 실측) L0 처음부터, 하드웨어 후엔 GRU만 재적합
  - 🎛 제어기 정합: [[research/sim2real_controller_alignment]] — PX4 펌웨어를 넣는 게 아니라 루프 수식(I·D·포화)만 torch로, L0는 처음부터가 아니라 미세조정, SITL은 검증용(진짜 PX4)
  - 🛒 구매 목록·가격·무게 예산: [[research/sim2real_bom]] — 장소 서울대 대운동장(108 × 65 m), 관악구 R-75 → 드론원스톱 사전 비행승인 필요, 총 약 430–440만 원(최소안)
  - 실내 대 실외·풍동·실내 측위: [[research/sim2real_indoor_vs_outdoor]] — 바람 없는 실험은 잔차 이득을 못 보여 줌(DR 0에서 +8.8%), KOCED 용인 대형 풍동(12 × 2.5 × 40 m, 0.3–12 m/s, 드론 시험 명시)이 실내 축소 + 통제 바람에 적합
  - 보완(우선): [[research/sim2real_indoor_legal_scale]] — 투하 금지는 "위험 우려 있는 낙하물" 한정, 실내 통제 환경이 가장 안전, 실측 서보 σ가 작으면 실내 축소 실증 성립, 기하가 바뀌면 L0 처음부터 재학습(약 1시간)
  - 근거: [[research/sim2real_hardware_spec]] · [[research/sim2real_prior_hw_experiments]] · [[research/sim2real_scale_wind_retrain]] · [[research/sim2real_firmware_stack]] · 검토 [[research/sim2real_strategy_review]]
- [[research/perception_integration_survey]] — 🔎 **(10-03) 표적을 참값 → YOLO로 바꿀 때 선행연구는 재학습하나?** 실제 검출기를 학습 루프에 넣은 연구 없음. 참값 학습 → 배포 시 검출기, 차이는 오차 모델 반영(Swift 미세조정)
- [[research/f450_motor_dynamics]] — (10-25) F450 로터 응답 가속 τ ≈ 80 ms, 감속 65–95 ms: Gazebo 기본값보다 느림 → SITL 모터 시정수는 벤치 실측으로 (Rule 48)
- [[research/sim2real_field_feasibility_f450]] — (10-11) 하한 5 m·F450 기준 부지(고정 방위 76×36 m, 버퍼 10 m)·추력 여유(T/W 2.2–2.5)·실기 오차 예산(CEP50 0.3–0.4 m 예상)·성공 가능성
- [[research/sim2real_hardware_f450]] — (10-16) **기체 구성 확정**: F450·Pixhawk 6C Mini·Jetson Orin Nano Super·4S 3000 mAh·모터당 1 kg → 이륙 1.60 kg, T/W 2.5, 관성 (0.0175, 0.0175, 0.024), 팩당 2비행; T/W·물리 질량·관성은 DR 대상 아님(제어기 불일치로 등가), 명령 지연·모터 지연 없음; 시뮬 반영값 표
- [[reports/강화학습 sim2real DR 설계 조사]] — (10-16) **sim2real DR 설계 조사 보고서**: 실기 ablation 1순위 = 지연·모터·저수준 제어기, DR은 SysID 중심으로 좁게; L0 재학습 전 설정 10항목(명령 지연 버퍼·모터 1차 지연·추력 배율·Dryden 돌풍 학습 투입)과 SysID 후 GRU 덤프 재중심화; 정정(Learning to Throw 서지·AeroThrow=NMPC·§V-A 미검증·학습 시 바람 돌풍 꺼짐)
- [[research/release_altitude_task_difficulty]] — (10-11) 정책은 투하 고도 하한에 붙는다; 난이도는 속도로(항력 ∝ v²), 하한은 운용 제약으로 유지; 선행 13편의 기체·고도·기동; F450 전환 방향
- [[research/related_work_survey]] — 선행연구 조사(CARP 계보·학습 투척·바람 하 RL·TossingBot), 겹치는 주장 없음
- [[research/sim2real_gap]] — 시뮬레이터에 없는 것(로터 유입류·모터 지연·게인 실측)과 실기 계획의 전제
- [[research/physical_payload_attach]] — 물리 페이로드 kinematic weld 패턴 (Rule 24)
- [[research/isaac_velocity_controller]] — 캐스케이드 속도 제어기, PX4 게인 매핑
- [[research/interim_report_isaac]] — 중간보고서 개요·초고·요약본 통합본 (09-07 수치, GRU-S 확정 이전)

### 실험 (experiments/) — 논문 단계
- [[experiments/training_history]] — 전체 학습·평가 히스토리 허브
- [[experiments/exp_047_l0_s2r5_5m_floor_3seed]] — ⚠️ **(11-15) 하한 5 m·3.8 rad/s, 3 seed × 1500: DR 1.0 CEP50 0.402 m, succ@0.5 61.9%, 배달 97.3%, 자세 붕괴 0. seed 편차 큼(0.333–0.474 m) → 쓰지 않는 차원 std 정리 후 재학습 검토**
- [[sessions/migration_to_local_2026-12-03]] — **(12-03) 서버 → 로컬 PC 이전 안내**: 백업 압축의 구성, 로컬 환경 재구성 순서, Claude Code 메모리 복원
- [[experiments/exp_048_l0_s2r6_level_release_3seed]] — **(11-17) 시작 6–8 m·수평 투하, 3 seed × 2000: model_500 DR 1.0 CEP50 0.332 m·succ@0.5 67.2%(seed 0.318–0.356), 최종 0.464 m. std 폭주로 결정론 성능 비단조 → L0 = model_500 후보, 다음 GRU-S**
- [[experiments/exp_049_l0_s2r7_std_fix_3seed]] — ⚠️ **(11-26) std 고정 재학습: seed 1·2 최종 DR 1.0 CEP50 0.400 m·succ@0.5 61.4%(exp_048 최종 0.464 m), seed 3은 학습 실패(추락 100%), 검증 곡선 비단조 지속**
- [[experiments/exp_065_m4eval_m4_fresh_eval_seeds]] — ✅ **(12-07) M4 새 평가 seed {6000, 7000, 8000}**: RMR − L0 CEP50 −38.6% [−43.0, −35.6], CEP90 −45.1% [−47.9, −41.0](구 seed −38.7 / −46.4%), 배달률·시간 차이 0; RMR − GRU −10.3%로 축소. 발견: [[research/fresh_eval_seed_selection_bias]] (Rule 51)
- [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] — ✅ **(12-07) r1 추가 실험(새 seed)**: 표 III 순서 유지(RMR −38.6%, 관측 경로 −37.1%, 상수 편향 +2.2% n.s. → 편향 보정 아님), 정지 낙하 판정 수정(바람 보정 정지 낙하 0.291 m, +2.4 s). M1 잠정 (갑). 발견: [[research/time_accuracy_tradeoff_and_bias_check]] (Rule 52), 종합: [[research/paper_revision/27_r1_results_and_next_experiments]]
- [[experiments/exp_067_e15_const_bias_s0_vector]] — ✅ **(12-07) E15 $s=0$ 전용 상수 편향 벡터**: 벡터 0.02–0.05 m($s=1$ 벡터와 진행 성분이 다름), CONST0V − L0 CEP50 −2.7% [−8.0, +2.3] n.s., RMR − CONST0V −13.0% [−17.2, −8.1](비쌍) → "고정 편향 보정이 아니다" $s=0$에서도 유지 (지도교수 r2 검토 [[research/paper_revision/14_advisor_review_draft_r2]])
- [[experiments/exp_068_r2exp_fig6_fitseed_altitude]] — ✅ **(12-07) r2 재심 조건 실험(새 seed)**: 그림 6 전 조건 L0·RMR, 적합 seed 5개(−39.5% [−45.0, −34.3], 정책·적합 seed·시나리오 재표집), 규칙 기준선 고도 6.1 m(+14–20%). 평가 282회, 종료 멈춤 0회. 자료 `paper/data/r2exp/`. 발견: [[research/fresh_seed_condition_sweep_and_fit_seed]]
- [[experiments/exp_070_pair_paired_scenarios_rule_vs_learned]] — ✅ **(12-08) E5·E6·E11 쌍 시나리오**: 규칙 팔 13개 − RMR 쌍 비교(바람 인지 등속 1.0·PX4 재현 1.0만 동률 −3.8·−4.1%), 관측 경로 규칙 팔(바람 인지 +26–39% 악화 → 잔차 대비 +27–34%), 부호 있는 착지 오차(RMR은 진행·횡 모두 줄이고 풍속 비례 성분 제거, $s=0$ 왼쪽 편향 −3.7 cm 제거). 평가 170회. 자료 `paper/data/pair/`. 발견: [[research/paired_scenarios_rule_vs_learned]]
- [[experiments/exp_071_e20_lateral_steer_rule_arm]] — ✅ **(12-08) E20·E4p 횡 조향 규칙 팔(동기 표본)**: $k$ seed 1000 사전 선택, 바람 인지 + 횡 1.0/1.5/2.5 m/s − 잔차 −53.8/−42.9/−10.7%(5.3 m), −42.7/−30.9/+3.8%(6.1 m), 모두 유의하게 느림 → U-3. E4p 6.1 m 바람 인지 1.0 +10.8% [−0.7, +22.1](쌍). 평가 81회. 자료 `paper/data/e20/`. 발견: [[research/lateral_steer_rule_arm]]
- [[experiments/exp_069_m1fresh_external_baselines_fresh_seeds]] — ✅ **(12-08) M1 외부 비교 방법 새 seed**: 평가 478회, 회귀 동일, 종료 멈춤 0. 추정 바람 보정(정책별 이득) 대비 −22.6% → P-갑; 규칙 팔 U-1(5.3 m)·U-2(6.1 m)·G-1; 12조건 스윕(자료 `paper/data/m1fresh/`)
- [[experiments/exp_072_d1_external_baselines_implementation]] — ✅ **(12-08) D1 외부 비교 팔 구현 기록**(문서만): 팔별 원 방법·옮긴 것/안 옮긴 것, 상태 입력(참 상태, 자세·참 속도 차분 가속도), 동결값, 조정 seed, 커밋·단위시험, 확인한 것/못한 것 표, 원고 서술과 다른 점 4곳
- [[experiments/exp_073_e20o_lateral_steer_observed_retuned]] — ✅ **(12-08) E20o 관측 조건 재조정 횡 조향 규칙 팔(동기 표본)**: `--wind_est_state observed` 신설, $k$·$\tau$ seed 1000 재선택, 관측판 − 잔차 2.5 m/s +57.9 / +90.6%(5.3 / 6.1 m), 1.0 m/s +25.4 / +52.0% → O-1. 평가 35회. 자료 `paper/data/e20o/`. 발견: [[research/rule_arm_observed_state_gap]]
- [[experiments/exp_074_sitl_local_rebuild_px4_1162]] — ✅ **(12-08) SITL 로컬 재구축·재실행(PX4 v1.16.2, Jazzy)**: 772회, 판정 S-불일치(J1, J4), 자료 `paper/data/sitl/`(복사본만으로 표 재현). 발견: [[research/sitl_wind_publish_and_lockstep]] · [[research/sitl_flight_stack_release_shift]]
- [[experiments/exp_075_localrepro_server_results_on_local]] — ✅ **(12-08) 서버 \Esel 수치의 로컬 재실행**: 평가 877회(08:19–11:36), 집계 `paper/data/localrepro/agg/compare.md`, seed 3 'FAILED' 8건은 착지 0개 요약 오류(재실행 불필요), S1–S4 성립, 원고 수치 변경 표 6절
- [[experiments/exp_076_m1m2_rule_grid_extension_decomposition]] — ✅ **(12-08) E20o-x(M1 격자 확장·M2 입력 분해)**: 선택 $k$ 1·$\tau$ 4 s, 1.0 m/s +30.1 / +56.6%(M1-가), 분해 0.200 → 0.267 → 0.353 m(D1·D1), `paper/data/m1r4/`
- [[experiments/exp_078_E21_observed_rules]] — ✅ **(12-09) E21 규칙 기반 방법 10개 관측 조건 재조정·재평가(동기 표본)**: 사전 등록 cd2cb0a, 평가 173회, 판정 E21-A(20단위 모두 관측판 > 잔차), NMPC 선택 $q_p$ 4·$c$ 0.0625(격자 끝), `paper/data/e21/`
- [[experiments/exp_079_EA_predictor_error_label]] — ✅ **(12-10) E-A 예측기 오차 정답 잔차**: 사전 등록 e4cb5c1, 덤프 6·적합 6·평가 45회. A1(예측기 오차) − A0(제안 정답 재적합) **+59.4% [+51.2, +68.7]** → 갈래 "A1이 나쁘다", 구성 C가 선다. A1은 기반 정책과 중앙값 구별 안 됨(−3.2%). `paper/data/ea/`
- [[experiments/exp_080_E0_reanalysis_obs_path]] — ✅ **(12-10) E-0**: 닫힌 루프의 상쇄 비율 $k_\parallel$ +0.42 [+0.39, +0.46], $k_\perp$ +0.25 [+0.21, +0.29](시나리오 변수 회귀, 사실상 평균풍); 관측 경로만 보정은 약 0.77(옆)·0.74(진행)가 비행 경로에 반영, 판정 경로만 −0.10; E-A 과보정 가설 탐색적 지지. 사후 분석: 학습 없는 CCIP 규칙 비행도 $k$ 0.09–0.25, 속도 방향 축에서도 −0.74 ~ −0.76 → [[research/self_compensation_exogenous_and_obs_refly]] · Rule 62
- [[experiments/exp_081_A3_predictor_error_scaled]] — ✅ **(12-10) A3 예측기 오차 정답 × 배율**: 배율을 맞추면 기반 정책 대비 −22.6%(스칼라)·−23.8%(성분별 $1-\hat k$)로 돌아오지만 제안 정답보다 +29.7%·+27.7% 큼 → 갈래 (i) "정책 결과를 정답으로 쓰는 잔차는 배율을 맞춘 예측 모형 잔차보다도 작다"; 과보정을 없애도 차이 남음
- [[experiments/exp_082_EE_error_source_decomposition]] — ✅ **(12-10) E-E 오차원 분해**: 고정 잔차의 감소는 바람에서 대부분 온다(바람만 −43.6%, 화물·지연만은 외란 없음 수준). 바람 끔 조건 재적합에서 제안 정답이 예측기 오차 정답보다 −33.5% → A3 남은 차이의 적어도 일부는 정책 자신의 계통 오차(갈래 (가)). exp_081 사후 분석(구간별·보류 R²·배율 상한 +27.5%, 표 X′ 통일)도 같은 날 추가
- [[experiments/exp_083_EC_same_input_finetune]] — ✅ **(12-10) E-C 같은 입력 미세조정**: 제안 R − 미세조정 FT −17.3% [98.3%: −22.8, −11.1] → **제안이 더 정확**(FT − 기반 정책 −25.8%, 정책 스텝 약 430배). FT 위 재적합 A0^FT − A1^FT −44.9% → 정답 원리 성립(네 번째 정책 변형), A0^FT − FT −21.6% → 보완적. FT의 상쇄 비율 $k$가 더 큼(+0.25 / +0.42) → [[research/label_policy_miss_vs_predictor_error]] 5절, [[research/rl_rules]] Rule 64
- [[experiments/exp_084_ED1_rl_landing_residual]] — ✅ **(12-10) E-D1 강화학습 착지점 잔차**: 착지 오차만 보상으로 같은 자리·입력·출력에서 학습한 잔차보다 제안이 착지 오차 중앙값 18.4% 작음(98.3% [13.6, 22.9], 세 정책 모두), 추가 정책 스텝 458분의 1. RL의 평균 보정(진행)은 제안과 비슷하고 예측기 평균 편향을 더하지 않음(사후 분석; 변동 부분은 가르지 못함; Rule 66). 98.75% [−23.1, −13.4]
- [[experiments/exp_085_G1_exogenous_constant_correction]] — ✅ **(12-10) G-1 외생 상수 보정 주입**: 착지점은 넣은 상수 크기의 약 0.8배 옮겨진다(두 경로 0.78–0.89, 관측 경로만 0.73–0.79; 갈래 "비례"). 바람 끔 평균 편향 상수 하나만으로 예측기 오차 정답과 같거나 큰 손해, 정책 순서 일치(사전 등록 팔 MB와 사후 추가 팔 MBa 공통; 크기 일치는 MBa에서만). 접근 축과 낙하 순간 속도 방향은 중앙값 35–41° 다름(Rule 65, 67). G-1b: 고정 틀 상수는 0.93–1.00배 옮김(차이는 주입 틀 때문), A0 × 1.15·1.3은 줄이지 않음
- [[experiments/exp_064_sitl_rmr_finetune_drag_mismatch]] — ✅ **(11-30) 항력 불일치 SITL에서 미세조정**: Isaac RMR −20.8%(유의하지 않음, x +0.28 m 치우침) → L0 비행 100회 미세조정 −50.0% [−62.1, −20.4], 50회 평균 기준 유의, 20회 유의하지 않음
- [[daily/daily_2026-11-30]] — **(11-30) exp_063 재실행**: 항력을 맞춘 SITL 무작위 50개에서 Isaac RMR −38.6% [−52.2, −13.1](재적합 없음), 미세조정 100회 동급·20회 악화
- [[experiments/exp_060_s2r_l0_variants_fidelity_and_training_dr]] — ✅ **(11-30) L0 변형 8개**: 지연 없이 학습 0.897 m, 모터 모델 없이 학습 배달 80%(P 제어기 68%); 학습 DR 0 / 0.5 / 1.5는 L0 단독을 개선하지 않음; RMR은 전 변형에서 −31 ~ −51%
- [[experiments/exp_063_sitl_rmr_gazebo_px4_matrix]] — ⚠️ **(11-28) Gazebo + PX4 SITL 120회**: L0 30 / 30 착지·중앙값 0.226 m(옮겨 감), Isaac 적합 RMR 0.283 m(이득 없음, 진행 방향 과보정) → 대상 플랜트에서 재적합·미세조정 필요
- [[experiments/exp_059_s2r_gru_rows_and_transfer]] — ✅ **(11-28) GRU 행(EMA 없음)·전이 시험**: GRU DR 1.0 0.249 m 대 RMR 0.212 m; 공용 RMR 0.216 m(개별과 동급), 처음 보는 L0에는 일반화 안 됨(하나 빼기 0.276 m); 소량 미세조정 N=100으로 −11 ~ −34%
- [[experiments/exp_058_s2r_rmr_part_ablations]] — ✅ **(11-28) RMR 부품 ablation**: 이득의 대부분은 L0 관측 경로(관측만 0.224 m, 게이트만 0.325 m, 둘 다 0.212 m); 드리프트 정답은 이득 0.5에서도 0.274 m; 정답 수 30개는 L0보다 나쁘고 1,000개 0.235 m; 적합 seed 편차 0.210–0.217 m
- [[experiments/exp_062_sitl_rmr_port_prep]] — 🔧 **(11-28) SITL 이식 준비 완료**: ROS 패키지를 새 L0 + RMR로, 상수 10건 수정, Gazebo 기체 F450화, T0·T2 팔 추가, 오프라인 테스트 13/13 — SITL 실행은 Isaac 작업 뒤
- [[experiments/exp_061_s2r_bootstrap_ci_final_tables_v7]] — ✅ **(11-28) 신뢰구간·최종 표 v7([[research/final_tables_v7]])·그림 5장**: DR 1.0 RMR − L0 −38.7% [−42.2, −34.7], RMR − GRU −16.4% [−20.0, −12.4]; 풍속이 셀수록 이득 증가(−22 / −42 / −53%)
- [[experiments/exp_057_s2r_rmr_cross_injection]] — ✅ **(11-28) A9 교차 주입: 잔차는 자기 L0에서 −36 ~ −41%, 비행 방식이 다른 L0에 넣으면 +6 ~ +62%로 악화** → L0별 재적합 필수; 손 설계 잔차 이름 **RMR** 확정
- [[experiments/exp_056_s2r_hand_features_grid]] — ✅ **(11-28) 손 설계 누적 특징 + MLP가 14조건 전부에서 GRU-S보다 좋음**(DR 1.0 0.212 대 0.253 m, 돌풍만 손해도 절반 이하); EMA 없음
- [[experiments/exp_055_s2r_baselines_unseen_dr_matched_gru]] — ✅ **(11-28) 새 플랜트 기준선: DR 1.0 CEP50 T0 0.489 · T2 0.401 · L0 0.345 · L0 + GRU-S 0.253**, 미학습 DR 2.0·2.5 이득 −36% / −29%, 크기 맞춘 GRU 0.248(손 설계 특징 0.222 우위 유지), EMA 무효
- [[experiments/exp_054_s2r_wind_conditions]] — ✅ **(11-28) 새 플랜트 바람 조건: 정상 −38%, 현실 돌풍 A −36%, B −29%**(3 seed 전부 개선); 돌풍만 τ ≤ 3 s는 +7 ~ +12% 손해 — 이전과 같은 경계
- [[experiments/exp_053_s2r_ablations_ema_label_features]] — ⚠️ **(11-28) 새 플랜트 제거 실험: 손 설계 누적 특징 + MLP(0.222 m)가 GRU-S(0.253 m)보다 좋고, EMA는 무관** — 이전 Table 5 두 행 재현 안 됨. 본 방법 구조 결정 필요
- [[experiments/exp_052_grus_s2r_miss_label_3seed]] — ✅ **(11-28) 본 검증: 정답을 L0 잔여 실제 착지 오차로 재정의 → 3 seed DR 1.0 CEP50 0.345 → 0.253 m, CEP90 0.897 → 0.546 m, succ@0.5 66.4 → 84.6%**, 전 조건·전 seed 개선, 계수 없음 (Rule 50)
- [[experiments/exp_051_grus_s2r_gain05_3seed_quick]] — ✅ **(11-28) 새 L0 3 seed + GRU-S×0.5: CEP50 0.345 → 0.284 m, CEP90 0.897 → 0.656 m, succ@0.5 66.4 → 77.2% (DR 1.0, 1800 ep)**; 오라클 ×0.5 이득의 70–90% 회수. 다음 = 라벨 재정의 후 전체 격자
- [[experiments/exp_050_grus_s2r_dryrun_l0_self_compensation]] — ⚠️ **(11-26) 새 L0는 바람 표류의 약 45%를 스스로 보정 → 전량 라벨 잔차·오라클은 과보정으로 악화, 오라클 ×0.5는 CEP50 −12%·CEP90 −23%. 잔차 라벨 재정의 필요**
- [[experiments/exp_046_l0_s2r_px4_plant_3m_floor]] — ⚠️ **(11-14) PX4 플랜트 L0 seed 1·2: DR 1.0 CEP50 0.25–0.28 m, succ@0.5 79–82%. 하한 3 m·2 rad/s로 학습된 참고 기준(하한 5 m·3.8 rad/s 누락), 하한 결정 후 3 seed 재학습**
- [[experiments/exp_045_isaac_px4_plant_dryrun]] — ✅ **(11-11) Isaac 플랜트를 PX4 경로(각속도 PID·믹서·로터 지연)와 실측 상수로 교체. 이득 12/4.5, dry-run 학습 진행 확인 (Rule 49)**
- [[experiments/exp_044_f450_motor_step_response]] — ⚠️ **(10-25) F450 단일 모터 스텝 응답(모터 2·3): 가속 τ ≈ 80 ms, 감속 65–95 ms, 명령→PWM 5 ms. Gazebo `x500_drop` 0.08/0.08 s로 변경**
- [[experiments/exp_043_gazebo_px4_sim2sim]] — ✅ **(10-11) Isaac 정책을 ROS 2 노드로 이식, Gazebo + 진짜 PX4 SITL에서 12/12 착지. L0 6/6 0.5 m 이내(중앙값 0.20 m), 장착 −0.140 m 정상. GRU는 PX4 재적합 전까지 불리**
- [[experiments/exp_042_px4_controller_noretrain]] — ⛔ **(10-03) PX4 속도 PID에서 재학습 없이: L0는 강건(0.279), GRU 잔차는 붕괴(0.338, L0보다 +21%) → GRU 재적합 필수 (Rule 47)**
- [[experiments/exp_041_ema_alpha_sweep]] — ✅ EMA α 민감도(정상 + 현실 돌풍 A·B): [0.1, 0.4] 평탄, 무필터만 유의 악화 → **α=0.3 유지, 논문 당위성 §5**
- [[experiments/exp_040_consistency_final]] — 🟰 시간 일관성 GRU 최종 비교, 12조건 전부 동률 → 본 방법 = GRU-S + EMA 유지
- [[experiments/exp_039_gate_aware_stage23]] — ⛔ 게이트를 손실에 결합: 악화 또는 유의차 없음
- [[experiments/exp_038_gate_aware_stage1]] — 평활 항(λ≥20)은 EMA 없이 동률 (원리상 등가)
- [[experiments/exp_037_relative_shrink_realistic_wind]] — ⭐⭐ 현실 바람(평균풍+돌풍)에서 이득 유지 −33%/−28% → **본 방법 = GRU-S**
- [[experiments/exp_036_uncertainty_head]] — 평균+분산 헤드: 스트레스 τ 손해 절반, 현실 조건 동률 (미채택)
- [[experiments/exp_035_realised_label]] — 실현 라벨: 스트레스 τ 개선, 정상 유지 (미채택)
- [[experiments/exp_034_learned_temporal_filter]] — ✅ 수제 누적 특징 → GRU 시간 필터 대체 (0.204 vs 0.209); OU 라벨 병목 (Rule 45)
- [[experiments/exp_033_tog7jqs5_l1rl_fixed_std_pilot]] — ⛔ 잔차 RL(std 고정): 반대 방향 성장 +18.2% (Rule 44)
- [[experiments/exp_032_icpj8p4r_l1rl_zero_pilot]] — ⛔ 잔차 RL(0 초기화): std 소멸, −1.9% (Rule 44)
- [[experiments/exp_031_ou_wind]] — 시변(OU) 바람 ablation 60 run — 준정상성 전제의 경계
- [[experiments/exp_030_gain_invariant_residual]] — ⭐⭐ 게인 무관 특징으로 정책 결합 해소 + Table 1 시드 정렬
- [[experiments/exp_029_l1_sl_generalization]] — 일반화 감사: 미지 사거리 ✅ / 정책 전이 ⛔ / 라벨 1,000개면 96%
- [[experiments/exp_028_l1_sl_pilot]] — ⭐ L1-SL 파일럿: PPO 없이 CEP50 −31.4%, EMA 발견 (Rule 38)
- [[experiments/exp_027_seen_unseen_3seed]] — seen/unseen + Table 1 3 seed + 잔차 상한선
- [[experiments/exp_026_release_rate_100hz]] — 릴리즈 판정 100 Hz + 성공 반경 0.5 m (T1≡T2)
- [[experiments/exp_025_dr_scale_sweep_gate]] — DR 스윕 유효성 게이트(무학습): 오라클 갭 단조 증가

### 에러 · 일지 · 세션 · 환경
전체 목록은 목차 [[00_toc]]에 있다. 최근: [[sessions/session_2026-12-10]] · [[daily/daily_2026-12-10]] · [[errors/err_20261011_offboard_yaw_nan]] · [[errors/err_20261003_yolo_eval_camera]] · [[daily/daily_2026-09-25]] · [[daily/daily_2026-09-24]] · [[sessions/session_2026-09-24]] · [[errors/err_20260827_free_exit_termination]]

---

## legacy — 구식 노트 (참고용, 현행 아님)

**research/legacy/** (37편): Gazebo/PX4/ROS2·SAC 시기(`system_overview`, `architecture`, `phase1_plan`, `rtf_fps_analysis`, `cruise_timeout_arming`, `reset_throughput_bottleneck`, `detection_gate_vs_altitude`, `terminal_overshoot_trap`, `eval_terminal_env_metrics`, `control_smoothness_wobble`, `ekf_east_reversal`(철회)),
Isaac 이식·커리큘럼 시기(`isaac_lab_reward_tuning`, `isaac_lab_wandb_guide`, `isaac_lab_experiment_workflow`, `isaac_ppo_tuning_recommendations`, `isaac_inertia_ctrl_mismatch`, `exp014_ablation_protocol`, `phased_curriculum`, `curriculum_phase_convergence`, `ccip_release_decoupling`, `ccip_aim_reward_stageA`, `release_terminal_stageB`, `moving_target_models`),
팀원 트랙(`*_junsang`, `00_index_junsang`), 상위 문서로 대체된 계획서(`paper_research_plan`, `research_overview_for_paper`).
→ [[research/legacy/system_overview]] · [[research/legacy/phased_curriculum]] · [[research/legacy/00_index_junsang]]

**experiments/legacy/** (37편): exp_001~024 — Gazebo SAC 학습, Isaac 이식 첫 학습(exp_013), plant 수정(exp_014), 커리큘럼(exp_015), 릴리스 종단(exp_018), 물리 페이로드(exp_019·020), 이동 표적(exp_021), v20 env·P0(exp_022), Table 1 1차(exp_023·024).
→ [[experiments/legacy/exp_013_wcjklw7a_isaac_ppo_first_training]] · [[experiments/legacy/exp_022_p0_handoff_dyn_dr]]

규칙(Rule 1~29)과 학습 이력의 해당 행은 [[research/rl_rules]]·[[experiments/training_history]]에 그대로 남아 legacy 노트를 가리킨다.
