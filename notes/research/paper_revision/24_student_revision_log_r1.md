---
date: 2026-12-07
tags: [research, paper, revision, student, revision-log]
status: active
type: research
---

# 학생 개정 기록 r1 — 논문 파일 개정 진행 (절마다 한 줄)

관련: [[research/paper_revision/22_student_revision_plan_r1]] · [[research/paper_revision/11_advisor_review_plan_r1]] · [[research/paper_revision/21_student_answers_r1]] · [[research/paper_revision/23_ablation_intervals]]

> 지도교수 검토(11번)의 조건부 승인에 따라 `paper/` 파일을 개정한 기록이다. 계획서(22번)와 충돌하는 곳은 11번을 따랐다. GPU는 쓰지 않았고 커밋하지 않았다. 결과 대기 자리는 PDF에 보이지 않는 LaTeX 주석(`% [M1]`, `% [M4]` 등)으로만 남겼다.

| 순서 | 대상 | 한 줄 기록 |
|---|---|---|
| 0 | `main.tex` | 제목을 계획서 1.1절 안으로, `\cepa`/`\cepb` 매크로를 "중앙값"/"90 백분위"로, `\planned` 삭제, 입력 순서를 00–06 파일 번호와 일치시킴(03_problem_system, 04_method, 05_experiments, 06_conclusion) |
| 1 | 그림 | `paper/figures/make_fig_selfcomp.py`(그림 3, 자체 보정 0.454/0.333/0.328 재현), `make_figs_r1.py`(그림 4·5, 용어표 라벨, GRU 제외, 그림 5 세 칸 병합) 작성·실행 |
| 2 | III `03_problem_system.tex` | 신설. 과제·지표, 예측기와 세 가정, 낙하 판정·채점이 참 상태, 표 I(이전 tab:sim+tab:dr 병합, $s$ 열), 행동 7차원, 시간 비용 2.3의 유래, 체크포인트 규칙의 사후 변경, 학습 실패 1/4, 수직 속도 경계 낙하(34–41%) |
| 3 | IV `04_method.tex` | 동기(자체 보정 0.45/0.33/0.33, 각주에 다른 방법 값), 학습 목표 식, 주입 경로("볼 수 있다"로 한정), 추정기·학습(보류 1/3은 결정계수에만, 설계 값 재조정 없음), 그림 2 다시 그림(관측→MLP 직접 경로, 두 경로 색 구분), 그림 3 (a)만. PPO 잔차 문장·"원인 분리 안 함" 문장 삭제 |
| 3a | PM 알림 반영 | M4 결과 도착(exp_065). III의 기반 정책 거동 수치를 새 seed 값(2.45 m/s, 6.04 m, 6.17 s)으로 교체 |
| 4 | I `01_introduction.tex` | 다시 씀. 그림 1(TikZ 도식, 표류 대 남는 오차 화살표 비 약 0.6), 기여 3개를 11번 3.4절 문구로(기여 2 수식어는 `% [M1]`), "precision airdrop" 영문 병기 삭제 |
| 5 | II `02_related_work.tex` | 굵은 머리말 세 묶음, 기존 문헌만 사용(새 문헌 추가 안 함), 부재 진술 삭제. `refs.bib`의 zhai2026throw를 arXiv(@misc)로 |
| 6 | V `05_experiments.tex` | 신설. V-A(Q1–Q4, 기준선 규칙·공정성·채점 문장, 통계와 선택 편향), V-B(표 II: 비쌍 기준선=구 seed, 쌍=새 seed 6000–8000; 그림 4), V-C(표 III, 23번 값), V-D(그림 5, 2단 폭), V-E(표 IV 교차 주입 + SITL 문단, 11번 5.4절 문구) |
| 6a | PM 알림 반영 | 표 II 기반 정책·잔차 행, V-B 본문, 초록 수치를 exp_065 새 seed 값으로(0.347→0.213 m, −38.6% [−43.0, −35.6], 90 백분위 −45.1%, 2단계 −38.6% [−45.0, −32.7]). RMR 대 GRU는 새 seed −10.3% [−14.6, −6.1]로 V-C 본문에 쓰고 탐색적이라 밝힘(GRU 행은 표 III에만, 구 seed 값). 기준선·표 III·그림 5·표 IV는 구 seed 값 + `% [M4-rest]` |
| 7 | VI `06_conclusion.tex` | 이전 05_conclusion·06_discussion 통합. 첫 문단 Q1–Q4 답, 한계 (a)–(d) 가정→결과→후속, 결론 문장은 11번 3.2절 중심 명제, 실기는 마지막 문장 |
| 8 | 초록 `00_abstract.tex` | 11번 3.3절 문장 지시대로 7문장, 수치 셋(0.347 m, 0.213 m, 약 2000회), SITL 없음, `% [M1]` 자리 주석 |
| 9 | 정리 | 이전 03_method·04_experiments·05_conclusion·06_discussion 삭제 → `paper/appendix_supplement.tex`(본문 미포함, 실기 소절·tab:hw 삭제, 용어 치환). 빌드 7쪽(참고문헌 포함), Overfull 0, 미정의 참조 0 |
