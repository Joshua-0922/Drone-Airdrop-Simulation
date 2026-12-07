---
date: 2026-12-07
tags: [research, paper, revision, related-work, references, survey]
status: done
type: research
---

# 26. 관련 연구 확장 — 문헌 확인 기록과 초안 (r1)

관련: [[research/paper_revision/12_advisor_review_draft_r1]] · [[research/paper_revision/00_process]] · [[research/related_work_survey]] · [[research/paper_revision/10_advisor_memo_r1]] · [[research/external_baseline_candidates]]

> 2026-12-07 완료. 원고(`paper/`)는 고치지 않았다. 결론: 신규 12편(모두 본문 확인) + 기존 17편 = **29편** 추천(부트스트랩 `efron1993bootstrap`을 V-A에서 인용하면 30편). 원고 서술 중 원문과 다른 것 3건(2절).

## 0. 확인 방법

- arXiv 문헌은 `https://arxiv.org/pdf/<id>`를 내려받아 `pdftotext`로 본문을 읽고, 인용할 사실은 본문 문장을 찾아 확인했다(작업 디렉터리: 세션 scratchpad). 확인일은 모두 2026-12-07.
- arXiv가 아닌 문헌은 Unpaywall·Semantic Scholar로 오픈 액세스 위치를 찾고, 출판사 사이트가 자동 접근을 막으면 기관 저장소(NTNU NVA API, 저자 연구실 PDF, IOP 오픈 액세스)에서 받았다. 서지(권·호·쪽·DOI·저자)는 Crossref API로 대조했다. "바람 조건을 다루지 않는다"는 부재 진술은 pdftotext 본문에서 "wind" 문자열을 검색해 0건(또는 참고문헌 제목에만)인 경우에만 적었다.
- 확인 수준: **본문** = 본문 PDF/HTML에서 해당 사실을 문장 단위로 확인 / **초록** = 초록·서지만 확인 / **미확인**.

## 1. 후보 문헌 표

E = 기존 refs.bib 항목의 원문 재확인, N = 신규 후보. "문단"은 5절 초안의 문단 번호(1: 낙하·바람 추정·던지기, 2: 학습 비행 제어와 외란 적응, 3: 잔차 학습과 결과 기반 보정).

