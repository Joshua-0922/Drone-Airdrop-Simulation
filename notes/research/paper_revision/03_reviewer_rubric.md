---
date: 2026-12-07
tags: [paper, review, rubric, iros, ral, payload-delivery, payload-drop]
status: complete
type: research
---

# 심사 기준서 — 바람 속 쿼드로터 페이로드 낙하(이동 에어드롭) 논문을 심사하기 위한 근거 자료

관련: [[research/paper_revision/00_process]] · [[00_index]]

> **작성 상태: 완료(2026-12-07).** 1절(공식 심사 기준)은 원문을 직접 열어 확인한 내용이다. 2절은 공개 심사평 36건(OpenReview 35건, 저자 공개 블로그 1건)을 실제로 읽고 정리했고, 3절은 그 지적을 유형별로 집계했다. 4절(심사자가 물을 질문 27개)과 5절(심사 절차·결함 등급·판정 규칙)은 리뷰어 에이전트가 개정본을 심사할 때 그대로 쓴다.
> 이 문서는 논문 자체를 심사하지 않는다. 드론 배송(payload delivery, package delivery)·페이로드 낙하(payload drop, airdrop, aerial throwing) 유형의 학습 기반 논문을 심사할 때 적용할 기준과 판정 규칙만 정리한다.

## 1. 기관별 공식 심사 기준 요약

### 1.1 IEEE RAS 학회 (ICRA, IROS)

출처
- ICRA: <https://www.ieee-ras.org/conferences-workshops/fully-sponsored/icra/information-for-icra-reviewers/>
- IROS: <https://www.ieee-ras.org/conferences-workshops/financially-co-sponsored/iros/information-for-reviewers-4/>
- IROS Associate Editor 지침: <https://www.ieee-ras.org/conferences-workshops/financially-co-sponsored/iros/information-for-iros-associate-editors/>

심사자의 임무(IROS 원문): "The task of the Reviewers is to provide high-quality assessments of each individual paper to them. These include statements about their own confidence, different criteria for the papers, a potential confidential statement to the ICPRB as well as a detailed review describing the contribution of paper and justifying the overall assessment."

점수 척도(ICRA와 IROS가 동일한 문구를 쓴다. 아래는 IROS 원문)

| 점수 | 권고 | 원문 정의 |
|------|------|-----------|
| A / 5.0 | Definitely accept | "Top 15% of accepted IROS papers, an excellent paper. I advocate and will fight for acceptance." |
| B+ / 4.5 | Accept | "A great paper. I will strongly argue for acceptance." |
| B / 4.0 | High Borderline | "I am leaning to accept. This paper should be accepted, although I would not be upset if it were rejected." |
| B- / 3.5 | Borderline | "I am undecided, I would not be upset if it were accepted or rejected." |
| C / 3.0 | Low Borderline | "I am leaning to reject. This paper should be rejected, although I would not be upset if it were accepted." |
| C- / 2.5 | Reject | "The paper needs substantial improvements. I will strongly argue for rejection." |
| D / 2.0 | Definitely Reject | "The paper is trivial or wrong or known. It is clearly below IROS conference quality, I assume no further discussion is needed." |
| U / 1.0 | Inappropriate | "This does not fit the conference or its standards." |

- 심사평 최소 분량: "Each review is required to meet the 1,200 non-white character threshold".
- AE 지침은 B-를 쓰지 말라고 한다: "Ratings of “B-” are discouraged and should not be used." 즉 AE 단계에서는 accept 쪽(B 이상)과 reject 쪽(C 이하) 중 하나를 골라야 한다.
- 심사 없이 기각(summary rejection)하는 조건(IROS AE 지침 원문): "It clearly makes no novel contribution to the state of the art." / "It contains significant technical errors." / 기발표 논문과 동일 / 표절.
- 반대로 심사 없이 기각해서는 안 되는 경우: "A paper should not be rejected without review merely because it makes only an incremental contribution, because it fails to report real-world experiments or because of poor writing quality."
  - 해석: 실기 실험이 없다는 사실만으로 desk reject 되지는 않는다. 그러나 이 문장은 "심사 없이" 기각하지 말라는 뜻이며, 심사 단계에서 실기 실험 부재가 감점 사유가 되지 않는다는 뜻은 아니다.
- 심사 양식의 축별 세부 항목(papercept 양식 본문)은 로그인 후에만 볼 수 있어 **미확인**이다. 공개 페이지에는 "statements about their own confidence, different criteria for the papers"라는 설명만 있다.

### 1.2 IEEE RA-L

출처
- 심사자 지침: <https://ieee-ras.org/publications/ra-l/ra-l-information-for-reviewers>
- AE 지침: <https://ieee-ras.org/publications/ra-l/information-for-associate-editors>

요구 수준(원문): "a RA Letter is a timely and concise account of innovative research ideas and application results, reporting significant theoretical findings and application case studies in areas of robotics and automation." / "a Letter can be considered similar in quality to short papers in RAS T-RO or T-ASE, although the requirement of timeliness favours originality over maturity."

학회 점수와의 대응(원문): "In terms of a conference scale, we consider that a paper in the “A”, “B+” or “B” classes could become, possibly through a deep revision and resubmission process, a RA Letter. In some cases, a paper that in its first submission would be in the “B-” class can become a RA Letter, if the paper has the potential to be substantially improved in a revised and resubmitted version".
- 해석: 학회 척도로 C(low borderline) 이하에 해당하는 원고는 RA-L에서 수정 기회 없이 reject 대상이다.

심사평의 표준 구성(원문 "The standard scheme of a RA-L review")
1. "A summary of the paper’s main contributions in your own words"
2. "Your evaluation of how well the paper reviews Related Work. You can suggest that the authors reference specific related papers you find, especially journal papers from the last 2-3 years."
3. "Your evaluation of strengths and weaknesses of the paper."
4. "Suggestions on specific edits to fix"
5. "A short summary of your overall evaluation and recommendation."

권장 검토 질문(원문): "What is the contribution of the paper?" / "Does the author explain the significance of this paper?" / "Is the paper clearly written and well-organized?" / "Does the introduction state the purpose of the paper?" / "Are the references relevant and complete? Supply missing references." / "If the paper is not technically sound, why not?" / "If the paper is too long, how can it be shortened?"

결정 등급: 1차 결정은 AP(Accepted for Publication), RR(Revise and Resubmit), Reject 세 가지이다. 재투고 후 2차 결정은 둘뿐이다(AE 지침 원문): "The second recommendation is also the final one for RA-L and can only be an Accept for Publication or a Reject."
- 일정: 원고 심사 30일, 재심 14일, 저자 수정 기간 1개월, 투고 후 6개월 이내 최종 결정.
- 최소 심사 수(원문): "every submitted paper must receive at least two substantial reviews".
- 이중 익명 심사(원문): "RA-L uses a double-anonymous review process."
- RA-L 심사 양식의 축별 평가 항목은 PaperPlaza 내부에서만 볼 수 있어 **미확인**이다.

### 1.3 IEEE T-RO

출처
- 심사자 지침: <https://ieee-ras.org/publications/t-ro/information-for-reviewers>
- 심사 양식 견본(Regular paper): <https://www.ieee-ras.org/images/publications/t-ro/T-RO_Review_Form_Regular.pdf>
- "How to review a scientific paper" (P. Robuffo Giordano, IEEE RAS YRP 2022): <https://www.ieee-ras.org/images/publications/t-ro/HowToReviewAScientificPaper.pdf>

양식의 평가 축(원문 "PLEASE RATE THE PAPER ACCORDING TO THE FOLLOWING CRITERIA"): Paper Contribution / Technical Quality / Originality / Thoroughness of Results / Clarity of Presentation / Adequacy of Citations / Relevance to the Field.

권고 등급(양식 원문)
- "Accept as Regular Paper provided that all typographic errors and minor recommendations are corrected in the final version"
- "Conditionally Accept as Regular Paper provided that minor revisions are made as indicated in the Comments Section"
- "Conditionally Accept as Short Paper ..."
- "Revise and Resubmit as Regular Paper as indicated in the Comments Section (if resubmitted, the revised paper should undergo a full review cycle keeping past review material into account)"
- "Revise and Resubmit as Short Paper ..."
- "Reject the Paper (future submission of this work will be treated as a new paper)"
- "Submit to Another Journal"

저자에게 보내는 의견의 항목(양식 원문): Major Contribution of the Paper / Organization and Style / Technical Accuracy / Presentation / Adequacy of Citations / Multimedia.

"How to review" 자료의 비교 실험 관련 조언(원문): "Comparison is essential in science but it should be reasonably feasible" / "Don’t ask the authors to compare against too many different algorithms/datasets (unless special cases)" / "Is the algorithm implementation (that you propose to compare against) publicly available ?"

### 1.4 CoRL

출처
- CoRL 2026: <https://www.corl.org/contributions/instruction-for-reviewers>
- CoRL 2025: <https://2025.corl.org/contributions/instruction-for-reviews>
- CoRL 2024: <https://2024.corl.org/contributions/instruction-for-reviews>

심사 기준(2024·2025 원문): "Submissions will be evaluated based on the significance and novelty of the results, either theoretical or empirical. Results will be judged on the degree to which they have been objectively established and/or their potential for scientific and technological impact, as well as their relevance to robotic learning."

실기 실험과 시뮬레이션에 대한 입장(2026 원문)
- "Where a method targets physical robots, evaluation on real hardware is the strongest evidence you can ask for, and a credible sim-to-real demonstration is the next best thing. Reward papers that close the loop on a real platform, and be appropriately skeptical of strong real-world claims supported only by simulation."
- "simulation-only results can be acceptable when the simulation is realistic and the relevance to real robot learning is clear"
- "The point is to value real-robot evidence highly and, when it is missing, to ask whether the paper still credibly speaks to learning on physical robots through transfer, data efficiency, or sound analysis."
- 범위(scope) 회색 지대의 예(2024~2026 공통): "An RL algorithm that works only in simulator X. Does it transfer to real robot learning (sim2real, data efficiency, …)? Yes for CARLA for autonomous driving. No for Cheetah/Human-oid in Mujuco."
- 한계 절(2026 원문): "check that the required Limitations section honestly discusses assumptions and failure modes."

