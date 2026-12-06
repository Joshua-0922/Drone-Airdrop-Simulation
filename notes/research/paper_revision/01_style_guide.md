---
date: 2026-12-07
tags: [paper, writing, style-guide, literature, payload-delivery, payload-drop]
status: in-progress
type: research
---

# 01. 고피인용 논문에서 배운 작성 지침 (드론 배송·페이로드 낙하 논문 개정용)

관련: [[research/paper_revision/00_process]] · [[00_index]]

> 본 논문의 주제는 **드론 배송(payload delivery)에서 멈추지 않고 지나가며 페이로드를 낙하(payload drop)시키는 문제**로 서술한다.
> 이 문서는 논문 원고를 고치지 않고, 고피인용 논문의 구조와 문체를 직접 읽어 정리한 것이다.
> 내려받은 원문과 추출 스크립트는 `/tmp/claude-1000/s/083585903981/scratchpad/lit/` 에 있다(임시 경로이므로 재부팅 시 사라질 수 있다).

## 0. 요약

- 직접 읽은 논문은 30편이다. 그중 28편은 OpenAlex와 Semantic Scholar 두 곳 모두에서 피인용 100회 이상을 확인했고, 2편(3.9, 3.19)은 두 출처가 100회를 사이에 두고 엇갈려 "보조 참고"로 분리했다.
- "전문을 읽었다"고 할 수 있는 논문은 1편(3.1)이다. 나머지는 초록·서론·관련연구·실험 도입·결론(및 한계)을 문장 단위로 읽고, 방법 절은 절 제목과 분량, 일부 문단만 확인했다. 논문별 "읽은 범위"에 그대로 적었다.
- 페이로드를 지나가며 낙하시키는 문제 자체를 다룬 피인용 100회 이상의 논문은 찾지 못했다(OpenAlex 제목 검색에서 "payload drop" 계열의 최대 피인용은 28회). 가장 가까운 고피인용 문헌은 케이블 페이로드 던지기를 포함한 3.5, 페이로드 운반·내려놓기의 3.8, 로봇 팔 던지기의 3.4이다.
- 현재 원고와 본보기의 가장 큰 차이는 세 가지이다. (1) 분량 배분: 원고는 서론과 관련연구가 각각 전체의 약 3.5%이고 실험이 약 58%인데, 본보기는 서론 10–15%, 관련연구 9–13%, 실험 25–40%이다. (2) 초록의 수치 밀도: 원고 초록에는 수치가 8개 이상(구간 포함)인데 본보기는 0–3개이다. (3) 표의 수: 원고는 21개(계획 표 1개 포함), 본보기는 7–9쪽 논문 기준 0–7개이다.
- 지침은 5절에 있다. 가장 중요한 10개는 5.11에 모았다.

## 1. 학회 요건 요약

확인일은 2026-12-07이다. 인용한 문구는 해당 공식 페이지를 WebFetch로 읽어 얻은 것이며, 페이지 원문을 직접 눈으로 대조하지는 못했다(도구가 요약해 준 인용문이다). 제출 전에 원문을 다시 확인해야 한다.

### 1.1 IROS

- IROS 2027(2027-09-27 ~ 10-01, 이탈리아 피렌체)의 논문 제출 마감은 2027-03-01로 IEEE RAS 행사 목록에 올라 있다. 공식 사이트(https://2027.ieee-iros.org)에는 아직 Call for Papers가 없어 **2027년도 요건은 확인하지 못했다.** 출처: https://www.ieee-ras.org/event/call-for-papers-paper-submission-deadline-iros-2027-ieee-rsj-international-conference-on-intelligent-robots-and-systems-iros-27403-0/
- 아래는 가장 최근에 공개된 IROS 2026 요건이다. 출처: https://2026.ieee-iros.org/contribute/call-for-papers/

| 항목 | IROS 2026 요건 |
|------|----------------|
| 쪽수 | "Papers should be up to eight pages (US letter size) in length." "The number of pages includes the references, appendices, etc." |
| 추가 쪽 | "This replaces the old 6+2 model, and there is no option to pay for additional pages." |
| 언어·형식 | "All papers must be in English and submitted electronically in PDF (up to 6 MB) format via PaperPlaza." 제공되는 LaTeX/Word 템플릿 사용 |
| 심사 | "The IROS review process is double-anonymous (both reviewers and authors stay anonymous)." "Author names and affiliations should be redacted from the submitted PDF." |
| 영상 | "A 1-minute video (up to 10 MB) can be added to supplement your paper." MPG/MPEG/MP4, 필수 아님 |
| RA-L 연계 | "IROS no longer offers an RA-L+IROS submission option." (게재된 RA-L 논문의 발표 기회는 별도) |
| ICRA 탈락 논문 | "ICRA-IROS transfer" 범주(저자 응답 파일 필요, 익명 유지) |
| 생성형 AI | 저자로 올릴 수 없음, AI가 생성한 내용은 acknowledgments에 도구와 해당 부분을 밝혀야 함 |
| 초록 길이·키워드 | 해당 페이지에 명시 없음 |

### 1.2 ICRA

출처: https://2027.ieee-icra.org/?p=1964 ("Important Information on Technical Papers")

| 항목 | ICRA 2027 요건 |
|------|----------------|
| 쪽수 | "The page limit is 8 pages for the complete paper (text, figures, tables, acknowledgement, bibliography/references)." 초과 논문은 심사 없이 반려 |
| 형식 | PDF, ICRA 2단 양식(템플릿은 PaperCept 지원 페이지) |
| 심사 | double-anonymous(RAS 규칙). 저자·소속 제거, URL은 본문에 적을 수 있으나 심사자가 볼 의무는 없음 |
| 영상 | 선택이지만 "strongly encouraged". 최대 20 MB, 최대 180초, mpeg/mp4/mpg, 세로 480 이상, 20 fps 이상. 처음 제출 때 내지 않으면 나중에 받지 않음 |
| 키워드 | 제출 시 ICRA 키워드 3개 이상 선택 |
| 일정(2027) | 제출 마감 2026-09-16(이미 지남), 결과 통지 2027-01-31 |
| 사전 공개 | arXiv 게시 논문과 DOI 없는 워크숍 논문은 제출 가능 |
| 생성형 AI | IROS와 같은 취지(저자 불가, acknowledgments에 공개) |
| 초록 길이 | 해당 페이지에 명시 없음 |

### 1.3 IEEE Robotics and Automation Letters (RA-L)

출처: https://www.ieee-ras.org/publications/ra-l/ra-l-information-for-authors

| 항목 | RA-L 요건 |
|------|-----------|
| 쪽수 | "Letters are six pages long in two-column IEEE format" (그림·표·부록 포함), "up to two extra pages with extra page charges, for a maximum of eight pages", 추가 쪽당 175달러 |
| 보충 자료 | 보충 본문·그림은 불가(시도하면 심사 없이 반려될 수 있음). 영상 1개만 허용, 압축 파일 최대 50 MB, ReadMe.txt와 Summary.txt 동봉. 논문은 영상 없이도 이해되어야 함 |
| 심사 | double-anonymous, 심사자 2인 이상 |
| 키워드 | 2–5개, 앞의 두 개는 RA-L 지정 목록에서 선택 |
| 일정 | 첫 결정 3개월 이내, 수정본 30일 이내(연장 없음), 최종 결정 5개월 이내 |
| 중복 제출 | 학회에서 심사 중인 논문은 받지 않음 |
| 초록 길이 | 해당 페이지에 명시 없음 |

### 1.4 IEEE 저자 안내의 논문 구성 요소

출처: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/create-the-text-of-your-article/structure-your-article/ (IEEE Author Center, 학술지 기준 안내)

- Title: "specific, concise, and descriptive". "new", "novel" 같은 단어는 피하라고 안내한다.
- Abstract: "a single paragraph up to 250 words", "self-contained; without abbreviations, footnotes, references, or mathematical equations". 핵심어 3–5개를 포함한다.
- Keywords(Index Terms): 표준 용어(IEEE Thesaurus) 권장.
- Introduction: 기존 문헌 검토, 연구의 위치, 질문과 그 중요성.
- Methodology: 다른 연구자가 재현할 수 있을 만큼.
- Results: 추세는 그림, 정확한 값이 중요하면 표.
- Discussion: 결과의 의미와 분야에 대한 기여.
- Conclusion: 함의와 후속 연구, 결과를 부풀리지 않는다.
- References, Acknowledgments(선택).

### 1.5 현재 원고와의 차이

- 현재 원고는 한국어이고 `main.pdf`가 11쪽이다. IROS와 ICRA는 영어, 참고문헌 포함 8쪽이며 추가 쪽을 살 수 없다.
- 심사가 double-anonymous이므로 저자·소속뿐 아니라 연구실 고유의 저장소 이름, 내부 실험 번호, 자기 선행연구를 1인칭으로 가리키는 표현을 빼야 한다.
- 원고의 초록에는 약어(\RMR, PX4, SITL)와 수치 구간이 있다. IEEE 안내는 초록에 약어·수식을 넣지 말라고 한다(학회 페이지에는 초록 규정이 없으므로 강제는 아니다).

## 2. 읽은 논문 표

피인용 수는 2026-12-07에 조회했다. "OA"는 OpenAlex API(`https://api.openalex.org/works?filter=title.search:...`)의 `cited_by_count`, "S2"는 Semantic Scholar Graph API(`/graph/v1/paper/batch`)의 `citationCount`이다. Google Scholar는 조회하지 않았다. 두 출처의 값은 수집 범위가 달라 서로 다르다.

읽은 방식의 뜻: "PDF 대부분" = 참고문헌을 뺀 본문 거의 전부를 읽음. "PDF 일부" = 초록, 서론, 관련연구, 실험 도입, 결론(또는 Discussion)을 문장 단위로 읽고 방법 절은 제목·분량·일부 문단만 확인함. 모두 arXiv 또는 공개 PDF를 `pdftotext`로 변환해 읽었고 HTML판은 쓰지 않았다.

### 2.1 피인용 100회 이상을 두 출처에서 확인한 논문 (28편)

| # | 제목 | 게재처 | 연도 | OA | S2 | 읽은 방식 | 비고 |
|---|------|--------|------|----|----|-----------|------|
| 3.1 | Control of a Quadrotor with Reinforcement Learning | RA-L | 2017 | 766 | 615 | PDF 대부분 | |
| 3.2 | Sim-to-(Multi)-Real: Transfer of Low-Level Robust Control Policies to Multiple Quadrotors | IROS | 2019 | 154 | 136 | PDF 일부 | |
| 3.3 | Autonomous Drone Racing with Deep Reinforcement Learning | IROS | 2021 | 302 | 213 | PDF 일부 | |
| 3.4 | TossingBot: Learning to Throw Arbitrary Objects with Residual Physics | T-RO (RSS 2019의 확장) | 2020 | 443 | 498 | PDF 일부 | 던지기 + 물리 잔차. OA의 RSS판은 113 |
| 3.5 | Fast Trajectory Optimization for Agile Quadrotor Maneuvers with a Cable-Suspended Payload | RSS | 2017 | 165 | 150 | PDF 일부 | 페이로드 던지기 실험 포함 |
| 3.6 | Neural Lander: Stable Drone Landing Control Using Learned Dynamics | ICRA | 2019 | 431 | 382 | PDF 일부 | 공칭 모델 + 학습 잔차 |
| 3.7 | Residual Reinforcement Learning for Robot Control | ICRA | 2019 | 984 | 872 | PDF 일부 | |
| 3.8 | Model-Based Meta-Reinforcement Learning for Flight with Suspended Payloads | RA-L | 2021 | 132 | 115 | PDF 일부 | 페이로드 운반·내려놓기 |
| 3.10 | Residual Policy Learning | arXiv | 2018 | 413 | 367 | PDF 일부 | 시뮬레이션만 |
| 3.11 | RMA: Rapid Motor Adaptation for Legged Robots | RSS | 2021 | 1039 | 1257 | PDF 일부 | RL 기반 정책 + 지도학습 모듈 |
| 3.12 | Sim-to-Real Transfer of Robotic Control with Dynamics Randomization | ICRA | 2018 | 2364 | 2091 | PDF 일부 | |
| 3.13 | Sim-to-Real: Learning Agile Locomotion For Quadruped Robots | RSS | 2018 | 1180 | 1096 | PDF 일부 | |
| 3.14 | Neural-Fly Enables Rapid Learning for Agile Flight in Strong Winds | Science Robotics | 2022 | 485 | 399 | PDF 일부 | 바람 적응, 서론 동기가 드론 배송 |
| 3.15 | Reaching the Limit in Autonomous Racing: Optimal Control versus Reinforcement Learning | Science Robotics | 2023 | 416 | 376 | PDF 일부 | |
| 3.16 | Champion-level drone racing using deep reinforcement learning | Nature | 2023 | 1307 | 1117 | PDF 일부 | |
| 3.17 | Reinforcement Learning for UAV Attitude Control | ACM TCPS | 2019 | 627 | 514 | PDF 일부 | 시뮬레이션만 |
| 3.18 | Learning to Fly—a Gym Environment with PyBullet Physics for Reinforcement Learning of Multi-agent Quadcopter Control | IROS | 2021 | 377 | 288 | PDF 일부 | 시뮬레이션만(도구 논문) |
| 3.20 | Geometric Tracking Control of a Quadrotor UAV on SE(3) | CDC | 2010 | 1878 | (주) | PDF 일부 | 수치 예제만 |
| 3.21 | Deep Drone Acrobatics | RSS | 2020 | 233 | 200 | PDF 일부 | 2단 추출이 섞여 읽은 양이 적음 |
| 3.22 | Learning High-Speed Flight in the Wild | Science Robotics | 2021 | 626 | 583 | PDF 일부 | |
| 3.23 | Data-Driven MPC for Quadrotors | RA-L | 2021 | 452 | 351 | PDF 일부 | 공칭 모델 + GP 잔차 |
| 3.24 | NeuroBEM: Hybrid Aerodynamic Quadrotor Model | RSS | 2021 | 217 | 176 | PDF 일부 | 물리 모델 + 학습 잔차 |
| 3.25 | Learning to Walk in Minutes Using Massively Parallel Deep Reinforcement Learning | CoRL | 2021 | 1445 | 1316 | PDF 일부 | |
| 3.26 | A Benchmark Comparison of Learned Control Policies for Agile Quadrotor Flight | ICRA | 2022 | 138 | 126 | PDF 일부 | 정량 비교의 대부분이 시뮬레이션 |
| 3.27 | Low-Level Control of a Quadrotor With Deep Model-Based Reinforcement Learning | RA-L | 2019 | 219 | 182 | PDF 일부 | |
| 3.28 | Differential Flatness of Quadrotor Dynamics Subject to Rotor Drag for Accurate Tracking of High-Speed Trajectories | RA-L | 2018 | 559 | 455 | PDF 일부 | |
| 3.29 | EGO-Planner: An ESDF-free Gradient-based Local Planner for Quadrotors | RA-L | 2021 | 787 | 665 | PDF 일부 | |
| 3.30 | Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World | IROS | 2017 | 5530 | 4641 | PDF 일부 | |

(주) 3.20의 S2 조회는 arXiv 번호(1003.2005)로 했는데, 그 번호에 연결된 레코드는 제목이 다른 확장판("Control of Complex Maneuvers for a Quadrotor UAV using Geometric Methods on SE(3)", 154회)이었다. CDC 논문 자체의 S2 값은 확인하지 못했다. 읽은 본문은 CDC 제목을 단 arXiv v1이다.

게재처별(28편): RA-L 6, RSS 5, ICRA 4, IROS 4, Science Robotics 3, Nature 1, T-RO 1, CoRL 1, CDC 1, ACM TCPS 1, arXiv 1.

### 2.2 보조 참고: 두 출처가 100회를 사이에 두고 엇갈린 논문 (2편, 20편 집계에서 제외)

| # | 제목 | 게재처 | 연도 | OA | S2 | 읽은 방식 | 남겨 둔 이유 |
|---|------|--------|------|----|----|-----------|--------------|
| 3.9 | Dynamic Landing of an Autonomous Quadrotor on a Moving Platform in Turbulent Wind Conditions | ICRA | 2020 | 101 | 71 | PDF 일부 | 서론의 동기가 드론 배송이고 "정지 후 수행" 대 "지나가며 수행"의 대비 구조가 본 논문과 같다 |
| 3.19 | Adaptive-Control-Oriented Meta-Learning for Nonlinear Systems | RSS | 2021 | 104 | 96 | PDF 일부 | 바람 외란을 다룬 시뮬레이션 전용 논문이며, 이후 논문(3.14)에서 어떻게 인용되는지 확인할 수 있다 |

### 2.3 후보였으나 넣지 않은 논문

- 피인용 100회 미만으로 제외: "Learning to Fly in Seconds"(RA-L 2024; S2 74, OA 92), "Learning Minimum-Time Flight in Cluttered Environments"(RA-L 2022; OA 85), "Learning to Throw: Agile and Accurate Cable-Suspended Payload Delivery with a Quadrotor"(arXiv 2026; OA 2), "Meta-Learning-Based Robust Adaptive Flight Control Under Uncertain Wind Conditions"(arXiv; OA 30).
- 피인용 100회 이상이나 원문을 구하지 못해 읽지 못함: "Cooperative quadrocopter ball throwing and catching"(IROS 2012; OA 171), "Aggressive Flight With Suspended Payloads Using Vision-Based Control"(RA-L 2018; OA 188), "Automated aerial suspended cargo delivery through reinforcement learning"(Artificial Intelligence; OA 178), "Trajectory generation for swing-free maneuvers of a quadrotor with suspended payload"(ICRA 2012; OA 293), "Geometric control and differential flatness of a quadrotor UAV with a cable-suspended load"(CDC 2013; OA 423), "Design, modeling, estimation and control for aerial grasping and manipulation"(IROS 2011; OA 556), "Minimum snap trajectory generation and control for quadrotors"(ICRA 2011; OA 3042). 드론 배송·페이로드 운반과 직접 관련된 것이 많으므로 개정 전에 기관 접속으로 구해 읽을 가치가 있다.
- 내려받았으나 시간 안에 읽지 못함(피인용은 OA로 100회 이상 확인): "Deep Drone Racing: From Simulation to Reality with Domain Randomization"(T-RO; 339), "Time-optimal planning for quadrotor waypoint flight"(Science Robotics; 333), "Learning quadrupedal locomotion over challenging terrain"(Science Robotics; 2116), "Flightmare: A Flexible Quadrotor Simulator"(CoRL; 350), "Policy Search for Model Predictive Control with Application to Agile Drone Flight"(T-RO; 159), "Accurate Tracking of Aggressive Quadrotor Trajectories Using Incremental Nonlinear Dynamic Inversion and Differential Flatness"(TCST; 317), "Agilicious"(Science Robotics; 248).
- 피인용을 확인하지 못함: "Back to Newton's Laws: Learning Vision-based Agile Flight via Differentiable Physics"(OpenAlex 제목 검색에서 나오지 않았다).

## 3. 논문별 구조 메모

표기 규칙: 절 제목은 원문 그대로 적고, 괄호 안 숫자는 PDF에서 추출한 본문 단어 수의 근사값이다(그림 안 글자와 각주가 섞여 ±10% 정도 오차가 있다). "읽은 범위"는 실제로 문장을 읽은 부분만 적었다.

### 3.1 Hwangbo et al., "Control of a Quadrotor with Reinforcement Learning" (RA-L 2017)

- 읽은 범위: 초록, I, II, III 앞부분, IV, V, VI 전문(참고문헌 제외 거의 전부).
- 절 구성과 분량: I. INTRODUCTION(약 740) / II. BACKGROUND(약 520) / III. METHOD — A. Network Structure, B. Exploration Strategy, C. Value Function Training, D. Policy Optimization(약 1,870) / IV. POLICY OPTIMIZATION IN SIMULATION — A. Robot model for simulation, B. Problem Formulation, C. Network Training, D. Performance in Simulation(약 1,570) / V. EXPERIMENTS(약 900) / VI. CONCLUSION(약 320). 독립된 Related Work 절이 없고 선행연구는 서론 셋째 문단 하나로 처리한다.
- 초록(9문장): 무엇을 제시하는가 → 왜 RL인가(사전 정의된 제어 구조가 필요 없음) → 새 학습 알고리즘 → 그 성질 → 시뮬레이션과 실기 양쪽 평가 → 정성적 결과("relatively accurately") → 대표 시연과 수치(거꾸로 던진 초기 속도 5 m/s) → 계산 시간 7 µs("two orders of magnitude less than ..."). 수치는 끝의 두 문장에만 있다.
- 서론: (1) RL의 장점 일반론 (2) "In this work, we demonstrate that ..." (3) 선행연구 2건과의 차이("They achieved a limited amount of success ... In this work, we show more dynamic motion") (4) 새 알고리즘 (5) 평가 요약 (6) 부수 장점(계산 비용) (7) 논문 구성 안내. 기여 목록(bullet)은 없고 "we demonstrate / we introduce / we present" 문장으로 푼다.
- 주장과 증거: "학습 정책이 안정화에 더 강하다" ↔ 무작위 초기 상태 100회 중 실패율 4%(제안) 대 71%(선형 MPC). "알고리즘이 실용적이다" ↔ 학습 곡선(DDPG, TRPO, 제안, 알고리즘당 5회 실행). "계산이 싸다" ↔ 7 µs 대 약 1,000 µs.
- 한계 서술 방식: 본문 곳곳에서 숨기지 않고 적는다. "The structure is not optimized in any sense. In fact, we did not try different number of nodes and layers.", "The validity of this method on other tasks should be further analyzed in the future.", 시뮬레이션과 실기의 차이 네 가지를 "First ... Fourth"로 나열, "The tracking error was higher than optimization based controllers. We believe that this is due to ...".
- 문체: 일인칭 능동("We ..."), 방법은 현재 시제, 실험은 과거 시제, 결론은 "We presented ..."로 과거 시제. 추정에는 "We believe", "We suspect"를 붙여 사실과 구분한다.

### 3.2 Molchanov et al., "Sim-to-(Multi)-Real: Transfer of Low-Level Robust Control Policies to Multiple Quadrotors" (IROS 2019)

- 읽은 범위: 초록, I, II, III 전문, IV 도입, VI 도입과 A·C 소절, VII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 350) / II. RELATED WORK(약 830) / III. PROBLEM STATEMENT(약 440) / IV. DYNAMICS SIMULATION — A. Rigid Body Dynamics for Quadrotors, B. Normalized Motor Thrust Input, C. Simulation of Non-Ideal Motors, D. Observation Model, E. Numerical Methods(약 1,250) / V. LEARNING & VERIFICATION — A. Randomization, B. Policy Representation, C. Policy Learning, D. Sim-to-Sim Verification, E. Sim-to-Real Verification(약 950) / VI. EXPERIMENTS — A. Ablation Analysis on Cost Components, B. Sim-to-Real: Learning with Estimated Model, C. Sim-to-Multi-Real: Learning without Model, D. Control Policy Robustness and Recovery(약 2,200) / VII. CONCLUSIONS AND FUTURE WORK(약 330).
- 초록(7문장): 문제(모델별 조정이 필요함) → 방법 → 정책의 수준(저수준, 상태→모터) → 강건성 주장 → 무엇을 분석했는가(비용 함수, 잡음 모델, 도메인 랜덤화) → "To the best of our knowledge, this is the first work that demonstrates ..." → 영상 주소. 초록에 수치가 없다.
- 서론: 두 문단(문제와 목표 / 방법과 평가) 뒤에 "Our contributions can be summarized as follows:" 와 bullet 4개. 각 bullet은 명사구로 시작한다("A system for ...", "Successful training and transfer of ...", "An investigation of ...", "A software framework ...").
- Related Work: 굵은 글씨의 문단 머리말로 묶는다("S2R with model parameter estimation.", "S2R with iterative data collection.", "Domain randomization.", "S2R for quadrotor control."). 각 묶음 끝에 차별화 문장을 둔다("The common problem of these approaches is ...", "In contrast to all of the works presented above, we are interested in a method that can i) ... v) ...", "In contrast to their work i) ... v) ...").
- Method 전개: 문제 정의 절에서 가정을 bullet로 명시한다("We make the following assumptions: ..."). 시뮬레이션 모델을 별도 절로 두고, 학습 절 안에 **Sim-to-Sim Verification**(다른 시뮬레이터에서 먼저 확인)과 Sim-to-Real Verification(지표 정의)을 둔다.
- Experiments: 시나리오마다 학습 seed 5개, 실기 시험에 쓸 seed를 고르는 절차를 그대로 공개한다(주관적 판단이 들어간 단계는 "(a subjective measure)"라고 표시). 표 다음에 "We make the following observations: 1) ... 2) ..." 처럼 번호 붙인 관찰을 쓰고 표의 행 번호를 직접 가리킨다("see rows 2 and 3").
- 결론: "Our experiments show the following interesting results. First, ... Fifth, ..." 의 번호 나열. 다섯째 항목은 기대에 못 미친 결과를 그대로 적는다("domain randomization is capable of improving results, but the extent of the improvement is moderate").
- 문체: "remarkably well", "very robust" 같은 강한 형용사가 초록에 있으나 본문 표에서는 "somewhat comparable performance" 로 낮춘다.