| # | 서지 | 확인 수준 | 원문에서 확인한 내용(우리와의 차이) | 문단 |
|---|---|---|---|---|
| E1 | Zhai, Raimondi, Ren, Geles, Armati, Xing, Scaramuzza, "Learning to Throw: Agile and Accurate Cable-Suspended Payload Delivery with a Quadrotor", arXiv:2606.27603 **v2 (2026-11-25), 머리글 "IEEE RA-L preprint version, accepted November 2026"** | 본문 | 하이브리드 시뮬레이터에서 학습한 PPO 정책이 CTBR과 낙하를 직접 출력, 1.5–2.5 m 표적에서 실기 평균 7.9–11.2 cm. 결론에서 가정 세 가지(지면 위 정지 표적, 고정 화물 질량, 낙하 후 무항력 탄도 예측)를 명시. **본문 전체에 "wind"라는 단어가 한 번도 나오지 않는다**(pdftotext 검색 0건). 기반 정책을 동결하지 않고 end-to-end로 학습 | 1 |
| E2 | Li, Chen, Lin, Ye, Lyu, "AeroThrow", arXiv:2507.13903v1 (저자 5명) | 본문 | 델타 팔 + 전자석, NMPC + 계층적 외란 보상(NDOB), 예측 상태로 낙하 시점 온라인 재평가. 원고 서술 "민감도를 낮추려 τ를 키우면 비행 속도가 줄어 목표 위에서 거의 정지하고 던지기가 놓기로 바뀐다"는 IV-A절 문장과 **일치**. "wind"는 참고문헌 [29](Yu 외의 DOB 바람 추정) 제목에만 나오고, 평가 조건에 바람은 없다. NDOB는 화물 질량 변화에 대한 외력 보상 용도 | 1 |
| E3 | Zeng, Song, Lee, Rodriguez, Funkhouser, "TossingBot", T-RO 2020 (arXiv:1903.11239v3) | 본문 | 잔차 δ는 탄도식이 낸 **낙하 속도 크기** $\lVert\hat v_{x,y}\rVert$에 더해진다. 정답 라벨은 $\bar\delta_i=\lVert v_{x,y}\rVert-\lVert\hat v_{x,y}\rVert_{\hat p}$, 즉 실제로 실행한 속도와 **실제 착지점 $\hat p$를 맞혔을 탄도 속도**의 차(IV절 "Training via self-supervision"). 원고의 "잔차를 실제 결과로 학습한다"는 맞지만, 정확히는 착지점을 탄도식으로 역산한 속도 공간의 라벨이다. 잡기 정책과 함께 학습(동결된 기반 정책 없음), 실내, 바람 없음 | 3 |
| N1 | Yu, Liang, Lyu, "DOB-based Wind Estimation of a UAV Using Its Onboard Sensor", IROS 2024, pp. 8126–8133 (arXiv:2409.01549) | 본문 | 비선형 외란 관측기로 추력·가속도·자세에서 외력을 추정하고, **풍동에서 미리 보정한 힘–상대기류 모델**로 3차원 바람을 구한다. 풍동에서 0–10 m/s, 평균 풍속 오차 0.11 m/s. 동적 비행 중에도 쓸 수 있다고 주장. 우리와 차이: 기체별 풍동 보정이 필요하고, 목적은 바람 측정이지 낙하 보정이 아님 | 2 |
| E4 | Foehn, Falanga, Kuppuswamy, Tedrake, Scaramuzza, RSS 2017 (roboticsproceedings.org/rss13/p30.pdf) | 본문 | MPCC 궤적 최적화로 케이블 화물을 흔들어 올린 뒤 놓는다. 놓은 뒤의 화물은 탄도 궤적으로 두고, 포물선과 표적 높이의 교점이 표적에서 $d_{max}=0.05$ m 안에 들도록 제약. 실험은 모션캡처 실내, 정지 초기 위치에서 약 1.5 m·2.0 m 던지기 각 10회. **"wind" 0건** | 1 |
| N2 | Shi, Shi, O'Connell, Yu, Azizzadenesheli, Anandkumar, Yue, Chung, "Neural Lander", ICRA 2019, pp. 9784–9790, doi:10.1109/ICRA.2019.8794351 (arXiv:1811.08027) | 본문 | 지면 효과로 생기는 미지 외력 $f_a$를 DNN으로 오프라인 학습(잔차 동역학의 시스템 식별)하고 비선형 제어기에 넣어 착륙. 스펙트럼 정규화로 립시츠 상수를 제한해 안정성을 보임. 우리와 차이: 잔차가 동역학(힘)에 있고 목적은 기체 추종 | 3 |
| N3 | Torrente, Kaufmann, Föhn, Scaramuzza, "Data-Driven MPC for Quadrotors", RA-L 6(2):3769–3776, 2021, doi:10.1109/LRA.2021.3061307 (arXiv:2102.05773) | 본문 | 공칭 모델의 잔차 동역학(공력 효과)을 가우시안 과정으로 학습해 MPC에 넣고, 고속 궤적 추종 오차를 최대 70% 줄였다고 보고. 우리와 차이: 잔차가 동역학에 있고 제어기를 다시 푼다 | 3 |
| N4 | Tal, Karaman, "Accurate Tracking of Aggressive Quadrotor Trajectories Using INDI and Differential Flatness", IEEE TCST 29(3):1203–1218, 2021, doi:10.1109/TCST.2020.3001117 (arXiv:1809.04048v2) | 본문 | INDI로 선·각가속도를 추종해 항력 등 외란을 측정 가속도로 상쇄하므로 공력 모델이 필요 없다고 주장. 최대 12.9 m/s, RMS 추종 오차 6.6 cm. 항력판 부착·로프 당김으로 강건성 시험. 우리와 차이: 기체 추종 오차를 줄일 뿐, 놓은 화물의 체공 중 표류는 다루지 않음 | 2 |
| N5 | Turcato, Giacomuzzo, Terreran, Allegro, Carli, Dalla Libera, "Data efficient Robotic Object Throwing with Model-Based Reinforcement Learning" (MC-PILOT), arXiv:2502.05595v1, 2025 (arXiv 페이지에 저널 정보 없음) | 본문 | Franka 팔의 던지기. 물체 자유 운동을 모션캡처로 측정해 GP 모델로 학습하고, 착지 위치만 비용으로 쓰는 정책 탐색. 투하 지연 분포는 실제 착지점과 모의 착지점의 거리를 줄이도록 추정. 실내, "wind" 0건. 우리와 차이: 착지 결과를 쓰지만 맞추는 대상이 물체 동역학 모델과 지연이고, 정책을 다시 최적화함 | 3 |
| (보류) | Belkhale 외, RA-L 6(2):1471–1478, 2021, doi:10.1109/LRA.2021.3057046 (arXiv:2004.11345) | 본문(초록·서론) | 케이블 화물을 붙인 뒤 수 초의 비행 자료로 동역학 모델을 메타학습으로 적응. 낙하·바람 조건 아님. 쪽수 한도로 추천에서 제외 | — |
| E5 | Mathisen, Grindheim, Johansen, IFAC-PapersOnLine 50(1):3566–3573, 2017 (기존 `mathisen2017approach`; 본문은 NTNU 저장소 수락본 `drop.pdf`) | 본문 | **고정익** 소형 무인기(X8)가 표적 상공을 선회한 뒤 접근해 놓는 문제. 바람 속도와 현재 상태로 CARP(계산 낙하점)를 2.5 Hz로 다시 계산하는 동적 방법을 정적 계산과 비교. 바람은 GNSS·IMU·피토관을 쓰는 칼만 필터로 추정(자세가 변해야 수렴). 비행 시험 80 m, 18 m/s, 바람 2–4 m/s, 낙하 9회. 원고의 "소형 무인기에 대해 접근 방법과 낙하 지점 계산이 제안" 서술과 **일치**. 다만 고정익이고 피토관(대기속도 측정)을 쓴다는 점을 원고가 밝히지 않음 | 1 |
| N6 | Mathisen, Leira, Helgesen, Gryte, Johansen, "Autonomous ballistic airdrop of objects from a small fixed-wing unmanned aerial vehicle", Autonomous Robots 44(5):859–875, 2020, doi:10.1007/s10514-020-09902-3 (CC BY, NTNU 저장소 `Mathisen.pdf`) | 본문 | 항력·바람을 넣은 낙하체 식(식 3–4)을 수치 적분해 낙하점을 계산하고, 자동조종장치(ArduPilot)의 바람 추정값과 1/7 거듭제곱 바람 단면을 쓴다. 바람을 거슬러 놓는다. X8, 고도 50 m, 18 m/s, 바람 1–8 m/s, 평균 착지 오차 5.5 m. 2017년 논문의 민감도로 바람 1 m/s 오차 → 약 0.1 m 표적 오차를 인용. 우리와 차이: 고정익·대기속도 센서, 학습 없음, 바람 추정 오차의 보정 경로 없음 | 1 |
| N7 | Meier, Hann, Skaloud, Garreau, "Wind Estimation with Multirotor UAVs", Atmosphere 13(4):551, 2022, doi:10.3390/atmos13040551 (CC BY, NTNU 저장소 PDF) | 본문 | 멀티로터 바람 추정 문헌 표(기울기: Neumann 2015 등, 칼만 필터, 시스템 식별, 기계학습)를 정리하고, 문헌의 세 한계(시뮬레이션·풍동 위주, 정지 비행 가정, 수직풍 미추정)를 지적. 기울기 방법은 정지 비행에서 기울기와 풍속의 상관을 쓴다. 추력 추정 + 항력–대기속도 모델(선형·이차)의 동역학 방법을 DJI Phantom 4로 야외 시험해, 정지 비행에서는 기울기 방법과 비슷하고 이동 비행에서도 추정 가능함을 보임. 우리와 차이: 목적이 기상 측정, 기체별 항력 모델 식별 필요 | 1·2 |
| N8 | Ma, Liu, Qu, Hutter, "Learning Accurate Whole-body Throwing with High-frequency Residual Policy and Pullback Tube Acceleration", IROS 2025, pp. 1771–1778, doi:10.1109/IROS60139.2025.11246279 (arXiv:2506.16986v3) | 본문 | 다리 달린 이동 매니퓰레이터의 던지기. 명목 정책을 학습한 뒤 **가중치를 동결**("we freeze its weights")하고, 400 Hz 잔차 정책이 팔 관절 위치 오프셋을 명목 행동에 더한다. 잔차는 명목 정책의 과제 보상(가속도로 수정한 위치·속도 참조) + 행동 크기 벌점으로 **강화학습**. 6 m 표적 평균 착지 오차 0.28 m. 실내·실외 던지기 있으나 바람 조건 평가는 없음("wind" 문자열은 모두 "window"). 우리와 차이: 잔차가 관절 명령에 있고 학습 목표가 끝점 추종 보상이지 착지 오차가 아님 | 3 |
| N9 | Molchanov, Chen, Hönig, Preiss, Ayanian, Sukhatme, "Sim-to-(Multi)-Real", IROS 2019, pp. 59–66, doi:10.1109/IROS40897.2019.8967695 (arXiv:1903.04628v2) | 본문 | 상태→모터 출력의 저수준 정책을 시뮬레이션에서 학습하고, 기체 모수를 명목값 주변·한계 내에서 무작위화해 여러 실기 쿼드로터로 옮김. 외란·던져 놓기 같은 초기 조건에 강건. 우리와 차이: 기체 안정화가 목적, 화물·바람 없음 | 2 |
| N10 | Tobin, Fong, Ray, Schneider, Zaremba, Abbeel, "Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World", IROS 2017, pp. 23–30, doi:10.1109/IROS.2017.8202133 (arXiv:1703.06907) | 본문 | 렌더링을 무작위화한 시뮬레이션 영상만으로 학습한 물체 위치 검출기가 실제 영상에서 1.5 cm 정확도. 동역학이 아니라 **시각** 무작위화. 쪽수가 빠듯하면 빼도 되는 후보(우선순위 낮음) | 2 |
| N11 | Liuswanto, Jenie, "Modelling and design of flight control for quadcopter in ballistic airdrop mission under wind perturbation", IOP Conf. Ser.: Mater. Sci. Eng. 1173:012064, 2021, doi:10.1088/1757-899X/1173/1/012064 (오픈 액세스 PDF) | 본문 | **쿼드로터** 낙하 임무를 MATLAB/Simulink로 모의. 표적 위에서 **정지 비행하며** 자세로 추력을 추정하고 항력 평형에서 풍속을 추정(식 34–37)한 뒤, 보정 위치로 이동해 **속도 0.1 m/s 미만에서** 놓는다. 고도 30 m, 40회 모의에서 평균 오차 0.57 m, 최대 1.62 m. 약풍에서 추정이 나빠 정확도가 낮다고 보고. 실기 없음. 우리와 차이: 정지 낙하, 학습 없음 → "바람 보정 정지 낙하" 팔의 출처 | 1 |
| N12 | Allison, Bai, Jayaraman, "Wind estimation using quadcopter motion: A machine learning approach", Aerospace Science and Technology 98:105699, 2020, doi:10.1016/j.ast.2020.105699 (본문은 arXiv:1907.05720v1로 확인) | 본문 | 바람 센서 없이 롤·피치·위치 이력을 LSTM에 넣어 **시뮬레이션의 참 바람을 정답으로** 회귀. Dryden 돌풍과 LES 대기경계층 바람으로 평가, 기울기 기반 바람 삼각형보다 평균·분산 오차가 작음. 학습 자료는 정지 비행(구간별 상수 바람), 직선 비행도 시험. 실기 없음. 우리와 차이: 정답이 바람(실기에서 얻을 수 없음)이고 낙하 보정에 쓰지 않음 → "추정 바람 보정" 팔(시뮬레이션 참 바람 레이블 회귀)의 출처 | 1·2 |
| N13 | Schoellig, Mueller, D'Andrea, "Optimization-based iterative learning for precise quadrocopter trajectory tracking", Autonomous Robots 33(1–2):103–127, 2012, doi:10.1007/s10514-012-9283-2 (저자 연구실 PDF) | 본문 | 같은 궤적을 반복 비행하며 이전 시도의 측정으로 **반복되는 외란**(주로 모델 오차)을 칼만 필터로 추정하고, 볼록 최적화로 피드포워드 입력을 갱신. ETH Flying Machine Arena 실기. 우리와 차이: 같은 과제의 반복을 전제하고 보정이 시간 신호(피드포워드)에 있음. 우리는 시나리오마다 다른 바람에서 한 번의 낙하이고, 보정은 상태의 함수로 예측 착지점에 더함 | 3 |
| E6 | O'Connell 외, Neural-Fly, Sci. Robot. 2022 (기존; arXiv:2205.06908) | 본문(초록·서론·실험 조건) | 오프라인에서 공력 표현(기저)을 학습하고 비행 중 합성 적응 법칙으로 선형 계수를 갱신. Caltech 풍동에서 최대 12.1 m/s 바람. 원고 서술("외란을 온라인 추정해 제어 입력 보정")과 **일치** | 2 |
| E7 | Huang 외, DATT, CoRL 2023 (기존; arXiv:2310.09053) | 본문(초록·서론·실험 조건) | 시뮬레이션에서 RL로 학습한 피드포워드–피드백–적응 정책, 실기에서는 L1 적응 외란 추정기를 붙임. Crazyflie 2.1, 비정상 바람장 + 판지 항력판. 원고 서술과 **일치** | 2 |
| E8 | Johannink 외, ICRA 2019 / Silver 외, arXiv 2018 (기존; arXiv:1812.03201, 1812.06298) | 본문(초록·서론) | 기존 제어기(Johannink: 손으로 설계한 피드백 제어, Silver: 손으로 설계한 정책·MPC)의 출력에 RL 잔차를 더함. 원고의 "해석 모델의 출력 위에 학습된 잔차" 서술은 Silver에는 정확하지 않음(초기 제어기가 해석 모델일 필요는 없음). "기존 제어기 위에"로 쓰면 둘 다 맞음 | 3 |

