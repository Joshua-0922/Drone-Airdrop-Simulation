# 포크 보고: 초기 daily(2026-07-30 이전) · research/legacy · experiments/legacy 훑어 읽기

담당 범위: notes/daily 중 07-30 이전분(07-30 포함), notes/research/legacy, notes/experiments/legacy. 수치는 기록 그대로이며 재계산하지 않았다.
경로 약어: L = notes/experiments/legacy/, R = notes/research/legacy/, D = notes/daily/. 행 번호는 해당 파일 기준이다.

## 1. 방법 변천 연표 (legacy 구간)

- 2026-03-20: Gazebo/PX4 + SAC, 선형 거리 보상 도입(run 8otphxy8, ~114K step, fps ~31). L/exp_001 L42–58.
- 03-22: 보상 패치 후 fresh 1M 계획(exp_002). 결과란 `_TBD_`, status pending으로 남아 있다. L/exp_002 L75–77.
- 04-16: RTF 1/2/4 dry-run, 평균 fps 40.5/59.5/51.5 → RTF=2 채택. 이유: Python RL 루프 병목. L/exp_003 L22–50.
- 04-17: CCIP 기반 auto-drop, obs 15→17(기존 체크포인트 불호환, fresh 필수). D/daily_2026-04-17 L21–23, R/phase1_plan L50–76.
- 05-30: 본 트랙이 에어드롭 로직을 제거하고 "X 마커 근접 비행"으로 과제 재정의(obs 17→14, action 5→4, CCIP 예측 제거). D/daily_2026-05-30_vision-refactor L19–37. 같은 날 Isaac Sim 5.1.0 + Isaac Lab v2.3.2 이미지 작성(Phase 1 인프라). D/daily_2026-05-30 L18–39.
- 05-31~06-05 (junsang, Gazebo SAC Round 1–7 → redux): SAC 발산 원인을 bounded action + target_entropy −5로 규명, −15로 처방. Round 7 v3(685K) best 1.32 m/16 success가 "isolated lucky drop"으로 판정되어 표적을 14.87 m→5 m로 당기고 random_drop=0으로 한 redux로 전환. R/phase1_summary_junsang L28–66, L/exp_005_phase1_redux_junsang(포크 발췌본 L41–51).
- 06-14: v9 보상 재설계(heading 항 제거, success 0.5 m/+100, overshoot −20 종단 신설). D/daily_2026-06-14 L18–24, L141–143.
- 06-16: v12(정하방 카메라) success 0회 → "종단 overshoot 트랩" 진단 → v13(success_radius 0.5→0.8, action 8/5→4/3, overshoot 임계 1.5→0.6). R/terminal_overshoot_trap L19–24, L83–92.
- 06-22: 순항 고도 5→10 m는 효과 없음(핸드오프 2.7 m) → 탐지 게이트(conf 0.5, 200→300 px)로 5.0–5.2 m. soft reset으로 처리량 약 3.9배. L/exp_008 L34–63, L/exp_009 L42–51.
- 07-01: v15 wobble 교정(LPF α=0.4 + 근접 속도 댐핑 + smoothness 가중). L/exp_011 L23–38.
- 07-03: Isaac Lab 이식(SAC→PPO rsl_rl, 2048 envs) 및 첫 본 학습 exp_013. L/exp_012 L11–14, L/exp_013 L11–15.
- 07-05: Gazebo 트랙 중단. 이유: 호스트 GPU 드라이버 580 업그레이드로 Gazebo 컨테이너(535) 기동 불가, v15 회귀 의심 미확정. D/daily_2026-07-05_gazebo_v15_regression L46–54, R/research_overview_for_paper L49.
- 07-05: exp_014 plant 수정(질량 authoring, inertia 일관화) + 비전 거리감쇠. 같은 날 exp_016에서 "근접 성공 ≠ 릴리스 능력" 확정. L/exp_014 L15–22, L/exp_016 L31–54.
- 07-06: exp_017(밀집 조준 보상 단독, 판정 b 정체) → exp_018(릴리스=종단 구조, det 100%). 이유: 보상 단독으로는 불가, 종단 구조가 지배 요인. L/exp_017 L57–71, L/exp_018 L48–69.
- 07-12~13: exp_015 phase 커리큘럼 완주 및 +2000 iter 연장 → 0.8 m 미돌파. L/exp_015 L155–164, L222–245.
- 07-15~23 (junsang v-track v11→v19_precise): 정책 drop_signal + 릴리스 엔벨로프, 정책 내 CCIP 잔차(action[5:7], RL 학습). R/research_overview_for_paper L123–136.
- 07-21~23: 물리 페이로드(kinematic weld) 구현·학습(exp_019/020). L/exp_019 L54–59, L/exp_020 L54–60.
- 07-28: Issac_JS(준상)를 isaac_jk에 머지(커밋 a099de3), 이동 표적 모델 + Singer-KF 구현. D/daily_2026-07-28 L11–15, L41–45.
- 07-30: exp_021 이동 표적(CV/CT/CA) warm-start. L/exp_021.
- 08-02~03: 본선 env를 v-track(v19)으로 단일화 결정, P0(핸드오프·동역학 DR, v20), Table 1 기준선, v20 warm-start 실패. R/paper_research_plan L128, L139–146; L/exp_022, exp_023, exp_024.