### 3.3 Song et al., "Autonomous Drone Racing with Deep Reinforcement Learning" (IROS 2021)

- 읽은 범위: 초록, I, II 전문, III 도입, IV 도입과 A·B·C·E·F 소절, V 전문.
- 절 구성과 분량: I. INTRODUCTION(약 840) / II. RELATED WORK(약 500) / III. METHODOLOGY — A. Quadrotor Dynamics, B. Task Formulation, C. Policy Training(약 2,400) / IV. EXPERIMENTS — A. Experimental Setup, B. Baseline Comparison on Deterministic Tracks, C. Handling Race Track Changes, D. Towards Learning a Universal Racing Policy, E. Computation Time Comparison and Ablation Studies, F. Real-world Flight(약 2,200) / V. CONCLUSION(약 100).
- 초록(7문장): 과제 맥락 → 핵심 난점과 기존 가정 → 기존 해법의 한계 → "In this work, a new approach to ... is presented." → 어떻게 → 장점 → 평가 범위와 대표 수치(60 km/h).
- 서론: 분야의 진전 → 문제의 본질(시간 최적 궤적은 구동 한계의 경계에 있다) → 기존 세 접근의 한계 → RL이 적합한 이유 → "Several research questions arise naturally" → 굵은 머리말 "Contributions" 문단. 기여 문단의 형식이 특징적이다: "Our main contribution is ..." 한 문장, "To the best of our knowledge, this is the first ..." 한 문장, 이어서 "Our empirical results indicate that: 1) ... 2) ... 3) ..." 로 실험 결론을 미리 말하고(1번에 "but sacrifices the performance guarantees that trajectory optimization can provide" 라는 양보를 포함), 마지막에 "The key ingredients of our approach are three-fold: ...".
- Experiments: 첫 문장이 연구 질문 목록이다 — "We design our experiments to answer the following research questions: (i) ... (iv) ...". 소절 B~F가 질문 (i)~(iv)에 순서대로 대응한다. 기준선을 고른 이유와 뺀 이유를 모두 쓴다("We do not compare to sampling-based methods due to their simplifying assumptions ... To the best of our knowledge, there exist no ..."). 결과는 상한 대비로 말한다("within 5.2 % of the theoretical limit illustrated by CPC"). 일반화는 처음 보는 무작위 트랙 1,000개, 난이도 3단계.
- 실기: 150단어 남짓이며 한계를 그대로 적는다("However, executing the trajectory results in large tracking errors. Future research will focus on ...").
- 결론: 100단어. 마지막 문장의 강도 조절 — "These findings suggest that deep RL has the potential for ... and merits further investigation."

### 3.4 Zeng et al., "TossingBot: Learning to Throw Arbitrary Objects with Residual Physics" (RSS 2019 / T-RO 2020)

- 읽은 범위(T-RO판): 초록, I, II 전문, IV 대부분, V 끝부분, VI 도입·A·B·C 소절, VII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 800) / II. RELATED WORK(약 570) / III. METHOD OVERVIEW — A. Perception Module, B. Grasping Module, C. Throwing Module(약 1,600) / IV. LEARNING RESIDUAL PHYSICS FOR THROWING(약 700) / V. JOINTLY LEARNING GRASPING AND THROWING(약 750) / VI. EVALUATION — A. Experimental Setup, B. Baseline Methods, C. Baseline Comparisons, D. Pick-and-Place Efficiency, E. Learning Stable Grasps for Throwing, F. Generalizing to New Target Locations, G. Deep Object Semantics Emerging from Task Training(약 3,800) / VII. DISCUSSION AND FUTURE WORK(약 310).
- 초록(6문장): 질문형 첫 문장("We investigate whether a robot arm can learn to ...") → 왜 던지는가(도달 범위와 속도) → "However, ... presents many challenges" → "In this work, we propose ..." → 그 안에서 조사하는 두 상승효과 → 시스템 이름과 대표 수치(500+ MPPH, 던지기 정확도 85%) 및 일반화.
- 서론: 던지기의 이득 → 어려운 이유(구체적 예: 드라이버를 잡는 위치에 따라 궤적이 달라짐, 탁구공의 공기 저항) → 기존 연구의 가정 → "In this work, we present TossingBot ..." → "There are two key aspects to our system:" bullet 2개(각각 한 문단 분량) → "The primary contribution of this paper is to provide new perspectives on throwing ..." 로 기여를 관점 수준에서 한 문장으로 말한다.
- Related Work: 굵은 머리말 세 묶음("Analytical models for throwing.", "Learning models for throwing.", "Learning residual models and policies."). 차별화 문장: "In contrast to prior work, we make no assumptions on ..., nor do we assume ...", "In contrast to prior work on learning residuals on predictions of future states ..., we instead directly learn the residuals on control parameters (i.e., action space)". 잔차의 위치(상태 예측 대 제어 변수)를 그림 3의 (a)~(d) 네 도식으로 분류해 자기 방법의 자리를 보여 준다.
- 잔차 방법 서술: (1) 물리 기반 제어기의 식과 가정 (2) 그 제어기의 장점("closed-form solution, generalizes well ...") (3) "However, it also relies on several assumptions that do not generally hold. First, ... Second, ..." (4) 잔차의 정의 $v = \hat v + \delta$ 와 정답 라벨의 정의(실제 착지점에서 역산한 값과 물리 예측의 차). 물리 모델의 한계를 먼저 구체적으로 보여 준 뒤 잔차를 도입한다.
- Evaluation: "The goal of the experiments are four-fold: 1) ... 4) ..." 로 시작하고 지표를 바로 정의한다. 기준선은 모두 자기 방법의 변형이며 그 이유를 쓴다("Since there are no comparable available algorithms that can learn joint grasping and throwing policies, we compare our approach to three baselines based on variations of the proposed method"): Regression, Regression-PoP, Physics-only, Residual-physics. 시뮬레이션의 한계를 실험 설정에서 먼저 밝힌다("Although simulation provides a consistent and controlled environment for fair ablative analyses, the simulated environment does not model aerodynamics ... As a result, performance in simulation does not necessarily reflect performance in the real world.").
- 결론: "The proposed system is a prototype with several limitations that suggest directions for future work. First, ... Second, ... Third, ... Finally, ..." — 한계 네 가지를 각각 후속 연구 방향과 짝지어 쓴다.

### 3.5 Foehn et al., "Fast Trajectory Optimization for Agile Quadrotor Maneuvers with a Cable-Suspended Payload" (RSS 2017)

- 읽은 범위: 초록, I 전문(A~D), III의 C·D·E, IV의 C·D, V, VI 전문.
- 절 구성과 분량: I. INTRODUCTION — A. Motivation(약 440), B. Related Work(약 360), C. Contribution(약 480), D. Structure of the Paper(약 80) / II. PROBLEM FORMULATION — A. Formulation of the System Dynamics, B. Trajectory Optimization Problem, C. Quadrotor with Suspended Payload as an MPCC Problem, D. Task Specifications(약 1,440) / III. EXPERIMENTAL SETUP — A. Control Architecture, B. Experimental Platform, C. Waypoint Navigation, D. Obstacle Avoidance, E. Payload Throwing(약 1,320) / IV. RESULTS — A. Waypoint Navigation, B. Obstacle Avoidance, C. Payload Throwing, D. Computation Time(약 950) / V. DISCUSSION — A. Advantages, B. Optimality of Slung-only Trajectories, C. Limitations(약 600) / VI. CONCLUSION(약 220).
- 초록(10문장): 문제 → 기존의 부담(계산 시간, 조정) → "We present a novel dynamical model and a fast trajectory optimization algorithm" → "Our first contribution is ..." → 기존과의 차이 → "Our second contribution is ..." → 정식화 → 비교 주장("outperforms the state of the art in terms of computation speed") → 실기 검증과 과제 예시(페이로드를 표적으로 던지기 포함) → "To the best of our knowledge, this is the first time that ...".
- 서론: 소절로 쪼갠다. Motivation은 응용(재난 대응, 구호품 전달)에서 시작해 시간의 중요성으로 좁힌다. Related Work는 "(i) ... (ii) ..."로 분류한 뒤 미해결 문제를 나열하고 마지막 문장으로 공백을 못 박는다("Finally, results have been shown only in simulation [3, 2], or in real world experiments limited to two-dimensional motions [24, 25]."). Contribution은 "The contribution of this paper is twofold: (i) ... (ii) ..." 뒤에 "Our framework: (i) outperforms ...; (ii) provides ...; (iii) guarantees ..." 로 성질 세 가지, 그리고 수치("typically needs less than 30 s on a simple laptop (at least 5 times faster than state of the art)").
- 실험 서술: Experimental Setup(과제별 설정)과 Results(과제별 결과)를 같은 소절 이름으로 대응시킨다. 던지기 실험은 표적 2개 각각 10회 투척, 착지 오차와 오차 타원(x·y축 RMS)을 그림으로 보인다. 물리적 기대를 먼저 계산하고(진자의 고유 진동수 약 0.53 Hz) 측정 스펙트럼으로 확인한다("As expected, ...").
- 한계: V-C "Limitations"라는 독립 소절. "we neglect the state of the cable ...", "there are no guarantees that a feasible trajectory can be found ... However, this never happened in our experiments. Nevertheless, a more general solution ... is out of the scope of this paper".
- 결론: 서론의 기여 문장을 과거 시제로 거의 그대로 되풀이한다("Our contribution was twofold: ...").

### 3.6 Shi et al., "Neural Lander: Stable Drone Landing Control Using Learned Dynamics" (ICRA 2019)

- 읽은 범위: 초록, I 전문, VI 도입과 D·E·F 소절, VII 전문. II~V(문제 정의, 학습, 제어기, 안정성 증명)는 제목과 분량만 확인했다.
- 절 구성과 분량: I. INTRODUCTION(약 710) / II. PROBLEM STATEMENT: QUADROTOR LANDING(약 360) / III. DYNAMICS LEARNING USING DNN — A. ReLU Deep Neural Networks, B. Spectral Normalization, C. Constrained Training(약 690) / IV. NEURAL LANDER CONTROLLER DESIGN — A. Reference Trajectory Tracking, B. Learning-based Discrete-time Nonlinear Controller(약 450) / V. NONLINEAR STABILITY ANALYSIS — A. Control Allocation as Contraction Mapping, B. Stability of Learning-based Nonlinear Controller(약 1,000) / VI. EXPERIMENTS — A. Bench Test, B. Real-World Flying Data and Preprocessing, C. DNN Prediction Performance, D. Baseline Controller, E. Setpoint Regulation Performance, F. Trajectory Tracking Performance(약 1,500) / VII. CONCLUSIONS(약 135). Related Work 절이 없고 서론 둘째·넷째 문단이 그 역할을 한다.
- 초록(9문장): 문제와 원인(지면 효과) → 기존 제어의 실패 → "In this paper, we present a novel ... (Neural-Lander)" → 구성(nominal dynamics + DNN) → 핵심 기법(spectral normalization) → 제어기와 증명 → "To the best of our knowledge, this is the first ..." → "Experimental results demonstrate that the proposed controller significantly outperforms a Baseline ..." → 일반화. 초록에는 수치가 없고, 수치는 서론 마지막 문단에 있다("decrease error in z axis from 0.13 m to 0, mitigate x and y drifts by as much as 90%", "from 0.153 m to 0.027 m").
- 서론: 문제 → 기존 모델의 가정이 깨지는 지점("derived based on steady-flow conditions, whereas most practical cases exhibit unsteady flow") → 우리 접근과 "three key challenges. First, ... Second, ... Third, ..." → 선행 DNN 연구가 그 난점을 풀지 못함 → 굵은 머리말 "Contributions." 서술형 문단 → 평가 요약(수치 포함).
- 기준선: 같은 제어기에서 학습 항만 0으로 둔 것($\hat f_a \equiv 0$)과 적분 항을 넣은 변형. 즉 "제안 방법에서 학습 성분을 뺀 것"을 주 기준선으로 쓴다. 용량 ablation(0 layer, 1 layer)과 spectral normalization 제거(추락)를 함께 보인다.
- 결과 문장: "From Fig. 3, we can conclude that there are two main benefits ... (a) ... (b) ...", 절 끝에 "In summary, the experimental results ... show that ...".
- 결론: "The main benefits are (1) ... (2) ... (3) ...". 후속 연구 한 문장(풍동 팬 어레이).