## 2. 기존 원고 서술과 원문의 대조

| # | 원고 위치 | 원고 서술 | 원문 확인 결과 | 판정·제안 |
|---|---|---|---|---|
| D1 | `01_introduction.tex:56` | "학습 기반 던지기 연구는 … 보였다\cite{zhai2026throw,li2026aerothrow}" | AeroThrow(arXiv v1)는 델타 팔 + NMPC + 계층적 외란 보상이며 **학습 요소가 없다**("learn"은 관련 연구 서술의 TossingBot·Ma 외에만 나온다) | **다름.** "모델 기반·학습 기반 던지기 연구는 …\cite{li2026aerothrow,zhai2026throw}"로 나누거나 AeroThrow를 "모델 예측 제어 기반"으로 따로 적는다 |
| D2 | `02_related_work.tex:23` | "\cite{zeng2020tossingbot}는 물리 모델이 낸 던지기 속도에 잔차를 더하고 잔차를 실제 결과로 학습한다" | 잔차는 탄도식이 낸 낙하 속도 크기에 더해지고, 정답은 **실제 착지점을 탄도식으로 역산한 속도**와 실행 속도의 차(E3). 잡기 정책과 함께 end-to-end로 학습 | **대체로 맞으나 부정확.** "실제 착지점을 탄도식으로 역산한 속도를 정답으로"로 고치면 우리(착지 오차를 미터 단위로 직접 정답)와의 차이가 오히려 분명해진다 |
| D3 | (r0 원고, 지금은 삭제) "선행 투척 연구는 바람 없는 조건에서만 평가했다" | — | Foehn 2017, TossingBot, AeroThrow v1, Zhai 2026 v2, Ma 2025, MC-PILOT 본문에 바람 조건이 없다(wind 0건, AeroThrow는 참고문헌 제목 1건). 그러나 **낙하 연구 전체로 넓히면 틀린다**: Mathisen 2017(실기 바람 2–4 m/s), Mathisen 2020(1–8 m/s), Liuswanto 2021(바람 모의)은 바람을 다룬다 | **범위를 한정하면 맞음.** "멀티로터·매니퓰레이터 던지기 연구는 본문에서 바람 조건을 다루지 않는다"로만 쓰고, 정밀 공중 낙하는 바람을 다룬다고 밝힌다 |
| D4 | `refs.bib` `zhai2026throw` | "게재 여부를 확인하지 못해 arXiv로만 인용" | arXiv v2(2026-11-25) 첫 쪽 머리글 "IEEE ROBOTICS AND AUTOMATION LETTERS. PREPRINT VERSION. ACCEPTED NOVEMBER, 2026". 저자 7명 일치. DOI·권·쪽 미발급 | 서지 자체는 맞음. 주석을 "RA-L 수락(arXiv v2 머리글), DOI 미발급"으로 갱신하고, 인용은 arXiv:2606.27603v2로 유지 |
| D5 | `refs.bib` `li2026aerothrow` | 저자 6명(Pan 포함), RA-L 11(3):2794–2801 | Crossref가 6명·같은 권호쪽을 확인. arXiv v1은 5명 | 서지 맞음. 인용 내용은 v1로만 확인했다는 주석 유지 |
| D6 | `02_related_work.tex:10`, `01_introduction.tex:55` | 소형 무인기의 접근 방법과 낙하 지점 계산\cite{mathisen2017approach} | 원문과 일치. 다만 **고정익**이고 바람 추정에 **피토관**을 쓴다 | 맞음. 문단 1 초안에서 "고정익, 대기속도 센서"를 조건으로 적어 우리(쿼드로터, 바람 미측정)와 구분 |
| D7 | `02_related_work.tex:19` | "이 방법들은 제어 공간에서 적응해 **기체의** 추종 오차를 줄인다" | Neural-Fly·DATT는 쿼드로터이나, 같은 문장이 묶는 Peng 외(매니퓰레이터)와 RMA(보행 로봇, 제목 기준)는 기체가 아니다 | 표현 문제. "로봇의 추종 오차" 또는 Neural-Fly·DATT에만 걸리게 문장을 나눈다 |

