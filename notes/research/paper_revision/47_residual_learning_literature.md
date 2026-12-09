---
date: 2026-12-09
tags: [literature, residual-learning, related-work, novelty, paper-revision]
status: draft
type: research
---

# 잔차 학습 문헌 조사: "관측(예측 착지점)에 들어가는 지도학습 잔차"의 새로움 점검

조사 대상 방법(이하 RMR): 동결된 PPO 비행 정책 L0가 "예측 착지점 − 목표 지점" 채널을 관측한다. L0가 실제로 남긴 착지 오차를 정답으로 작은 MLP를 지도학습하고, 그 출력을 행동이 아니라 L0가 보는 예측 착지점에 더한다. 정책은 재학습하지 않으며 착지 기록은 약 1950회이다.

검색 방법: 웹 검색으로 제목·저자·연도·식별자를 확인했다. 전문을 읽지 않은 것은 "초록만 확인" 또는 "검색 스니펫만 확인"으로 표시했다. 전문은 한 편도 읽지 않았다. 따라서 아래의 "잔차가 어디에 들어가는가"는 초록과 검색 요약에 근거한 판단이며, 인용 전에 전문 확인이 필요하다.

## 1. 요약 결론

1. 가장 가까운 선행 연구는 (a) TossingBot (zeng2020tossingbot)의 residual physics, (b) Aboaf-Drucker-Atkeson (1989)의 task-level learning, (c) 던지기 로봇의 반복학습제어(Miyashita 등, 2009/2010), (d) learning reference governor 계열(Ayubirad-Ossareh 2025 등), (e) DSRL (Wagenmaker 2025)이다. 이 가운데 (a)–(c)는 "과제 결과 오차를 정답으로 다음 시도의 보정량을 학습한다"는 점에서 RMR의 학습 신호와 같고, (d)는 "고정된 폐루프의 기준 입력을 바꾼다"는 점에서 개입 위치와 같고, (e)는 "동결 정책을 바꾸지 않고 입력 쪽에서 유도한다"는 점에서 구조가 같다.
2. 차이는 조합에 있다. TossingBot의 잔차는 물리 컨트롤러의 출력(릴리스 속도)에 더해지고 종단 학습된다. 반복학습제어는 한 과제의 기준 궤적을 시도마다 고치며 정책이 없다. 기준 통제기(reference governor)는 제약 만족이 목적이고 보정량은 제약에서 나온다. RMR은 학습된 신경망 정책의 관측 채널에 과제 공간 예측량의 오차를 지도학습으로 더한다.
3. 말할 수 있는 범위: "잔차를 행동 공간이 아니라 동결 정책의 관측(예측 착지점)에 넣고, 정책 실제 착지 오차를 정답으로 지도학습하는 방식"을 드론 낙하 문제에서 제시하고 평가했다. 선행 연구 조사 범위 안에서 같은 구성을 찾지 못했다고 쓸 수 있다.
4. 말하면 안 되는 범위: "잔차를 행동이 아닌 곳에 넣은 최초", "오차를 정답으로 하는 지도학습 보정의 최초", "재학습 없는 정책 적응의 최초". 각각 TossingBot·ILC·reference governor·RMA/DSRL 계열이 선행한다. "학습 목표 설정값 보정" 일반을 새롭다고 주장해서도 안 된다.
5. 방어 가능한 서술은 "새로운 잔차 학습 패러다임"이 아니라 "기존 잔차 학습의 결합 위치를 바꾼 구체적 구성"이다. 이 조사에서는 같은 구성을 찾지 못했을 뿐, 없다고 증명하지는 못했다(5절 참조).

## 2. 분류표

bib 키가 있는 항목은 키를 적었다. 판정: 전문 아님은 모두 "초록/스니펫"이다.