### 3.7 Johannink et al., "Residual Reinforcement Learning for Robot Control" (ICRA 2019)

- 읽은 범위: 초록, I 전문, III-A, IV-C, VI-A, VII, VIII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 590) / II. PRELIMINARIES — A. Problem Statement - System Theoretic Interpretation, B. Interpretation as a Reinforcement Learning Problem(약 890) / III. METHOD — A. Residual Reinforcement Learning, B. Method Summary(약 690) / IV. EXPERIMENTAL SETUP — A. Simulated Environment, B. Real-World Environment, C. Overview of Experiments(약 680) / V. EXPERIMENTS — A~D(약 720) / VI. RESULTS — A. Sample Efficiency of Residual RL, B. Effect of Environment Variation, C. Recovering from Control Noise, D. Sim-to-Real with Residual RL(약 830) / VII. RELATED WORK(약 640, 논문 뒤쪽) / VIII. DISCUSSION AND FUTURE WORK(약 250).
- 초록(7문장): 기존 제어의 강점 → "However" 접촉과 마찰 → 그 결과(수동 조정) → RL의 가능성 → "In this paper, we study how we can solve ... by decomposing them into a part that is solved efficiently by conventional feedback control methods, and the residual which is solved with RL." → 합성 방식(superposition) → 시연. 수치 없음.
- 서론: 수사 의문문으로 문단을 연다("Why is designing a feedback controller for many tasks hard with classical methods?"). 기여는 한 문장("The main contribution of this paper is a methodology that ..."). 수치는 하나("in under 3 hours")이고 일반화는 낮춰 말한다("This suggests that we could usefully apply ...").
- 방법: "The key insight of residual RL is that ..." 한 문장으로 핵심을 말한 뒤 식 $u = \pi_H(s_m) + \pi_\theta(s_m, s_o)$. 보상을 두 항으로 나누어 어느 항을 기존 제어기가, 어느 항을 학습이 맡는지 대응시킨다.
- 실험: "In our experiments we evaluate the following research questions: 1) Does ... 2) Can ... 3) Can ..." 질문 세 개. V(설정)와 VI(결과)의 소절 이름을 똑같이 맞춘다.
- Related Work를 뒤에 둔다. 동시 연구와의 구분: "Most closely related to our work, residual policy learning concurrently and independently explores ... Our work instead focuses on ...".
- 한계: "A limitation of our method is that it requires ..." 로 시작하는 한 문단, 이어서 그 한계에서 나오는 후속 방향.

### 3.8 Belkhale et al., "Model-Based Meta-Reinforcement Learning for Flight with Suspended Payloads" (RA-L 2021)

- 읽은 범위: 초록, I, II 전문, V 도입(질문 목록, 표 캡션), V-A 끝부분, 그림 6 캡션. III·IV(방법)는 제목과 분량만 확인했다.
- 절 구성과 분량: I. INTRODUCTION(약 550) / II. RELATED WORK(약 590) / III. PRELIMINARIES(약 690) / IV. MODEL-BASED META-LEARNING FOR QUADCOPTER PAYLOAD TRANSPORT — A. Data Collection, B. Model Training with Known Dynamics Variables, C. Meta-Training with Latent Dynamics Variables, D. Test-Time Task Inference, E. Method Summary, F. Method Implementation(약 2,300) / V. EXPERIMENTAL EVALUATION — A. Trajectory Following, B. End-to-End Payload Transportation, C. Additional Use Cases(약 1,300) / VI. DISCUSSION & CONCLUSION(약 220).
- 초록(5문장 + 영상 주소): 문제와 원인(페이로드가 동역학을 바꿈) → 그 결과(성능 저하, 추락) → "Although ... can in principle ..., rapid mid-flight adaptation to payloads that have a priori unknown physical properties remains an open problem." → "We propose ..." → "Our experiments demonstrate that our online adaptation approach outperforms non-adaptive methods ...". 수치 없음.
- 서론: 그림 1의 과제를 직접 가리키며 시작한다("Consider the task illustrated in Figure 1: ..."). 페이로드 집기 → 운반 → 내려놓기의 전 과정을 그림 1 캡션에서 (a)~(e)로 설명한다. 기여는 "Our novel contribution is in ..." 한 문장과 "To our knowledge, this is the first ... that successfully shows improvement in closed-loop performance compared to non-adaptive methods ..." 한 문장.
- Related Work: 네 문단(수동 시스템 식별 → 자동 식별·적응 제어 → 모델 없는 RL과 모델 기반 RL → 메타학습). 각 문단이 "Although ..., they require ..." 또는 "However, ..." 로 한계를 말하고 "In contrast, our data-driven method only requires ..." 로 닫는다. 가장 가까운 선행연구를 지목해 차이를 결과 수준에서 말한다("Although they demonstrated ... improved the model's accuracy, the resulting adapted model did not improve the performance of the closed-loop controller. In contrast, we demonstrate ...").
- 실험: "In these experiments, we aim to answer the following questions: Q1 ... Q6 ..." 질문 여섯 개. 본문에서 결과 문장 끝에 "(Q5)", "(Q1)" 을 붙여 어느 질문에 답했는지 표시한다. 기준선은 MBRL, MBRL with history, PID controller, 그리고 자기 방법의 두 변형(known / unknown variable).
- 표 캡션이 자족적이다: 과제, 칸의 의미("average pixel tracking error over 5 trials, with ∞ denoting when all trials failed"), 조건, 그리고 결론 한 문장("Our method was able to most closely track all specified paths for all payloads.").

### 3.9 Paris et al., "Dynamic Landing of an Autonomous Quadrotor on a Moving Platform in Turbulent Wind Conditions" (ICRA 2020)

- 읽은 범위: 초록, I 전문(A. Related Work 포함), II 도입, III-A, III-C, III-D, IV 전문.
- 절 구성: I. INTRODUCTION — A. Related Work, B. Contributions / II. SYSTEM OVERVIEW — A. Finite State Machine, B. Trajectory Planning: Model Predictive Control, C. Ancillary Controller: Boundary Layer Sliding Controller, D. Landing Platform Estimation: Extended Kalman Filter, E. Visual detection: AprilTag visual fiducial system / III. EXPERIMENTAL RESULTS — A. Simulations, B. Hardware, C. Static Platform Experiments, D. Moving Platform Experiments / IV. CONCLUSION. (2단 추출 순서가 섞여 소절별 분량은 신뢰할 수 없어 적지 않는다. 본문 전체는 약 4,500단어이다.)
- 초록(7문장): 문제와 요구 사항 → 공백("Previous works studied this problem but most lack explicit consideration of the wind disturbance, which typically leads to slow descents") → "This work presents a fully autonomous vision-based system that addresses these limitations by ..." → 추정 → 계획과 제어 → 바람 특성 반영 → 결과의 성질("fast, direct, and does not require hovering over the platform, as is typical of most state-of-the-art approaches") → 검증. 수치 없음.
- 서론의 동기는 드론 배송이다: 온라인 쇼핑 증가 → 배송 시간·비용 → 트럭-드론 배송 → 트럭이 멈춰야만 이착륙할 수 있다는 현행 한계 → 그래서 움직이는 플랫폼 착륙.
- Related Work: 선행연구를 하나씩 들며 **조건의 수치**로 한계를 보인다(플랫폼 속도 0.18 m/s, 1.2 m/s, 0.5 m/s, 착륙 시간 약 1 min, 12–20 s, 24 s 등). 끝에 "In summary, most current approaches ... involve hovering above the platform ... In contrast, our approach investigates a direct trajectory ...". 본 논문의 "정지 후 낙하 대 지나가며 낙하" 대비와 구조가 같다.
- 시뮬레이션의 위치: 60단어로 줄인다. "Due to the difficulty of accurately modeling the complex turbulent wind effects on a quadrotor, our simulations consider steady wind but serve to test our finite state machine, planner, controller, and estimator. For space constraints, simulation experiments are not analyzed here ...".
- 실험: 기준선은 바람을 고려하지 않는 같은 제어기(standard BLSC). 바람 환경을 먼저 계측해 그림으로 보인다(열선 풍속계, 거리 0.5 m 간격, 지점마다 60 s). 결과는 착륙 시간으로 말한다(27.2 s 대 6.8 s 등).
- 결론: 두 문장 요약과 후속 계획. 매우 짧다.

### 3.10 Silver et al., "Residual Policy Learning" (arXiv 2018)

- 읽은 범위: 초록, I 전문, II 앞부분, V-D, V-E 도입과 첫 과제, VI 전문.
- 절 구성과 분량: I. INTRODUCTION(약 760) / II. RELATED WORK(약 620) / III. BACKGROUND(약 420) / IV. RESIDUAL POLICY LEARNING (RPL) — A. Initializing the Residual, B. RPL with Actor-Critic Methods, C. Recurrent RPL for POMDPs(약 730) / V. EXPERIMENTS — A. Tasks(약 1,130), B. Initial Policies, C. Architectures and Training Details, D. Baselines, E. Results(약 1,750) / VI. DISCUSSION AND CONCLUSION(약 700) / VII. APPENDIX.
- **시뮬레이션만으로 구성된 논문이다**(MuJoCo 과제 6개). 실기 실험이 없다.
- 초록(8문장): "We present Residual Policy Learning (RPL): a simple method for ..." → 어디에 맞는가 → 왜(처음부터 학습은 비효율) → 평가 범위를 그대로 밝힘("We study RPL in six challenging MuJoCo tasks involving partial observability, sensor noise, model misspecification, and controller miscalibration.") → 초기 제어기의 종류 → 결과 두 문장 → "We argue that RPL is a promising approach ...". 수치 없음.
- 서론: 구체적 과제 예시로 시작(그림 1a의 과제는 손으로 만든 정책이 완벽히 푼다 → 그림 1b처럼 과제를 바꾸면 자주 실패한다) → 질문("What should be done when a policy ... performs below par?") → "In this work, we propose ..." 와 식 $\pi_\theta(s) = \pi(s) + f_\theta(s)$ → 잔차의 두 해석(보정 항 / 탐색의 힌트) → 실험이 검증할 주장을 번호로 명시("Our experiments are designed to investigate when and to what extent the following two claims hold: 1) RPL improves on initial policies; and 2) RPL is more data-efficient than learning from scratch.").
- 기준선 선정 논리: 세 가지이고 셋째는 가설을 분리하려는 것이다("Our third baseline is designed to disentangle the causes of RPL's success. One hypothesis ... is that the initial policy provides a smart means for exploration."). 모든 결과는 seed 5개의 평균과 표준편차.
- 초기 정책의 실패 원인을 먼저 분석한다("We noticed three common sources of suboptimality for this initial policy. First, ... Second, ... Third, ...").
- 결론: "We postulate three main causes for the success of RPL. First, ... The second cause ... A third likely cause ..." 처럼 원인을 가설로 제시하고 각 가설을 어느 실험이 뒷받침하는지 연결한다. 일반성 주장은 범위를 밝힌 뒤 한다("Though the six case studies we have presented all involve robotic manipulation with DDPG and HER, RPL is far more general ...").
- 실기 부재를 다루는 방식: 사과하거나 변명하지 않는다. 초록과 서론에서 "simulated Fetch robot", "six challenging MuJoCo tasks" 라고 범위를 먼저 밝히고, 대신 과제가 로봇 공학의 실제 문제(부분 관측, 센서 잡음, 모델 오차, 제어기 보정 오차)를 담고 있다는 점을 과제 설계로 보인다.

### 3.11 Kumar et al., "RMA: Rapid Motor Adaptation for Legged Robots" (RSS 2021)

- 읽은 범위: 초록, I 전문, III 도입, V 도입(기준선·지표 목록), VI 전문.
- 절 구성과 분량: I. INTRODUCTION(약 1,330) / II. RELATED WORK(약 1,060) / III. RAPID MOTOR ADAPTATION — A. Base Policy, B. Adaptation Module(약 900) / IV. EXPERIMENTAL SETUP — A. Environment Details, B. Training Details, C. Asynchronous Deployment(약 1,400) / V. RESULTS AND ANALYSIS — A. Indoor Experiments, B. Outdoor Experiments, C. Simulation Results, D. Adaptation Analysis(약 1,400) / VI. CONCLUSION(약 120).
- 구조상 본 논문과 가장 닮았다: **강화학습으로 학습한 기반 정책(base policy) + 지도학습으로 학습한 적응 모듈(adaptation module)**. 서론이 이 두 단계를 그림 2와 함께 먼저 다 설명하고, 방법 절은 "We now describe each component of the RMA algorithm introduced in the third paragraph of Section I and summarized in Figure 2." 로 시작한다.
- 초록(7문장): 필요(실시간 적응) → "This paper presents Rapid Motor Adaptation (RMA) algorithm to solve this problem ..." → 구성 요소 둘 → 능력 → 학습 조건(시뮬레이션만, 미세조정 없음) → 학습·배포 환경 → "RMA shows state-of-the-art performance across diverse real-world as well as simulation experiments." 초록에 수치가 없고 수치는 그림 1 캡션에 있다(성공률 70%, 80%).
- 서론의 수사: 문제를 질문으로 던진다("But, how?"). 핵심은 한 문장으로("The key insight is that when we command a certain movement of the robot joints, the actual movement differs from that in a way that depends on the extrinsics."). 가장 가까운 선행연구를 지목한다("The most comparable work ... is that of Lee et al. [32] which, unlike our work, relies on ...").
- 기준선 목록이 번호로 정리되어 있고 각 기준선의 역할이 한 줄로 적혀 있다: 1) A1 Controller(제조사 제어기) 2) Robust(도메인 랜덤화만) 3) Expert("This is an upper bound to the performance of RMA.") 4) RMA w/o Adaptation(ablation) 5) System Identification 6) AWR. 공정성 문장: "Learning baselines were trained with the same architecture, reward function and other hyper-parameters." 지표도 번호 목록(TTF, forward reward, success rate, distance, samples, torque, smoothness, ground impact).
- 결론: 120단어. 넷째 문장부터 한계("However, a blind robot has limitations. Larger perturbations ... sometimes lead to failures.").

### 3.12 Peng et al., "Sim-to-Real Transfer of Robotic Control with Dynamics Randomization" (ICRA 2018)

- 읽은 범위: 초록, I 앞부분, V 도입, V-B, V-C, VI 전문.
- 절 구성과 분량: I. INTRODUCTION(약 320) / II. RELATED WORK — A. Domain Adaptation, B. Domain Randomization, C. Non-prehensile Manipulation(약 1,100) / III. BACKGROUND — A. Policy Gradient Methods, B. Hindsight Experience Replay(약 850) / IV. METHOD — A. Tasks, B. State and Action, C. Dynamics Randomization, D. Adaptive Policy, E. Recurrent Deterministic Policy Gradient, F. Network Architecture(약 1,700) / V. EXPERIMENTS — A. Comparison of Architectures, B. Ablation, C. Robustness(약 1,400) / VI. CONCLUSIONS(약 170).
- 초록(9문장): 시뮬레이션의 장점 → "But" 시뮬레이터 의존 → 그 결과(전이 실패) → "In this paper, we demonstrate a simple method to bridge this 'reality gap'." → 방법 한 문장 → 효과 → 과제 → 실기 결과(정성) → 설계 선택의 분석. 수치 없음.
- 실험: 랜덤화 범위를 표 I 한 장에 모은다. Ablation은 "파라미터 일부를 고정하고 학습한 정책"을 실기에서 비교하는 표 한 장이고, 해석은 한 단계만 나아간다("This suggests that coping with the latency of the controller and sensor noise are important factors ..."). 성공률은 평균 ± 편차로 적는다(0.91 ± 0.04 대 0.89 ± 0.06).

### 3.13 Tan et al., "Sim-to-Real: Learning Agile Locomotion For Quadruped Robots" (RSS 2018)

- 읽은 범위: 초록, I 전문, V 도입, VI 도입, VI-B 일부, VII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 650) / II. RELATED WORK — A. Legged Locomotion Control, B. Overcoming the Reality Gap(약 710) / III. ROBOT PLATFORM AND PHYSICS SIMULATION(약 300) / IV. LEARNING LOCOMOTION CONTROLLERS — A. Background, B. Observation and Action Space, C. Reward Function, D. Policy Representation(약 960) / V. NARROWING THE REALITY GAP — A. Improving Simulation Fidelity, B. Learning Robust Controllers(약 1,580) / VI. EVALUATION AND DISCUSSION — A. Locomotion Tasks, B. Narrowing the Reality Gap(약 1,900) / VII. CONCLUSION(약 370).
- 초록(11문장, 짧은 문장 위주): 문제 → "In this paper, we present a system ..." → 기능 둘 → 학습과 배포 → 현실 격차 → 줄이는 두 방법("We narrow this reality gap by improving the physics simulator and learning robust policies.") → 각 방법의 내용 → 평가 과제 → 결과.
- 서론: 질문으로 전환한다("Can we automate this process?"). 기여는 번호 목록 3개이고 **동사로 시작**한다: "1) We propose a complete learning system ... 2) We show that the reality gap can be narrowed by ... and conduct comprehensive evaluations on their effectiveness. 3) We demonstrate that ...".
- 구성의 대칭: 방법 절 V의 두 소절(시뮬레이션 충실도 개선 / 강건한 제어기 학습)이 평가 절 VI-B에서 같은 순서로 검증된다. 본 논문의 "PX4 제어 체인·벤치 실측 상수 반영"과 "도메인 랜덤화"를 이렇게 대칭으로 배치할 수 있다.
- 불리한 결과의 서술: 랜덤화가 평균 성능을 낮춘다는 것을 그대로 적고 일반 규칙으로 정리한다("These results demonstrate a clear trade-off between robustness and optimality when randomization is used. Since randomization is not a free meal, we should use it only when necessary."). 필수 요소도 단정한다("We also found that both accurate actuator model and latency simulation are important. Without either of them, the learned controllers do not work on the real robot.").
- 결론: 현재완료("We have shown ...", "We have presented ..."). 범위 한정 문장이 있다("The focus of our paper is on learning transferable locomotion policies. For this purpose, we used a simple reward function and a simple environment ...").