## 3. 최종 추천 (29편 = 기존 17 + 신규 12)

신규는 모두 1절 표에서 **본문** 확인한 것만 넣었다. 제외: Tobin 2017(시각 무작위화, 과제와 멀다), Belkhale 2021(쪽수), Neumann 2015·Yang & Jeon 2019·Yakimenko 2016·Cao 2025·Liu & Billard 2024(본문을 열지 못함, 6절).

| 문단 | 기존(17 중 관련 연구 절) | 신규(12) |
|---|---|---|
| 1 낙하·바람 추정·던지기 | mathisen2017approach, foehn2017fast, li2026aerothrow, zhai2026throw | mathisen2020ballistic, meier2022wind, yu2024dobwind, allison2020wind, liuswanto2021airdrop |
| 2 학습 비행 제어·외란 적응 | oconnell2022neuralfly, huang2023datt, peng2018dynrand, kumar2021rma, cho2014gru | molchanov2019sim2multi, tal2021indi |
| 3 잔차 학습·결과 기반 보정 | zeng2020tossingbot, johannink2019residual, silver2018residual | shi2019neurallander, torrente2021datadriven, ma2025throwing, schoellig2012ilc, turcato2025mcpilot |
| 다른 절(변경 없음) | schulman2017ppo, rudin2022rslrl, mittal2023orbit, meier2015px4, koenig2004gazebo | — |