점수: 2026 지침은 "Weak accept (5) is the acceptance threshold."라고 한다. 또한 1차 기각 규정이 있다: "A paper with no score of weak accept or above (from any reviewer or the AC) may be rejected without rebuttal". 전체 점수표의 각 등급 정의는 공개 페이지에 없어 **미확인**이다.

### 1.5 RSS

출처
- RSS 2025 Review Process: <https://roboticsconference.org/2025/reviewps/>
- RSS 2020 Paper Review Form: <https://roboticsconference.org/2019/12/04/review-form/>
- RSS 2014 Review Form: <https://rll.berkeley.edu/RSS2014/reviewform.pdf>

권고 등급(2025 원문): "A recommendation will be one of: Strong Accept (SA), Accept (A), Weak Accept (WA), Weak Reject (WR), Reject (R), and Strong Reject (SR)." Weak Accept 이상이 하나도 없으면 1차에서 기각된다. 또한 "a submission will be rejected if the reviewers feel that the required revisions would not be achievable within the time frame."

2020 양식의 품질 점수(원문): "Excellent (among the most interesting papers you have read over the past year)" / "Very Good (a solid paper that makes an important contribution)" / "Good (a paper that has its flaws but makes a good contribution)" / "Fair (a paper that is on its way to making a good contribution but not there yet)" / "Poor (a paper that needs significant work)".

2014 양식의 평가 축(원문)
- "Technical Strength: Is the paper technically sound?" (Major technical contribution / Technically sound / Has minor errors / Has major errors / Fundamentally incorrect)
- "Evaluation of Results: Are the claims well supported (by experimental evaluation or proofs)?" (Very convincing and thorough / Convincing / Some small additional evaluation is needed / Significant additional evaluation is needed / This work is lacking a necessary evaluation)
- "Significance and Relevance: Is the community likely to use the results?"
- "References to Prior Work" / "Clarity" / "Originality: Does this work contain new problems or approaches? Does it combine existing methods in novel ways?"
- 영향 점수의 최하 등급: "This work is incremental and unlikely to have much impact even though it may be technically correct and well executed."

### 1.6 NeurIPS, ICLR

출처
- NeurIPS 2025 Reviewer Guidelines: <https://neurips.cc/Conferences/2025/ReviewerGuidelines>
- ICLR 2026 Reviewer Guide: <https://iclr.cc/Conferences/2026/ReviewerGuide>

NeurIPS 2025의 네 축(원문 일부)
- Quality: "Is the submission technically sound? Are claims well supported (e.g., by theoretical analysis or experimental results)? Are the methods used appropriate? Is this a complete piece of work or work in progress? Are the authors careful and honest about evaluating both the strengths and weaknesses of their work?"
- Clarity: "a superbly written paper provides enough information for an expert reader to reproduce its results."
- Significance: "Does the submission address a difficult task in a better way than previous work?"
- Originality: "Is it clear how this work differs from previous contributions, with relevant citations provided?" / "Does this work offer a novel combination of existing techniques, and is the reasoning behind this combination well-articulated?"

NeurIPS 2025 종합 점수(원문)
- "6: Strong Accept: Technically flawless paper with groundbreaking impact ..."
- "5: Accept: Technically solid paper, with high impact on at least one sub-area of AI ..."
- "4: Borderline accept: Technically solid paper where reasons to accept outweigh reasons to reject, e.g., limited evaluation. Please use sparingly."
- "3: Borderline reject: Technically solid paper where reasons to reject, e.g., limited evaluation, outweigh reasons to accept, e.g., good evaluation. Please use sparingly."
- "2: Reject: For instance, a paper with technical flaws, weak evaluation, inadequate reproducibility and incompletely addressed ethical considerations."
- "1: Strong Reject: For instance, a paper with well-known results or unaddressed ethical considerations"

확신도(원문 일부): "5: You are absolutely certain about your assessment. You are very familiar with the related work and checked the math/other details carefully." … "1: Your assessment is an educated guess."

ICLR 2026의 네 가지 핵심 질문(원문)
- "What is the specific question and/or problem tackled by the paper?"
- "Is the approach well motivated, including being well-placed in the literature?"
- "Does the paper support the claims? This includes determining if results, whether theoretical or empirical, are correct and if they are scientifically rigorous."
- "What is the significance of the work? Does it contribute new knowledge and sufficient value to the community? Note, this does not necessarily require state-of-the-art results."

ICLR 심사평 구성(원문): 요약 → "List strong and weak points of the paper." → "Clearly state your initial recommendation (accept or reject) with one or two key reasons for this choice." → "Provide supporting arguments for your recommendation." → "Ask questions you would like answered by the authors ..." → "Provide additional feedback with the aim to improve the paper."

### 1.7 Science Robotics