| 연구 | 연도·학회 | 잔차/보정이 들어가는 곳 | 학습 방식 | 기반 제어기/정책 재학습 | 이 논문과의 차이 |
|---|---|---|---|---|---|
| Residual Policy Learning, Silver et al. (silver2018residual) | 2018, arXiv 1812.06298 | 행동(기반 정책 출력에 합산) | 모델 프리 RL | 기반 제어기 고정, 잔차만 학습 | 잔차 위치가 행동이다. 학습이 RL이다 |
| Residual RL for Robot Control, Johannink et al. (johannink2019residual) | 2019, ICRA | 제어 명령(고전 피드백 제어기 출력에 합산) | RL | 기반 제어기 고정 | 같음 |
| ProxFly, Zhang-Zhang-Mueller | 2025, ICRA (arXiv 2409.13193) | 상위 명령(추력, 몸체 각속도)에 합산 | 잔차 RL | 캐스케이드 제어기 고정 | 드론 사례. 행동 공간 잔차 |
| TossingBot, Zeng et al. (zeng2020tossingbot) | 2020, T-RO (RSS 2019 확장), arXiv 1903.11239 | 물리 기반 릴리스 속도 추정치에 합산 | 던지기 결과(착지 성공)로 종단 학습 | 물리 컨트롤러 고정, 신경망 잔차 학습 | 잔차가 물리 모델의 출력(제어 변수)에 들어간다. 정책 관측에는 들어가지 않는다 |
| Task-level robot learning, Aboaf-Drucker-Atkeson | 1989, ICRA | 과제 수준 명령(타구 조정), 다항식 곡면으로 오차 보정 | 시도 결과 오차에서 회귀 | 로봇 제어 고정 | 신경망 정책이 아니다. 입력 쪽이 아닌 명령 보정. 기억할 선행 연구 (초록/스니펫) |
| 던지기 반복학습제어, Miyashita-Yamawaki-Yashima | 2009 ICRA, 2010 AIM | 던지기 동작 기준(virtual goal 등) | 시도 간 반복 갱신 | 기존 제어 고정 | 시도 간 갱신. 학습된 정책과 일반화 모델이 없다 (초록/스니펫) |
| ILC for quadrotor, Schoellig et al. (schoellig2012ilc) | 2012, 학술지 | 입력 궤적/기준 궤적 | 반복 학습 | 기반 제어기 고정 | 같은 궤적 반복이 전제. 신경망 아님 |
| Learning reference governor / ML-based RG, Ayubirad-Ossareh | 2025, IEEE T-CST (arXiv 2410.03894) | 폐루프 시스템의 기준 입력 | 지도학습(신경망이 RG 출력 근사) | 안정화된 폐루프 고정 | 목적이 제약 만족. 학습 신호가 오차가 아니라 RG 출력. (초록만 확인) |
| Neural Lander, Shi et al. (shi2019neurallander) | 2019, ICRA | 동역학 모델의 잔차 힘 | 지도학습 | 제어기가 학습 모델 사용 | 잔차가 동역학 항. bib에 있으나 이번 검색에서 재확인하지 않음 |
| Neural-Fly, O'Connell et al. (oconnell2022neuralfly) | 2022, Science Robotics, 10.1126/scirobotics.abm6597 | 공기역학 잔차 모델(제어기 보상에 사용) | 오프라인 메타학습 + 온라인 적응 | 기반 제어기 고정 | 동역학 잔차. 정책 관측이 아님 |
| Data-Driven MPC for Quadrotors, Torrente et al. (torrente2021datadriven) | 2021, RA-L (arXiv 2102.05773) | 공칭 동역학 모델의 잔차(GP) | 지도학습 | MPC 구조 고정 | 동역학 잔차 (초록만 확인) |
| RMA, Kumar et al. (kumar2021rma) | 2021, RSS, arXiv 2107.04034 | 정책 입력에 환경 인자 외부 벡터(추정 잠재) | 기반 정책은 RL, 어댑테이션 모듈은 이력으로 지도학습 | 기반 정책이 잠재 벡터를 입력으로 받도록 학습되어 있음 | 정책이 외부 인자 입력을 받도록 사전 학습되어야 한다. 입력은 환경 인자이지 과제 공간 예측량이 아니다 |
| DSRL, Wagenmaker et al. | 2025, CoRL (arXiv 2506.15799) | 동결 확산 정책의 잠재 노이즈 입력 | RL | 확산 정책 동결 | 입력 측 유도의 선례. 관측이 아니라 노이즈 공간이고 RL이다 (초록/스니펫) |
| Learning to Throw, Zhai et al. (zhai2026throw) | 2026, arXiv 2606.27603 | 정책이 직접 CTBR 명령 | RL | 해당 없음 | 드론 낙하 과제의 경쟁 방법. 잔차 방식 아님 |
| Learning Accurate Whole-body Throwing with High-frequency Residual Policy (ma2025throwing) | 2025 | 행동(고주파 잔차 정책) | RL | 기반 정책 고정 | 던지기에서 행동 공간 잔차 |