V-A 기준선 팔과의 연결(12번 II-1 필수 항목): 추정 바람 보정 팔 → `allison2020wind`(시뮬레이션 참 바람 레이블 회귀), 바람 인지 규칙 통과 팔 → `mathisen2020ballistic`(항력·바람 탄도식) + `meier2022wind`·`yu2024dobwind`(멀티로터 바람 추정), 바람 보정 정지 낙하 팔 → `liuswanto2021airdrop`, NMPC 팔 → `li2026aerothrow`.

## 4. BibTeX (refs.bib에 추가할 12편)

```bibtex
% 아래 12편은 2026-12-07 Crossref로 서지를, 본문 PDF로 인용 내용을 확인했다
% (notes/research/paper_revision/26_related_work_expansion.md 1절).

% 본문은 arXiv:2409.01549로 확인.
@inproceedings{yu2024dobwind,
  author    = {Yu, Haowen and Liang, Xianqi and Lyu, Ximin},
  title     = {{DOB}-based Wind Estimation of a {UAV} Using Its Onboard Sensor},
  booktitle = {2024 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)},
  pages     = {8126--8133},
  year      = {2024},
  doi       = {10.1109/IROS58592.2024.10801906}
}

% 본문은 NTNU 저장소의 출판본(CC BY)으로 확인.
@article{mathisen2020ballistic,
  author  = {Mathisen, Siri Gulaker and Leira, Frederik Stendahl and Helgesen, H{\aa}kon Hagen and Gryte, Kristoffer and Johansen, Tor Arne},
  title   = {Autonomous ballistic airdrop of objects from a small fixed-wing unmanned aerial vehicle},
  journal = {Autonomous Robots},
  volume  = {44},
  number  = {5},
  pages   = {859--875},
  year    = {2020},
  doi     = {10.1007/s10514-020-09902-3}
}

@article{meier2022wind,
  author  = {Meier, Kilian and Hann, Richard and Skaloud, Jan and Garreau, Arthur},
  title   = {Wind Estimation with Multirotor {UAVs}},
  journal = {Atmosphere},
  volume  = {13},
  number  = {4},
  pages   = {551},
  year    = {2022},
  doi     = {10.3390/atmos13040551}
}

@inproceedings{liuswanto2021airdrop,
  author    = {Liuswanto, C. and Jenie, Y. I.},
  title     = {Modelling and design of flight control for quadcopter in ballistic airdrop mission under wind perturbation},
  booktitle = {IOP Conference Series: Materials Science and Engineering},
  volume    = {1173},
  pages     = {012064},
  year      = {2021},
  doi       = {10.1088/1757-899X/1173/1/012064}
}

% 본문은 arXiv:1907.05720v1로 확인.
@article{allison2020wind,
  author  = {Allison, Sam and Bai, He and Jayaraman, Balaji},
  title   = {Wind estimation using quadcopter motion: A machine learning approach},
  journal = {Aerospace Science and Technology},
  volume  = {98},
  pages   = {105699},
  year    = {2020},
  doi     = {10.1016/j.ast.2020.105699}
}

% 본문은 arXiv:1809.04048v2로 확인.
@article{tal2021indi,
  author  = {Tal, Ezra and Karaman, Sertac},
  title   = {Accurate Tracking of Aggressive Quadrotor Trajectories Using Incremental Nonlinear Dynamic Inversion and Differential Flatness},
  journal = {IEEE Transactions on Control Systems Technology},
  volume  = {29},
  number  = {3},
  pages   = {1203--1218},
  year    = {2021},
  doi     = {10.1109/TCST.2020.3001117}
}

% 본문은 arXiv:1903.04628v2로 확인.
@inproceedings{molchanov2019sim2multi,
  author    = {Molchanov, Artem and Chen, Tao and H{\"o}nig, Wolfgang and Preiss, James A. and Ayanian, Nora and Sukhatme, Gaurav S.},
  title     = {Sim-to-(Multi)-Real: Transfer of Low-Level Robust Control Policies to Multiple Quadrotors},
  booktitle = {2019 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)},
  pages     = {59--66},
  year      = {2019},
  doi       = {10.1109/IROS40897.2019.8967695}
}

% 본문은 arXiv:1811.08027로 확인.
@inproceedings{shi2019neurallander,
  author    = {Shi, Guanya and Shi, Xichen and O'Connell, Michael and Yu, Rose and Azizzadenesheli, Kamyar and Anandkumar, Animashree and Yue, Yisong and Chung, Soon-Jo},
  title     = {Neural Lander: Stable Drone Landing Control Using Learned Dynamics},
  booktitle = {2019 International Conference on Robotics and Automation (ICRA)},
  pages     = {9784--9790},
  year      = {2019},
  doi       = {10.1109/ICRA.2019.8794351}
}

% 본문은 arXiv:2102.05773으로 확인.
@article{torrente2021datadriven,
  author  = {Torrente, Guillem and Kaufmann, Elia and F{\"o}hn, Philipp and Scaramuzza, Davide},
  title   = {Data-Driven {MPC} for Quadrotors},
  journal = {IEEE Robotics and Automation Letters},
  volume  = {6},
  number  = {2},
  pages   = {3769--3776},
  year    = {2021},
  doi     = {10.1109/LRA.2021.3061307}
}

% 본문은 arXiv:2506.16986v3으로 확인.
@inproceedings{ma2025throwing,
  author    = {Ma, Yuntao and Liu, Yang and Qu, Kaixian and Hutter, Marco},
  title     = {Learning Accurate Whole-body Throwing with High-frequency Residual Policy and Pullback Tube Acceleration},
  booktitle = {2025 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)},
  pages     = {1771--1778},
  year      = {2025},
  doi       = {10.1109/IROS60139.2025.11246279}
}

% 본문은 저자 연구실(dynsyslab.org)의 PDF로 확인.
@article{schoellig2012ilc,
  author  = {Schoellig, Angela P. and Mueller, Fabian L. and D'Andrea, Raffaello},
  title   = {Optimization-based iterative learning for precise quadrocopter trajectory tracking},
  journal = {Autonomous Robots},
  volume  = {33},
  number  = {1--2},
  pages   = {103--127},
  year    = {2012},
  doi     = {10.1007/s10514-012-9283-2}
}

% arXiv 페이지에 저널 정보 없음(2026-12-07). 게재되면 갱신.
@misc{turcato2025mcpilot,
  author       = {Turcato, Niccol{\`o} and Giacomuzzo, Giulio and Terreran, Matteo and Allegro, Davide and Carli, Ruggero and Dalla Libera, Alberto},
  title        = {Data efficient Robotic Object Throwing with Model-Based Reinforcement Learning},
  howpublished = {arXiv:2502.05595},
  year         = {2025}
}
```