심사자 지침 페이지(<https://www.science.org/content/page/science-robotics-information-reviewers>)는 HTTP 403으로 열리지 않았다. **미확인.** 확인한 것은 2022년 사설 "What we look for at Science Robotics"의 초록 한 문장뿐이다: "Science Robotics welcomes papers demonstrating technical and scientific advances, with potential for influence beyond robotics." (서지 기록: <https://kops.uni-konstanz.de/entities/publication/765999bf-6df2-4353-84ac-1c0a56d40f37/full>)

## 2. 읽은 공개 심사평 목록

**수집 방법.** OpenReview 웹 페이지(`openreview.net/forum?id=...`)와 포럼 단위 API(`api2.openreview.net/notes?forum=...`)는 자동 접근 확인(challenge) 때문에 열리지 않았다. 대신 공개 전문 검색 API(`api2.openreview.net/notes/search?term=...`)가 심사평·메타리뷰·결정 노트 본문을 그대로 돌려주므로, 주제어(quadrotor, wind, residual, sim-to-real 등)와 논문 약칭으로 검색해 해당 포럼의 노트를 모아 읽었다. 이 방식은 검색어와 맞는 노트만 돌려주므로 **포럼의 심사평을 전부 모았다는 보장이 없다.** 아래 표의 "읽은 노트"는 실제로 본문을 읽은 심사평·메타리뷰·결정의 수이다. 점수는 각 학회 척도 그대로 적는다(ICLR 2025–2026: 0–10, NeurIPS: 1–6(2025부터) 또는 1–10(2024까지), CoRL 2024: recommendation 1–4로 보이며 척도 정의는 미확인). 판정의 근거는 포럼의 `venue` 필드(예: "CoRL 2024", "ICLR 2026 Conference Withdrawn Submission")와 결정 노트이다.

| # | 논문 | 학회/연도 | URL | 판정 | 읽은 노트 | 핵심 지적 요약 |
|---|------|-----------|-----|------|-----------|----------------|
| 1 | Monocular Event-Based Vision for Obstacle Avoidance with a Quadrotor | CoRL 2024 | <https://openreview.net/forum?id=82bpTugrMt> | Accept (심사 3/3/3) | 심사 3, 결정 1 | 장애물 밀도가 낮아 시나리오가 쉽다, 저속에서 성능이 떨어지는 방법 고유 한계, 다른 센서(CMOS·깊이·LiDAR)와의 비교 부재로 실용 가치가 불분명, 새 환경마다 미세조정이 필요해 일반화가 제한됨, 한계 절 품질 점수 2 |
| 2 | OCCAM: Online Continuous Controller Adaptation with Meta-Learned Models | CoRL 2024 | <https://openreview.net/forum?id=xeFKtSXPMd> | Accept (읽은 심사 1건은 4점, 처음엔 weak reject로 기재 후 갱신) | 심사 1 | 적응 제어 분류 오류(L1 적응 제어를 direct로 분류), Kalman 필터를 쓰는 근거 부재, 기술 세부의 정당화 요구 |
| 3 | Bootstrapping Reinforcement Learning with Imitation for Vision-Based Agile Flight | CoRL 2024 | <https://openreview.net/forum?id=bt0PX0e4rE> | Accept (읽은 심사 1건 3점) | 심사 1 | RL 기준선이 처음부터 학습한 것뿐이라 약하다, 특권 정보(privileged state)를 쓰는 기존 방법과 비교해야 한다, 미세조정 단계의 기여를 분리해 보여야 한다, 기준선(DAgger) 수행 방법이 불명확, 방법의 새로움은 약하고 시스템 설계가 기여 |
| 4 | ABPT: Amended Backpropagation through Time with Partially Differentiable Rewards | ICLR 2026 | <https://openreview.net/forum?id=vvFmFfoaIT> | Withdrawn (2/4/4/4) | 심사 4 | 중심 가정과 제거 실험 결과가 모순, 쿼드로터 과제만으로 일반적 방법이라 주장, 고정 지평 하나로만 제거 실험, 편향 감소 주장을 직접 측정하지 않음, 정의·인용 부정확, 실기·센서 잡음·지연·바람 외란에서의 성능 질문 |
| 5 | AD-NODE: Adaptive Dynamics Learning with Neural ODEs for Mobile Robots Control | ICLR 2026 | <https://openreview.net/forum?id=9JRN8iGtdf> | 미채택으로 보임(4/4/6/0, venue "Submitted to ICLR 2026") | 심사 4 | RMA와 구조가 거의 같은데 비교·차별화가 없다, 기존 모듈(NODE+MPC)의 통합에 그쳐 새로움이 제한적, 바람을 x방향 상수로만 둔 것은 불충분(실제 바람은 3차원·시변), 실험이 단순화된 모형, 관련 연구 누락, 한계와 가정을 논해야 함 |
| 6 | Feedback Favors the Generalization of Neural ODEs | ICLR 2025 | <https://openreview.net/forum?id=cmfyMV45XO> | Accept (8/8/8, 메타리뷰 accept) | 심사 3, 메타 1 | 수렴 분석이 "학습 잔차 오차 유계" 가정에 의존해 이상적, 피드백 이득을 손으로 조정, 2단계 학습의 결합 문제, 구성요소별 제거 실험·민감도 분석 요구, 쿼드로터 비행 데이터 수집 방법과 바람장 등 환경 조건 설명 부족, 학습 동역학 기준선(NeuroBEM 등) 누락 |
| 7 | Zero-Shot Transfer of Neural ODEs | NeurIPS 2024 | <https://openreview.net/forum?id=OgnYoIxtIN> | Accept, poster (6/5/6) | 심사 3 | 기저 함수 직교성 가정을 검증하지 않음, 학습 분포(convex hull) 밖 조건에서의 성능 질문, 예측 정확도 외에 과제 성능 지표 요구, 적응 기법(도메인 무작위화로 학습한 model-free 방법 등) 기준선 부족, 계산 비용 |
| 8 | Disentangling Linear Quadratic Control with Untrusted ML Predictions | NeurIPS 2024 | <https://openreview.net/forum?id=WXqukapoa7> | Accept, poster (6/5) | 심사 2 | 가정(혼합 함수의 연속·가역)이 실제로 성립하는지, 실험 데이터가 실제 응용의 복잡성을 담지 못함, 핵심 갱신 규칙이 본문에 없어 재현 불가, 용어 정의 없이 기술 세부로 들어가는 서론, 드론 항법 등 특정 응용 밖 적용성 불확실 |
| 9 | Adviser-Actor-Critic: Reducing Steady-State Error in Reinforcement Learning for Robotics Control | ICLR 2026 | <https://openreview.net/forum?id=03fFxN6Orj> | Withdrawn (4/4) | 심사 2 | 직접 관련된 오차 보상(적분항·PI 혼합) RL 연구 누락으로 새로움이 과장됨, 실패 사례(Slide 환경) 분석이 본문에서 부족, 정의가 본문·의사코드·부록에서 불일치, 이론 가정이 실제 구현과 연결되지 않음, 더 단순한 방법(허용오차 기반 성공 보상 등)으로 같은 효과를 얻을 수 있는지, PID보다 오버슈트·정착시간이 나쁜데 왜 쓰는가 |
| 10 | GeoWind2Plan: Mission-Time 3D Urban Wind Prediction for Energy-Efficient UAV Planning | NeurIPS 2026 | <https://openreview.net/forum?id=qmFNLvxGRp> | Accept, spotlight (5/5/5, 6점 척도) | 심사 3, 메타 1, 결정 1 | 학습·평가 모두 CFD 바람장이며 실제 바람·실제 비행 검증 없음, 풍향은 회전·풍속은 선형 축척으로 처리하는 물리 가정에 의존, 다른 빠른 바람 예측법·대리 모형과의 비교 없음, 학습 사례 수가 적고 다양성 불명확, 학습 구성요소가 꼭 필요한지(더 단순한 대리 모형으로 같은 이득이 나는지) 입증 요구 |
| 11 | Learning Safe Control via On-the-Fly Bandit Exploration | ICML 2025 | <https://openreview.net/forum?id=X6nIBckemw> | Accept, poster (AC가 borderline을 weak accept로 판단) | 심사 2, 결정 1 | 탐색 중 안전 보장 부재, 실험 샘플링 주파수(1e5 Hz)가 현실적이지 않음, 고차원 확장성, 실험이 동역학이 잘 알려진 쿼드로터·순항 제어 시스템에 한정 |
| 12 | Learning Provable Neural Network Observer for Uncertain Dynamical Systems | NeurIPS 2026 | <https://openreview.net/forum?id=yy5SiFn9vr> | Accept, poster (읽은 심사 1건 5점) | 심사 1 | 보증이 어느 단계에서 나오는지 분리해 밝힐 것, 이론이 제시한 양(안정 반경·확률적 포함률)을 실험에서 보고하지 않음, 구성요소별 비교(무작위 초기화 vs 사전학습 등)를 소수 seed로라도 요구, 인증 영역 밖·더 큰 모델 불일치·외란 가정 위반 시 어떻게 되는지 본문에 명시 요구 |
| 13 | (제목 미확인) Koopman 표현 기반 영상 입력 LQR 제어 | ICLR 2024 (Submission 5328) | <https://openreview.net/forum?id=7sMR09VNKU> | 미확인 (5/1) | 심사 2 | 단순 시스템 2개(진자·카트폴)만으로 일반성 주장 불가, 쿼드로터 등 더 일반적 비선형 예제 요구, 이론 적용 조건(제어 아핀) 서술 오류, 관련 문헌 인용 부족 |
| 14 | Residual-MPPI: Online Policy Customization for Continuous Control | ICLR 2025 | <https://openreview.net/forum?id=gVnJFY8nCM> | Accept, poster (6/8/5/6, 메타 accept) | 심사 4, 메타 1 | 휴리스틱 변형(Greedy-MPPI)과 성능이 거의 같아 차이 분석 요구, 학습 seed 수 미기재(표준편차가 평가 에피소드 기준이면 그렇다고 밝히고 정당화할 것), 소수점 자릿수, 사전 정책을 전체 과제로 다시 학습한 것과의 비교, 최신 기준선 부족, 본문이 길고 요점이 불명확 |
| 15 | Residual Q-Learning: Offline and Online Policy Customization without Value | NeurIPS 2023 | <https://openreview.net/forum?id=LaNeRwDrTk> | Accept, poster (4/8/7/4/5, 1–10 척도) | 심사 5 | 실험 환경이 단순, 직접 관련 기준선(RL 미세조정 + 모방 목적 등) 부재, 사전 정책 품질에 대한 의존성, 사전 정책 목적과 새 목적이 충돌할 때, 강한 가정(볼츠만 분포)이 복잡한 환경에서 성립하지 않을 가능성, 문제 설정의 필요성 논증 부족 |
| 16 | EASI: Evolutionary Adversarial Simulator Identification for Sim-to-Real Transfer | NeurIPS 2024 | <https://openreview.net/forum?id=DqiggGDOmA> | Accept, poster (6/6/7/7/6) | 심사 5, 결정 1 | 실기 sim-to-real 실험이 카트폴 하나뿐, 기준선이 오라클과 균일 도메인 무작위화뿐(GAT 등 누락), 방법이 오라클(상한)을 넘는 이유 설명 요구, 하이퍼파라미터 민감도·계산 비용, 고차원 매개변수 공간 주장에 대한 근거 부족, 한계 절이 약함 |
| 17 | Domain Randomization via Entropy Maximization (DORAEMON) | ICLR 2024 | <https://openreview.net/forum?id=GXtmuiVrOM> | Accept, poster (5/6/6/6/5/8) | 심사 6 | 기준선이 낡음, ADR·자기 진도 커리큘럼 방법과 개념이 매우 비슷해 새로움이 제한적이고 그들과 비교해야 함, 이득이 어느 구성요소에서 나오는지 불명확, 분포 형태(Beta)만 시험, 실기 과제가 쉬움(PushCube), 하이퍼파라미터 민감도 분석 요구 |
| 18 | GapONet: Nonlinear Operator Learning for Bridging the Humanoid Sim-to-Real Gap | ICLR 2026 | <https://openreview.net/forum?id=AC1XQjy8Sa> | 미채택으로 보임(2/6/4, venue "Submitted to ICLR 2026") | 심사 3 | 다른 비선형 시스템 식별 방법과 비교 없음, 페이로드 질량 변화 밖으로의 일반화 미입증, 기준선 학습 세부(학습·시험 분할) 누락으로 재현 불가, 핵심 구조(연산자 학습)가 같은 입력의 큰 MLP 잔차보다 나은지 제거 실험이 없음, 지도학습이 아닌 PPO로 학습한 동기 불명 |
| 19 | Student-Informed Teacher Training | ICLR 2025 | <https://openreview.net/forum?id=Dzh0hQPpuf> | Accept, spotlight (6/6/5/6) | 심사 4 | 관측 비대칭(teacher–student)을 다룬 선행 연구와 비교·논의가 없고 BC·DAgger처럼 실패가 예정된 기준선만 둠, "유일하다"는 위치 설정이 틀림, 구성요소별 제거 실험 부족, 하이퍼파라미터 민감도, 기준선 학습 세부 누락, 표준 벤치마크와 드론 결과의 sim-to-real 요구 |
| 20 | Dynamic Drone-Assisted Pickup and Delivery Routing | ICLR 2026 | <https://openreview.net/forum?id=leoXWCu6CO> | 미채택으로 보임(6/4/2/4/2, venue "Submitted to ICLR 2026") | 심사 5 | 표준 DQN에 휴리스틱을 더한 것이라 방법의 새로움이 없음, MDP(상태·전이·보상) 정의가 엄밀하지 않아 재현 불가, 주문 도착 가정이 비현실적, 정성적 시각화 부재, 최신 트럭–드론 배송 방법과 비교 없음, 추론 시간 비교 없음, 글이 프로젝트 보고서 같음 |
| 21 | VVC-Gym: A Fixed-Wing UAV Reinforcement Learning Environment for Multi-Goal Long-Horizon Problems | ICLR 2025 | <https://openreview.net/forum?id=5xSRg3eYZz> | Accept, poster (6/5/8) | 심사 3 | 과제가 하나뿐이라 벤치마크로서 기여가 제한됨, 문제 정의·관련 연구 서술의 논리 구성이 약함, 그림·표 참조 오류, 모든 기준선의 성공률이 낮은 이유 설명 요구 |
| 22 | A Trust Region Approach for Few-Shot Sim-to-Real Reinforcement Learning | ICLR 2024 | <https://openreview.net/forum?id=06mzMua9Rw> | Withdrawn (읽은 심사 1건 3점) | 심사 1 | 기존 신뢰 영역 방법의 직접 적용이라 새로움 부족, 식 정의·증명 누락, 알고리즘 서술이 모호, 이론 명제와 실제 알고리즘의 연결이 불분명 |
| 23 | DATT: Deep Adaptive Trajectory Tracking for Quadrotor Control | CoRL 2023 | <https://openreview.net/forum?id=XEw-cnNsr6> | Accept (Oral) | 심사 1(반박 후 Strong Accept로 상향), 결정 1 | 시뮬레이션의 알려진 외란으로 학습하고 배포 시 외란을 온라인 추정하는 구상은 RMA와 같아 차이를 밝히고 비교해야 함, 학습 외란이 상수 힘뿐(시변 외란 요구), 기체 한 종류(Crazyflie)에서만 시험, 본문 주장과 그림 결과의 불일치(z축), 더 강한 기준선 요구. 반박에서 새 결과를 대량 추가해 해소됨 |
| 24 | QuaDUE-CCM: Interpretable Distributional RL using Uncertain Contraction Metrics for Precise Quadrotor Trajectory Tracking | CoRL 2022 | <https://openreview.net/forum?id=oud6xgdpqVM> | Accept (Poster) (WA/WA/WA/SA) | 심사 4, 메타 1 | **실기 실험 없음**, 평가 영역이 하나(쿼드로터)뿐, 학습 곡선이 수렴하는지 불분명해 수렴 이론의 근거가 되지 못함, 기존 방법(C51-DDPG, QuaDRED-MPC)과 성능이 비슷, 기호 정의 누락, 보상 설계 의문. 메타리뷰: 실기 부재와 좁은 평가 때문에 oral이 아닌 poster |
| 25 | Online Dynamics Learning for Predictive Control with an Application to Aerial Robots | CoRL 2022 | <https://openreview.net/forum?id=8-8e18idYLD> | Accept (Poster) (WA/SR/SA) | 심사 3 | 온라인 동역학 갱신 자체는 새롭지 않음, 메모리·계산이 무한히 늘어나는 구조, 예시 하나로는 적응성 입증 불충분, 수렴 보장·이론 부재, 기준선 범위가 좁음, 쿼드로터 적응 제어 문헌 인용 누락 |
| 26 | Decentralized Control of Quadrotor Swarms with End-to-end Deep Reinforcement Learning | CoRL 2021 | <https://openreview.net/forum?id=ofioIEZvJRG> | Accept (Poster) (WA/WA/SR) | 심사 3, 결정 1 | 기존 방법과 비교하지 않고 자기 변형끼리만 비교, 기준선(예: 이웃을 보지 못하는 기체)이 너무 약함, 대규모 분산 제어 RL 선행 연구 누락으로 새로움 의문, 학습 확장성 논증이 약함. 실기(Crazyflie 4대) 배치는 장점으로 평가 |
| 27 | Real-Time Generation of Time-Optimal Quadrotor Trajectories with Semi-Supervised Seq2Seq Learning | CoRL 2022 | <https://openreview.net/forum?id=ZJYbW8Cwys> | Accept (Poster) (WA/WR/WA) | 심사 3, 메타 1 | 학습 알고리즘의 새로움이 낮음, 일반화 평가 부족, 재현에 필요한 정보(망 구조·학습 데이터 준비) 부족, 공개된 최신 방법과 비교하지 않고 더는 최신이 아닌 기준선(minimum snap) 하나만 이김, 선행 연구와의 비교에 대한 틀린 서술 |
| 28 | (제목 미확인) 시간 합성곱망(TCN)으로 쿼드로터 동역학을 학습하는 연구 | CoRL 2021 (Paper 290) | <https://openreview.net/forum?id=BwxKS05SYPy> | **Reject** (WR/SA/SA/SR) | 심사 4, 결정 1 | MLP를 TCN으로 바꾼 정도라 기여가 작음, 출력(속도 직접 예측) 선택의 동기 부재, 오프라인 기록 데이터에서만 검증해 실제 기체 성능 보장 없음, 보고 지표(장기 MSE)가 실제 로봇 과제에 쓸모 있는지 불분명, 매개변수 추정 기법과의 비교 누락. AC: "this will help my robot get better at x task"로 서술을 바꾸라고 권고 |
| 29 | Reinforcement Learning Enables Real-Time Planning and Control of Agile Maneuvers for Soft Robot Arms | CoRL 2023 | <https://openreview.net/forum?id=rPye6EZxmI> | Accept (Poster) (읽은 심사 1건 WR→WA) | 심사 1 | 학습 부분의 새로움·기술 기여가 약함(공학적 sim-to-real 노력은 높이 평가), 실험적으로 정한 지연·필터 매개변수를 무작위화하면 어떻게 되는지, 무작위화한 매개변수를 본문에 밝힐 것 |
| 30 | (제목 미확인) 학습 기반 쿼드로터 제어 정책의 행동 공간(위치·속도·추력+각속도) 비교 벤치마크. 내용과 시기로 보아 이후 ICRA 2022 "A Benchmark Comparison of Learned Control Policies for Agile Quadrotor Flight"로 발표된 원고로 **추정** | CoRL 2021 (Paper 263) | <https://openreview.net/forum?id=-MCCc5JqrBK> | **Reject** (WR/WR/SA, 메타 reject) | 심사 3, 메타 1, 결정 1 | **신뢰구간 요구: 각 방법을 여러 번 학습해 평균과 분산을 보고하라**, 결과가 다른 RL 알고리즘·학습 방식·하위 제어기에서도 성립하는지(일반성), 기존 행동 공간 연구 대비 새 통찰이 무엇인지, 학습 곡선·데이터 요구량, 시뮬레이션과 실기 결과가 서로 반대인 경우의 설명, 시뮬레이션이 어떤 조건에서 실제를 충실히 대표하는지. 반박 후에도 새로움과 일반화 우려로 기각 |
| 31 | (제목 미확인) LTC 신경망으로 드론 시각 항법을 학습하는 연구 | CoRL 2022 (Paper 295) | <https://openreview.net/forum?id=IoOB3NTtbxY> | 메타리뷰가 개선점만 적음, 읽은 심사 1건 WR. 판정 미확인 | 심사 1, 메타 1 | 실험이 너무 단순해 이점을 입증하지 못함(비행 패턴 단순, 목표 물체의 색만으로 풀림), "zero-shot 일반화" 주장이 증거로 뒷받침되지 않음(과장된 주장), 관련 연구 부족, 이론 기여 약함 |
| 32 | Dynamic Handover: Throw and Catch with Bimanual Hands | CoRL 2023 | <https://openreview.net/forum?id=dgwvY3H8PAS> | Accept (Poster) (읽은 심사 1건 SA) | 심사 1 | 실기에서 sim-to-real이 된 것을 높이 평가, 착지(목표) 위치 예측기 사용이 타당하다고 봄, 3단계 학습의 설명과 sim-to-real 분석 보완 요구 |
| 33 | AdaptSim: Task-Driven Simulation Adaptation for Sim-to-Real Transfer | CoRL 2023 | <https://openreview.net/forum?id=9GRE34K0SB> | Accept (Poster) (읽은 심사 1건 WA) | 심사 1 | 비슷한 선행 연구(SimOpt, TuneNet)와의 관계 논의와 기준선 비교 요구, 참 물체 위치 같은 특권 정보 접근이 필요하다는 가정, 적응 정책 자체의 sim-to-real 문제 |
| 34 | What Went Wrong? Closing the Sim-to-Real Gap via Differentiable Causal Discovery | CoRL 2023 | <https://openreview.net/forum?id=zvl2LuLTtgr> | Accept (Poster) (읽은 심사 1건 WA, 기술 품질 Fair) | 심사 1 | 더 단순한 기준선(순환 신경망 정책 + 넓은 도메인 무작위화, RMA류)이 빠짐, 해당 분야 sim-to-real 문헌 누락 |
| 35 | Efficient Sim-to-real Transfer of Contact-Rich Manipulation Skills with Online Admittance Residual Learning | CoRL 2023 | <https://openreview.net/forum?id=gFXVysXh48K> | Accept (Poster) (읽은 심사 1건 SA) | 심사 1 | 시뮬레이션에서 학습한 정책에 가벼운 온라인 잔차 적응을 더하는 구상을 많은 실기 결과가 뒷받침해 높이 평가, 방법 세부(온라인 최적화, 이득) 설명 부족 |
| 36 | "Leverage Deep Neural Network" 학습(숙련도가 다른 시연자로부터의 모방, 시뮬레이션 차선 변경 과제). 저자가 블로그에 공개한 IROS 2017 심사평 | IROS 2017 | <https://enginius.tistory.com/673> | 미확인(블로그는 투고 3편 중 2편 채택·1편 기각이라고만 적음) | 심사 3 | 공통 지적: "the merits of this work are only assessed in simulation scenarios with unrealistic data", 비교의 공정성(같은 데이터 양으로 기준선을 학습했는가), 평가 지표의 적절성, 저자 자신의 변형끼리만 비교하고 현실적 기준선이 없음, 과제가 단순해 학습이 필요한지 의문, 선행 연구 대비 새로움 부족·설명이 복잡 |

**참고: 심사자 관점을 밝힌 공개 글(개별 논문 심사평이 아니므로 위 집계에서 제외)**

| 글 | URL | 요지 |
|----|-----|------|
| A. Winfield, "Robot simulators and why I will probably reject your paper" (2014) | <https://alanwinfield.blogspot.com/2014/11/robot-simulators-and-why-i-will.html?m=1> | 시뮬레이션 결과만 있는 논문은 기각을 권고할 가능성이 높다고 밝힘. 받아들이려면 시뮬레이터 이름·버전, 모형과 제어 코드 공개, 직접 만든 시뮬레이터의 검증, 센서·물리 모형 서술, 로봇이 실제 기체인지 이상화된 추상인지, reality gap에 비추어 결과를 해석할 것을 요구. "Dangerous because it is too easy to assume that they are telling us the truth." |

**미확인으로 남긴 후보.** 검색 결과 제목이 "Response to Reviews on Manuscript RA-L 21-2636"로 나온 arXiv 2207.05220(Safe Drone Flight with Time-Varying Backup Controllers)은 ar5iv와 arXiv v1 PDF를 열어 보았으나 본문에 심사 응답이 없었다(원본 소스 묶음은 열지 않음). 목록에 넣지 않았다.

## 3. 지적 유형의 분류와 빈도, 대표 문장

**집계 방법.** 2절 표의 36건(OpenReview 35건 + 공개 블로그 1건)에 대해, 한 논문에서 어떤 유형의 지적이 한 번이라도 나오면 1로 센다(같은 논문 안에서 여러 심사자가 같은 지적을 해도 1). 분류는 작성자가 심사평 본문을 읽고 판단한 것이며, 포럼의 심사평을 다 모으지 못한 경우가 있으므로 빈도는 **하한**이다. "드론 관련"은 쿼드로터·UAV 실험이 있는 17건(#1, 3, 4, 5, 6, 10, 11, 20, 21, 23–28, 30, 31)이다.

| 순위 | 유형 | 전체 36건 중 | 드론 관련 17건 중 | 해당 항목(# 번호) |
|------|------|-------------|------------------|-------------------|
| 1 | B. 기준선 약함·불공정·누락 (자기 변형끼리만 비교, 낡은 기준선 하나, 가장 가까운 방법 누락, 같은 데이터·예산이 아님) | 23 | 12 | 1, 3, 5, 6, 7, 9, 10, 14–20, 23–28, 33, 34, 36 |
| 2 | H. 명료성·재현성 (정의·식·갱신 규칙·학습 세부 누락, 본문과 의사코드 불일치, 분량 대비 요점 불명확) | 19 | 7 | 2–4, 6, 8, 9, 14, 16, 18–22, 24, 27, 29, 32, 35, 36 |
| 3 | F. 일반화 범위 (단일 과제·단일 기체·상수 외란·학습 분포 안에서만 시험) | 18 | 11 | 1, 4, 5, 7, 8, 10, 11, 13, 15–18, 21, 23–25, 27, 30 |
| 4 | A. 새로움 부족·선행 연구와의 차별화 부족 (기존 모듈 조합, RMA·ADR 등과 같은 구상) | 17 | 11 | 3, 5, 9, 10, 17, 19, 20, 22, 23, 25–31, 36 |
| 5 | J. 이론·모형 가정의 현실성, 이론과 실험의 연결 | 14 | 5 | 2, 4, 6–13, 15, 22, 25, 33 |
| 6 | C. 실기 부재·sim-to-real 간극·시뮬레이션 충실도 | 13 | 7 | 4, 5, 10, 11, 16, 17, 19, 24, 28–30, 32, 36 |
| 7 | I. 관련 연구 누락 | 11 | 6 | 5, 6, 9, 13, 19, 25, 26, 28, 31, 33, 34 |
| 8 | E. 제거 실험 부족·구성요소 기여 미분리 | 7 | 3 | 3, 4, 6, 12, 17–19 |
| 8 | K. 실용적 의미·지표의 타당성 ("왜 학습이 필요한가", "지표가 실제 과제를 대표하는가") | 7 | 3 | 1, 7, 9, 15, 20, 28, 36 |
| 10 | G. 과장된 주장·주장과 결과의 모순 | 6 | 5 | 4, 19, 23, 24, 27, 31 |
| 10 | L. 계산 비용·실시간성·확장성 | 6 | 3 | 7, 8, 16, 20, 25, 26 |
| 10 | O. 시험 과제·조건이 너무 단순 | 6 | 4 | 1, 5, 11, 13, 15, 31 |
| 13 | N. 한계 절·실패 사례 분석 부족 | 5 | 2 | 1, 5, 9, 12, 16 |
| 14 | M. 하이퍼파라미터 민감도 | 4 | 1 | 6, 16, 17, 19 |
| 15 | D. 통계·학습 seed 수·신뢰구간 | 3 | 1 | 12, 14, 30 |

**해석.**
- 빈도 상위 5개는 기준선(B), 명료성·재현성(H), 일반화 범위(F), 새로움(A), 가정의 현실성(J)이다. 실기 부재(C)는 전체 6위이지만 드론 관련 논문에서는 17건 중 7건(41%)으로 비율이 높다.
- **기각(Reject)으로 확인된 2건(#28, #30)은 모두 드론 논문**이다. #28은 새로움 부족 + 오프라인 지표의 실용성 불명확, #30은 **신뢰구간·반복 학습 부재** + 결론의 일반성 부족이 핵심이었다. 통계 지적(D)은 빈도는 낮지만 나오면 판정에 직접 영향을 주었다.
- **실기 실험이 없어도 채택된 사례가 있다**(#24 QuaDUE-CCM, CoRL 2022 poster; #6, #7, #10). 다만 #24의 메타리뷰는 실기 부재와 좁은 평가 때문에 oral이 아닌 poster로 낮췄다고 적었다. 즉 실기 부재는 단독 기각 사유라기보다 등급을 깎는 사유로 작동했다(IROS AE 지침의 "심사 없이 기각하지 말라"와도 일치, 1.1절).
- "외란을 시뮬레이션에서 알고 학습하고 배포 시 추정한다"는 구상은 심사자가 곧바로 **RMA와 같은가**를 묻는다(#5, #23, #34). 본 논문 유형에서는 이 질문이 거의 확실히 나온다.
- 바람 외란에 대해 심사자는 **상수·한 방향 바람이면 불충분하다**고 지적한다(#5, #23). 시변·3차원 바람, 돌풍에서의 결과가 요구된다.

**유형별 대표 문장(원문 인용)**

- **B. 기준선**
  - "The paper shows convincing results, but lacks any comparison to even naive baselines." (#26, CoRL 2021)
  - "Some realistic baseline would have been relevant, currently there are only comparisons to the authors' own LfD variants." (#36, IROS 2017)
  - "the authors only compare their approach to BC and DAgger, which were not specifically designed to handle observation asymmetry." (#19, ICLR 2025)
  - 메타리뷰의 약점 목록: "an improvement over a single baseline that is not state of the art anymore" (#27, CoRL 2022)
- **H. 명료성·재현성**
  - "The MDP formulation and environment definition are vague and incomplete. Key components — such as state representation, transition dynamics, and reward specification — are not defined rigorously, making it difficult to assess reproducibility or correctness." (#20, ICLR 2026)
  - "Without a clear and explicit definition of the update rule of $\lambda_t$, it is very hard to reproduce or evaluate the proposed method." (#8, NeurIPS 2024)
  - "The full 10 pages are used, but there are many aspects which are unclear/undefined (see below), while there are large sections of text for which the key point is not clear." (#14, ICLR 2025)
- **F. 일반화 범위**
  - "real wind disturbance is three-dimensional and time-varying. It is not sufficient to consider only the constant x-direction in simulation." (#5, ICLR 2026)
  - "It seems a limitation where the training is conducted with constant force perturbation. Why not use a time-varying disturbance?" / "The experiments are only demonstrated on a crazyflie quadrotor." (#23, CoRL 2023)
  - "The method is presented as a general solution but is only validated on quadrotor tasks" (#4, ICLR 2026)
- **A. 새로움**
  - "The idea of training with simulated (known) disturbance and deploying an online estimator of the disturbance for the actual system is not new: the Rapid Motor Adaptation (RMA) mechanism (reference [26]) has proposed a similar idea, and it worked well for quadrupedal and quadrotors." (#23, CoRL 2023)
  - "the main contribution appears to be an integration of existing modules (NODE + MPC) into a coherent system." (#5, ICLR 2026)
  - "A convincing explanation of the ML novelty and why simpler surrogate models cannot achieve similar planning gains would also substantially strengthen the paper." (#10, NeurIPS 2026 메타리뷰)
- **J. 가정의 현실성**
  - "The convergence analysis is solely based on bounded learning residual error (Assumption 1) ... This idealized assumption limits the applicability of theoretical analysis in real scenarios." (#6, ICLR 2025)
  - "the main text should be clearer about when the certificate is valid and when it may fail." (#12, NeurIPS 2026)
  - "the assumptions behind wind-speed scaling should be discussed more carefully" (#10, 메타리뷰)
- **C. 실기 부재·충실도**
  - "I would rather recommend a poster presentation here due to missing hardware experiments and a rather narrow evaluation of the algorithm (only one domain)." (#24, CoRL 2022 메타리뷰)
  - "Both training and evaluation are based on CFD wind fields, without validation using real urban wind fields or real UAV flight energy consumption." (#10, NeurIPS 2026)
  - "it would be good to understand under which conditions and flight modes the simulation results are considered to be high fidelity representation of the reality and can be used." (#30, CoRL 2021)
  - "the method is only learned on an offline captured dataset, limiting the applicability of this work on real-world quadrotors." (#28, CoRL 2021)
- **I. 관련 연구 누락**
  - "This omission undermines the claim of distinctiveness and may inflate the paper’s originality." (#9, ICLR 2026)
- **E. 제거 실험**
  - "The authors should provide an ablation comparing GapONet to a simpler, non-operator network that takes the same inputs ... Without this, it is difficult to ascertain if the performance gain is due to the operator learning formulation or simply the nonlinear, payload-conditioned residual structure." (#18, ICLR 2026)
  - "It appears to be just based off of a single fixed experiment with a fixed horizon length (96)" (#4, ICLR 2026)
- **K. 실용적 의미**
  - "my main piece of feedback is to encourage the rebuttal and revision to focus on better orienting the proposed work from the standpoint of “this will help my robot get better at x task” rather than “this makes y metric better”." (#28, CoRL 2021 결정문)
  - "The simulated driving task seems pretty simple, is learning even needed here?" (#36, IROS 2017)
- **G. 과장·모순**
  - "The paper's most critical weakness is a fundamental contradiction between its premise and its own ablation study" (#4, ICLR 2026)
  - "The claim of \"zero-shot generalization\" is not well supported by evidences." (#31, CoRL 2022 메타리뷰)
- **N. 한계 절**
  - "The limitation section is very good to have, but quite weak as limitation sections go." (#16, NeurIPS 2024)
- **D. 통계**
  - "For a benchmark comparison, it is important to provide the confidence interval of the presented results to understand the pros and cons of different approaches, e.g., training each policy method multiple times and presenting both the average performance and varian[ce] in it." (#30, CoRL 2021 결정문)
  - "How many training seeds were used? If only one seed was used, it should be stated that the std is over the evaluation period, not over different training runs, and this should be justified." (#14, ICLR 2025)
- **잔차·사전 정책 의존성(본 논문과 직접 관련)**
  - "Does the performance of residual-Q highly rely on the performance of the prior policy?" (#15, NeurIPS 2023)

## 4. 이 유형의 논문에서 심사자가 반드시 묻는 질문 목록

대상 유형: (가) 시뮬레이션 전용, (나) 학습 기반 드론 비행 정책 + 지도학습 잔차 보정, (다) 바람 외란 아래 이동 중 페이로드 낙하(airdrop)·착지점 정확도. 각 질문 끝의 [ ]는 3절의 지적 유형과 그 근거가 된 심사평 번호이다. "필요한 증거"는 그 질문에 답했다고 인정할 최소 조건이다. 리뷰어 에이전트는 개정본에서 각 질문의 답이 **어디(절·표·그림)** 에 있는지 찾아 기록한다.

### 4.1 문제 설정과 기여

| # | 질문 | 이 질문에 답하려면 논문에 필요한 증거 |
|---|------|--------------------------------------|
| Q1 | 이동 중 낙하(정지하지 않고 지나가며 떨어뜨림)가 왜 필요한가? 정지 후 낙하나 착륙 배송과 비교해 무엇을 얻는가? [K: #28, #36] | 배달 시간·에너지 등 이동 낙하의 이득을 수치로 보인 비교(같은 조건의 정지 낙하 행), 또는 근거 문헌. "x 과제를 더 잘하게 된다"로 서술된 동기 |
| Q2 | 기여가 정확히 무엇인가? 학습 비행 정책, 잔차, 정답 정의, 주입 위치 중 무엇이 새로운가? [A: #5, #23] | 서론의 기여 목록이 실험 절의 표·그림과 1:1로 대응. 각 기여에 대응하는 제거 실험 또는 비교 |
| Q3 | 시뮬레이션에서 외란을 알고 학습한 뒤 배포 때 보정한다는 구상은 RMA·적응 제어·외란 관측기와 무엇이 다른가? [A·B: #5, #23, #34] | 관련 연구 절에서 RMA류(잠재 적응), 외란 관측기, 잔차 동역학 학습, 학습형 낙하 지점 예측과의 차이를 표나 문단으로 명시. 가능하면 RMA류 팔 하나의 정량 비교, 불가능하면 왜 불가능한지와 대체 증거 |
| Q4 | "비행과 조준 보정을 분리한다"는 주장이 결과와 맞는가? 기반 정책이 표류의 상당 부분을 스스로 보정하고, 이득 대부분이 정책 관측 경로를 통해 나온다면 분리라 할 수 있는가? [G: #4] | 주장 문장과 제거 실험 결과가 모순되지 않을 것. 모순되면 주장을 결과에 맞게 고친 서술(예: "결합되어 있으며 정책별로 다시 적합해야 한다") |

### 4.2 기준선과 비교의 공정성

| # | 질문 | 필요한 증거 |
|---|------|-------------|
| Q5 | 바람을 추정해 해석적 낙하 지점 계산(연속 착지점 예측)에 넣는 고전적 방법과 비교했는가? 그것이 가장 자연스러운 경쟁자 아닌가? [B: #10, #33, #36] | 온보드 바람 추정 + 해석적 낙하 지점 계산 팔을 같은 시나리오·같은 센서 조건에서 평가한 행. 참 바람을 쓰는 상한 참조 행이 있으면 그 성격을 명시 |
| Q6 | 기준선이 저자 방법의 변형뿐인가? 외부 방법은 몇 개인가? [B: #26, #36, #19] | 비교 표에서 외부 방법(타 연구 재현 또는 표준 방법)과 저자 변형(제거 실험)을 구분해 표기. 외부 방법이 최소 1개 이상 |
| Q7 | 기준선과 제안 방법이 같은 시나리오(같은 바람·같은 시작 상태)에서 평가되었는가(쌍 비교)? 기준선만 참 상태를 읽거나 낙하 고도가 다르지 않은가? [B: #36 "fairness of comparison"] | 쌍 비교 설계(같은 seed·같은 시나리오 ID) 명시, 관측 조건(잡음·지연·참 상태 여부)과 낙하 조건의 대조표. 다르면 그 차이를 본문에 밝히고 결론을 그에 맞게 제한 |
| Q8 | "모델 기반보다 정확하다"류의 주장은 모델 기반 쪽이 충분히 조정된 상태에서 나온 것인가? [B: #27 "single baseline that is not state of the art"] | 기준선의 조정 절차와 예산을 서술. 조정하지 않았다면 우월 주장 대신 조건부 서술 |

### 4.3 잔차(RMR) 설계

| # | 질문 | 필요한 증거 |
|---|------|-------------|
| Q9 | 잔차의 정답을 외란(바람)이 아니라 "동결 정책의 실제 착지 오차"로 정한 이유는? 바람을 정답으로 하면 실제로 과보정되는가? [E: #18] | 정답 정의만 바꾼 제거 실험(같은 입력·같은 망), 그 차이의 통계적 유의성 |
| Q10 | 누적 평균 입력이 필요한가? 같은 입력의 더 큰 MLP, GRU, 상수 편향 보정, 이력 없는 잔차와 비교했는가? [E: #18] | 입력·구조만 바꾼 제거 실험 표. 상수 편향 보정과 이력 없는 잔차는 "더 단순한 방법으로 같은 이득이 나는가"에 대한 직접 답 |
| Q11 | 잔차를 정책 관측의 예측 착지점에 넣는 것과 최종 낙하 판정에만 넣는 것의 차이는? 이득은 어느 경로에서 나오는가? [E] | 주입 위치별 제거 실험과 이득 분해(각 경로의 기여 비율) |
| Q12 | 잔차 성능이 기반 정책 품질에 얼마나 의존하는가? 다른 정책에 그대로 쓰면? 다시 적합하는 비용은? [잔차 의존성: #15] | 정책 간 교차 적용 결과(실패 포함), 재적합에 필요한 데이터 양과 시간 |
| Q13 | 잔차가 실제로 보정하는 것은 무엇인가? 평균풍에 비례하는 표류인가, 상수 편향인가, 정책 고유 오차인가? [J·E] | 오차 분해 분석(상수 편향 / 바람 × 이득 / 나머지), 풍속별 잔차 크기 그림 |

### 4.4 바람 외란과 일반화

| # | 질문 | 필요한 증거 |
|---|------|-------------|
| Q14 | 바람 모형은 무엇인가? 상수·한 방향인가, 시변·3차원·돌풍을 포함하는가? [F: #5, #23] | 바람 모형의 식과 매개변수 범위, 학습 분포와 평가 분포의 표. 시변·돌풍 조건 결과 |
| Q15 | 학습 분포 밖(더 센 바람, 다른 돌풍 시간 척도, 다른 페이로드 질량·항력)에서는? 이득이 사라지는 조건은? [F: #7, #10; N: #1] | 분포 밖 조건 표와 실패 조건의 명시(예: 평균풍 없는 돌풍에서 이득 소멸). 실패 사례를 본문에 둠 |
| Q16 | 기체 하나, 정책 학습 seed 하나에서만 성립하는 결과 아닌가? [F: #23; D: #30] | 여러 학습 seed의 정책 각각에서 RMR을 적합·평가한 결과(평균과 분산), 다른 기체 매개변수에서의 결과 또는 범위 한정 서술 |
| Q17 | 페이로드 낙하 후의 탄도(항력 계수, 질량, 형상)를 얼마나 정확히 모형화했는가? 착지점 예측기의 모형 오차가 결과를 좌우하지 않는가? [J: #10] | 페이로드 탄도 모형과 매개변수 출처, 모형 오차 주입 실험 |

### 4.5 시뮬레이션 충실도와 sim-to-real

| # | 질문 | 필요한 증거 |
|---|------|-------------|
| Q18 | 실기 실험이 없다. 시뮬레이션 결과가 실제 비행에 대해 무엇을 말해 주는가? [C: #24, #30, Winfield] | 시뮬레이터 이름·버전, 기체 모형의 출처(벤치 실측 상수 등), 제어 체인 재현 범위, 시뮬레이터 검증(실측과 비교한 것이 있으면 그 결과), 실기 부재를 한계로 명시하고 주장을 시뮬레이션 범위로 한정 |
| Q19 | 두 번째 시뮬레이터(Gazebo + PX4 SITL) 결과는 같은 결론을 주는가? 항력 등 매개변수를 맞춘 뒤의 결과라면 맞추기 전에는? [C: #30 "simulation vs real contradict"] | 맞추기 전·후 결과를 모두 보고, 신뢰구간 포함. 기준선 행도 SITL에서 평가 |
| Q20 | 센서 잡음, 상태 추정 지연, 낙하 메커니즘 지연, 통신 지연을 모형화했는가? 실기로 옮길 때 가장 큰 간극은 무엇으로 예상하는가? [C: #4 질문, #29] | 모형화한 비이상성 목록과 크기, 그 매개변수의 무작위화 여부, 간극 예상과 실기 적용 절차(무엇을 다시 적합해야 하는가) |
| Q21 | 실기에서 RMR을 다시 적합하려면 착지 기록이 몇 번 필요한가? 현실적인가? [K] | 재적합 표본 수에 따른 성능 곡선(예: 비행 N회로 미세조정), 데이터 수집 절차 |

### 4.6 통계와 평가 절차

| # | 질문 | 필요한 증거 |
|---|------|-------------|
| Q22 | 신뢰구간은 무엇의 변동을 반영하는가? 평가 시나리오 표집만인가, 정책 학습 seed·잔차 학습 seed도 포함하는가? [D: #14, #30] | 신뢰구간 계산 방법(부트스트랩 단위), 학습 seed 수와 seed 간 분산. 학습 seed가 하나면 그렇다고 밝히고 정당화 |
| Q23 | 방법·하이퍼파라미터·체크포인트 선택을 최종 보고와 같은 평가 seed에서 하지 않았는가? [D·G] | 검증 seed와 평가 seed의 분리 명시, 또는 새 평가 seed로 다시 평가한 주 표 |
| Q24 | 평가 지표(CEP50·CEP90, 배달률, 배달 시간)는 배송 과제의 성공과 어떻게 연결되는가? 실패한 에피소드는 지표에 어떻게 반영되는가? [K: #28] | 지표 정의, 실패 에피소드 처리 규칙, 배달률과 정확도의 동시 보고 |

### 4.7 서술·재현성

| # | 질문 | 필요한 증거 |
|---|------|-------------|
| Q25 | 독자가 재현할 수 있는가? 관측 벡터, 보상, 잔차 입력·출력·정답, 학습 하이퍼파라미터가 정의되어 있는가? 코드는 공개되는가? [H: #8, #20, Winfield] | 관측·보상·정답의 식, 하이퍼파라미터 표(부록 가능), 코드·모형 공개 계획 |
| Q26 | 6쪽(IROS) 안에서 핵심 결과가 읽히는가? 표가 너무 많지 않은가? 수행하지 않은 실험(예정 실기)이 본문에 남아 있지 않은가? [H: #14] | 주 결과 표 1–2개 + 제거 실험 표 1개 수준의 구성, 예정 실험 소절 삭제, 본문과 표의 수치 일치 |
| Q27 | "처음", "강건", "검증"처럼 증거보다 강한 단어를 쓰지 않았는가? [G: #31] | 주장 문장마다 대응 증거가 있는지 대조한 결과(02a 근거 대장과 대조) |

## 5. 심사 절차와 판정 규칙

이 절은 리뷰어 에이전트가 개정본(`paper/sections/`)을 심사할 때 따르는 규칙이다. 목표 학회는 IROS이며, 판정은 IROS 척도(1.1절)로 낸다. RA-L로 옮길 경우의 해석은 5.6에 둔다.

### 5.1 심사 절차

1. **입력 확인.** 컴파일된 원고(PDF와 `sections/*.tex`), 근거 대장(`02a_claim_evidence_ledger.md`), 미수록 결과·취약점(`02b_unreported_results_and_weaknesses.md`), 지도교수 메모(`10_advisor_memo_r1.md` 이후 판)를 받는다. 재심이면 직전 심사 보고서(`3N_review_r*.md`)와 저자 응답도 받는다.
2. **요약.** 기여를 자기 말로 3–5문장 요약한다(RA-L 표준 구성 1번). 요약이 저자의 기여 목록과 다르면 그 차이 자체를 지적으로 기록한다.
3. **주장 추출.** 초록·서론·결론의 주장 문장을 모두 뽑아 번호를 매기고, 각 주장에 대응하는 표·그림·절을 찾는다. 대응 증거가 없거나 증거보다 강한 주장은 G 유형 결함 후보로 둔다. 수치는 근거 대장과 대조해 불일치를 기록한다.
4. **질문 점검.** 4절의 Q1–Q27 각각에 대해 "답 있음(위치) / 부분 / 없음"을 표로 적는다. "없음"이나 "부분"은 결함 후보가 된다.
5. **결함 분류.** 결함 후보를 5.2의 치명·중대·경미로 분류한다. 각 결함에는 근거(원고의 줄·표 번호)와 대응하는 3절 유형을 붙인다.
6. **방어 여부 판정.** 중대 결함마다 5.3의 기준으로 "해소 / 방어됨 / 미방어"를 판정한다.
7. **점수.** 5.4의 7개 축을 1–5로 매긴다.
8. **판정.** 5.5의 규칙으로 판정을 낸다. 규칙이 정한 판정과 직관이 다르면 규칙을 따르고 그 이견을 기밀 의견란에 적는다.
9. **보고서 작성.** 5.7의 형식으로 `3N_review_rM.md`에 쓴다. 본문은 1,200자(공백 제외) 이상(IROS 최소 분량 규정, 1.1절).
10. **실현 가능성 점검.** 요구하는 추가 실험이 이 프로젝트의 자원(로컬 GPU 1대, 실기 없음)으로 가능한지 표시한다. T-RO 심사 지침처럼 "Comparison is essential in science but it should be reasonably feasible"을 따른다. 불가능한 요구(실기 비행 등)는 결함을 "방어"로 해소할 수 있는 서술 조건을 함께 제시한다.

### 5.2 결함 등급

**치명 결함(Critical).** 하나라도 남아 있으면 판정은 Reject(IROS C- 이하)이다. 서술만으로 방어할 수 없고, 수정하거나 삭제해야 한다.

| 코드 | 치명 결함 | 근거 |
|------|-----------|------|
| X1 | 본문 수치가 근거(노트·결과 JSON)와 다르거나 근거가 없다(근거 대장과 대조해 불일치가 해소되지 않음) | IROS AE 지침의 "significant technical errors" |
| X2 | 핵심 주장이 논문 자신의 결과와 모순된다(예: "분리"를 주장하면서 이득의 대부분이 정책 관측 경로에서 나옴) | #4 "fundamental contradiction between its premise and its own ablation study" |
| X3 | 수행하지 않은 실험·검증을 수행한 것처럼 쓰거나, 수행 예정인 실험 소절이 결과 절에 남아 있다(예: "Hardware Experiments" 소절) | 과장(G), 기술적 오류 |
| X4 | 평가 seed에서 방법·계수·체크포인트를 고르고 같은 seed로 최종 수치를 보고하면서 이를 밝히지 않았다 | 통계(D), 선택 편향 |
| X5 | 외부 비교 대상이 하나도 없다(모든 비교가 저자 방법의 변형) | B 유형이 기각·하향의 주요 사유(#26, #36), IROS AE 지침 "no novel contribution"의 판단 근거가 됨 |
| X6 | 기준선과 제안 방법의 평가 조건 차이(비쌍, 참 상태 vs 잡음 관측, 다른 낙하 고도)를 밝히지 않은 채 우월 또는 동등을 주장한다 | B 유형(#36 "fairness of comparison") |

**중대 결함(Major).** 해소하거나(실험·분석 추가) 방어해야 한다(5.3). 미방어로 남으면 판정을 깎는다.

| 코드 | 중대 결함 | 3절 유형 |
|------|-----------|----------|
| M1 | 바람 추정 + 해석적 낙하 지점 계산(고전적 방법)과의 비교 부재 | B |
| M2 | RMA류·외란 관측기·잔차 학습 선행 연구와의 차별화 부족 | A, I |
| M3 | 실기 실험 부재 | C |
| M4 | 시뮬레이터 충실도(모형 출처, 비이상성, 제2 시뮬레이터 결과의 조건)의 서술 부족 | C, J |
| M5 | 정책 학습 seed·잔차 학습 seed 변동이 신뢰구간에 반영되지 않음, 또는 학습 seed 1개 | D |
| M6 | 구성요소(정답 정의, 누적 평균 입력, 주입 위치) 제거 실험 부족, 또는 더 단순한 대안(상수 편향 보정, 이력 없는 잔차)과의 비교 부족 | E |
| M7 | 바람 모형이 상수·한 방향뿐이거나, 분포 밖 조건·실패 조건 결과가 없음 | F, N |
| M8 | 정책 간 이식성·재적합 비용을 밝히지 않음 | F, K |
| M9 | 재현에 필요한 정의(관측, 보상, 정답, 하이퍼파라미터) 누락 | H |
| M10 | 분량·구성 문제로 핵심 결과가 읽히지 않음(표 과다, 쪽수 초과) | H |
| M11 | 증거보다 강한 표현("처음", "강건", "검증", "모델 기반보다 정확")이 남아 있음(X2·X3 수준이 아닌 것) | G |
| M12 | 이동 중 낙하의 실용적 이득(배달 시간 등)이 수치로 제시되지 않음 | K |

**경미 결함(Minor).** 기호·용어 불일치, 그림 가독성, 인용 형식, 오탈자. 판정에 영향을 주지 않으며 목록으로만 전달한다.

### 5.3 "해소"와 "방어"의 기준

- **해소**: 요구한 실험·분석이 원고에 들어갔고, 결과가 주장과 맞는다(결과가 불리하면 주장을 고쳤다).
- **방어됨**: 실험을 추가하지 못한 경우, 다음 세 조건을 **모두** 만족한다.
  1. 그 결함을 한계로 본문(결론·한계 절)에 **명시**했다.
  2. 관련된 모든 주장(초록·서론·결론 포함)의 **범위를 그 한계에 맞게 줄였다**(예: 실기 부재 → "시뮬레이션에서", "실기 검증은 범위 밖").
  3. 가능한 **대체 증거**를 제시했다(예: 실기 부재 → 실측 상수·PX4 제어 체인·제2 시뮬레이터 결과와 그 조건, 실기에서 재적합에 필요한 데이터 양 추정).
- **미방어**: 위 조건 중 하나라도 빠졌다.
- M3(실기 부재)은 이 프로젝트에서 해소가 불가능하므로 **방어됨**이 최선이다. CoRL 2026 지침의 "simulation-only results can be acceptable when the simulation is realistic and the relevance to real robot learning is clear"와 #24의 사례(실기 없이 채택, 등급만 하향)를 근거로, 방어된 M3만으로는 Weak accept를 막지 않는다.

### 5.4 점수표

각 축을 1–5로 매긴다. 축은 T-RO 양식의 평가 축(1.3절)과 RSS 2014 양식(1.5절), NeurIPS의 네 축(1.6절)을 합쳐 이 유형의 논문에 맞게 줄였다.

| 축 | 5 | 4 | 3 | 2 | 1 |
|----|---|---|---|---|---|
| S1 기여·새로움 | 새 문제 또는 새 원리, 선행 연구와의 차이가 명확 | 기존 요소의 새 조합이며 조합의 근거와 차이가 명확 | 차이가 있으나 서술이 약하거나 가장 가까운 방법과의 비교가 부족 | 가장 가까운 방법(RMA류 등)과 사실상 같음 | 알려진 결과 |
| S2 기술적 타당성 | 오류 없음, 가정이 현실적이고 검증됨 | 사소한 오류, 가정이 서술됨 | 가정의 현실성이 불분명 | 결과 해석에 영향을 주는 오류 | 근본적 오류 |
| S3 증거의 충분성(실험) | 모든 주장에 대응 실험, 제거 실험·분포 밖·실패 조건까지 | 주요 주장 모두 뒷받침, 작은 보완 필요 | 일부 주장이 약하게 뒷받침 | 중요한 실험이 빠짐 | 필요한 평가가 없음 |
| S4 비교의 공정성 | 외부 기준선 여럿, 쌍 비교, 같은 관측 조건, 충분히 조정됨 | 외부 기준선 1개 이상, 조건 차이가 모두 밝혀짐 | 외부 기준선은 있으나 조건 차이·조정이 불충분 | 외부 기준선이 사실상 없음 또는 비쌍 | 비교 없음 |
| S5 통계·재현성 | 학습 seed 변동 포함 신뢰구간, 검증·평가 seed 분리, 정의·코드 완비 | 대부분 갖춤, 한계가 명시됨 | 신뢰구간이 평가 표집만 반영하나 명시됨 | seed 1개이며 명시 없음, 정의 누락 | 재현 불가 |
| S6 명료성·구성 | 6쪽 안에서 핵심이 바로 읽힘 | 작은 개선 필요 | 구성은 되나 표·서술이 과다 | 핵심이 묻힘 | 읽기 어려움 |
| S7 한계·주장의 정직성 | 한계와 실패 조건을 본문에서 구체적으로 논의, 주장이 증거와 정확히 일치 | 한계 서술 충분, 과장 1–2곳 | 한계 서술이 일반론 수준 | 과장이 여러 곳 | 증거와 모순되는 주장 |

확신도는 NeurIPS 척도(1–5, 1.6절)로 함께 적는다.

### 5.5 판정 규칙

판정은 위에서부터 차례로 적용해 처음 만족하는 것으로 정한다.

| 판정(이 프로젝트) | 조건 | IROS 척도 | 통과 여부 |
|-------------------|------|-----------|-----------|
| **Reject** | 치명 결함 ≥ 1, 또는 어떤 축이든 1점 | C- (2.5) 또는 D (2.0) | 불통과 |
| **Weak reject** | 치명 0이지만 미방어 중대 결함 ≥ 2, 또는 2점인 축이 2개 이상 | C (3.0) | 불통과 |
| **Borderline** | 치명 0이고 다음 중 하나: 미방어 중대 결함 1개, 2점인 축 1개, 또는 (미방어 중대 결함 0이고 모든 축 ≥ 3이지만) 축 평균 < 3.5 | B- (3.5) | 불통과(IROS AE 지침이 B- 사용을 권하지 않으므로, 이 등급은 "한 번 더 고치면 통과" 신호로만 쓴다) |
| **Weak accept** | 치명 0, 미방어 중대 결함 0(모든 중대 결함이 해소 또는 방어됨), 모든 축 ≥ 3, 축 평균 ≥ 3.5 | B (4.0) | **통과** |
| **Accept** | Weak accept 조건 + 방어로만 처리한 중대 결함이 M3(실기 부재) 하나 이하 + S1·S3·S4가 모두 ≥ 4 | B+ (4.5) 이상 | 통과 |

**통과 기준(요약).** 치명 결함 0개, 중대 결함은 전부 해소 또는 5.3의 세 조건을 갖춘 방어, 7개 축 모두 3점 이상이고 평균 3.5 이상. 이 조건을 만족하면 IROS 척도 B(High Borderline, "This paper should be accepted, although I would not be upset if it were rejected") 이상이며, 반복 절차를 끝낸다.

**추가 규칙.**
- M1(고전적 바람 추정 방법과의 비교)은 이 유형의 논문에서 가장 먼저 나올 지적(3절 B·A, 4절 Q5)이므로 **방어로 처리할 수 없다**. 실험으로 해소해야 한다. 다른 세션이 구현 중인 비교 팔의 결과가 들어오면 해소로 본다.
- M5(학습 seed)는 "학습 seed 1개"를 밝히고 정당화하면 방어로 인정하되, 그 경우 S5는 최대 3점이다.
- 같은 결함이 두 라운드 연속 미방어로 남으면, 다음 라운드에서는 한 등급 높여(중대→치명) 다룬다.
- 판정은 결함 목록에서 기계적으로 나와야 한다. 결함 목록에 없는 이유로 판정을 깎지 않는다.

### 5.6 다른 학회 척도와의 대응

| 이 프로젝트 | IROS/ICRA | RA-L 1차 결정 | CoRL·NeurIPS(참고) |
|-------------|-----------|---------------|---------------------|
| Accept | A, B+ | AP 또는 경미 수정 RR | Accept / Strong accept |
| Weak accept | B | RR(수정 후 채택 가능) | Weak accept(CoRL 2026 채택 기준선) / Borderline accept |
| Borderline | B- | RR이 가능하나 불확실(1.2절: "a paper that in its first submission would be in the “B-” class can become a RA Letter, if the paper has the potential to be substantially improved") | Borderline reject |
| Weak reject | C | Reject(1.2절 해석: C 이하는 RA-L에서 수정 기회 없이 reject 대상) | Weak reject |
| Reject | C-, D | Reject | Reject / Strong reject |

RA-L로 투고할 경우 기준을 한 단계 올린다: Weak accept 조건에 더해 S1 ≥ 4, S3 ≥ 4를 요구한다(RA-L은 저널 단편 수준을 요구하며, 2차 결정이 Accept/Reject 둘뿐이기 때문이다, 1.2절).

### 5.7 심사 보고서 형식

RA-L 표준 구성(1.2절)과 ICLR 심사평 구성(1.6절)을 합친다.

1. 기여 요약(자기 말로)
2. 관련 연구 평가(빠진 문헌 제시, 최근 2–3년 저널 우선)
3. 강점
4. 결함 목록: 치명 / 중대 / 경미. 각 항목에 코드(X·M), 근거 위치, 해소에 필요한 것(실험 또는 서술), 실현 가능성
5. 4절 질문 점검표(Q1–Q27: 답 있음·부분·없음, 위치)
6. 점수표(S1–S7)와 확신도
7. 판정과 그 근거(5.5의 어느 조건에 해당하는지)
8. 재심인 경우: 직전 라운드 결함별 상태표(해소 / 방어됨 / 미방어 / 새로 생김)
9. 기밀 의견(PM에게만): 규칙 판정과 직관의 차이, 심사자의 확신이 낮은 부분

## 6. 확인하지 못한 것

- Science Robotics 심사자 지침(HTTP 403).
- ICRA/IROS/RA-L papercept 심사 양식의 축별 세부 항목(로그인 필요).
- CoRL 점수표의 등급별 정의. CoRL 2021–2023 심사평에서는 "Strong Accept / Weak Accept / Weak Reject / Strong Reject"와 기술 품질 "Very Good / Good / Fair" 문구를 실제로 보았으나(#23–#30), CoRL 2024의 숫자 recommendation(1–4로 보임)의 정의는 확인하지 못했다.
- **OpenReview 포럼 전체.** 웹 페이지와 포럼 단위 API가 자동 접근 확인(challenge)으로 막혀, 전문 검색 API가 돌려준 노트만 읽었다. 그래서 여러 포럼에서 심사평 일부만 읽었고(2절 "읽은 노트" 열), 저자 반박(rebuttal)은 거의 읽지 못했다. 3절 빈도는 하한이다.
- **일부 논문의 제목과 판정.** #13(ICLR 2024 Submission 5328), #28(CoRL 2021 Paper 290), #30(CoRL 2021 Paper 263), #31(CoRL 2022 Paper 295)은 검색 결과에 제출 노트가 없어 제목을 확인하지 못했다. #30의 제목은 내용으로 **추정**한 것이다. #5, #18, #20은 venue가 "Submitted to ICLR 2026"이라 미채택으로 보았으나 결정 노트는 읽지 못했다. #13, #31, #36의 최종 판정은 미확인이다.
- **IEEE 계열(RA-L·IROS·ICRA)의 실제 심사평.** 이 학회들은 심사평을 공개하지 않는다. 저자가 공개한 것은 IROS 2017 블로그 1건(#36)만 읽었다. arXiv에 응답서가 붙었다고 검색된 RA-L 원고(arXiv 2207.05220)는 본문에 응답서가 없어 제외했다. 드론·잔차·바람 주제의 RA-L·IROS 공개 심사평은 찾지 못했다. 그래서 3절의 빈도는 ML 학회(ICLR·NeurIPS·ICML)와 CoRL 심사 문화에 치우쳐 있다. IROS 심사자는 ML 학회 심사자보다 실기 실험과 시스템 완성도를 더 무겁게 볼 가능성이 있으나, 이 문서의 자료로는 확인하지 못했다.
- **공개 심사 저널**(예: 저널이 심사평을 공개하는 경우)은 조사하지 못했다.
- **페이로드 낙하·공중 투척 주제의 심사평.** 이 주제와 직접 같은 논문의 공개 심사평은 찾지 못했다. 가장 가까운 것은 던지기·받기 과제(#32)와 바람 인지 UAV 경로 계획(#10)이다.