## 3. 질문별 상세

### 3.1 행동 공간 잔차

- Silver et al. (silver2018residual)과 Johannink et al. (johannink2019residual)는 둘 다 2018년 12월에 arXiv에 올라온 동시기 연구다. 전자는 비미분 가능 기반 정책에 신경망 잔차를 더해 RL로 학습한다(MuJoCo 6개 과제, 초록 확인). 후자는 고전 피드백 제어기에 RL 잔차를 더한 실로봇 블록 조립이다(ICRA 2019, DOI 10.1109/ICRA.2019.8794127, 초록 확인). 둘 다 "잔차는 행동에 합산, 학습은 RL"이다. 기존 정의에 비추면 RMR은 이 정의에서 벗어나므로 "잔차 학습의 새 방식"이라는 문구는 이 정의를 기준으로 하면 옳지만, 용어를 "residual"로 쓰는 것 자체는 선행 연구와 같은 용법이다.
- 드론: ProxFly(Zhang, Zhang, Mueller, ICRA 2025, arXiv 2409.13193)는 캐스케이드 제어기 위에 상위 명령(추력·각속도) 잔차를 RL로 학습한다(초록/요약 확인). Neural Lander·Neural-Fly·Data-Driven MPC는 잔차가 동역학 모델 쪽이다.
- 정리: 드론에서도 잔차는 행동 또는 동역학 항에 들어간다. 관측에 넣는 사례는 이번 검색에서 찾지 못했다.

### 3.2 행동 공간이 아닌 곳의 잔차·보정

가장 중요한 부분이다. 다섯 갈래로 나눴다.

(a) TossingBot (zeng2020tossingbot). 던질 물체를 집어 던지는 로봇이다. 물리 모델 기반 컨트롤러가 릴리스 속도 v̂를 계산하고 신경망이 잔차 δ를 학습해 합산한다. 학습 신호는 던진 결과가 상자에 들어갔는지 여부이며 종단 학습된다. 요점은 "물리 모델 예측의 오차를 학습으로 보정한다"는 것으로, 예측량의 오차를 학습한다는 발상은 RMR과 같다. 다른 점: (i) 보정이 컨트롤러의 출력(릴리스 속도)에 들어가고, 정책의 관측으로 들어가지 않는다. (ii) 잔차를 던지기 결과로 종단 학습한다. RMR은 정책 착지 오차를 회귀 정답으로 하는 지도학습이다. (iii) 물리 모델이 있고 그 출력이 제어 변수다. RMR은 학습된 정책이 관측한 예측 착지점이 보정 대상이다. 이 점이 RMR의 가장 가까운 선행 연구이므로 관련 연구에서 반드시 대조해야 한다.

(b) 시도 결과 오차를 정답으로 하는 보정. Aboaf-Drucker-Atkeson(1989 ICRA)은 공 오차를 다항식 곡면으로 맞추어 타구 명령을 정정한다(초록/스니펫 확인). Miyashita 등(2009 ICRA, 2010 AIM)은 던지기에서 시도마다 보정하는 반복학습제어를 제안한다(스니펫 확인). Schoellig 등(schoellig2012ilc)은 쿼드로터 궤적 추종에 반복학습을 쓴다. 이들은 "과제 결과 오차를 다음 시도의 보정으로 쓴다"는 선례다. RMR의 학습 신호는 이 계열과 같은 종류이므로 "결과 오차를 정답으로 쓴다"는 점은 새롭지 않다. 다른 점은 (i) 단일 과제의 반복 수정이 아니라 관측으로부터 보정을 예측하는 일반화 모델이라는 점, (ii) 신경망 정책이 있다는 점이다.

(c) 기준/목표를 학습으로 바꾸는 계열. Learning reference governor는 안정화된 폐루프의 기준 입력을 수정한다. Ayubirad-Ossareh (arXiv 2410.03894, IEEE T-CST 2025)는 신경망으로 prediction-based RG의 출력을 근사하고 제약 위반 시 민감도 기반 조정을 더한다(초록 확인). 구조는 "고정된 안쪽 루프에 들어가는 기준을 바꾼다"로 RMR과 닮았다. 다른 점은 목적(제약)과 학습 신호(RG 출력)이다. 또 다른 갈래로 learning-based reference modification이 있으나 이번 검색에서는 구체적 논문을 확인하지 못했다(5절).