서지 대조: 12편 모두 Crossref의 저자·권·호·쪽과 일치(`schoellig2012ilc` 호 1–2, `yu2024dobwind` 저자명 Haowen·Xianqi 포함). `turcato2025mcpilot`만 Crossref 기록이 없어 arXiv로 둔다.

## 5. 관련 연구 절 한국어 초안 (세 문단, 약 0.55쪽)

```latex
\section{관련 연구}
\label{sec:related}

\textbf{정밀 공중 낙하, 바람 추정, 던지기.}
정밀 공중 낙하에서는 바람 추정값을 항력이 있는 낙하체 운동식에 넣어 낙하 지점을 계산한다.
소형 고정익 무인기에서는 GNSS, IMU, 피토관으로 추정한 바람으로 낙하 지점을 비행 중에 다시 계산하는 접근 방법이 제안되었고\cite{mathisen2017approach}, 자동조종장치의 바람 추정값을 쓴 비행 시험에서 고도 50~m, 속도 18~m/s, 바람 1--8~m/s 조건의 평균 착지 오차 5.5~m가 보고되었다\cite{mathisen2020ballistic}.
대기속도 센서가 없는 멀티로터는 기울기나 추력·항력 모델\cite{meier2022wind}, 외란 관측기\cite{yu2024dobwind}, 시뮬레이션의 참 바람을 정답으로 학습한 회귀\cite{allison2020wind}로 바람을 추정하며, 쿼드로터가 목표 위에서 정지해 바람을 추정한 뒤 낙하하는 모의 연구도 있다\cite{liuswanto2021airdrop}.
멀티로터의 던지기는 케이블 화물의 궤적 최적화\cite{foehn2017fast}, 공중 매니퓰레이터와 비선형 모델 예측 제어의 낙하 시점 재평가\cite{li2026aerothrow}, 강화학습 정책\cite{zhai2026throw}으로 연구되었다. 세 연구는 모션캡처 상태 추정을 쓰고 본문에서 바람 조건을 다루지 않으며, \cite{zhai2026throw}는 정지 목표, 고정된 화물 특성, 항력 없는 낙하 예측을 가정으로 밝혔다.
본 논문은 바람을 측정하지 않는 쿼드로터가 순항 속도로 지나가며 낙하하는 과제에서, 바람을 명시적으로 추정하지 않고 착지 오차를 직접 줄이는 경로를 다룬다.

\textbf{학습 기반 비행 제어와 외란 적응.}
시뮬레이션에서 학습한 쿼드로터 정책은 동역학 무작위화로 여러 실기에 옮겨졌다\cite{molchanov2019sim2multi}.
바람 속 궤적 추종에서는 오프라인에서 학습한 공력 표현의 계수를 비행 중에 갱신하거나\cite{oconnell2022neuralfly}, 강화학습 정책에 적응 외란 추정기를 붙이거나\cite{huang2023datt}, 측정 가속도로 외란을 상쇄한다\cite{tal2021indi}.
관측되지 않는 요인을 상태와 행동의 이력에서 추정하는 방식으로는 동역학을 무작위화한 시뮬레이션에서 기억을 가진 정책을 학습하는 방법\cite{peng2018dynrand}과 최근 이력에서 환경 요인의 추정값을 내는 적응 모듈\cite{kumar2021rma}이 있다.
이 방법들은 비행 중 기체에 작용하는 외란을 제어 입력에서 보상해 추종 오차를 줄인다.
낙하한 화물의 착지점은 체공 중의 바람에도 달려 있어 기체가 정확히 추종해도 착지 오차가 남으므로, 본 논문은 보정을 예측 착지점에 두고 이력 기반 추정기(GRU\cite{cho2014gru})를 같은 정답과 주입 경로 안의 비교 대상으로 둔다.

\textbf{잔차 학습과 결과 기반 보정.}
공칭 모델이나 기존 제어기 위에 학습된 잔차를 더하는 방식은 동역학, 제어 명령, 던지기 변수에서 쓰였다.
동역학 잔차는 지면 효과의 외력\cite{shi2019neurallander}이나 고속 비행의 공력 효과\cite{torrente2021datadriven}를 학습해 제어기에 넣는다. 제어 명령 잔차는 기존 제어기 위에서 강화학습으로 학습되며\cite{johannink2019residual,silver2018residual}, \cite{ma2025throwing}는 가중치를 동결한 던지기 정책 위에 관절 명령 잔차를 추종 보상으로 학습했다.
결과 측정으로 보정하는 방법으로는 같은 궤적의 반복 비행에서 반복되는 외란을 추정해 피드포워드 입력을 고치는 반복 학습 제어\cite{schoellig2012ilc}와, 측정한 물체 궤적과 착지점으로 물체 모델과 낙하 지연을 맞춘 뒤 정책을 다시 최적화하는 던지기 학습\cite{turcato2025mcpilot}이 있다.
가장 가까운 \cite{zeng2020tossingbot}는 탄도식이 낸 던지기 속도에 잔차를 더하고, 실제 착지점을 탄도식으로 역산한 속도를 정답으로 잡기 정책과 함께 학습한다.
본 논문의 잔차는 제어 명령이나 동역학이 아니라 동결한 비행 정책이 관측하는 예측 착지점에 더해지고, 정답은 그 정책이 바람 속에서 단독으로 비행해 남긴 착지 오차이다.
```