### 3.14 O'Connell et al., "Neural-Fly Enables Rapid Learning for Agile Flight in Strong Winds" (Science Robotics 2022)

- 읽은 범위: 초록, INTRODUCTION 앞 절반과 둘째 관련연구 소절, RESULTS 도입과 Experimental Platform, DISCUSSION 전문. MATERIALS AND METHODS는 분량만 확인했다.
- 절 구성과 분량(Science Robotics 양식): Abstract(약 230) / INTRODUCTION(약 2,960, 내부에 "Related Work for Precise Quadrotor Control", "Related Work in Multi-environment Deep Learning for Robot Control" 소제목) / RESULTS(약 2,950) / DISCUSSION(약 1,080; 소제목 "State-of-the-art Tracking Performance", "Challenges Caused by Unknown and Time-varying Wind Conditions", "Computational Efficiency of Our Method", "Generalization to New Trajectories and New Aircraft") / MATERIALS AND METHODS(약 3,070) / SUPPLEMENTARY MATERIALS.
- 초록(9문장): 필요(강풍 속 안전하고 정밀한 비행) → "However, since ... is not well understood, it is challenging to design ..." → "We present Neural-Fly, a learning-based approach that ..." → 두 가지 핵심 관찰("builds on two key observations that ...") → 오프라인 학습과 자료량(12분) → 온라인 적응 → 평가 조건과 결과(풍속 최대 43.6 km/h (12.1 m/s), "substantially smaller tracking error than state-of-the-art nonlinear and adaptive controllers") → 이론적 보증 → 확장(처음 보는 풍속, 실외, 다른 기체로의 전이). 개선 비율(66%)은 초록이 아니라 서론에 있다.
- 서론 첫 문단의 동기가 드론 배송이다: "drone delivery requires transporting goods to a narrow target area in various weather conditions".
- 관련연구에서 동시대 연구와의 구분을 직설적으로 쓴다: "[40] focuses on a planar and fully-actuated rotorcraft simulation without experiment validation and there is no stability or robustness analysis. Neural-Fly instead ...". 시뮬레이션만 한 선행연구가 이렇게 지적된다는 점은 본 논문이 대비해야 할 부분이다. 도메인 랜덤화와의 차이도 한 문장이다: "However, robust policy learning optimizes average performance under a broad range of conditions rather than achieving precise control by adapting to specific environments."
- RESULTS 도입 문단이 절의 순서를 예고한다("In this section, we first ... Second, ... Third, ... Finally, ...").
- 그림 3 캡션: 학습 자료의 입력과 **정답 라벨의 계산 방식**("label (offline calculation of aerodynamic residual force)"), 그리고 조건에 따른 분포 이동을 히스토그램으로 보인다. 잔차 학습 논문에서 정답이 어떻게 만들어지는지를 그림으로 보여 주는 예이다.
- DISCUSSION: 성능의 하한을 추정해 남은 오차를 해석한다("we estimate that the localization precision from the OptiTrack system is about 1 cm, which is a practical lower bound for the average tracking error"). 다른 기체로 옮긴 변형(Neural-Fly-Transfer)을 별도 이름으로 평가한다. 한계는 "However, further work is needed to understand ..." 꼴로 각 소제목 끝에 붙인다.

### 3.15 Song et al., "Reaching the Limit in Autonomous Racing: Optimal Control versus Reinforcement Learning" (Science Robotics 2023)

- 읽은 범위: 초록, INTRODUCTION 앞 절반, RESULTS 첫 소절 도입, DISCUSSION 전문, 그림 5 캡션.
- 절 구성과 분량: Abstract / INTRODUCTION(약 1,260) / RESULTS(약 3,410; 첫 소제목 "RL versus OC") / DISCUSSION(약 490) / MATERIALS AND METHODS(약 3,670).
- 초록(10문장): 큰 질문("A central question in robotics is how to design a control system for an agile mobile robot.") → 연구의 범위 → 결과("We show that ... outperforms ...") → 원인 탐구 → **명제 한 문장**("Our study indicates that the fundamental advantage of RL over OC is not that it optimizes its objective better but that it optimizes a better objective.") → 그 이유 두 문장 → 대비("In contrast, RL can directly optimize a task-level objective ...") → 대표 수치(12 g, 108 km/h) → 학습 비용 → 의의.
- 주장과 증거: 원인 후보 둘(최적화 방법의 차이 / 최적화 목표의 차이)을 세우고 통제 실험으로 하나를 고른다("Controlled analysis indicates that the key factor is the optimization objective"). 기체 모델 세 단계(nominal / realistic / real-world)에서 같은 비교를 되풀이한다.
- 한계: 유리한 조건을 스스로 밝힌다("Although the autonomous policy benefited from a number of structural advantages, such as access to perfect state estimation from a motion capture system, this is a milestone towards ...").
- 그림 캡션: 패널별 설명 뒤에 결론을 적는다("Despite the battery voltage drop in trial 3, ..., the policy is successful in 100% of the trials and flies close to the theoretical optimum lap time (dashed red line).").

### 3.16 Kaufmann et al., "Champion-level drone racing using deep reinforcement learning" (Nature 2023)

- 읽은 범위: 초록, 본문 첫 두 문단, Discussion 전문. Results와 Methods는 분량만 확인했다.
- 구성: 초록 → 제목 없는 도입 → (시스템 설명) → Results(약 570) → Discussion(약 320) → Methods(약 4,900). 본문이 짧고 방법은 Methods로 보낸다.
- 초록(8문장): 배경 두 문장(무엇인지 모르는 독자를 위한 설명) → 왜 어려운가 → "Here we introduce Swift, an autonomous system that ..." → 구성("combines deep reinforcement learning (RL) in simulation with data collected in the physical world") → 평가 → 결과 → 의의.
- 본 논문과의 접점: 시뮬레이션에서 학습한 정책에 실제 자료로 적합한 잔차 모델(residual observation model 등)을 더하는 구조이다.
- Discussion의 균형: 자기 시스템의 구조적 이점 두 가지("First, ... Second, ...")와 인간 조종사의 이점("On the other hand, ...")을 나란히 적고, 한계를 가정의 형태로 쓴다("Swift's perception system assumes that ... If this assumption fails, the system can fail."). 마지막 문장은 "Notwithstanding the remaining limitations and the work ahead, ..." 로 한계를 인정한 뒤 의의를 말한다.

### 3.17 Koch et al., "Reinforcement Learning for UAV Attitude Control" (ACM Trans. Cyber-Physical Systems 2019)

- 읽은 범위: 초록 뒷부분, I 끝부분(기여 목록, 논문 구성), V 도입과 A. Setup, VI 전문, 그림 5·6 캡션.
- 절 구성과 분량: I. INTRODUCTION(약 740) / II. BACKGROUND — A. Quadcopter Flight Dynamics, B. Reinforcement Learning(약 1,660) / III. RELATED WORK(약 220) / IV. ENVIRONMENT — A. Digital Twin Layer, B. Communication Layer, C. Environment Interface Layer(약 2,700) / V. EVALUATION — A. Setup, B. Results(약 1,750) / VI. FUTURE WORK AND CONCLUSION(약 370).
- **시뮬레이션만으로 구성된 논문이다**(Gazebo 기반 환경, 실기 없음).
- 기여 목록: "To summarize, this paper makes the following contributions:" 뒤 bullet 4개(환경 공개, 학습 구조, 알고리즘 평가, PID와의 비교). 셋째 bullet에 기준점으로서의 가치를 넣는다("As a first work in this direction, our evaluation also establishes a baseline for future work.").
- 기준선의 조정 절차를 밝힌다: "The PID controller was first tuned using the classical Ziegler-Nichols method [32] and then manually adjusted to improve performance ...". 그리고 얻은 이득 값을 그대로 적는다. 시뮬레이션 조건도 수치로 적는다(물리 갱신 1 ms, 목표 각속도 범위 ±5.24 rad/s, 1천만 스텝).
- 실기 부재를 다루는 방식: (1) 환경을 "digital twin" 이라 부르고 "with the intention of eventually be used to transfer the trained controller to physical hardware" 라고 목적을 적는다. (2) 결론에서 결과의 지위를 스스로 정한다("The results presented in this work can be considered as a first milestone"). (3) 실기 전이를 후속 과제 세 가지 중 하나로 명시한다("we intend to transfer our trained agents onto a real aircraft to evaluate their live performance"). (4) 결론의 주장은 "on almost every metric" 처럼 범위를 한정한다.

### 3.18 Panerati et al., "Learning to Fly—a Gym Environment with PyBullet Physics for Reinforcement Learning of Multi-agent Quadcopter Control" (IROS 2021)

- 읽은 범위: 초록, I 전문, V 도입, VI 도입, VII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 530) / II. RELATED WORK — A. Reinforcement Learning Environments, B. Quadcopter Simulators(약 790) / III. METHODS — A. Gym Environment Classes, B. Bullet Physics, C. Quadcopter Dynamics, D. Observation Spaces, E. Action Spaces, F. Learning Workflows, G. ROS2 Wrapper Node(약 1,900) / IV. COMPUTATIONAL PERFORMANCE(약 280) / V. EXAMPLES — A. Control, B. Reinforcement Learning(약 1,300) / VI. EXTENSIONS(약 120) / VII. CONCLUSIONS(약 130).
- **시뮬레이션만으로 구성된 논문이다**(도구 논문). 기여가 방법이 아니라 공개 환경이므로, 선행 시뮬레이터와의 차이를 표 I(기능 비교표) 한 장으로 보인다("FEATURE COMPARISON BETWEEN THIS WORK AND RECENT QUADCOPTER SIMULATORS").
- 초록(7문장): 시뮬레이터의 필요 → RL 환경의 필요 → "Yet, ..." 한계 → "Vice versa, ..." 반대쪽 한계 → 공백("we still lack the software tools to simultaneously develop—and fairly compare—...") → "In this paper, we propose ..." → "to the best of our knowledge, a first of its kind" → 사용 예.
- 실기 부재를 다루는 방식: 실기 결과를 주장하지 않고 "Realism" 을 기능 목록의 첫 항목으로 두어 무엇을 모델링했는지(충돌, 지면 효과, 항력, 다운워시)를 밝힌다. 결론은 "We believe our work will contribute to ..." 로 기대를 말한다.

### 3.19 Richards et al., "Adaptive-Control-Oriented Meta-Learning for Nonlinear Systems" (RSS 2021)

- 읽은 범위: 초록, I 전문(Contributions 포함), VI 도입, VI-C 앞부분, VII 전문, 그림 1 캡션.
- 절 구성과 분량: I. INTRODUCTION(약 610) / II. RELATED WORK — A. Control-Oriented System Identification, B. Adaptive Control, C. Meta-Learning(약 1,020) / III. PROBLEM STATEMENT(약 300) / IV. BI-LEVEL META-LEARNING(약 450) / V. ADAPTIVE CONTROL AS A BASE-LEARNER — A~C(약 1,940) / VI. EXPERIMENTS — A. Baselines, B. Data Generation and Training, C. Testing with Distribution Shift, D. Results and Discussion(약 2,400) / VII. CONCLUSIONS & FUTURE WORK(약 280).
- **시뮬레이션만으로 구성된 논문이다**(바람을 받는 평면 회전익기 모델).
- 초록(6문장): 필요 → 기존 방법의 전제 → "However, it is often difficult to specify such features a priori, such as for aerodynamic disturbances on rotorcraft ..." → "In this paper, we turn to ..." → "Our key insight is that ... rather than ..." → 평가 대상을 그대로 밝힌 결과 문장("With a nonlinear planar rotorcraft subject to wind, we demonstrate that our adaptive controller outperforms ...").
- 기여: 굵은 머리말 "Contributions:" 서술형 문단. "we acknowledge this distinction ... and propose ...", "We formalize ...", "We discuss how ...", "Through our experiments, we show that ...", 마지막에 재현 코드 주소.
- 실험 소절 이름에 평가의 엄격함이 드러난다: "Testing with Distribution Shift". 시험 분포를 학습 분포보다 넓게 잡은 것을 그림으로 보이고 이유를 쓴다("the test distribution has a higher mode and larger support than the training distribution ... This ensures the generalizability of each approach is tested"). 시험 궤적 200개. 기준선에 불리하지 않도록 한 조치도 쓴다("However, for the sake of comparison, we test every method with various manually chosen gains ...").
- 실기 부재를 다루는 방식: 초록의 결과 문장에서 대상이 시뮬레이션 모델임을 먼저 밝히고, 대신 (1) 분포 밖 시험 (2) 다수의 시험 궤적 (3) 코드 공개로 신뢰를 확보한다. 그런데도 3.14의 Neural-Fly는 이 논문을 "simulation without experiment validation" 이라고 적었다. 시뮬레이션 논문은 이렇게 인용된다는 점을 감안해야 한다.

### 3.20 Lee et al., "Geometric Tracking Control of a Quadrotor UAV on SE(3)" (CDC 2010)

- 읽은 범위(arXiv v1): 초록, I 전문, IV 도입, V 전문. II·III(모델, 제어기, 증명)은 제목과 분량만 확인했다.
- 절 구성과 분량: I. INTRODUCTION(약 570) / II. QUADROTOR DYNAMICS MODEL(약 570) / III. GEOMETRIC TRACKING CONTROL ON SE(3) — A. Tracking Errors, B. Tracking Controller, C. Exponential Asymptotic Stability, D. Almost Global Exponential Attractiveness, E. Properties and Extensions(약 2,380) / IV. NUMERICAL EXAMPLE(약 470) / V. CONCLUSION(약 170) / APPENDIX(증명).
- **수치 예제만 있는 논문이다.** 실험이 본문의 약 10%이고 절 이름도 "NUMERICAL EXAMPLE" 이다. 기여가 이론(제어기와 안정성 증명)이기 때문에 가능한 구성이다.
- 초록(5문장): "This paper provides new results for ..." → 문제의 구조(입력 4, 자유도 6, 출력 4) → 모델 → 제어기와 성질 → "Several numerical examples, including an example in which the quadrotor recovers from being initially upside down, illustrate the versatility of the controller." 수치 예제의 동사는 "prove" 나 "demonstrate" 가 아니라 "illustrate" 이다.
- 서론: 플랫폼 소개 → 공백("Despite the substantial interest ..., little attention has been paid to ...") → 기존 방법의 근본 한계(오일러 각의 특이점) → 접근의 배경(기하 제어) → "In this paper, we develop ..." → 차별점("Compared to other geometric control approaches ..., this is distinct in the sense that ...") → 논문 구성 안내. 증명은 부록으로 보낸다("Proofs are relegated to the Appendix.").

### 3.21 Kaufmann et al., "Deep Drone Acrobatics" (RSS 2020)

- 읽은 범위: 초록 일부(그림 1 캡션과 섞여 추출됨), I 뒷부분(접근과 평가 요약), V 도입, VI 전문. 2단 추출이 뒤섞여 절반 정도만 문장 단위로 읽을 수 있었다.
- 절 구성과 분량: I. INTRODUCTION(약 650) / II. RELATED WORK(약 390) / III. OVERVIEW(약 730) / IV. METHOD — A. Reference Trajectories, B. Privileged Expert, C. Learning, D. Sensorimotor Controller, E. Implementation Details(약 2,640) / V. EXPERIMENTS — A. Experimental Setup, B. Experiments in Simulation, C. Deployment in the Physical World(약 1,440) / VI. CONCLUSION(약 210).
- 방법 앞에 "OVERVIEW" 절을 따로 두어 문제 설정과 전체 흐름을 먼저 설명한다.
- 서론에서 시뮬레이션 학습의 이점을 번호로 든다("Learning agile maneuvers entirely in simulation has several advantages: (i) ... (ii) training is safe and does not pose any physical risk to the quadrotor, and (iii) ...").
- 실험 도입: 질문 형식이되 번호 없이 문장으로 쓴다("We design our evaluation procedure to address the following questions. Is the presented sensorimotor controller advantageous to a standard decomposition of state estimation and control? What is the role of input abstraction in facilitating transfer from simulation to reality? Finally, we validate our design choices with ablation studies."). 같은 연구실의 3.3, 3.23, 3.26이 같은 틀을 쓴다.
- 결론 첫 문장이 주장이다: "Our approach is the first to enable an autonomous flying machine to perform ...". 마지막 문장은 일반화("The presented methodology is not limited to autonomous flight ...").

### 3.22 Loquercio et al., "Learning High-Speed Flight in the Wild" (Science Robotics 2021)

- 읽은 범위: 초록, 1. INTRODUCTION 뒷부분(방법 요약과 결과 요약), 2. RESULTS 도입, 3. DISCUSSION 전문.
- 절 구성과 분량: Abstract / 1. INTRODUCTION(약 1,340) / 2. RESULTS — A. High-Speed Flight in the Wild(약 1,140), B. Controlled experiments(약 1,600), C. Computational cost(약 880), D. The effect of latency and sensor noise(약 740) / 3. DISCUSSION(약 620) / 4. MATERIALS AND METHODS — A. The privileged expert, B. The student policy, C. Training environments, D. Method validation(약 3,600).
- 초록(9문장): 능력과 현실의 차이 → 기존 구조(감지·지도·계획의 분리) → 그 구조의 문제(지연, 오차 누적) → "Here we propose an end-to-end approach that ..." → "The key principle is to ..." → 그 효과 → 학습 방식 → 전이 결과(처음 보는 환경의 구체적 나열) → "Our work demonstrates that ..., outperforming traditional obstacle avoidance pipelines." 초록에 수치가 없다.
- RESULTS 첫 문단이 결과 전체의 요약이다: "Our experiments in simulation show that the proposed approach reduces the failure rate up to 10 times with respect to state-of-the-art methods. We confirm our results in a variety of real-world environments ...". 시뮬레이션의 통제 실험이 정량 비교를 맡고 실기는 확인을 맡는다.
- DISCUSSION의 한계 서술이 가장 구체적이다: "We see several opportunities for future work. Currently, the learned policy exhibits low success rates at average speeds of 10 m s−1 or higher in the real world. ... This is mainly because of the fact that ... The second reason for the performance drop ... is the mismatch between the simulated and physical drone ... A third reason is perception latency ...". 실패하는 조건을 수치로 밝히고 원인을 세 가지로 나누며, 원인마다 해결 방향을 붙인다. 응용 예에 배송(delivery)이 들어 있다.