(d) 동결된 정책의 입력·관측을 바꾸는 계열. DSRL (arXiv 2506.15799)은 동결 확산 정책의 잠재 노이즈 공간에서 RL을 돌려 정책을 바꾸지 않고 유도한다(초록/스니펫). 논문 스스로 "입력 관측이나 프롬프트를 바꾸는 것"을 향후 방향으로 언급했다고 검색 요약에 나왔다(원문 확인 필요). 이는 관측 공간 유도가 열린 방향이라는 증거이지만, 동시에 "동결 정책을 입력 쪽에서 유도한다"는 개념 자체는 새롭지 않다는 근거이기도 하다. 그 밖에 Warp RL(NeurIPS 2026 목록, 출력 쪽), Reverse Action Transformation(arXiv 2302.04013, Semage 등, 초록만 확인, 변환 위치 불명)이 검색에 나왔으나 위치와 세부를 확인하지 못해 비교 근거로 쓰지 않는다.

(e) 모델 예측 오차의 지도학습 보정. Neural Lander, Neural-Fly, Data-Driven MPC, "Learning on the Fly" 계열은 잔차를 동역학 모델에 넣는다. TossingBot과 달리 과제 결과가 아니라 상태 전이 오차를 학습한다. RMR은 동역학이 아니라 결과 예측(착지점) 수준의 잔차다.

관측에 넣는다는 점의 정당화 측면에서 구분이 필요하다. 이 논문의 L0는 예측 착지 오차를 채널로 받도록 처음부터 학습되어 있으므로, 이 채널에 보정된 값을 넣는 것은 정책의 학습 시 입력 분포와 같은 의미(예측 착지 오차)를 갖는다. RMA처럼 정책이 처음부터 보조 입력을 받도록 설계된 경우와 비슷하지만, 보조 입력은 환경 인자가 아니라 이미 정책에 있던 채널의 보정이라는 점이 다르다.

### 3.3 적응 모듈 계열

- RMA (kumar2021rma): 기반 정책이 환경 인자 벡터를 입력으로 받도록 RL로 학습되고, 어댑테이션 모듈이 최근 상태·행동 이력으로 그 벡터를 지도학습으로 추정한다. 배치 시 기반 정책은 고정되고 모듈만 이력으로 갱신된다. 기반 정책 재학습은 필요 없다(어댑테이션 모듈 학습 후). 이 점은 RMR과 같다.
- 다른 점: (i) RMA의 기반 정책은 환경 인자 입력을 가지고 학습 단계에서 특권 정보를 사용한다. RMR의 L0는 보조 입력이 없다. (ii) RMA는 시뮬레이션에서 인자를 알아야 어댑테이션 모듈을 학습할 수 있다. RMR은 정책이 남긴 착지 오차만 있으면 된다. (iii) RMA의 입력은 잠재 벡터이고 RMR의 입력은 과제 공간 예측량이다.
- 따라서 RMR을 "이력 기반 적응의 한 종류"로 읽는 심사자가 있을 수 있으며, 에피소드 누적 평균을 입력으로 쓰는 점이 그 읽기를 강화한다. RMA를 대비 항목으로 명시하는 편이 안전하다. 이 저장소의 history-adaptive baseline 노트(proposal_history_adaptive_baseline.md)와 연결된다.

### 3.4 드론 페이로드 낙하/배송의 학습 기반 보정

- 확인한 것: Zhai 등 Learning to Throw (zhai2026throw, 케이블 현수 페이로드 직접 RL), AeroThrow (li2026aerothrow, 릴리스 타이밍), Mathisen 등 (mathisen2017approach, mathisen2020ballistic, 고정익 낙하와 바람 보정, 규칙/모델 기반), Sineglazov 등 (sineglazov2024fpv, 바람과 위치 보정 알고리즘, 규칙 기반), Allison 등 (allison2020wind, 쿼드로터 움직임으로 바람 추정에 머신러닝), Liuswanto 등 (liuswanto2021airdrop). 모두 bib에 있다.
- 검색에서 별도로 나온 것: 바람 인지 RL 제어(WA-TD3, IJCAI 2026 등)와 RoVerFly(arXiv 2509.11149, 페이로드 구성 일반화). 낙하와 직접 관련은 없다. 스니펫만 확인했다.
- 바람 표류를 학습으로 보정하거나 낙하 지점을 학습으로 정한 연구 가운데 "정책이 남긴 착지 오차에 대한 지도학습 보정을 정책 관측에 넣는" 구성은 찾지 못했다. 다만 검색은 제한적이었다.