분량 점검: 문장 수 6/5/6. 원고 현재 판(0.4쪽, 17편)보다 한 문단당 2문장가량 늘어 약 0.55–0.6쪽으로 추정. 줄여야 하면 문단 2의 Molchanov 문장과 문단 3의 반복 학습 제어 문장을 먼저 뺀다(두 편 빠지면 27편).

작성 규칙 점검: "처음/유일" 표현 없음. 부재 진술은 D3에서 확인한 범위(세 던지기 연구의 본문)로 한정. 수치는 모두 1절 표의 원문 확인값. 12번 II-3 권고대로 셋째 문단 끝에 기여 문장(제거 실험 언급)을 두지 않았다.

## 6. 서론에서 쓸 빈틈 서술 문장

1. 멀티로터의 던지기와 낙하 연구\cite{foehn2017fast,li2026aerothrow,zhai2026throw}는 모션캡처 환경에서 수 m 거리의 목표를 다루었고, 조사한 범위에서 이 계열이 바람 조건을 평가한 것은 찾지 못했다.
2. 바람을 고려한 정밀 낙하\cite{mathisen2017approach,mathisen2020ballistic,liuswanto2021airdrop}는 대기속도 센서나 정지 비행 중의 바람 추정에 기대며, 학습된 비행 정책이 지나가며 낙하할 때 바람 추정 없이 착지점을 보정한 연구는 조사한 범위에서 찾지 못했다.
3. 학습 잔차는 주로 제어 명령, 던지기 속도, 동역학에 더해졌고\cite{zeng2020tossingbot,ma2025throwing,torrente2021datadriven}, 동결한 정책이 실제로 남긴 착지 오차를 정답으로 삼아 예측 착지점에 더한 경우는 조사한 범위에서 찾지 못했다.