### 3.23 Torrente et al., "Data-Driven MPC for Quadrotors" (RA-L 2021)

- 읽은 범위: 초록, I 뒷부분(Contributions), IV 도입, V 전문.
- 절 구성과 분량: I. INTRODUCTION(약 830) / II. RELATED WORK(약 990) / III. METHODOLOGY — A. Notation, B. Nominal Quadrotor Dynamics Model, C. Gaussian Process-Augmented Dynamics, D. MPC Formulation, E. Practical Implementation, F. Data Collection and Model Learning(약 1,440) / IV. EXPERIMENTS AND RESULTS — A. Experimental Setup, B. Experiments in Simulation, C. Experiments in the Real World(약 2,360) / V. CONCLUSION(약 190).
- 본 논문과 구조가 같다: **공칭 모델 + 자료로 학습한 잔차**를 기존 제어 루프 안에 넣는다.
- 초록(5문장): 문제 → 원인과 어려움 → 요구 조건("This necessitates a modeling procedure that is both accurate and efficient to evaluate.") → "Therefore, we present an approach to ..., leading to up to 70% reduction in trajectory tracking error at high speeds." → 검증 범위와 조건 수치("in synthetic and real-world experiments at speeds of up to 14 m/s and accelerations beyond 4g"). 다섯 문장 안에 방법, 대표 수치, 비교 대상, 시험 조건이 모두 들어 있다. 본 논문 초록의 본보기로 적합하다.
- 기여: 굵은 머리말 "Contributions" 서술형 문단. 선행연구의 확장임을 숨기지 않는다("We extend the approach presented in [11, 12] to three-dimensional GP predictions for the quadrotor platform."). 잔차를 배우는 이유를 한 문장으로("Learning the residual dynamics simplifies the learning problem and allows ...").
- 실험 도입: "We design our evaluation procedure to address the following questions: (i) What is the contribution of the learned dynamics ... in a closed-loop tracking task? (ii) How does our GP-MPC compare to ...? (iii) How does the learned model generalize to unseen trajectories? Finally, we validate our design choices with ablation studies."
- 결론: 현재 시제 요약 뒤에 후속 연구 두 가지("On one hand, ... On the other hand, ...").

### 3.24 Bauersfeld et al., "NeuroBEM: Hybrid Aerodynamic Quadrotor Model" (RSS 2021)

- 읽은 범위: 초록, I 뒷부분(Contribution), VI, VII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 890) / II. RELATED WORK(약 710) / III. QUADROTOR MODEL — A. Notation, B. Quadrotor Dynamics, C. Rotor Model: Quadratic, D. Rotor Model: BEM, E. Learned Residual Dynamics(약 2,700) / IV. EXPERIMENTAL SETUP — A. Data Collection, B. Quadrotor Platform, C. Control System, D. Simulator Extension(약 700) / V. EXPERIMENTS AND RESULTS — A. Experimental Setup, B. Comparison of Predictive Performance, C. Closed-Loop Comparison(약 1,700) / VI. DISCUSSION(약 630) / VII. CONCLUSION(약 180).
- **물리 모델 + 학습 잔차** 논문이다. 초록이 두 진영의 한계를 차례로 말한 뒤 결합을 제시한다: "First principles fail to capture such aerodynamic effects ... Data-driven approaches try to capture aerodynamic effects with blackbox modeling ...; however, they struggle to robustly generalize ... Our hybrid approach unifies and outperforms both ...".
- 기준선 설계: 결합의 각 성분을 단독으로 쓴 것(물리만, 학습만: "None+NN")과 기존 파라미터 모델("PolyFit")을 모두 비교해 "outperforms each of its compositional submodules" 를 보인다. 잔차가 좋은 물리 모델 위에서 더 잘 배운다는 상호작용도 수치로 적는다("the learned residual prediction achieves up to 30% better performance when combined with a rotor model based on blade-element-momentum theory").
- 이득이 없는 영역을 스스로 밝힌다: "While the proposed approach significantly improves upon state-of-the-art ... for highly aggressive maneuvers by up to 60%, its advantages for slow speed trajectories below 5 m s−1 are limited. Our experiments indicate that for such slow trajectories, a traditional parametric approach such as [13] achieves very strong performance at a lower computational cost." 본 논문의 "평균풍 없이 돌풍만 있으면 이득이 사라진다"를 쓰는 본보기이다.
- 지표와 최종 목표의 차이도 적는다: "accurate aerodynamic force and torque prediction does not necessarily translate to good closed-loop performance, as demonstrated in our evaluation." 순수 학습 잔차가 추락으로 이어진 사례도 한 문장으로 보고한다.
- 초록과 결론에 "unprecedented accuracy", "astonishing accuracy" 같은 강한 표현이 있다. 이 문서에서 읽은 다른 논문들에 비해 드문 편이며, 본 논문에서는 따르지 않는 편이 안전하다.

### 3.25 Rudin et al., "Learning to Walk in Minutes Using Massively Parallel Deep Reinforcement Learning" (CoRL 2021)

- 읽은 범위: 초록, 서론 앞 절반, 실기 배포 문단, 결론 전문. 소절 제목은 추출하지 못했다(CoRL 양식의 번호가 본문과 분리되어 추출됨).
- 본문 약 4,850단어(참고문헌 제외).
- 초록(8문장): "In this work, we present and study a training set-up that ..." → 분석 대상 → 추가 제안(curriculum) → 평가 과제 → 대표 수치("in under four minutes, and in twenty minutes for uneven terrain") → 비교("a speedup of multiple orders of magnitude compared to previous work") → 실기 전이("Finally, we transfer the policies to the real robot to validate the approach.") → 코드 공개.
- 결론에서 논문의 목적과 비목적을 구분한다: "The purpose of this work is not to obtain the absolute best-performing policy with the highest robustness. For that use case, many other techniques can be incorporated into the pipeline. We aim to show that ...". 심사자가 물을 "왜 최고 성능이 아닌가"를 먼저 막는 문장이다.
- 실기의 불리한 결과: "Unfortunately, this height map is far from perfect, which results in a decrease in robustness between simulation and reality. We observe that these issues mainly occur at high velocities and therefore reduce the maximum linear velocity commands to 0.6 m/s for policies deployed on the hardware."

### 3.26 Kaufmann et al., "A Benchmark Comparison of Learned Control Policies for Agile Quadrotor Flight" (ICRA 2022)

- 읽은 범위: 초록, 그림 1 캡션, I 뒷부분, V 도입, VI 전문.
- 절 구성과 분량: I. INTRODUCTION(약 580) / II. RELATED WORK(약 740) / III. QUADROTOR DYNAMICS — A. Notation, B. Quadrotor Dynamics(약 660) / IV. METHODOLOGY — A. Observations, Actions, and Rewards, B. Policy Learning, C. Training Details(약 1,110) / V. EXPERIMENTS — A. Simulation Experiments(약 1,170), B. Real World Experiments(약 270) / VI. CONCLUSION(약 110).
- 초록(5문장): 배경 → 학습 기반 제어의 가능성 → 실기 학습의 불가능 → 시뮬레이션 학습의 조건(영역 차이에 강건해야 함) → "In this work, we make two contributions: (i) we perform the first benchmark comparison ... and show that ...; (ii) we demonstrate for the first time that ... at speeds over 45 km/h." 기여를 초록 안에서 번호로 센다.
- 실험: "Specifically, we design our experiments to answer the following research questions: (i) How is the peak control performance in situation of perfect model identification affected by ...? (ii) How does the choice of action space affect the robustness against model mismatch? (iii) What is the impact of ... on training data requirement?" 시험 조건의 범위를 밝힌다("All test trajectories are within the distribution of training trajectories and are feasible").
- **분량 배분**: 시뮬레이션 실험이 약 1,170단어, 실기 실험이 약 270단어이다. 정량 비교의 대부분을 시뮬레이션에서 하고("In a set of controlled experiments in simulation, ...") 모델 불일치에 대한 강건성도 시뮬레이션에서 모델을 바꿔 가며 잰다.
- 결론(110단어): 과거 시제 네 문장과 의의 한 문장("This work can serve as guideline for future work ...").

### 3.27 Lambert et al., "Low-Level Control of a Quadrotor With Deep Model-Based Reinforcement Learning" (RA-L 2019)

- 읽은 범위: 초록, VII, VIII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 670) / II. RELATED WORK — A. Attitude and Hover Control of Quadrotors, B. Learning for Quadrotors, C. Model-based Reinforcement Learning(약 1,060) / III. EXPERIMENTAL SETUP(약 430) / IV. LEARNING FORWARD DYNAMICS(약 830) / V. LOW LEVEL MODEL-BASED CONTROL(약 780) / VI. EXPERIMENTAL EVALUATION — A. Experimental Setting, B. Learning Process, C. Performance Summary(약 840) / VII. DISCUSSION AND LIMITATIONS(약 290) / VIII. CONCLUSIONS AND FUTURE WORK(약 290) / IX. APPENDIX.
- 결과가 수수한 논문이 어떻게 쓰였는지 보여 준다. 초록의 마지막 문장이 수치를 그대로 말한다("the quadrotor achieved hovering capability of up to 6 seconds with 3 minutes of experimental training data"). 논문의 성격을 스스로 규정한다("we argue for ...", "we explore the capabilities of ...", "This work is an exploration of ...").
- 한계를 절 제목에 올린다("DISCUSSION AND LIMITATIONS"). 성능이 낮은 원인을 "First, ... Additionally, ..." 로 나열하고 조사할 항목을 구체적으로 적는다.

### 3.28 Faessler et al., "Differential Flatness of Quadrotor Dynamics Subject to Rotor Drag for Accurate Tracking of High-Speed Trajectories" (RA-L 2018)

- 읽은 범위: 초록, I-B(Related Work), VIII, IX 전문, 표 I·그림 7 캡션.
- 절 구성과 분량: I. INTRODUCTION — A. Motivation(약 360), B. Related Work(약 320) / II. NOMENCLATURE(약 350) / III. MODEL(약 310) / IV. DIFFERENTIAL FLATNESS(약 930) / V. CONTROL LAW(약 390) / VI. DRAG COEFFICIENTS ESTIMATION(약 320) / VII. EXPERIMENTS — A. Experimental Setup, B. Trajectories, C. Drag Coefficients Identification, D. Trajectory Tracking Performance(약 1,680) / VIII. COMPARISON TO OTHER CONTROL METHODS(약 710) / IX. CONCLUSION(약 130) / 기술 보고서 부록.
- 초록(6문장): "In this paper, we prove that ..." → 그 성질의 용도 → 제어 법칙 → 비교("Compared to state-of-the-art control methods, which treat the rotor drag as an unknown disturbance, our method reduces the trajectory tracking error significantly.") → 부수 기여(계수 식별 방법) → 검증. 초록에는 수치가 없고 결론에 있다("reduces the root mean squared tracking error by 50 % independently of the executed trajectory").
- 기호를 별도 절(NOMENCLATURE)로 정의하고 용어 구분도 거기서 한다(reference values 대 desired values).
- 실험으로 비교하지 못한 방법은 독립 절에서 **정성 비교**한다("In this section, we present a qualitative comparison to other quadrotor controllers that consider rotor drag effects ..."). 각 선행연구의 모델 가정, 생략한 항, 실험 조건(시뮬레이션인지, 최고 속도가 얼마인지)을 한 문단씩 적고, 상대의 장점도 인정한다("unlike us also show trajectory tracking improvements in vertical flight"). 본 논문에서 재현할 수 없는 선행 투척·에어드롭 연구를 다룰 때 쓸 수 있는 형식이다.
- 표 캡션이 실험 조건을 모두 담는다(오차의 정의, 반복 횟수 "over ten loops", 비교하는 세 조건). 교차 검증 설계: 한 궤적에서 식별한 계수를 다른 궤적에 적용한다.

### 3.29 Zhou et al., "EGO-Planner: An ESDF-free Gradient-based Local Planner for Quadrotors" (RA-L 2021)

- 읽은 범위: 초록, I 뒷부분(기여 목록), VII 전문.
- 절 구성과 분량: I. INTRODUCTION(약 820) / II. RELATED WORK — A. Gradient-based Motion Planning, B. Euclidean Signed Distance Field (ESDF)(약 450) / III. COLLISION AVOIDANCE FORCE ESTIMATION(약 340) / IV. GRADIENT-BASED TRAJECTORY OPTIMIZATION — A. Problem Formulation, B. Numerical Optimization(약 1,700) / V. TIME RE-ALLOCATION AND TRAJECTORY REFINEMENT(약 570) / VI. EXPERIMENT RESULTS — A. Implementation Details, B. Optimization Algorithms Comparison, C. Trajectory Generation With & Without ESDF, D. Multiple Planners Comparison, E. Real-world Experiments(약 1,330) / VII. CONCLUSION AND FUTURE WORK(약 90).
- 초록(8문장): 기존 방식과 그 핵심 부품 → "Nevertheless, computing such a field has much redundancy ..." → "In this paper, an ESDF-free gradient-based planning framework is proposed, which significantly reduces computation time." → 핵심 개선 → 세부 둘 → 검증 → 코드 공개. 수동태가 많다.
- 기여 목록: "Contributions of this letter are:" 뒤 번호 3개, 모두 "We propose / We propose / We integrate ... and release our software" 로 시작한다.
- 비교 주장에 양보를 넣는다: "It achieves comparable performance to some state-of-the-art ESDF-based planners but reduces computation time for over an order of magnitude." 모든 면에서 이긴다고 하지 않고, 같은 성능에 다른 비용이라고 말한다. 본 논문의 "같은 배달 시간과 배달률에서 착지 오차를 줄인다"와 같은 꼴이다.
- 실험 소절 이름이 비교 대상을 그대로 말한다("Trajectory Generation With & Without ESDF", "Multiple Planners Comparison").

### 3.30 Tobin et al., "Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World" (IROS 2017)

- 읽은 범위: 초록, I 뒷부분, IV 도입(실험 목표), V 전문.
- 절 구성과 분량: I. INTRODUCTION(약 710) / II. RELATED WORK — A. Object detection and pose estimation for robotics, B. Domain adaptation, C. Bridging the reality gap(약 1,370) / III. METHOD — A. Domain randomization, B. Model architecture and training(약 770) / IV. EXPERIMENTS — A. Experimental Setup, B. Localization accuracy, C. Ablation study, D. Robotics experiments(약 1,560) / V. CONCLUSION(약 75).
- 초록(7문장): 큰 목표 → "This paper explores domain randomization, a simple technique for ..." → 직관 한 문장("With enough variability in the simulator, the real world may appear to the model as just another variation.") → 과제 범위 → 결과와 수치("accurate to 1.5 cm") → 시연 → "To our knowledge, this is the first successful transfer of ...".
- 실험 목표를 (a)(b)(c)로 적는다: "The goals of our experiments are: (a) Evaluate ... (b) Assess which elements of our approach are most critical ... (c) Determine whether ...". 하이퍼파라미터 탐색 범위와 보고 기준도 밝힌다("we performed a small hyperparameter search ... We report the performance of the best network.").
- 논문의 지위를 낮춰 잡는다: "This work is a first step toward ...", "we see sim-to-real transfer for object localization as a stepping stone to ...". 결론은 75단어이다.

## 4. 종합 패턴

30편(2.1의 28편 + 2.2의 2편)에서 되풀이되는 것만 적는다. "n편"이라는 집계는 읽은 범위 안에서 센 것이므로 하한으로 보아야 한다.

### 4.1 절 구성과 분량

IEEE 2단 양식의 학회·레터 논문(7–9쪽)은 거의 같은 뼈대를 쓴다.

```
I.   INTRODUCTION
II.  RELATED WORK
III. PROBLEM STATEMENT / PRELIMINARIES / OVERVIEW      (없는 논문도 많다)
IV.  METHOD (METHODOLOGY)                              (시뮬레이션 모델을 별도 절로 두기도 한다)
V.   EXPERIMENTS (EXPERIMENTS AND RESULTS / EVALUATION)
VI.  DISCUSSION (AND LIMITATIONS)                      (있는 논문이 절반 이하)
VII. CONCLUSION (AND FUTURE WORK)
```

| 절 | 본보기의 분량(단어) | 본문 대비 | 현재 원고(`wc -w`, LaTeX 명령 포함 근사) |
|----|---------------------|-----------|-------------------------------------------|
| Introduction | 350–1,330, 대부분 550–850 | 10–15% | 291 (약 3.5%) |
| Related Work | 390–1,060, 대부분 500–850 | 9–13% | 286 (약 3.4%) |
| Problem + Method(+ 시뮬레이션 모델) | 1,400–3,000 | 35–45% | 2,095 (약 25%) |
| Experiments | 900–2,400 | 25–40% | 4,828 (약 58%) |
| Discussion + Conclusion | 100–700, 결론만은 75–370 | 2–8% | 648 (약 8%) |

- 7–9쪽 논문의 참고문헌 제외 본문은 약 4,600–6,500단어이고 8쪽 논문은 대체로 5,400–6,000단어이다(3.1 5,932 / 3.3 5,874 / 3.7 5,553 / 3.8 5,893 / 3.12 5,820 / 3.23 5,988 / 3.29 5,502).
- 그림은 4–10개, 표는 0–7개이다(추출 텍스트에서 번호를 세어 얻은 근사값이며, 표는 덜 세어졌을 수 있다). 표가 5개를 넘는 논문은 3.26(7개) 하나였다.
- Science Robotics·Nature 양식(3.14, 3.15, 3.16, 3.22)은 INTRODUCTION → RESULTS → DISCUSSION → MATERIALS AND METHODS 순서이다. 결과를 방법보다 먼저 쓰므로 RESULTS 첫 문단이 결과 전체의 요약 역할을 한다. 이 습관(절 첫 문단에서 결론부터 말하기)은 IEEE 양식에도 옮겨 쓸 수 있다.
- 방법 절의 소절 이름은 구성 요소의 이름이다("Base Policy", "Adaptation Module", "Privileged Expert", "Nominal Quadrotor Dynamics Model", "Learned Residual Dynamics"). 실험 절의 소절 이름은 비교 대상이나 질문이다("Baseline Comparison on Deterministic Tracks", "Handling Race Track Changes", "Testing with Distribution Shift", "Trajectory Generation With & Without ESDF").
- 방법 절과 실험 절을 같은 순서로 맞추는 논문이 많다(3.5, 3.7, 3.13). 방법에서 A, B를 제안했으면 실험에서 A, B의 효과를 같은 순서로 보인다.

