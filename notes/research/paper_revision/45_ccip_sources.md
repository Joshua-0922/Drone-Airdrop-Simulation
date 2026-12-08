---
date: 2026-12-08
tags: [paper, revision, baselines, citations, r5]
status: complete
type: research
---

# 45 — CCIP·바람 보정 CCIP 문헌 근거와 PX4 bottle_drop 제거 (r5.3)

관련: [[research/paper_revision/00_process]] · [[research/paper_revision/44_baseline_cleanup]] · [[research/paper_revision/41_writing_principles_r5]]

## 확인한 문헌

| 문헌 | 확인 수준 | URL |
|---|---|---|
| mathisen2017approach (IFAC-PapersOnLine 50(1):3566-3573, 2017) | 서지: Crossref 확인. 초록: Semantic Scholar 요약(바람 속도에 따른 방출 상태를 동적으로 계산, 자주 다시 최적화, 시뮬레이션·야외 시험, 정적 계산과 비교). 본문 미확인 | https://doi.org/10.1016/j.ifacol.2017.08.624 |
| mathisen2020ballistic (Auton. Robots 44(5):859-875, 2020) | 서지: Crossref 확인. 초록: 영상으로 표적 찾기, 방출점까지 경로 계획, 표적 추정 평균 오차 3.4 m, 착지 평균 오차 5.5 m. 항력·바람 모형과 풍속 1-8 m/s는 이번에 본문을 못 읽어 재확인 못 함(Springer 접근 거부; 기존 bib 주석은 NTNU 출판본으로 확인했다고 적음) | https://doi.org/10.1007/s10514-020-09902-3 |
| liuswanto2021airdrop (IOP Conf. Ser. 1173:012064, 2021) | IOP 페이지에서 초록 확인. 본문 미확인 | https://iopscience.iop.org/article/10.1088/1757-899X/1173/1/012064 |
| sineglazov2024fpv (Electron. Control Syst. 3(81):54-58, 2024), 신규 | doi.org가 저널 페이지로 연결됨, 초록 확인. 본문 미확인 | https://doi.org/10.18372/1990-5548.81.18993 |

## 우리 구현과의 차이

- 2017: 고정익이 바람에 맞춰 방출 상태를 다시 계산. 바람 추정 입력(대기속도 센서 등)과 방출 자세 선택이 다르고, 본 구현은 쿼드로터가 추정 바람으로 예측 착지점을 옮김. 개념(추정 바람으로 방출점 재계산)은 같다.
- 2020: 고정익, 영상 표적 추정, 방출점 경로 계획. 본 구현은 낙하 적분만 옮김(부록 B가 이미 그렇게 적음).
- 2024: FPV 드론, 바람 세기·방향·드론 속도·화물 무게와 면적·공기 밀도로 방출 좌표 계산, 야외 시험. 쿼드로터 계열에서 가장 가까운 출처. 항력 모형 세부는 초록에 없음.
- 일반 CCIP(바람 무보정): 알맞은 학술 문헌을 찾지 못해 인용하지 않았다(미확인).

## 기존 인용 적합성 판정

- 2017: 적합(바람 보정 방출 계산). 단 고정익.
- 2020: 초록은 영상 기반 전달 체계이며 바람 보정 낙하 적분의 직접 근거는 초록만으로 확인 불가. 부록 B 문장은 본문 재확인 필요.
- liuswanto2021: 초록은 쿼드로터 Simulink 모형, 칼만 필터의 바람 추정, 자유낙하 화물, 웨이포인트 비행 후 방출, "고속에서 정밀도 양호"이다. 정지 비행(hover)은 초록에 없다. 관련 연구 문장은 초록이 뒷받침하는 내용으로 고쳤다. 정지 후 낙하의 정의 인용(05절, tab:methods)은 근거가 약하므로 사용자 판단이 필요하다.

## 원고 변경

- refs.bib: sineglazov2024fpv 추가.
- 02 관련 연구: 쿼드로터 문장을 sineglazov2024fpv와 liuswanto2021의 초록 내용으로 교체.
- 05 V-A·tab:methods: 바람 보정 CCIP 인용을 mathisen2017approach + sineglazov2024fpv로 교체. PX4 bottle_drop 단락·행 삭제, 본문 "각각 2.48, 2.44 s"를 2.48 s로 정리, 그림 4 캡션 "두 쌍"을 "한 쌍"으로, tab:rules 행 삭제.
- 10 부록 B: 공통 추정기를 공유하는 방법 수 3개를 2개로, bottle_drop 설명 문장 삭제, tab:altmatch 행과 캡션 구절 삭제.
- figures/make_figs_r1.py: SY_BDv1.0 점·지터·범례 삭제, r1_fig_time.png 재생성(호스트 python3).
- meier2015px4는 PX4 설명(03절, 부록 A)에만 남음. 초록은 미수정. 남은 수치는 그대로.