## 7. 열지 못했거나 넣지 않은 문헌

| 문헌 | 상태 | 이유 |
|---|---|---|
| Neumann & Bartholmai 2015 (기울기 기반 바람 추정) | 미확인 | 출판사 본문을 열지 못함. Meier 2022의 문헌 표로만 존재를 확인 → 인용하지 않음 |
| Yang & Jeon, JGCD 2019 (정밀 낙하 바람장 추정) | 미확인 | 본문 미확보 |
| Yakimenko 2016 (낙하산 정밀 배송 단행본) | 미확인 | 단행본 |
| Cao, Fang, Liang, T-ASE 2025 (시간 최적 던지기) | 미확인 | 본문 미확보 |
| Liu & Billard, T-RO 2024 (Tube Acceleration) | 초록 | EPFL 기록의 초록만 확인 |
| PX4 EKF2 항력 융합 | 문서 | 논문이 아님. 필요하면 V-A에서 소프트웨어 문서로 각주 처리 |
| Tobin 2017 | 본문 | 시각 무작위화라 과제와 거리가 멀어 제외 |
| Belkhale 2021 | 본문(초록·서론) | 쪽수 한도로 제외 |
| chen2025simpleflight, kaufmann2023swift | bib에만 있음 | 원고가 인용하지 않으며 이번에 본문 재확인하지 않음 |