### 4.2 초록

- 길이는 5–11문장이고 7–9문장이 가장 많다.
- 순서는 거의 고정이다.
  1. 문제 또는 필요 (1–2문장)
  2. 공백: "However, ...", "Although ..., ... remains an open problem.", "Previous works ... but most lack ..." (1문장)
  3. 제안: "In this paper/work, we present/propose ...", "We present X, a ... that ...", "Here we introduce ..." (1문장)
  4. 핵심 아이디어 또는 구성 요소: "The key principle is ...", "Our key insight is that ...", "X builds on two key observations that ..." (1–2문장)
  5. 평가 범위와 대표 결과 (1–2문장)
  6. 의의 또는 "first" 주장, 영상·코드 주소 (0–1문장)
- 수치: 초록에 정량 결과가 있는 논문은 30편 중 11편이고 그 수는 1–3개이다. 신뢰구간이나 유의성 표시를 초록에 넣은 논문은 없다. 수치가 없는 19편은 "significantly outperforms", "substantially smaller tracking error than state-of-the-art ..." 같은 비교 문장으로 대신하고 수치는 서론 마지막 문단에 둔다(3.6, 3.14).
- 수치의 꼴은 세 가지이다. (a) 비율: "up to 70% reduction in trajectory tracking error" (3.23), "50% reduced prediction errors" (3.24) (b) 조건의 극한: "at speeds of up to 14 m/s and accelerations beyond 4g" (3.23), "wind speeds up to 43.6 km/h (12.1 m/s)" (3.14) (c) 비용: "only using 12 minutes of flight data" (3.14), "in under four minutes" (3.25).
- 평가 범위를 초록에서 밝힌다. 실기가 있으면 "in simulation and the real world", 없으면 대상을 그대로 적는다("in six challenging MuJoCo tasks", "With a nonlinear planar rotorcraft subject to wind, we demonstrate ...", "Several numerical examples ... illustrate ...").
- "To the best of our knowledge, this is the first ..." 를 쓰는 논문이 30편 중 12편이다. 예외 없이 한정어를 길게 붙여 범위를 좁힌다(3.8: "the first meta-learning approach demonstrated on a real-world quadcopter using only real-world training data that successfully shows improvement in closed-loop performance compared to non-adaptive methods for suspended payload transportation").

### 4.3 서론

문단의 역할은 다음 순서가 가장 흔하다.

| 문단 | 역할 | 대표 문장 꼴 |
|------|------|--------------|
| 1 | 응용과 필요. 넓은 응용에서 한두 문장 만에 과제로 좁힌다 | 3.9(온라인 쇼핑 → 트럭-드론 배송 → 움직이는 트럭 착륙), 3.14("drone delivery requires transporting goods to a narrow target area in various weather conditions") |
| 2 | 왜 어려운가. 구체적 물리 현상이나 예를 든다 | 3.4(드라이버를 잡는 위치, 탁구공의 공기 저항), 3.6("derived based on steady-flow conditions, whereas most practical cases exhibit unsteady flow") |
| 3 | 기존 접근과 한계. 접근별로 묶어 각각 한계 한 가지 | 3.3(이산 최적화는 수 시간, 다항식·질점 근사는 구동 한계를 반영하지 못함) |
| 4 | 제안. 무엇을 어떻게 | "In this work, we present ...", "The key insight is that ..." |
| 5 | 기여와 평가 요약(수치 포함) | 아래 |
| (6) | 논문 구성 안내 | 2017–2018년 논문에 있고(3.1, 3.5, 3.17, 3.20) 이후 논문에는 거의 없다 |

- 첫 쪽에 그림 1(과제를 한눈에 보여 주는 사진이나 합성 이미지)이 있다. 3.8과 3.10은 서론 첫 문장이 그림 1을 가리킨다("Consider the task illustrated in Figure 1: ...").
- 질문으로 문단을 전환하는 수사가 자주 보인다: "Can we automate this process?" (3.13), "Why is designing a feedback controller for many tasks hard with classical methods?" (3.7), "What should be done when a policy ... performs below par?" (3.10), "But, how?" (3.11).
- 기여의 형식은 네 가지이다.
  - bullet 또는 번호 목록(3.2 4개, 3.13 3개, 3.17 4개, 3.29 3개): 2–4개. 동사로 시작하거나("We propose ...", "We show that ...", "We demonstrate that ...") 명사구로 시작한다("A system for ...", "An investigation of ...").
  - 굵은 머리말 "Contributions" 서술형 문단(3.3, 3.6, 3.19, 3.23, 3.24): 6–8문장. 방법 한 문장, 차별점, 실험이 보인 것, 대표 수치.
  - "twofold" 한 문장(3.5, 3.26): "The contribution of this paper is twofold: (i) ... (ii) ...".
  - 단일 문장(3.4, 3.7, 3.8): "The main contribution of this paper is a methodology that ...".
- 기여에 쓰는 동사는 성격별로 다르다. 방법: propose, present, introduce, develop, formalize. 증명: prove, show. 실험: demonstrate, show, evaluate, validate, investigate, analyze. 공개물: release, provide, open-source.
- 기여 항목 안에 실험 결론을 미리 말하는 논문이 있다(3.3: "Our empirical results indicate that: 1) ... but sacrifices the performance guarantees ..., 2) ..., 3) ..."). 불리한 점을 기여 문단에서 먼저 인정한다.

### 4.4 중심 명제와 실험의 대응

- 실험 절 첫 문단에 질문(또는 목표, 주장)을 번호로 적는 논문이 30편 중 9편이다(3.3, 3.4, 3.7, 3.8, 3.10, 3.21, 3.23, 3.26, 3.30). 질문은 3–6개이고 대부분 3–4개이다.
- 질문의 꼴은 정해져 있다. (i) 기준선보다 나은가("How does ... compare to ...?") (ii) 처음 보는 조건으로 일반화하는가("How does the learned model generalize to unseen ...?") (iii) 어느 요소가 필요한가("What is the contribution of ...?", "Assess which elements of our approach are most critical") (iv) 실기에서 실행되는가("Can the trajectory generated by our policy be executed with a physical quadrotor?"). 3.21, 3.23은 마지막을 "Finally, we validate our design choices with ablation studies." 로 닫는다.
- 질문과 소절이 일대일로 대응하고, 3.8은 본문 문장 끝에 "(Q5)" 처럼 표시까지 한다.
- 명제를 한 문장으로 만들어 초록·서론·결론에서 같은 문장으로 되풀이하는 논문이 강하다(3.15: "not that it optimizes its objective better but that it optimizes a better objective", 3.7: "decomposing them into a part that is solved efficiently by conventional feedback control methods, and the residual which is solved with RL").
- 원인을 주장할 때는 후보를 세우고 통제 실험으로 가른다(3.15의 두 후보, 3.10의 "Expert Explore" 기준선: "designed to disentangle the causes of RPL's success").

### 4.5 Related Work

- 묶는 단위는 **접근 방식**이다. 2–4묶음이고, 굵은 문단 머리말(3.2, 3.4)이나 소절(3.12, 3.13, 3.19, 3.27, 3.29, 3.30)로 나눈다. 분량이 빠듯한 논문은 문단 머리말을 쓴다.
- 각 묶음의 끝 문장이 차별화 문장이다. 꼴은 다음과 같다.
  - "In contrast to prior work, we make no assumptions on ..., nor do we assume ..." (3.4)
  - "In contrast, our data-driven method only requires ..." (3.8)
  - "The common problem of these approaches is ..." (3.2)
  - "We extend these works by showing that ..." (3.28)
  - "However, robust policy learning optimizes average performance under a broad range of conditions rather than achieving precise control by adapting to specific environments." (3.14)
- 가장 가까운 선행연구 한두 편을 지목해 차이를 항목으로 센다: "The approaches most related to ours are ... In contrast to their work i) ... v) ..." (3.2), "The most comparable work ... is that of Lee et al. [32] which, unlike our work, relies on ..." (3.11), "Most closely related to our work, ... concurrently and independently explores ... Our work instead focuses on ..." (3.7).
- 선행연구의 한계를 **조건의 수치**로 적는 방식이 설득력이 있다(3.9: 플랫폼 속도와 착륙 시간, 3.28: 각 선행연구의 최고 속도와 시뮬레이션 여부).
- 위치는 서론 뒤가 표준이다. 서론의 소절로 넣거나(3.5, 3.9, 3.28) 뒤로 보내거나(3.7) 아예 없는(3.1, 3.6, 3.20) 논문도 있다.
- 실험으로 비교할 수 없는 선행 방법은 정성 비교 절이나 기능 비교표로 다룬다(3.28의 VIII절, 3.18의 표 I).

### 4.6 Method

- 전개 순서: (문제 정의와 가정) → (기호) → 물리·공칭 모델 → 학습하는 부분 → 학습 절차 → 구현·배포. 가정은 bullet로 명시하기도 한다(3.2: "We make the following assumptions: ...").
- 방법의 전체 그림(시스템 그림)은 2쪽 위쪽에 있고, 서론이나 방법 첫 문단이 그 그림을 따라가며 설명한다(3.11의 그림 2, 3.14의 그림 2, 3.9의 그림 2).
- 방법이 여러 부품으로 되어 있으면 "OVERVIEW" 를 먼저 둔다(3.4 "METHOD OVERVIEW", 3.21 "OVERVIEW", 3.9 "SYSTEM OVERVIEW").
- 잔차 학습 논문 다섯 편(3.4, 3.6, 3.7, 3.23, 3.24)의 공통 순서는 다음과 같다.
  1. 물리 기반(또는 기존) 부품의 식을 적는다.
  2. 그 부품의 장점을 인정한다("closed-form solution, generalizes well to new landing locations").
  3. 그 부품의 가정이 깨지는 지점을 구체적으로 든다("First, it assumes that the effects of aerodynamic drag are negligible. ... Second, ...").
  4. 잔차를 한 줄 식으로 정의한다($v = \hat v + \delta$, $u = \pi_H(s_m) + \pi_\theta(s_m, s_o)$, $\pi_\theta(s) = \pi(s) + f_\theta(s)$).
  5. 잔차가 **어느 공간에** 더해지는지와 그 이유를 말한다(3.4의 그림 3: 상태 예측의 잔차와 제어 변수의 잔차를 도식으로 구분).
  6. 정답 라벨이 어떻게 만들어지는지를 식이나 그림으로 보인다(3.4의 $\bar\delta$, 3.14의 그림 3).
- 핵심을 한 문장으로 못 박는다: "The key insight of residual RL is that ..." (3.7), "The key insight is that when we command a certain movement ..., the actual movement differs ... in a way that depends on the extrinsics." (3.11), "Our key insight is that ... rather than ..." (3.19).
- 재현에 필요한 값(랜덤화 범위, 보상 계수, 학습 설정)은 표 한두 장에 모으고 본문은 설계 이유만 말한다(3.12의 표 I).

### 4.7 Experiments

- 순서: Experimental Setup → 기준선 비교 → 일반화·강건성 → Ablation → (계산 비용) → 실기.
- 기준선은 역할이 분명한 것들로 구성한다.

| 역할 | 예 |
|------|-----|
| 관행적·고전적 방법(충분히 조정한 것) | 3.1 선형 MPC, 3.2 Mellinger 제어기, 3.11 제조사 제어기, 3.17 PID(Ziegler-Nichols 후 수동 조정) |
| 제안 방법에서 학습 성분을 뺀 것 | 3.4 Physics-only, 3.6 $\hat f_a \equiv 0$, 3.9 standard BLSC, 3.10 Initial policy, 3.11 RMA w/o Adaptation, 3.23 nominal MPC |
| 학습만 쓴 것(물리 없이) | 3.4 Regression, 3.10 DDPG+HER from scratch, 3.24 None+NN |
| 같은 목적의 다른 학습 방식 | 3.8 MBRL with history, 3.11 System Identification·AWR·Robust(DR) |
| 상한·하한 | 3.3 CPC("theoretical limit"), 3.11 Expert("upper bound"), 3.14 측위 정밀도 1 cm("practical lower bound"), 3.15 이론적 최적 랩 타임 |

- 기준선을 고른 이유와 뺀 이유를 쓴다("Since there are no comparable available algorithms that can ..., we compare our approach to three baselines based on variations of the proposed method" (3.4), "We do not compare to sampling-based methods due to ..." (3.3)). 공정성 문장을 넣는다("Learning baselines were trained with the same architecture, reward function and other hyper-parameters." (3.11)).
- 결과 문단은 "표·그림 지목 → 관찰(수치) → 해석 한 문장" 이다. 해석 문장은 "This suggests that ...", "This is likely because ...", "As expected, ..." 로 시작한다. 표 뒤에 번호 붙인 관찰을 쓰는 논문도 있다(3.2).
- 통계: 반복 수를 반드시 밝힌다(seed 5개: 3.2, 3.10 / 100 rollouts: 3.1 / 무작위 트랙 1,000개: 3.3 / 시험 궤적 200개: 3.19 / 표적당 10회: 3.5 / 5 trials: 3.8). 평균 ± 표준편차가 가장 흔하다(3.10, 3.12). 읽은 범위에서 부트스트랩 신뢰구간이나 쌍 비교 검정을 본문에 쓴 논문은 없었다. 현재 원고의 통계 처리는 본보기보다 엄격하다.
- 일반화 실험은 "학습 분포 밖"임을 명시한다(3.19 "Testing with Distribution Shift", 3.3 처음 보는 트랙 1,000개, 3.4 Seen/Unseen 열). 반대로 분포 안에서만 시험했으면 그것도 밝힌다(3.26: "All test trajectories are within the distribution of training trajectories").
- Ablation은 표 한 장이 표준이다(3.2 표 III, 3.12 표 III, 3.3 표 V). 요소를 하나씩 빼고, 결론은 "어느 요소가 필수인가"로 한 문단에 정리한다.
- 불리한 결과를 감추지 않는다. 꼴은 "양보 + 범위 + 원인"이다: "its advantages for slow speed trajectories below 5 m s−1 are limited" (3.24), "domain randomization is capable of improving results, but the extent of the improvement is moderate" (3.2), "Since randomization is not a free meal, we should use it only when necessary." (3.13), "However, executing the trajectory results in large tracking errors." (3.3).
- 한계는 Discussion이나 Conclusion에 1–4개를 쓴다. 각 한계는 "가정 → 그 가정이 깨질 때의 결과 → 후속 방향"의 세 부분이다(3.4의 네 항목, 3.16: "assumes that ... If this assumption fails, the system can fail. Robustness ... can be provided by ..."). 한계를 8개씩 나열한 논문은 없었다.
- 실기 실험의 분량은 생각보다 작다(3.3 약 150단어, 3.26 약 270단어). 정량 비교는 시뮬레이션의 통제 실험이 맡고 실기는 "실행된다"는 확인을 맡는 구성이 흔하다(3.22, 3.26).

### 4.8 문체

- 일인칭 복수 능동("We ...")이 기본이다. 수동태가 많은 논문은 3.3의 초록과 3.29 정도이다.
- 시제: 방법과 일반적 주장은 현재("Our approach combines ..."), 수행한 실험은 과거("We conducted 10 throws ..."), 표·그림이 보여 주는 것은 현재("Table I shows ..."), 결론은 과거 또는 현재완료("We presented ...", "We have shown ...").
- 강도 조절: 측정한 사실은 단정하고 원인과 일반화는 낮춘다.
  - 원인 추정: "We believe that this is due to ...", "This is likely because ...", "We suspect that ...", "We hypothesize that ...", "We postulate three main causes ...".
  - 일반화: "These findings suggest that ... has the potential for ... and merits further investigation." (3.3), "This suggests that we could usefully apply ..." (3.7), "Our experimental results suggest that ..." (3.10).
  - 범위 한정: "on almost every metric" (3.17), "in most comparable scenarios" (3.5), "comparable performance to some state-of-the-art ... planners" (3.29).
- 수치 제시: 비교 대상과 조건을 같은 문장에 넣는다. "from 0.13 m to 0" (3.6), "within 5.2 % of the theoretical limit" (3.3), "4 % and 71 % respectively for 100 rollouts" (3.1), "0.91 ± 0.04, which is comparable to ... 0.89 ± 0.06" (3.12), "(at least 5 times faster than state of the art)" (3.5). "up to" 는 최댓값임을 밝히는 표현이므로 평균과 섞지 않는다.
- 강한 형용사("remarkably", "astonishing", "unprecedented")는 3.2와 3.24의 초록에 있으나 대다수는 쓰지 않는다. "significantly" 는 통계 검정 없이도 널리 쓰인다.
- 그림 캡션은 자족적이다. 구성은 (1) 무엇의 그림인가 (2) 패널·선·색의 뜻 (3) 조건 (4) 읽어야 할 결론이다. 예: "Fig. 7. Our method (Residual-physics) outperforms baseline alternatives in terms of throwing success rates in simulation on the Hammers object set." (3.4), 3.8의 표 I 캡션, 3.15의 그림 5 캡션. 캡션만 읽어도 논문의 주장을 따라갈 수 있다.
- 방법에 짧은 이름을 붙이고 초록 둘째·셋째 문장에서 정의한 뒤 끝까지 그 이름만 쓴다(Neural-Lander, RMA, RPL, Residual Physics, Swift).

### 4.9 실기 실험 없이 게재된 고피인용 논문이 실기 부재를 다루는 방식

읽은 30편 중 실기 실험이 전혀 없는 논문은 5편이다.

| 논문 | 무엇으로 평가했는가 | 기여의 성격 | 실기 부재를 다루는 문장 |
|------|---------------------|-------------|--------------------------|
| 3.10 Residual Policy Learning (arXiv 2018) | MuJoCo 과제 6개, seed 5개 | 일반적 방법 | 초록: "We study RPL in six challenging MuJoCo tasks involving partial observability, sensor noise, model misspecification, and controller miscalibration." 사과 없음 |
| 3.17 RL for UAV Attitude Control (ACM TCPS 2019) | Gazebo 기반 환경, PID와 비교 | 환경 공개 + 기준 평가 | "digital twin ... with the intention of eventually be used to transfer the trained controller to physical hardware", "can be considered as a first milestone", "we intend to transfer our trained agents onto a real aircraft" |
| 3.18 Learning to Fly (IROS 2021) | 예제 6개, 계산 성능 | 도구 | 실기 주장을 하지 않음. "Realism" 을 기능 목록 첫 항목으로 두고 모델링한 효과를 나열 |
| 3.19 Adaptive-Control-Oriented Meta-Learning (RSS 2021) | 바람을 받는 평면 회전익기, 시험 궤적 200개, 분포 밖 풍속 | 학습 정식화 | 초록: "With a nonlinear planar rotorcraft subject to wind, we demonstrate that ...". 코드 공개 |
| 3.20 Geometric Tracking Control on SE(3) (CDC 2010) | 수치 예제 2개 | 이론(증명) | "Several numerical examples ... illustrate the versatility of the controller." |

