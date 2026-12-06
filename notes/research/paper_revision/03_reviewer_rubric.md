---
date: 2026-12-07
tags: [paper, review, rubric, iros, ral, payload-delivery, payload-drop]
status: draft
type: research
---

# 심사 기준서 — 바람 속 쿼드로터 페이로드 낙하(이동 에어드롭) 논문을 심사하기 위한 근거 자료

관련: [[research/paper_revision/00_process]] · [[00_index]]

> **작성 상태: 초안(조사 진행 중).** 1절(공식 심사 기준)은 원문을 직접 열어 확인한 내용이다. 2~5절은 공개 심사평 조사가 끝나는 대로 채운다.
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

(조사 진행 중)

## 3. 지적 유형의 분류와 빈도, 대표 문장

(조사 진행 중)

## 4. 이 유형의 논문에서 심사자가 반드시 묻는 질문 목록

(조사 진행 중)

## 5. 심사 절차와 판정 규칙

(조사 진행 중)

## 6. 확인하지 못한 것

- Science Robotics 심사자 지침(HTTP 403).
- ICRA/IROS/RA-L papercept 심사 양식의 축별 세부 항목(로그인 필요).
- CoRL 점수표의 등급별 정의.