## 4. 인용 후보 목록

bib에 이미 있는 것(키 표기)과 새로 확인한 것을 구분한다. 새 항목의 서지는 검색에서 확인한 범위만 적었다.

bib에 있음:
- silver2018residual: T. Silver, K. Allen, J. Tenenbaum, L. Kaelbling, Residual Policy Learning, arXiv:1812.06298, 2018.
- johannink2019residual: T. Johannink et al., Residual Reinforcement Learning for Robot Control, ICRA 2019, DOI 10.1109/ICRA.2019.8794127, arXiv:1812.03201.
- zeng2020tossingbot: A. Zeng, S. Song, J. Lee, A. Rodriguez, T. Funkhouser, TossingBot: Learning to Throw Arbitrary Objects With Residual Physics, IEEE T-RO 2020, DOI 10.1109/TRO.2020.2988642, arXiv:1903.11239.
- kumar2021rma: A. Kumar, Z. Fu, D. Pathak, J. Malik, RMA: Rapid Motor Adaptation for Legged Robots, RSS 2021, arXiv:2107.04034.
- oconnell2022neuralfly: M. O'Connell et al., Neural-Fly enables rapid learning for agile flight in strong winds, Science Robotics 2022, DOI 10.1126/scirobotics.abm6597.
- shi2019neurallander, torrente2021datadriven, schoellig2012ilc, ma2025throwing, turcato2025mcpilot, zhai2026throw, li2026aerothrow, mathisen2017approach, mathisen2020ballistic, sineglazov2024fpv, allison2020wind.

bib에 없음(추가 후보, 위험도 낮은 순):
- E. W. Aboaf, S. M. Drucker, C. G. Atkeson, Task-level robot learning: juggling a tennis ball more accurately, ICRA 1989, pp. 1290-1295. (서지 확인, 내용은 초록/스니펫)
- A. Wagenmaker et al., Steering Your Diffusion Policy with Latent Space Reinforcement Learning (DSRL), CoRL 2025, arXiv:2506.15799. 제목은 검색 요약에 없어 내 기억에 근거하므로 인용 전에 제목을 확인할 것. 저자와 학회는 검색 요약에 따랐다.
- M. Ayubirad, H. R. Ossareh, A Machine Learning-Based Reference Governor for Nonlinear Systems With Application to Automotive Fuel Cells, IEEE T-CST 2025 (early access), arXiv:2410.03894.
- R. Zhang, D. Zhang, M. W. Mueller, ProxFly: Robust Control for Close Proximity Quadcopter Flight via Residual Reinforcement Learning, ICRA 2025, arXiv:2409.13193.
- Miyashita, Yamawaki, Yashima, Control for Throwing Manipulation by One Joint Robot, ICRA 2009 (서지 세부 미확인).

## 5. 확인하지 못한 것

- 전문을 읽은 문헌이 없다. 모든 "잔차가 들어가는 곳" 판단은 초록과 검색 요약이다.
- 관측/목표 공간에 지도학습 잔차를 넣는 기존 연구가 없다는 것은 증명하지 못했다. 검색 몇 회에서 찾지 못했을 뿐이다. 다음 키워드가 미검색 또는 불충분하다: "observation correction", "state estimate bias correction for RL policy", "learned goal offset", "sensor-space residual", "predictor correction (Smith predictor, learned)", "inverse model target offset", "learning reference governor" 외의 "learned set-point compensation", "hindsight goal relabeling"과 목표 보정의 관계.
- Neural Lander의 서지(arXiv 번호)는 이번 검색에서 재확인하지 못했다. bib 항목을 그대로 두었다.
- RMA와의 관계(정책이 보조 입력을 받도록 학습되어야 하는지)는 일반적 이해에 근거하며 원문 대조가 필요하다.
- DSRL이 "관측 수정"을 향후 방향으로 언급했다는 문장은 검색 요약에서 나온 것이며 원문에서 확인하지 못했다.
- Warp RL, Reverse Action Transformation, Found-adapt, Semantic Alignment stitching은 검색에 나왔으나 개입 위치를 확인하지 못해 비교에서 제외했다.
- 드론 낙하의 학습 기반 보정은 bib 항목 외에 추가 선행 연구를 광범위하게 확인하지 못했다.

관련: [[research/rl_rules]], [[research/l1_sl_pipeline]], [[00_index]]