공통점은 다음과 같다.

1. **범위를 초록에서 먼저 밝힌다.** 평가 대상이 시뮬레이션임을 결과 문장의 주어나 부사구로 적는다. 숨기지도, 한 문장을 따로 내어 사과하지도 않는다.
2. **기여가 실기 없이도 성립하는 종류이다.** 일반적 방법(3.10), 이론(3.20), 도구(3.17, 3.18), 정식화(3.19)이다. "실제 기체에서 동작한다"를 기여로 내세운 논문은 없다.
3. **동사를 낮춘다.** 수치 예제에는 "illustrate", 시뮬레이션 결과에는 "we find", "our results highlight", "suggest" 를 쓰고 "prove", "validate in the real world" 는 쓰지 않는다.
4. **시뮬레이션의 대표성을 과제 설계로 확보한다.** 3.10은 과제마다 실제 문제(부분 관측, 센서 잡음, 모델 오차, 제어기 보정 오차)를 하나씩 심었고, 3.19는 시험 분포를 학습 분포보다 넓혔으며, 3.17은 실제 펌웨어의 믹서와 PID를 옮겨 와 기준선으로 썼다.
5. **통계를 늘린다.** seed 5개(3.10), 시험 궤적 200개(3.19).
6. **재현 수단을 공개한다.** 코드나 환경(3.10, 3.17, 3.18, 3.19).
7. **실기는 결론의 후속 과제 한 문장이다.** 계획표나 절차를 본문에 싣지 않는다.

실기가 있는 논문에서도 시뮬레이션의 비중과 한계를 다루는 문장이 참고가 된다.

- 3.4: "Although simulation provides a consistent and controlled environment for fair ablative analyses, the simulated environment does not model aerodynamics ... As a result, performance in simulation does not necessarily reflect performance in the real world."
- 3.2: 실기 전에 다른 시뮬레이터에서 확인하는 단계를 "Sim-to-Sim Verification" 이라는 소절로 둔다.
- 3.15: 같은 비교를 기체 모델 세 단계(nominal, realistic, real-world)에서 되풀이한다. 정책은 nominal 모델로 학습하고 더 충실한 모델에서 시험한다.
- 3.26: 모델 불일치에 대한 강건성을 시뮬레이션에서 모델을 바꿔 가며 잰다.

반대로, 시뮬레이션만 한 연구는 후속 논문에서 그 점이 지적된다.

- 3.14가 3.19를 두고: "[40] focuses on a planar and fully-actuated rotorcraft simulation without experiment validation and there is no stability or robustness analysis."
- 3.5가 선행연구를 두고: "Finally, results have been shown only in simulation [3, 2], or in real world experiments limited to two-dimensional motions [24, 25]."
- 3.28이 선행연구를 두고: "Simulation results are presented in [10] while real experiments with speeds of up to 2.5 m s−1 were conducted in [11]."

따라서 시뮬레이션 전용 논문은 "실기가 없어도 성립하는 기여"를 앞세우고, 실기에서 달라질 수 있는 부분을 스스로 특정해 두어야 한다.

## 5. 본 논문용 작성 지침

대상은 "바람 속에서 멈추지 않고 지나가며 페이로드를 낙하시키는 드론 배송(payload drop for drone delivery)"을 다루는 현재 원고이며, IROS 양식 8쪽(참고문헌 포함), 영어, double-anonymous를 전제로 한다. 수치는 현재 원고(`paper/sections/*.tex`)에 적힌 값을 예로 썼을 뿐이며 최종 표와 다시 대조해야 한다.

### 5.1 권장 절 구성

```
(Title, Abstract, Index Terms 없음: IROS는 키워드를 PaperPlaza에서 고른다)

I.   INTRODUCTION                                   약 0.9쪽, 600–750단어, 그림 1 포함
II.  RELATED WORK                                   약 0.6쪽, 450–600단어, 굵은 문단 머리말 3개
       Aerial payload delivery, drop, and throwing.
       Flight in wind and online adaptation.
       Residual learning on physics-based models.
III. PROBLEM FORMULATION                            약 0.5쪽
       A. Fly-By Payload Drop Task                  (과제, 기호, 성공 기준, 지표의 정의)
       B. Nominal Impact-Point Predictor            (낙하 궤적 적분식, 에어드롭 게이트, 예측기가 모르는 것 세 가지)
IV.  METHOD                                         약 2.0쪽, 그림 2(시스템 그림) 포함
       A. Overview                                  (비행과 조준 보정의 분리, 그림 2를 따라 설명)
       B. Flight Policy                             (관측, 행동, 보상은 표 1장, 학습 설정)
       C. Impact-Point Residual                     (잔차의 정의식, 정답 라벨, 입력, 주입 위치와 그 이유)
       D. Simulation Model and Randomization        (PX4 제어 체인, 벤치 실측 상수, 랜덤화 범위 표 1장)
       E. Refitting and Fine-Tuning                 (정책·플랜트가 바뀔 때의 절차)
V.   EXPERIMENTS                                    약 3.0쪽
       (도입: 연구 질문 Q1–Q4)
       A. Experimental Setup                        (비교 방법과 역할, 시나리오와 표본, 지표와 통계)
       B. Comparison with Baselines                 (Q1)
       C. Robustness to Unseen Conditions           (Q2, 이득이 사라지는 조건 포함)
       D. Ablation Study                            (Q3)
       E. Transfer across Policies and Simulators   (Q4, Gazebo + PX4 SITL)
VI.  DISCUSSION AND LIMITATIONS                     약 0.3쪽
VII. CONCLUSION                                     100–180단어
REFERENCES                                          약 0.6–0.7쪽
```

- 현재 원고의 `\subsection{Hardware Experiments}`(계획과 `\planned{}` 자리표시자, 빈 표)는 제출본에서 뺀다. 읽은 30편 가운데 수행하지 않은 실험의 계획을 본문에 실은 논문은 없다. 실기는 결론의 후속 과제 한두 문장으로 옮긴다(4.9의 7번).
- 현재의 "고찰" 절 세 소절(왜 착지점 공간이고 왜 지도학습인가 / 누적 평균과 GRU / 결합의 성질과 새 플랜트로 옮기는 절차)은 다음과 같이 나눈다. 첫째는 IV-C의 설계 근거 문단으로(3.4가 물리 제어기의 장단점을 방법 절에서 말하듯이), 둘째는 V-D ablation의 해석 문장으로, 셋째는 IV-E와 VI로 옮긴다.
- PROBLEM FORMULATION을 독립시키는 이유: 본 논문의 기여는 "잔차를 어디에 넣고 무엇을 정답으로 삼는가"이므로, 공칭 예측기가 무엇을 계산하고 무엇을 모르는지가 방법보다 먼저 나와야 한다(4.6의 잔차 논문 공통 순서 1–3).
- 분량 목표(본문 약 5,500단어 기준): Introduction 12% / Related Work 9% / Problem + Method 35% / Experiments 38% / Discussion + Conclusion 6%. 현재 원고에서 실험을 줄이고 서론과 관련연구를 각각 두 배 이상으로 늘려야 한다.

### 5.2 제목

- IEEE 안내는 "novel", "new" 를 제목에 쓰지 말라고 한다. 본보기의 제목은 "이름: 무엇을 하는가" 꼴이 30편 중 10편이고(Neural Lander, TossingBot, RMA, NeuroBEM, EGO-Planner, Neural-Fly 등), 나머지는 과제와 방법을 그대로 적는다("Data-Driven MPC for Quadrotors", "Control of a Quadrotor with Reinforcement Learning").
- 제목에 과제(fly-by payload drop 또는 payload delivery), 조건(wind), 방법의 성격(residual, impact point)을 넣는다. 시뮬레이션 전용이라는 점은 제목이 아니라 초록에서 밝힌다.
- 방법 이름 "RMR"은 원고가 기준선의 근거로 인용하는 "RMA"(3.11)와 한 글자 차이이다. 같은 표에 나란히 놓이면 혼동될 수 있으므로 이름을 바꿀지, 풀어 쓴 이름(Running-Mean Residual)을 더 자주 쓸지 검토한다.

### 5.3 초록 틀

- 한 문단, 7–8문장, 180–220단어(IEEE 안내의 상한은 250단어).
- 수치는 최대 3개: 대표 개선(절댓값 두 개 또는 비율 하나), 유지된 비용 지표 하나, 전이 결과 하나. 신뢰구간과 90 백분위 수치는 본문으로 보낸다.
- 약어는 방법 이름 하나만 정의한다. "PX4", "SITL" 은 초록에서는 풀어 쓴다("an open-source autopilot's control stack", "software-in-the-loop").

| 문장 | 역할 | 틀 (영어) |
|------|------|-----------|
| 1 | 필요 | "Releasing a payload while flying past the target, rather than hovering above it, shortens drone delivery, but ..." |
| 2 | 공백 | "However, the ballistic predictor that times the release does not know ⟨wind, payload drag variation, release delay⟩, and ⟨기존 방법의 귀결: 속도를 낮춘다 / 바람 없는 조건에서만 평가되었다⟩." |
| 3 | 제안 | "We present ⟨이름⟩, which decouples flight from aim correction: a flight policy is trained with reinforcement learning and frozen, and a supervised residual corrects the predicted impact point of a physics-based predictor." |
| 4 | 핵심 아이디어 | "The residual is regressed on the landing error that the frozen policy actually leaves, from the policy's observation and its running mean within the episode, without a wind sensor." |
| 5 | 대표 결과 | "In a simulation that includes ⟨제어 체인과 실측 상수⟩, it reduces the median landing error from ⟨0.345⟩ m to ⟨0.212⟩ m at unchanged delivery time and delivery rate." |
| 6 | 성립 범위 | "The gain grows with model mismatch and mean wind speed and vanishes under zero-mean gusts." |
| 7 | 전이 | "In a second simulator with the autopilot in the loop, the gain is retained without refitting when airframe drag matches, and is recovered by fine-tuning on ⟨100⟩ flights otherwise." |
| (8) | 범위 | 5·7번 문장의 "In a simulation ...", "In a second simulator ..." 로 범위가 드러나므로 "실기 비행 검증은 포함하지 않는다"를 따로 한 문장으로 쓰지 않는다(4.9의 1번). 굳이 쓰려면 마지막에 "All results are obtained in simulation." 한 문장으로 한다. |

- 현재 초록의 "잔차는 비행 정책과 플랜트에 결합되어 있어 정책마다 다시 적합해야 한다"는 한계이므로 초록에서 빼고 서론의 기여 둘째 항목과 VI절에서 말한다. 초록에는 성립 범위 한 문장(6번)이면 충분하다. 본보기 초록 가운데 한계를 두 문장 이상 쓴 것은 없다.

### 5.4 서론 문단 틀

| 문단 | 역할 | 내용 | 분량 |
|------|------|------|------|
| 1 | 필요 | 드론 배송에서 정지 낙하는 느리고 정지 비행 자체가 바람에 흔들린다. 지나가며 낙하시키면 빠르다. 그림 1을 이 문단에서 가리킨다 | 4–5문장 |
| 2 | 왜 어려운가 | 낙하 순간의 속도·시점 오차와 낙하 중 바람이 착지 오차로 커지는 과정을 구체적 수치 예로 든다(예: 낙하 시간 ⟨t⟩ s 동안 평균풍 ⟨w⟩ m/s가 만드는 편차). 예측기가 모르는 세 가지(바람, 페이로드 항력 편차, 에어드롭 기구 지연 편차)를 나열한다 | 5–6문장 |
| 3 | 기존 접근과 한계 | (a) 규칙·모델 기반 에어드롭: 정확도를 위해 속도를 낮춘다 (b) 학습 기반 투척: 바람 없는 조건에서 평가 (c) 바람 적응 제어: 추종 오차를 줄이지만 낙하 후 페이로드의 착지점은 다루지 않는다. 각 한 문장씩 한계를 조건으로 적는다 | 5–6문장 |
| 4 | 제안 | "In this paper, we decouple ...". 핵심 한 문장("The key idea is to correct the predicted impact point rather than the control command: ...")과 그 이유 두 가지(물리 예측기가 루프에 남는다, 보정의 단위가 미터라서 정답을 착지 기록에서 직접 얻는다) | 5–6문장 |
| 5 | 기여 | 아래 5.5의 형식 | 목록 3개 |
| 6 | 평가 범위 | 한 문장: 어디서 평가했는가(시뮬레이션, 두 번째 시뮬레이터). 논문 구성 안내 문단은 쓰지 않는다 | 1–2문장 |

- 문단 2의 수치 예는 본문 실험 수치와 별개로 간단한 물리 계산이어야 한다(3.5가 진자의 고유 진동수를 계산해 보이듯이).
- 문단 3에서 선행연구의 평가 조건을 단정하려면 원문을 다시 확인해야 한다(원고 주석에도 TODO로 남아 있다).

### 5.5 기여 목록 작성 규칙

1. 개수는 3개로 한다(본보기는 2–4개). 현재의 2개는 둘째 항목에 세 가지 내용이 겹쳐 있다.
2. 각 항목은 "We + 동사" 로 시작하고 한 문장(길어야 두 문장)이다. 동사는 성격에 맞춘다: 방법은 propose/present, 실험적 사실은 show/demonstrate, 범위의 규명은 characterize/identify.
3. 항목마다 그 주장을 뒷받침하는 절을 괄호로 붙인다("(Sec. V-B)").
4. 수치는 첫 항목에만 하나 넣는다. 나머지 수치는 실험 절로 보낸다.
5. 한계는 "성립 범위를 규명했다"는 기여의 형태로 쓴다. 3.3이 기여 문단 안에서 "but sacrifices the performance guarantees ..." 라고 한 것과 같은 방식이다.
6. "novel", "first" 는 근거가 있을 때만 쓰고, 쓸 때는 한정어로 범위를 좁힌다. 현재 조사 범위에서는 "바람 속 fly-by payload drop에서 착지점 잔차를 지도학습한 첫 사례"임을 확인하지 못했으므로 쓰지 않는 편이 안전하다.

권장 형태(내용은 현재 원고 기준):

```
• We propose ⟨이름⟩, a supervised residual on the predicted impact point of a physics-based
  predictor, whose label is the landing error left by a frozen RL flight policy; it reduces the
  median landing error by ⟨38.7⟩% at unchanged delivery time and delivery rate (Sec. V-B).
• We characterize when the residual helps: the gain grows with model mismatch and mean wind
  speed, vanishes under zero-mean gusts, and depends on three design choices that we isolate
  by ablation (Sec. V-C, V-D).
• We show that the residual is coupled to the flight policy and the plant, and give a
  refit / fine-tune procedure that retains or recovers the gain in a second simulator with the
  autopilot in the loop (Sec. V-E).
```

### 5.6 Related Work 작성 규칙

1. 굵은 문단 머리말 세 묶음으로 쓴다: "Aerial payload delivery, drop, and throwing." / "Flight in wind and online adaptation." / "Residual learning on physics-based models."
2. 각 묶음은 4–6문장이고 마지막 문장이 차별화 문장이다. 권장 꼴:
   - 묶음 1: "In contrast, we consider release at cruise speed in wind that the vehicle does not measure."
   - 묶음 2: "These methods reduce the tracking error of the vehicle; the landing point of a released payload additionally depends on wind acting during the fall, which we correct at the predicted impact point."
   - 묶음 3: "Unlike residuals on control commands [3.7, 3.10] or on dynamics [3.6, 3.23, 3.24], our residual acts on the predicted impact point, so that its label is measured directly as a landing error in meters." 가장 가까운 것은 던지기 속도에 잔차를 더하는 3.4이므로 지목해서 차이를 말한다("Most closely related to our work, TossingBot ... ; our setting differs in that ...").
3. 선행연구의 한계는 형용사가 아니라 조건으로 적는다(3.9의 방식): 평가 풍속, 통과 속도, 표적 조건, 시뮬레이션인지 실기인지.
4. 재현하지 못해 실험으로 비교하지 않는 선행 방법(학습 기반 투척 등)은 한 문장으로 그 이유를 밝힌다(3.4: "Since there are no comparable available algorithms that ...").
5. 원고가 빌려 온 구조(RL 기반 정책 + 지도학습 모듈)는 3.11과 같은 계열임을 인정하고 차이를 말한다. 출처를 밝히는 편이 차별화에 유리하다(3.23: "We extend the approach presented in [11, 12] to ...").

### 5.7 Method 작성 규칙

1. III-B에서 공칭 예측기의 식을 적고 장점을 한 문장으로 인정한 뒤, 가정이 깨지는 지점을 "First, ... Second, ... Third, ..." 로 든다(4.6).
2. IV-A는 그림 2를 왼쪽에서 오른쪽으로 따라가며 5–7문장으로 쓴다. 그림 2에는 동결된 부분과 학습되는 부분, 잔차가 들어가는 두 곳(관측되는 조준 오차, 에어드롭 게이트)을 구분해 그린다.
3. IV-C의 첫 문장은 핵심 문장이다: "The key idea is ...". 이어서 잔차의 정의식(예측 착지점 + 2차원 보정), 정답 라벨의 정의식(동결 정책 단독 비행의 실제 착지점 − 표적), 입력(관측 26차원과 그 에피소드 누적 평균 12차원), 구조와 손실을 차례로 적는다.
4. "왜 착지점 공간인가"는 대안과의 대비로 쓴다. 3.4의 그림 3처럼 (a) 제어 명령의 잔차 (b) 동역학의 잔차 (c) 예측 착지점의 잔차를 작은 도식이나 한 문단으로 나란히 놓는다.
5. 보상 계수, 학습 설정, 랜덤화 범위, 시뮬레이션 구성 블록은 표로 모으되 8쪽 안에서는 두 장을 넘기지 않는다. 현재 방법 절의 표 5장 가운데 "학습 중 검증 seed의 값" 표는 실험 절의 내용이므로 옮기거나 뺀다.
6. IV-D는 3.13의 V절처럼 "충실도를 높인 것"과 "랜덤화한 것"을 나누어 쓰고, 각 항목의 값이 측정값인지 가정값인지 표에 표시한다(현재 표 "시뮬레이션 구성 블록과 값의 출처"가 이 역할을 한다. 유지할 가치가 있다).
7. 기호는 III-A에서 한 번 정의하고 표로 다시 정의하지 않는다. 내부 코드명(L0 등)은 영어 원고에서 풀어 쓴 이름("base policy", "flight policy")으로 통일한다.