※ 이 구간의 잔차는 전부 "정책 action에 포함된 RL 잔차"이다. 지도학습 잔차(RMR)로의 전환은 본 포크 범위 밖 기록이다.

## 2. 버그·오류로 결과가 무효화되거나 재실행된 사례

1. EKF East 축 반전 오진(06-12 → 06-14 철회): 잘못된 좌표 가정으로 표적 부호를 뒤집어 드론이 마커의 East-거울상 위치로 비행. "06-12 이후 모든 성공 로그(d_xy≈0.45 m)는 거울상 위치 도달". R/ekf_east_reversal L11–17. L/exp_004_rl_yolo_debug_vision L32–39, L91은 반전을 "치명적 버그 수정"으로 기술하며, 포크가 확인한 30–92행에는 정정 표기가 없다.
2. dry-run이 v13 체크포인트 파괴(06-17): YAML 중복 키로 격리 무효 → 10K–30K 5개 삭제, preempt를 599-step으로 덮음, "30K 복구 불가" → fresh 재시작(iyhfy5ps). L/exp_006_xgzum51v L77–81.
3. v13 eval 하니스(06-20): 20회 요청 중 13회 실행, ep 4–13이 EKF 발산 루프로 무효(원인: YOLO 노드 누수). `evaluate.py`의 miss-distance/CEP 컬럼은 env가 키를 emit하지 않아 전부 NaN. 수정 후 clean 20-ep 재평가 0.800(16/20). L/exp_007_iyhfy5ps L42–61, L78–81, L98–106.
4. replay buffer 오염(06-09): 보상이 바뀌었는데 구 체크포인트(95K)에서 resume, 1,385 에피소드 중 1,381개 stagnation. 이후 fresh. D/daily_2026-06-09 L30–42.
5. v15 첫 run이 잘못된 base config로 크래시(07-01, 10.8K/300K): `--config` 누락으로 soft reset 0회, action 8/5·success_radius 0.5로 회귀. 수정 후 재기동(53v6ehpx). 선행 LPF A/B도 hyperparams.yaml(scale 8)로 실행되어 raw jerk 절대값이 "~2× 부풀려졌을 수 있음"(−45% 비율은 유효하다고 기록). L/exp_011 L53–63.
6. v15(310K) 회귀 의심(07-05): 정식 eval이 한 번도 실행되지 않았고, 드라이버 불일치로 eval 불가. 원인 후보 2건(댐핑 반경 3.0 m > success 0.8 m, crash-resume 시 replay buffer 초기화) 모두 미확정. L/exp_011 L65–76, D/daily_2026-07-05_gazebo_v15_regression L68–71.
7. Isaac 비전 env-origin 프레임 버그(07-03): 2048-env에서 conf≡0, exp013_v1을 iter 106에서 중단·재기동. 선행 256-env dry-run의 d_xy_min 0.747도 비전이 죽은 상태에서 얻은 값. `yolo_eval.py` 동일 버그. L/exp_013 L21–29.
8. `ballistic_impact` 브로드캐스트 버그: N=1에서만 우연히 통과. L/exp_012 L157–160.
9. exp_013 plant: 판정이 세 번 바뀌었다. 07-03 "속도킥이 run 전체 오염" → 07-04 철회(킥은 프로세스당 1회, 36% 수치 복권) → 07-05 "rate loop 약 1300배 저토크 plant에서 학습됨". 구 정책을 수정 plant에서 재평가하면 success 36%→8.5%, bad_attitude 69.0%. 이후 전부 fresh. L/exp_013 L68–72, D/daily_2026-07-04 L19–21, L/exp_014 L21, L28–33.
10. play.py "final d_xy"가 리셋 후 새 스폰 거리를 읽던 버그. L/exp_013 L62–64.
11. `drop_impact_error_m` 지표 의미론 버그: exp_014의 4.59 m는 에어드롭 오차가 아니라 종단 잔여속도의 낙하 궤적 캐리. 재평가로 0.137 m(10 Hz)/0.172 m(100 Hz), 단 release_rate 6.0%/11.5%. exp_013의 24.0 m도 같은 의미론. L/exp_016 L31–58.
12. exp_018 사전 검증에서 done-flag alias 버그(play.py가 success 0%로 보고할 뻔함). L/exp_018 L23–25.
13. 페이로드 착지 래치 버그(08-03): v19 기준선이 91.0%(17/200 오분류)로 측정되었다가 100.00%로 정정. exp_022 §3 표는 재측정본이며 최초 측정은 비-paired·seed 42였다. "이 env로 측정된 모든 과거 절대 수치는 재측정 대상"(v16/v19/v20). L/exp_022 L89–91, L139–141; L/exp_023 L49–53; R/paper_research_plan L131–132. → exp_021(07-30) 이동 표적 수치와 준상 v16–v19 수치는 날짜상 수정(08-03) 이전 측정이며(포크의 날짜 기준 판단), 재측정 기록은 본 범위에서 미확인.
14. exp_021 1차 cv eval은 play.py NameError로 figure 미기록, 재실행분이 표에 실림. L/exp_021 L75–76.
15. 준상 v19: iter499에서 release 0% 붕괴(aim_err med 0.35 m), 옛 v19 iter375(0.56 m) 체크포인트 유실. A+B+D 재학습으로 복구. R/isaac_v19_collapse_nodrop_junsang L21–27, R/research_overview_for_paper L180.
16. Gazebo junsang: Round 3 "PX4 로그 20GB", Round 6 "OOM" 진단이 후에 동일 gz timeout(#021)으로 정정. R/phase1_summary_junsang L49.
17. wandb 키 공백으로 exp_020 1차 기동 silent 실패(exit 0). L/exp_020 L29–31.

## 3. seed·평가 프로토콜 기록

- 학습 시드: legacy 구간 Isaac 학습은 전부 seed 42 단일. "거의 전부 단일 시드" 자인. R/research_overview_for_paper L206–207. exp_024는 seed 42만 실행했고 43/44는 "진단을 근거로 사용자 판단에 따라 중단". L/exp_024 L24.
- 체크포인트 선택 편향: v19_abd/precise 대표 수치는 `select_best_checkpoint.py`가 15개 체크포인트를 동일 eval 지표(150 ep 실착지 success)로 훑어 고른 best(iter599, iter875). 독립 held-out 재평가 필요로 기록. R/research_overview_for_paper L208–209, L/exp_015_v19_abd_retrain_junsang(발췌본 L23–25), L/exp_016_v19_precision_landing_junsang(발췌본 L27). 이 v19_precise best가 exp_021·022·023·024의 warm-start 및 "T5 ours 100.00%"의 출처이다. L/exp_023 L71, L95("단일 시드·단일 체크포인트").
- eval 시드: 07-30까지 play.py에 seed 옵션이 없어 동일 cv 체크포인트가 32.0%↔44.5%. L/exp_021 L73–74. 08-03에 `--seed` 및 paired 평가(num_envs=episodes, 각 슬롯 첫 에피소드만 채점) 도입, seed 1000·200 ep. L/exp_023 L21–25, L61–63. 계획 문서는 n≥500, seed {42,43,44}, best 선택 금지, 단일 시드 수치 본문 금지를 규정. R/paper_research_plan L142–146, L158–159.
- 에피소드 수 변천: Gazebo 20 ep(exp_007, exp_010) → Isaac det 200 ep(num_envs 32/4/64, 비-paired) → paired 200 ep.
- 성공 정의 변천: Gazebo junsang 5 m→1 m(redux v2); Gazebo 본 트랙 0.5 m(v9, v12)→0.8 m(v13); v14 eval 표에는 "성공 반경 ≤0.50 m"(L/exp_010 L40); Isaac base env d_xy≤0.8 m(고도 무관, L/exp_014 L111); exp_016 referee 릴리스 허용오차 0.2 m; exp_018 이후 release_rate ≡ success(비종단 래치 시절 수치와 직접 비교 금지, R/release_terminal_stageB L106–107); v-track 및 Table 1은 실제 물리 착지 1.0 m(L/exp_023 L63).
- 릴리스 판정 주기: 10 Hz 대 100 Hz 병기(release 6.0%/11.5%). L/exp_016 L23–24, L36–38.
- 비-paired 비교: exp_017의 2.5/5.5/3.5%는 n=200에서 p≈0.13. L/exp_017 L68–69. 준상 v14 residual ON/OFF는 시드 1개씩. L/exp_009_v14_ccip_residual_junsang(발췌본 L48–49).
- 평가 프로토콜 계획 변경: exp_014 ablation 설계의 A1 arm은 생략되고 A0′가 사후 추가. R/exp014_ablation_protocol L9–17.

## 4. 논문 미수록 가능 결과·진단

Gazebo SAC 시기
- v11(전방 카메라): 404 successes, best d_xy 0.92→0.68 m(~42K step에서 중단). L/exp_005_rl_yolo_v12 L31–41.
- v13 clean 20-ep: 0.800(16/20), 실패 4건 전부 stagnation. L/exp_007 L98–112.
- v14(195K): 0.650(13/20), 실패 7건 전부 final-approach stagnation. soft reset 3096회 중 성공 2826. L/exp_010 L25, L34–43.
- EKF 재수렴 bimodal(0.0 s 7건, 13.0–15.7 s 5건/12). L/exp_006_xgzum51v L43–56. EKF2_GPS_CHECK A/B 음성. L/exp_009 L22–30.
- wobble: 명령 jerk RMS 2.92→1.61(−45%), 두 조건 모두 착지 0/2. L/exp_011 L23–29.
- YOLO: 실 마커 conf 0.10–0.35(06-12)와 0.73–0.95(06-22), 지면 FP ≤0.45; target_lost ~29% 미해결. L/exp_004 L43–46, L/exp_008 L66–69, L/exp_006 L87.
- junsang redux v1: 830 drops 중 799 success(96.3%, 5 m 기준), best 0.809 m. Round 4 ent_coef 6.03 발산. R/phase1_summary_junsang L28–40.

Isaac base env
- exp_013: det 36.00%(72/200), max_altitude 33%, crash 27%, noise_std 0.8→3.92. L/exp_013 L52–54, L39.
- exp_014: A2 max_alt 0.0000/success 0.9985, A0′ 0.0365/0.9649 → 지배 요인은 plant. 실 YOLO 캘리브레이션은 TiledCamera 크래시로 차단, 감쇠 커브는 "calibration-pending" 분석식. L/exp_014 L74–81, L128–148.
- exp_015 커리큘럼 실패: P2 success 0.01, drop 4.66→2.91 m; P3 success 0.008; +2000 iter 후 P2 2.87 m·release 0.01, P3 5.31 m·reward 74.5. L/exp_015 L159–163, L224–228.
- exp_017/018: det release 2.5/5.5/3.5% 대 100.00/100.00/98.51/100.00%(B0–B3). 수렴 행동은 "호버-드롭"(final_speed med 0.11 m/s). L/exp_017 L60, L/exp_018 L50–57.
- exp_019/020: 측정 대 해석 착지 |Δ| mean 0.012/max 0.021 m; det 100.00%(200/200), drop err mean 0.169 m; iter 약 3.1 s(+35%); σ 1.41→1.71. L/exp_019 L56–59, L/exp_020 L45–57.

v-track(junsang) 및 통합 이후
- v14 residual ON/OFF: 착지 0.694/0.823 m, success 81.5/72.2%. v15 wind_std 4.0에서 드리프트 3.7–7.7 m > ±3 m로 정체, wind 2.0 dry-run은 미실행. v18 에어드롭 데드락. v19_abd 76.7%/0.563 m, v19_precise 100%/0.356 m. 발췌본 exp_009–016_junsang, R/research_overview_for_paper L128–135.
- 이동 표적(exp_021) det 200 ep: cv 44.5%, ct 33.8%, ca 16.5%; 착지 med 0.775/0.783/1.063 m; ca OOR 25%. 리드 부재가 1차 병목. KF 스모크 kf_pos_err 0.093–0.118 m. L/exp_021 L63–71, R/moving_target_models L46–48.
- P0 분포 전이(exp_022, paired 200): A 100.00% → B 99.00% → C 87.50% → D(방위 ±180°) 7.50%, OOR 60%. L/exp_022 L97–100.
- Table 1 1차(exp_023): T0 hover 91.50%(CEP50 0.358 m, T_deliver 7.90 s), T1 6.50%, T2 35.50%, T3 47.50%, T5 100.00%(0.370 m, 5.95 s). 정직성 메모: "T5도 사실상 호버-드롭에 수렴"(종단 속도 ~0.4 m/s), T3 잔차 부호를 반대로 두면 47.5%→7.0%. L/exp_023 L67–71, L86–94.
- v20 warm-start 실패(exp_024): reward −44.8→+10.8이나 d_xy_min 14.74→14.41 m, σ 2.10→6.27; det v20 13.00%, v19 100.00%→8.50%. L/exp_024 L30–39, L59–60.
- 준상 트랙의 처리: 07-28 머지 후 08-02에 v-track(v19)을 본선 env로 채택, base env 결과는 "포팅해 재현" 대상. R/paper_research_plan L128, L139–140. 이후 폐기 여부는 본 범위에서 미확인.

## 5. 기록 간 모순·수치 불일치

1. v11 착지값: 0.43 m(R/research_overview L125, L/exp_007_v12_junsang 발췌본 L44) 대 ~0.75 m(L/exp_006_v11_junsang 발췌본 L67). 문서 스스로 미확정으로 표기(R/research_overview L138–139).
2. v13 80% 대 v14 65% "회귀": v13은 0.8 m 게이트(L/exp_007 L110–113), v14 eval 표는 "성공 반경 ≤0.50 m"(L/exp_010 L40)인데 같은 노트 L52는 "reward env 동일 terminal"로 적고 반경 차이를 원인으로 다루지 않는다. 어느 쪽이 맞는지 미확인.
3. A2 success: 학습 내 0.9985(L/exp_014 L88)와 det 100.0%(202/202)(L/exp_016 L33)가 혼용되고, A0′ "96.5%"는 학습 롤아웃 평균(0.9649)인데 R/research_overview L103은 eval 수치와 나란히 적는다.
4. exp_013 36%: "유효"(L/exp_013 L150–152) 대 "구 ckpt 무효"(R/research_overview L103, L167).
5. v19 기준선: 준상 100% 대 최초 재측정 91.0% 대 수정 후 100.00%(L/exp_022 L139–141). 착지값도 0.356 m(준상 med_err), ~0.39 m(L/exp_021 L25), CEP50 0.370 m(L/exp_023 L71)로 지표가 다르다.
6. v15 중단 사유: 07-01에는 정상 stop으로 기록, 07-05에 드라이버 업그레이드 중 강제 중단으로 정정(D/daily_2026-07-05_gazebo L52).
7. exp_015 P2 release tail 0.32(표 L161) 대 0.33(본문 L180, L232).
8. YOLO 실 마커 conf 범위가 06-12(0.10–0.35)와 06-22(0.73–0.95)에서 크게 다르다(카메라·고도 변경 사이, 원인 설명 미확인).
9. 실험 번호 충돌: exp_004–016이 본 트랙과 junsang 트랙에 중복 존재. R/research_overview L299.

## 6. legacy 기록상 미해결로 남은 항목

- exp_002 결과 미기입; v15(310K) 정식 eval 미실행; replay buffer 재개 횟수 미정량. L/exp_002 L77, D/daily_2026-07-05_gazebo L79–91.
- 실 YOLO 거리감쇠 캘리브레이션 미완(커브 수치 pending). L/exp_014 L77–81.
- PX4 속도 스텝응답 캡처(Isaac 컨트롤러 게인 검정 자료)는 Gazebo 삭제 전 선행 조건으로 보류. 수행 여부 미확인. L/exp_012 L210–219.
- exp_013 crash 27% 원인 "미확정 이월". L/exp_013 L152.
- v19_abd의 A/B 귀속 분리, best-ckpt 수치의 held-out 재평가, 3–5 시드 재학습, v20 fresh 대 커리큘럼 비교. R/paper_research_plan L312–315.
- 이동 표적 리드 개입, gm baseline. D/daily_2026-07-30 L88–91.
- Stage C(DR+residual) 및 물리 페이로드 낙하에 drag/wind 힘 정합. D/daily_2026-07-23 L50–51.
- v20 방위 문제: (a′) 방위 커리큘럼 또는 (b) 관측 프레임 불변화, 사용자 판단 대기. L/exp_024 L90–95.
- 데이터 위치(이관 후 생존 여부는 본 범위 파일에 기술 없음, 미확인): 호스트 `/opt/drone-airdrop/checkpoints/{exp017,exp018,exp021,exp024,v19_junsang_copy}`, `/opt/drone-airdrop/eval/p0/*.json`, `/opt/drone-airdrop/isaac-worktree/logs/{exp015_orch,exp015_cont}`, 컨테이너 `/workspace/...`, 준상 노트북 `~/v19_backup`. 기록상 이미 소실: v13 30K 체크포인트, 옛 v19 iter375.

## 읽은 범위

- 본문 대부분을 읽음(빈 줄 제외, 행당 330–420자 절단): L/exp_007(iy), 009(soft), 010(by), 016–024 전부, exp_006–016_junsang(각 75행까지).
- 섹션 발췌: L/exp_001, 003, 004(rl_yolo), 005(rl_yolo), 006(xg), 008, 011, 012, 013, 014_A2, 015, exp_004_round5_junsang, exp_005_phase1_redux_junsang; R/research_overview_for_paper, paper_research_plan, moving_target_models, isaac_v19_collapse_nodrop_junsang, eval_terminal_env_metrics, phase1_summary_junsang, 00_index_junsang, terminal_overshoot_trap, ekf_east_reversal, exp014_ablation_protocol, isaac_model_spec_junsang, isaac_expansion_roadmap_junsang, release_terminal_stageB, ccip_aim_reward_stageA, sac_bounded_action_target_entropy_junsang; D/ 05-30~07-30 각 파일의 "주요 결정·문제" 섹션 위주(04-16, 04-17은 키워드 필터).
- 제목만 확인: L/exp_002(결과란만 확인); R/architecture, ccip_release_decoupling, control_smoothness_wobble, cruise_timeout_arming, curriculum_phase_convergence, detection_gate_vs_altitude, isaac_cruise_handoff_junsang, isaac_inertia_ctrl_mismatch, isaac_lab_experiment_workflow, isaac_lab_reward_tuning, isaac_lab_wandb_guide, isaac_model_intro_junsang, isaac_ppo_tuning_recommendations, isaac_v11_v13_design_guide_junsang, isaac_v18_curriculum_continuation_junsang, isaac_viz_tools_junsang, phase1_plan, phased_curriculum, reset_throughput_bottleneck, rtf_fps_analysis, sac_reward_density_junsang, system_overview; D/daily_2026-04-14, 04-23(인프라 위주로 판단), 07-03·07-06·07-07의 나머지 섹션.
- 열지 않음: D/_template.md. 08-01 이후 daily, sessions, errors, RL_Project_Log, training_history는 담당 범위 밖.