### 5.8 Experiments 작성 규칙

1. 절의 첫 문단은 연구 질문 네 개이다. 현재 원고의 "(i)(ii)(iii) 요소" 서술을 질문 꼴로 바꾼다.

```
We design our experiments to answer the following questions:
(Q1) Does the residual reduce the landing error of the frozen flight policy, and of rule-based
     release, without slowing delivery or lowering the delivery rate?
(Q2) Does the gain hold under conditions not seen during fitting (model-mismatch level, wind
     structure, target distance), and where does it vanish?
(Q3) Which design choices (input, label, injection path, number of labels) does the gain
     depend on?
(Q4) How far can a fitted residual be reused across flight policies and across simulators,
     and what does it take to recover the gain when it cannot?
```

2. 소절 B–E가 Q1–Q4에 하나씩 대응한다. 각 소절은 "질문 한 문장(이탤릭) → 설정 1–2문장 → 표·그림 지목 → 관찰 2–4문장 → 해석 한 문장"으로 쓴다. 현재 원고가 이미 "설정. / 결과." 머리말을 쓰고 있으므로 틀은 유지하고 분량만 줄인다.
3. 기준선은 역할과 함께 소개한다(4.7의 표). 현재 다섯 방법은 역할이 잘 나뉘어 있다: 정지 낙하(관행), 모델 기반 낙하(규칙 기반 fly-by), 비행 정책 단독(제안에서 학습 잔차를 뺀 것), GRU 잔차(같은 목적의 다른 학습 방식), 제안. 각 방법 옆에 한 구절로 역할을 적는다("isolates the contribution of the residual" 등).
4. 가능하면 상한을 하나 둔다. 3.11의 Expert나 3.3의 CPC처럼, 바람을 아는 예측기(오라클)의 착지 오차를 "upper bound"로 제시하면 남은 오차가 얼마나 줄일 수 있는 것인지 해석된다. 원고에서 오라클을 제외하기로 한 결정이 있으므로, 넣지 않는다면 대신 "바람·모델 오차가 없는 조건에서의 착지 오차"를 하한으로 적는 방법을 검토한다.
5. 공정성 문장을 Setup에 둔다. 현재의 "모든 방법은 같은 환경, 같은 착지 예측기, 같은 에어드롭 게이트를 쓴다"와 "학습 기반 방법끼리는 같은 시나리오를 쓰는 쌍 비교이다"가 그것이다. 기준선에 불리한 차이(에어드롭 고도 차이)를 밝힌 문장도 유지한다(3.19가 기준선에 유리하게 조정했음을 밝힌 것과 같은 취지).
6. 통계는 Setup에서 한 번만 설명하고(표본 수, 부트스트랩 구간, 쌍 비교), 본문 문장에는 대표 수치 하나와 구간 하나만 넣는다. 현재의 "38.7\% [34.7, 42.2]\sig, ... 46.4\% [42.7, 50.9]\sig ... 21.7\,\%p [18.9, 24.3]\sig" 처럼 한 문장에 구간 셋이 들어가는 서술은 표로 보내고 문장에는 하나만 남긴다. 본보기는 문장당 수치가 1–2개이다.
7. 이득이 사라지는 조건(평균풍 없이 돌풍만 있는 경우)은 V-C 안에서 독립 문단으로 쓰고 "양보 + 범위 + 원인" 꼴을 따른다(3.24). 권장: "The gain vanishes when the wind has no mean component: the running mean then carries no information about the disturbance during the fall, whose time scale is shorter than ..."
8. Ablation은 표 한 장으로 줄인다. 현재의 세 표(구성 요소 제거, 정답 수, 학습 환경 변형) 가운데 본문에는 구성 요소 제거 표를 두고, 정답 수는 그림 하나나 문장 두 개로, 학습 환경 변형은 가장 큰 효과 두 가지만 문장으로 남긴다.
9. V-E의 SITL은 "두 번째 시뮬레이터에서의 전이"로 부른다. 3.2의 "Sim-to-Sim Verification", 3.15의 모델 세 단계와 같은 지위임을 한 문장으로 밝히고, 실기 검증을 대신한다고 쓰지 않는다. 표본이 작다는 점(정책 seed 1개, 시나리오 50개)은 그 소절 안에서 말한다.
10. 실험 절 끝에 요약 문단을 둔다(3.6: "In summary, the experimental results ... show that ..."). 질문 네 개에 대한 답을 한 문장씩 적는다.

### 5.9 표·그림 규칙

1. 예산(8쪽): 그림 6–7개, 표 4–5개. 현재는 그림 7개, 표 21개이다.
2. 그림 1은 첫 쪽 오른쪽 위에 둔다. 과제를 한눈에 보여 주는 그림이어야 한다(접근 → 낙하 → 착지의 합성 장면, 바람 화살표, 예측 착지점과 보정된 착지점). 본보기 대부분이 첫 쪽에 이런 그림을 둔다.
3. 그림 2는 시스템 그림이다(5.7의 2번).
4. 실험의 추세(모델 오차 세기별, 풍속별, 정답 수별)는 그림으로, 정확한 값이 필요한 비교(기준선 비교, ablation, SITL)는 표로 한다. 같은 자료를 표와 그림으로 두 번 싣지 않는다(현재 바람 조건 결과가 표와 그림에 모두 있다. 캡션에 "표와 같은 자료"라고 적혀 있다).
5. 캡션은 자족적으로 쓴다: 무엇을, 어떤 조건에서(세기, 표본 수), 기호의 뜻, 읽어야 할 결론 한 문장. 예: "Median landing error versus model-mismatch level. Shaded levels were not seen during fitting. The residual's gain grows with the mismatch level." 현재 캡션은 조건과 기호는 잘 적혀 있으나 결론 문장이 없다.
6. 표는 제안 방법 행을 굵게, 가장 좋은 값을 굵게 하고, 단위를 머리행에 적는다. 구간은 표에만 둔다.
7. 표의 행 이름에 내부 코드명을 쓰지 않는다. "Hover drop", "Model-based fly-by drop", "RL policy", "RL policy + GRU residual", "RL policy + ⟨이름⟩ (ours)" 처럼 읽는 즉시 뜻이 통해야 한다.
8. 영상(IROS 2026 기준 1분, 10 MB)은 시뮬레이션 장면으로도 만들 수 있다. 낙하 장면, 잔차 유무의 착지 분포, SITL 장면을 넣는다.

### 5.10 문체 규칙 (영어 원고)

1. 주어는 "We". 방법은 현재 시제, 수행한 실험은 과거 시제, 표·그림의 내용은 현재 시제, 결론은 과거 또는 현재완료.
2. 측정한 것은 단정한다("reduces the median landing error from A to B"). 원인은 낮춘다("This is likely because ...", "We attribute this to ..."). 시뮬레이션 밖으로의 일반화는 더 낮춘다("These results suggest that ...", "we expect ...").
3. 수치는 "from A to B (C%)" 또는 "by C%" 로 쓰고 같은 문장에 조건(세기, 표본 수)을 붙인다. "up to" 는 최댓값에만 쓴다. 중앙값과 평균을 섞지 않는다.
4. "significantly" 는 구간이 0을 포함하지 않는 차이에만 쓴다(현재 원고가 그렇게 하고 있다). 구간이 0을 포함하면 "no significant difference" 라고 쓴다.
5. "novel", "remarkably", "unprecedented" 는 쓰지 않는다.
6. 용어를 통일한다. 한 개념에 한 단어: payload(화물), drop 또는 release(에어드롭; 하나만 고른다), impact point(착지점), landing error(착지 오차), delivery time, delivery rate, flight policy, residual. "bombing" 계열의 군사적 표현은 쓰지 않고 drone delivery의 payload drop으로 서술한다.
7. 문단의 첫 문장이 그 문단의 결론이 되게 한다(4.1의 Science Robotics식 습관).
8. 각 절의 첫 문단에서 그 절이 무엇을 보이는지 말한다("In this section, we first ... Second, ... Finally, ...").

### 5.11 실기 부재를 다루는 규칙

1. 초록과 서론 마지막 문단에서 평가 범위를 사실로 적는다. 사과하는 문장("실기 비행 검증은 본 논문의 범위에 포함하지 않는다")을 초록에 따로 두지 않는다.
2. 기여를 실기 없이 성립하는 것으로 구성한다: 방법(잔차의 위치와 정답 정의), 성립 범위의 규명, 재적합·미세조정 절차. "실제 기체에서 착지 오차를 줄인다"는 주장은 어디에도 쓰지 않는다.
3. 시뮬레이션의 대표성을 근거로 보인다: 실제 자동조종 장치의 제어 체인, 벤치에서 측정한 상수(어느 값이 측정값이고 어느 값이 가정인지 표로), 두 번째 시뮬레이터로의 전이. 3.17이 "digital twin" 과 실제 펌웨어의 믹서를 근거로 든 것과 같다.
4. 실기에서 달라질 수 있는 것을 스스로 특정한다. VI절에 3–4개로 묶는다(현재 8개):
   - (a) 실기로 확정되지 않은 플랜트 값(자세·각속도 이득, 추력·관성·기체 항력) → 그래서 잔차는 실기에서 재적합 또는 미세조정이 필요할 수 있고 그 절차는 IV-E에 있다.
   - (b) 바람 모델의 범위(수평·공간 균일, 낙하 시간보다 빠른 변화는 보정하지 못함).
   - (c) 과제의 범위(정지 표적, 평탄 지면, 한 종류의 페이로드, 표적 위치의 관측 가정).
   - (d) 표본의 범위(정책 seed 수, SITL의 seed 1개와 시나리오 50개).
   각 항목은 "가정 → 깨질 때의 결과 → 후속 방향"으로 쓴다(3.4, 3.16).
5. 동사를 맞춘다: "in simulation, we find / observe / show", SITL은 "indicates", 실기에 대한 말은 "we expect", "remains to be validated".
6. 실기는 결론의 마지막 한두 문장이다: "Flight experiments with ⟨기체⟩ are the next step; ...".
7. 코드, 학습된 가중치, 평가 시나리오의 공개를 검토한다. 시뮬레이션 전용 논문 5편 중 4편이 코드나 환경을 공개했다. double-anonymous 심사 중에는 익명 저장소를 쓴다.

### 5.12 피해야 할 것

1. 초록에 수치를 4개 이상 넣는 것, 신뢰구간을 넣는 것, 약어를 여러 개 넣는 것.
2. 수행하지 않은 실험의 계획, 빈 표, 자리표시자를 본문에 싣는 것.
3. 한계를 8개씩 bullet로 나열하는 것. 묶어서 3–4개로 하고 각각 후속 방향과 짝짓는다.
4. 내부 코드명과 내부 실험 번호(L0, exp_0NN, seed 번호 등)를 본문·표·그림에 남기는 것.
5. 같은 자료를 표와 그림에 중복해 싣는 것.
6. 한 문장에 구간이 붙은 수치를 셋 이상 넣는 것.
7. 근거를 확인하지 않은 "first" 주장과 "novel".
8. 선행연구의 한계를 원문 확인 없이 단정하는 것(특히 "바람 조건에서 평가하지 않았다").
9. 기준선을 약하게 두는 것. 모델 기반 낙하의 통과 속도처럼 기준선에 유리한 설정을 함께 보고하는 현재의 방식(1.0 m/s와 2.5 m/s 둘 다)을 유지한다.
10. SITL 결과를 "실기 검증에 준한다"는 식으로 쓰는 것.
11. 서론을 300단어 안팎으로 두는 것. 문제의 어려움(문단 2)과 기존 접근의 한계(문단 3)가 빠지면 기여가 서지 않는다.
12. 저자를 드러내는 표현(double-anonymous 위반): 자기 선행연구를 "our previous work" 로 부르는 것, 저장소·연구실 이름, 감사의 글(심사본에서는 뺀다).

### 5.13 가장 중요한 지침 10개

1. 영어, 참고문헌 포함 8쪽, 저자 익명이 전제이다. 현재 11쪽이므로 실험 절을 줄이고 표를 21개에서 4–5개로 줄인다.
2. 분량을 Introduction 12% / Related Work 9% / Problem + Method 35% / Experiments 38% / Discussion + Conclusion 6%로 다시 배분한다. 서론과 관련연구를 각각 두 배 이상으로 늘린다.
3. 초록은 7–8문장, 수치 최대 3개, 구간 없음, "문제 → 공백 → 제안 → 핵심 아이디어 → 대표 결과 → 성립 범위 → 전이" 순서로 쓴다.
4. 서론은 "필요 → 왜 어려운가(물리 계산 예) → 기존 접근별 한계 → 제안과 핵심 한 문장 → 기여 3개 → 평가 범위" 여섯 문단으로 쓰고, 첫 쪽에 과제 그림을 둔다.
5. 기여는 "We + 동사" 세 항목으로 쓰고 각 항목에 뒷받침하는 절을 붙인다. 한계(이득이 사라지는 조건, 정책·플랜트 결합)는 "성립 범위를 규명했다"는 기여로 바꿔 쓴다.
6. 방법 앞에 PROBLEM FORMULATION을 두어 공칭 착지 예측기의 식, 장점, 가정이 깨지는 세 지점을 먼저 보인 뒤 잔차를 한 줄 식과 정답 라벨의 식으로 정의한다. 잔차가 왜 착지점 공간에 있는지는 대안(제어 명령의 잔차, 동역학의 잔차)과의 대비로 쓴다.
7. 실험 절은 연구 질문 Q1–Q4로 시작하고 소절을 질문과 일대일로 맞춘다. 각 소절은 "질문 → 설정 → 표·그림 → 관찰 → 해석 한 문장"이며 절 끝에 질문별 답을 요약한다.
8. 기준선마다 역할을 적고(관행, 규칙 기반 fly-by, 학습 잔차를 뺀 것, 다른 학습 방식), 공정성 문장과 기준선에 유리한 설정의 보고를 유지한다. 가능하면 상한이나 하한을 하나 제시한다.
9. 실기 부재는 사과하지 않고 범위로 쓴다. 실기 계획 소절을 빼고, 평가 범위를 초록과 서론에서 사실로 밝히며, 실기에서 달라질 수 있는 것을 3–4개의 "가정 → 결과 → 후속 방향"으로 특정하고, 동사를 시뮬레이션 수준에 맞춘다.
10. 표·그림 캡션은 조건과 기호에 더해 읽어야 할 결론 한 문장을 담고, 본문 문장에는 수치 1–2개와 구간 하나만 남긴다. 내부 코드명은 풀어 쓴 이름으로 바꾸고, 과제는 drone delivery의 payload drop으로 일관되게 부른다.

## 6. 확인하지 못한 것

- **IROS 2027의 제출 요건.** 공식 사이트에 Call for Papers가 아직 없다. 1.1의 표는 IROS 2026 것이다. 초록 길이 제한은 IROS, ICRA, RA-L 어느 페이지에서도 찾지 못했다(IEEE Author Center의 250단어는 학술지 일반 안내이다).
- **학회 페이지의 원문 대조.** 1절의 인용문은 WebFetch 도구가 페이지를 읽고 돌려준 문구이다. 직접 원문과 한 글자씩 대조하지 않았다. IEEE RAS의 double-anonymous 세부 규칙 페이지와 영상 제출 안내 페이지는 읽지 않았다.
- **Google Scholar 피인용 수.** 조회하지 않았다. OpenAlex와 Semantic Scholar의 값만 적었고 두 값은 최대 30% 가까이 다르다(예: 3.3은 302와 213).
- **3.20의 Semantic Scholar 피인용 수.** arXiv 번호로 조회된 레코드가 제목이 다른 확장판이어서 CDC 논문의 값을 얻지 못했다.
- **방법 절의 세부.** 3.1을 뺀 29편은 방법 절을 제목과 분량, 일부 문단만 확인했다. 따라서 알고리즘 박스의 유무와 위치, 수식의 수, 기호 정의 방식에 대한 집계는 하지 못했다(알고리즘 목록은 3.1에서만 직접 보았다). 4.6의 서술은 절 제목과 읽은 문단에 근거한다.
- **그림 자체.** PDF를 텍스트로 변환해 읽었으므로 그림의 모양, 색, 배치는 보지 못했다. 그림에 관한 서술은 캡션과 본문 언급에 근거한다. "첫 쪽에 그림 1이 있다"는 것도 추출 텍스트에서 그림 1 캡션이 초록 근처에 나오는 것으로 판단했다.
- **절별 단어 수.** 2단 PDF의 추출 순서가 섞인 논문(3.9, 3.11, 3.21)은 절별 분량이 부정확하다. 표·그림 개수도 추출 텍스트에서 번호를 센 근사값이며 표는 덜 세어졌을 수 있다.
- **실기 실험이 없는 고피인용 논문의 전체 규모.** 읽은 30편 안에서 5편을 찾았을 뿐이며, 분야 전체에서의 비율은 알 수 없다. IROS·ICRA에 시뮬레이션만으로 게재된 드론 배송·페이로드 낙하 논문이 얼마나 되는지도 조사하지 못했다.
- **드론 배송·페이로드 낙하의 고피인용 문헌.** 2.3에 적은 7편(공 던지기·받기, 케이블 페이로드 비행, 화물 운반 RL 등)은 원문을 구하지 못해 읽지 못했다. 고정익 정밀 낙하(precision airdrop) 문헌은 OpenAlex 제목 검색에서 최대 41회였고 본문은 읽지 않았다.
- **현재 원고의 수치.** 5절에서 예로 든 수치(0.345 m, 0.212 m, 38.7%, 100회 등)는 `paper/sections/00_abstract.tex` 에 적힌 값을 옮긴 것이며 결과 JSON이나 최종 표와 대조하지 않았다. 원고의 단어 수는 `wc -w` 로 센 값이라 LaTeX 명령과 표 내용이 섞여 있다.
- **선행 투척 연구의 평가 조건.** 원고가 인용하는 학습 기반 투척 연구가 바람 없는 조건에서만 평가했는지는 이번에 원문으로 확인하지 않았다(원고 주석에도 확인 필요로 남아 있다).
