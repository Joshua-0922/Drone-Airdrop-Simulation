---
date: 2026-12-18
tags: [paper, references, verification, r7]
status: done
type: research
---

# 62. 참고문헌 독립 검증 (원고 r7)

상위: [[research/paper_revision/61_annotation_response]]

## 0. 범위와 방법

- 대상: `paper/sections_r7/*.tex`, `paper/assets/tables/*.tex`에서 `\cite`로 인용한 **41편**. 키는 2026-12-18 08시대 원고에서 다시 뽑았고, 12-17 사본과 인용 키 집합이 같았다(표 안에는 인용이 없음). 검증에는 사본(`/tmp/claude-1000/s/754226988801/scratchpad/ref2/`)을 썼다.
- 12-18 원고에서 인용이 붙은 문장 가운데 바뀐 것은 IV-A의 모델 기반 방법 비교뿐이다. 인용이 붙은 문장(88–90행) 자체는 바뀌지 않았다.
- 서지: Crossref API(DOI 28건, 제목 검색), arXiv API, PMLR 페이지, PubMed, 출판사와 학회 공식 PDF로 필드별 대조.
- 내용: `paper/literature/txt_en`, `txt_kci`의 원문(첫 쪽 제목과 저자로 해당 논문인지 확인) + 직접 받은 공식 PDF(Antonić, Watkins, MIL-F-8785C, Davoudi, Dota 2, Ng 1999, Cho 2014). `analysis/`와 이전 노트의 요약은 근거로 쓰지 않았다.
- 판정: **확인됨 / 서지 수정 필요 / 내용 불일치 / 찾지 못함**.
- 접근하지 못한 것: Mathisen 2020 본문(Springer와 NTNU 저장소 모두 자동 접근 불가), Mathisen 2017 본문(초록만), AeroThrow RA-L 게재본(arXiv v1으로 확인).

## 1. 요약

| 판정 | 수 | 문헌 |
|---|---|---|
| 확인됨 | 34 | 아래 표 |
| 서지 수정 필요 | 2 | zhai2026throw, li2017dnn |
| 내용 불일치 | 4 | antonic2024drop, sineglazov2024fpv(서지도 경미), mittal2023orbit(경미), rudin2022rslrl(경미) |
| 찾지 못함 | 1 | mathisen2020ballistic의 "1–8 m/s" 수치(서지는 확인됨) |

지어낸 문헌은 없었다. 41편 모두 1차 출처에서 실재를 확인하였다.

## 2. 고칠 것 (심각한 순)

| # | 위치 | 문제 | 제안 |
|---|---|---|---|
| 1 | I장 13행 (CCIP 정의), III-C "이 예측기는 … CCIP와 같은 원리" | 인용한 Antonić et al.은 CCIP를 **Continuously Calculated Impact Point**로 푼다(본문 67쪽; 초록은 "continually calculated impact point prediction"). 이 문헌의 CCIP는 **반자동**이다. 현재 위치에서 놓았을 때의 착지점을 계산해 지상국 화면에 보여 줄 뿐이고, "it is the users responsibility to manually control the release"라고 적혀 있다. 자동으로 낙하하는 것은 CCRP(Continuously Calculated Release Point)이다. 또한 이 문헌의 CCIP 계산에는 풍속과 풍향이 이미 들어 있다. | 서론: "대표적인 방법은 CCIP(continuously calculated impact point)로, 현재 위치에서 페이로드를 놓았을 때의 착지점을 비행 중에 계속 계산하여 운용자에게 보여 주고, 운용자는 이 점이 목표 지점에 겹칠 때 페이로드를 낙하한다\cite{antonic2024drop}. 목표 좌표가 주어지면 낙하 위치를 계산하여 기체를 자동으로 유도하고 낙하하는 방법(CCRP)도 사용되었다\cite{antonic2024drop}." / III-C: "다만 CCIP에서는 운용자나 미리 정한 경로점이 접근 경로를 정하는 반면, …" / IV-A의 CCIP 비교군은 "자동으로 낙하하도록 구현한 CCIP"라고 적으면 원 정의와 충돌하지 않는다. 원고 머리 주석의 용어 목록도 함께 고쳐야 한다. |
| 2 | IV-A 88행 "바람 보정 CCIP\cite{mathisen2017approach,sineglazov2024fpv}는 … 기체의 속도와 자세로부터 추정한 바람을 반영" | Sineglazov et al.은 바람을 **차압식 대기속도 센서로 측정**한다("Airspeed Sensor: A small differential sensor is used to measure wind speed during flight", 56–57쪽). Mathisen 2017은 초록 기준으로 "wind velocity"를 반영한다고만 적었다. 두 문헌 모두 속도와 자세로 바람을 추정하지 않는다. 속도와 자세에서 추정하는 것은 본 논문의 구현이다. | "바람 보정 CCIP는 비행 중 얻은 바람을 착지점 계산에 반영하는 방법\cite{mathisen2017approach,sineglazov2024fpv}을 따르되, 풍속 센서 대신 기체의 속도와 자세로부터 추정한 바람을 사용한다." / 서론 14행 "비행 중에 추정한 바람" → "비행 중에 추정하거나 측정한 바람" |
| 3 | refs.bib `zhai2026throw` | **게재가 완료되었다.** Crossref: IEEE Robot. Autom. Lett., vol. 12, no. 1, pp. 1201–1208, Jan. 2027, DOI 10.1109/LRA.2026.3761185. 저자 7명은 bib과 같다. "accepted for publication"은 사실이었으나(arXiv v2 첫 쪽 "Accepted November, 2026", arXiv journal_ref "IEEE RA-L, 2026") 이제는 오래된 표기이다. | `@article`로 바꾼다: journal = IEEE Robot. Autom. Lett., volume = 12, number = 1, pages = 1201--1208, year = 2027, month = jan, doi = 10.1109/LRA.2026.3761185. note와 howpublished는 지운다. 제목은 "Cable-Suspended"로 쓴다(Crossref 제목의 "Cable- Suspended"는 입력 오류). |
| 4 | III-C 보상 "착지 오차에 따른 지수 형태의 보상과 시간 비용은 드론 던지기 연구\cite{zhai2026throw}에서도 사용" | 대체로 맞지만, Zhai의 지수 항은 실제 착지 오차가 아니라 **낙하 순간 닫힌 식으로 예측한 착지점의 오차**에 주는 보상이다($r^{land}=k_\ell e^{-\lambda\lVert\hat x_{imp}-x_g\rVert}$, III-C b). 시간 비용은 페이로드를 매달고 있는 동안 매 스텝 주는 비용($r^{time}$)이다. | (선택) "낙하 순간의 예측 착지점 오차에 대한 지수 형태의 보상과 매 스텝의 시간 비용은 드론 던지기 연구\cite{zhai2026throw}에서도 사용되었다." |
| 5 | refs.bib `li2017dnn` | 쪽 번호와 DOI가 없다. | pages = 5183--5189, doi = 10.1109/ICRA.2017.7989607 (Crossref) |
| 6 | III-B "학습과 평가는 Isaac Lab\cite{mittal2023orbit}에서" | 인용한 논문은 Isaac Lab의 전신인 Orbit이다. Isaac Lab 공식 README는 기술 보고서 Mittal et al., "Isaac Lab: A GPU-Accelerated Simulation Framework for Multi-Modal Robot Learning", arXiv:2511.04831, 2025를 인용하라고 적고 있다(arXiv에서 실재 확인). | Isaac Lab 보고서를 추가하거나 바꾼다. Orbit을 유지하려면 "Orbit\cite{mittal2023orbit}을 이은 Isaac Lab"처럼 적는다. |
| 7 | III-C "rsl\_rl\cite{rudin2022rslrl}" | Rudin et al. 2022 본문에는 "rsl_rl"이라는 이름이 없다("custom implementation of the PPO algorithm"). rsl_rl 공식 README는 Schwarke et al., "RSL-RL: A Learning Library for Robotics Research", arXiv:2509.10771, 2025를 인용하라고 적고 있다(arXiv에서 실재 확인). | Schwarke 2025로 바꾸거나 함께 인용한다. |
| 8 | II-A "1--8\,m/s의 바람에서 비행 시험으로 평가되었다\cite{mathisen2020ballistic}" | **찾지 못함.** 본문(Springer OA, CC BY)에 자동으로 접근하지 못하였다. 초록에는 현장 실험(평균 오차 5.5 m)만 있고 풍속 범위는 없다. | 제출 전에 사람이 Springer PDF의 실험 절에서 "1–8 m/s"를 직접 확인한다. 확인하지 못하면 "비행 시험으로 평가되었다"까지만 쓴다. |
| 9 | I장 16행 "이러한 방법은 … 접근 경로와 속도를 사람이 미리 정해야 한다" (인용 없음) | 일반화가 지나칠 수 있다. Mathisen 2017(초록)은 낙하 위치, 속도, 자세를 비행 중에 다시 최적화한다. Mathisen 2020(초록)은 낙하 지점까지의 경로를 자동으로 계획한다. Antonić의 CCRP도 기체를 자동으로 유도한다. | "이러한 방법은 계산이 간단하고 동작을 이해하기 쉽지만, 접근 방식과 비행 속도를 설계자가 정한 규칙에 따라 정해야 한다." |
| 10 | refs.bib `sineglazov2024fpv` | 학술지 표기는 "2024. N 3(81): 54-58"이다. 권이 따로 없고 3호(통권 81호)이다. Crossref는 vol 3, issue 81로 등록하였다. | number = {3(81)}로 쓰고 volume은 지운다(경미). |
| 11 | II-A "낙하산을 이용하는 무인기에서는 신경망으로 착지 위치를 예측하여 낙하산을 펼칠 지점을 정하는 방법" | 맞다. 다만 Kim et al.은 페이로드 투하가 아니라 **무인기 자체를 낙하산으로 착륙**시키는 연구이다(초록). | (선택) "무인기를 낙하산으로 착륙시키는 연구에서는 …" |

참고(고칠 필요는 없음):
- `ng1999shaping`: 원고의 $r^{aim}$은 $m_t$를 차분 전체에 곱하고 할인율 $\gamma$가 없으므로 엄밀한 퍼텐셜 기반 성형($F=\gamma\Phi(s')-\Phi(s)$)은 아니다. "형태를 따라"라는 표현이면 무리가 없다. 정책 불변성을 주장하지 않도록만 유의한다.
- `milspec8785c`: refs.bib 주석의 "미확인: 저고도 Dryden 모델이 이 문서에 실려 있는지"는 이제 확인되었다(아래 표). Dryden 모델에서 공간 주파수를 시간으로 바꿀 때는 원래 **기체의 대기속도**로 나눈다. 원고처럼 평균풍 속력으로 나누는 것은 저자의 선택이다. 원고 문장도 "정하였으며"로 적었으므로 문제는 없다.
- `nisingizwe2022drone`: 79분은 응급 주문(5517건)에서 RCBT의 추정 운전 시간과 비교한 값이다. Google Maps 추정과 비교하면 98분이다. "응급 배송에서"를 넣으면 더 정확하다(선택).

## 3. 문헌별 표 (41편)

| 키 | 서지 대조 (1차 출처) | 판정 | 비고 |
|---|---|---|---|
| nisingizwe2022drone | Crossref 10.1016/S2214-109X(22)00048-1: Lancet Glob Health 10(4) e564–e569, 2022, 저자 10명 일치 | 확인됨 | PubMed 35303465 초록 |
| antonic2024drop | Crossref 10.5937/OTEH2402065A: Sci. Tech. Rev. 74(2) 65–70, 2024, 저자 4명 일치 | **내용 불일치** | §2 #1. 원문 PDF는 scindeks-clanci.ceon.rs(학술지 공식 저장소) |
| mathisen2017approach | Crossref 10.1016/j.ifacol.2017.08.624: IFAC-PapersOnLine 50(1) 3566–3573, 2017, 저자 3명 일치 | 확인됨(초록) | 본문 미열람. 비행 중 바람으로 낙하 상태를 다시 계산함(초록) |
| mathisen2020ballistic | Crossref 10.1007/s10514-020-09902-3: Auton. Robots 44(5) 859–875, 2020, 저자 5명 일치 | **찾지 못함**(수치) | §2 #8 |
| sineglazov2024fpv | Crossref 10.18372/1990-5548.81.18993, 저자와 제목 일치. 54–58쪽 | **내용 불일치**(+서지 경미) | §2 #2, #10. 로컬 G09는 학술지 PDF(DOI 표기 일치) |
| zhai2026throw | arXiv 2606.27603v2(저자 7명 일치) → 게재본 Crossref 10.1109/LRA.2026.3761185 | **서지 수정 필요** | §2 #3, #4 |
| foehn2017fast | Crossref 10.15607/RSS.2017.XIII.030, RSS XIII, 저자 5명 일치 | 확인됨 | 로컬 E05: 페이로드 던지기 궤적(III-E, IV-C) |
| li2026aerothrow | Crossref 10.1109/LRA.2026.3653279: RA-L 11(3) 2794–2801, 2026, 저자 6명 일치 | 확인됨 | 내용은 arXiv 2507.13903v1(저자 5명)로 확인: NMPC, NDOB 외란 보상, 낙하 시점 재평가. 바람 실험 없음. 게재본 미열람 |
| kim2013parachute | Crossref 10.5139/JKSAS.2013.41.6.465: 41(6) 465–472, 저자 4명 일치 | 확인됨 | 로컬 K39 초록. §2 #11(선택) |
| liuswanto2021airdrop | Crossref 10.1088/1757-899X/1173/1/012064, 저자 2명 일치 | 확인됨 | 로컬 F10 §4: "Hover for a few second to estimate wind speed at target" → "Correction" → Drop. MATLAB 시뮬레이션 |
| meier2022wind | Crossref 10.3390/atmos13040551: Atmosphere 13(4) 551, 저자 4명 일치 | 확인됨 | 로컬 F08 §2.2 tilt method, 추력과 항력 모델 |
| yu2024dobwind | Crossref 10.1109/IROS58592.2024.10801906, pp. 8126–8133, 저자 일치 | 확인됨 | 로컬 F03: DOB 기반 |
| allison2020wind | Crossref 10.1016/j.ast.2020.105699: AST 98 105699, 저자 일치 | 확인됨 | 로컬 F11: 자세와 위치로 LSTM 학습. Dryden 돌풍을 평균풍 $u_0$에 더함(식 31–32) |
| zeng2020tossingbot | Crossref 10.1109/TRO.2020.2988642: T-RO 36(4) 1307–1319, 저자 일치 | 확인됨 | 로컬 E04: 탄도식이 낸 투척 속도에 잔차 $\delta$를 더하고, 실제 착지점에서 정답을 얻음. 바람 언급 없음 |
| ma2025throwing | Crossref 10.1109/IROS60139.2025.11246279, pp. 1771–1778, 저자 일치 | 확인됨 | 로컬 F09: 잔차 정책 학습. 바람 실험 없음 |
| turcato2025mcpilot | arXiv 2502.05595v1, 저자 6명 일치. 게재본은 Crossref에 없음 | 확인됨 | 로컬 F05: 모델 기반 RL 던지기. 바람 언급 없음 |
| molchanov2019sim2multi | Crossref 10.1109/IROS40897.2019.8967695, pp. 59–66, 저자 6명 일치 | 확인됨 | 로컬 E02: 도메인 랜덤화, 여러 기체에 전이. 비용에 자세 회전각 항 $\alpha_R\cos^{-1}((\mathrm{Tr}R-1)/2)$ 포함(요 포함, "큰 기울기"는 대략적 표현) |
| oconnell2022neuralfly | Crossref 10.1126/scirobotics.abm6597: Sci. Robot. 7(66), 저자 7명 일치 | 확인됨 | 로컬 E14: 바람 속 궤적 추종, 온라인 적응 |
| huang2023datt | PMLR v229 pp. 326–340, 저자 5명 일치 | 확인됨 | 로컬 F13: L1 적응 외란 추정, 궤적 추종 |
| shi2019neurallander | Crossref 10.1109/ICRA.2019.8794351, pp. 9784–9790, 저자 8명 일치 | 확인됨 | 지면 근처 공기력(지면 효과)을 DNN으로 학습 |
| torrente2021datadriven | Crossref 10.1109/LRA.2021.3061307: RA-L 6(2) 3769–3776, 저자 일치 | 확인됨 | GP로 공기력 학습 |
| johannink2019residual | Crossref 10.1109/ICRA.2019.8794127, pp. 6023–6029, 저자 9명 일치 | 확인됨 | 기존 제어 신호에 RL 잔차를 더함 |
| silver2018residual | arXiv 1812.06298v2, 저자 4명 일치 | 확인됨 | 기존 제어기 위에 잔차를 학습 |
| li2017dnn | Crossref 10.1109/ICRA.2017.7989607, 저자 6명 일치 | **서지 수정 필요** | §2 #5. 로컬 G06: 제어기 기준 입력을 DNN으로 수정 |
| meier2015px4 | Crossref 10.1109/ICRA.2015.7140074, pp. 6235–6240, 저자 일치 | 확인됨 | 도구 인용 |
| mittal2023orbit | Crossref 10.1109/LRA.2023.3270034: RA-L 8(6) 3740–3747, 저자 15명 일치 | **내용 불일치**(경미) | §2 #6 |
| milspec8785c | MIL-F-8785C, 1980-11-05, "Flying Qualities of Piloted Airplanes" (everyspec.com 사본, 표지 확인) | 확인됨 | §3.7.1.2 Dryden 스펙트럼 $\Phi_u=\sigma_u^2\frac{2L_u}{\pi}\frac{1}{1+(L_u\Omega)^2}$(1차), §3.7.3.4 저고도 난류, 그림 10 $L_u=L_v=h/(0.177+0.000823h)^{1.2}$ (10<h<1000 ft), $\sigma_w=0.1u_{20}$. $h\approx26$ ft이면 $L_u\approx56$ m이고 6 m/s에서 9.3 s와 맞음 |
| davoudi2020quadrotor | Crossref 10.2514/1.J058327: AIAA J. 58(5) 1992–2004, 저자 5명 일치 | 확인됨 | arXiv 1902.01465 §III-B: Dryden 변동을 평균풍에 더함(비교 기준으로 사용) |
| watkins2012turbulence | TU Braunschweig 심포지엄 공식 PDF: Third Symp. "Simulation of Wing and Nacelle Stall", 21–22 June 2012 | 확인됨 | $z_0=0.1$ m, 5 m 높이에서 $I_u\approx0.24$. 매끈한 지형은 10% 미만, 도심은 50% 이상. 10–25%는 근거 범위 안 |
| song2021racing | Crossref 10.1109/IROS51168.2021.9636053, pp. 1205–1212, 저자 일치 | 확인됨 | 로컬 E03: 경로 진행 보상(투영 거리의 증가) |
| kaufmann2023swift | Crossref 10.1038/s41586-023-06419-4: Nature 620(7976) 982–987, 저자 6명 일치 | 확인됨 | 로컬 E16 Methods: $r^{prog}=\lambda_1[d_{t-1}-d_t]$, $r^{cmd}=\lambda_4 a^\omega+\lambda_5\lVert a_t-a_{t-1}\rVert^2$ |
| ng1999shaping | ICML 1999 pp. 278–287(mlanthology). 저자 공식 PDF(Berkeley) 제목과 저자 일치 | 확인됨 | $F=\gamma\Phi(s')-\Phi(s)$. §2 참고 |
| chen2025simpleflight | Crossref 10.1109/LRA.2025.3575011: RA-L 10(7) 7134–7141, 저자 12명 일치 | 확인됨 | 로컬 G01 §III-C: $\lVert u_t-u_{t-1}\rVert^2$ 평활 보상 |
| schulman2017ppo | arXiv 1707.06347v2, 저자 5명 일치 | 확인됨 | |
| rudin2022rslrl | PMLR v164 pp. 91–100, 저자 4명 일치 | **내용 불일치**(경미) | §2 #7 |
| efron1993bootstrap | Crossref 10.1007/978-1-4899-4541-9 (Chapman & Hall/Springer US, 1993) | 확인됨 | |
| julian2021finetuning | PMLR v155 pp. 2120–2136, "Proceedings of the 2020 Conference on Robot Learning"(2021년 발행), 저자 6명 일치 | 확인됨 | 사전학습한 RL 정책의 미세조정(오프폴리시). 용어 인용으로 적절 |
| berner2019dota | arXiv 1912.06680(첫 저자 표기 "OpenAI", 다음이 Christopher Berner) | 확인됨 | 부록 B 식 (9): 새 관측의 가중치를 0으로 초기화하여 출력이 바뀌지 않게 함 |
| zhang2025proxfly | Crossref 10.1109/ICRA55743.2025.11127714, pp. 13683–13689, 저자 3명 일치 | 확인됨 | 로컬 G02: 캐스케이드 제어기 위의 잔차 RL |
| cho2014gru | Crossref 10.3115/v1/D14-1179: EMNLP 2014 pp. 1724–1734, 저자 7명 일치 | 확인됨 | arXiv 1406.1078v3 §2.3: reset 게이트와 update 게이트 유닛("GRU"라는 이름은 이후에 붙음, 관례상 문제없음) |
| koenig2004gazebo | Crossref 10.1109/IROS.2004.1389727: IROS 2004 vol. 3 pp. 2149–2154 | 확인됨 | |

## 4. 문장별 표

| 위치 | 문장(요지) | 문헌 | 판정 | 근거 |
|---|---|---|---|---|
| I 7행 | 르완다 혈액 배송, 추정 도로 운송보다 평균 79분 빠름 | nisingizwe | 확인됨 | 초록 "79 min faster than existing road delivery methods based on estimated driving times" |
| I 13행 | CCIP(continuously computed impact point) 정의, 일치할 때 낙하 | antonic | **내용 불일치** | §2 #1 |
| I 14행 | 비행 중 추정한 바람을 착지점 계산에 반영 | mathisen17, mathisen20, sineglazov | 확인됨(표현 보완) | Mathisen 2017 초록, Mathisen 2020 초록("autopilot … wind estimates"는 검색 요약만 있음), Sineglazov는 측정. "추정하거나 측정한"으로 고칠 것 |
| I 16행 | 접근 경로와 속도를 사람이 미리 정해야 함 | (없음) | 과장 가능 | §2 #9 |
| I 21행 | 줄에 매단 페이로드를 던지는 정책을 실제 드론에서 구현 | zhai | 확인됨 | 로컬 F01 초록 "Deployed zero-shot on hardware" |
| I 22행 | 던지기 연구는 바람 조건을 다루지 않음 | foehn, zhai, li2026 | 확인됨 | F01, E05 원문 전체에 "wind" 0회. F02(arXiv v1)는 참고문헌 제목 1회뿐이고, NDOB는 미지의 페이로드 질량 때문에 씀 |
| II-A | 고정익, 비행 중 추정한 바람으로 낙하 위치를 반복 계산 | mathisen17 | 확인됨(초록) | "dynamic calculation of the release state with respect to the wind velocity … re-optimization frequency" |
| II-A | 1–8 m/s 바람에서 비행 시험 | mathisen20 | **찾지 못함** | §2 #8 |
| II-A | 낙하산 무인기, 신경망으로 착지 위치를 예측해 전개 지점 결정 | kim2013 | 확인됨 | K39 초록(입력: 위치, 속도, 바람) |
| II-A | 목표 위 정지 후 바람 추정 / 풍속과 풍향으로 보정 | liuswanto / sineglazov | 확인됨 | F10 §4, G09 §IV |
| II-A | 기울기와 항력 모델 / 외란 관측기 / 신경망 | meier22 / yu24 / allison | 확인됨 | F08 §2.2, F03 제목과 초록, F11 초록 |
| II-B | 줄에 매단 페이로드 던지기 궤적 | foehn | 확인됨 | E05 §III-E |
| II-B | AeroThrow: NMPC + 외란 보상, 낙하 시점 재계산 | li2026 | 확인됨(arXiv v1) | F02 §III "Hierarchical Disturbance Compensation", release time reassessment |
| II-B | 비행 명령과 낙하를 함께 출력하는 RL 정책, 실제 드론 | zhai | 확인됨 | F01 §III "outputs a release scalar at each control step", CTBR |
| II-B | 매니퓰레이터 던지기 학습 / 바람 조건 없음 | zeng, ma, turcato | 확인됨 | 원문 검색: wind 0회(ma는 참고문헌 제목 1회) |
| II-C | 랜덤화 시뮬레이션 학습 후 여러 실제 기체 | molchanov | 확인됨 | E02 초록 |
| II-C | 외란 추정이나 모델 갱신, 경로 추종 목표 | oconnell, huang | 확인됨 | E14, F13 초록 |
| II-C | 지면 효과, 공기 저항 같은 힘을 학습 | shi, torrente | 확인됨 | E06, E23 초록 |
| II-C | 기존 제어기 명령에 더할 보정량을 RL로 | johannink, silver | 확인됨 | E07, E10 초록 |
| II-C | 기준 궤적을 신경망으로 보정 | li2017 | 확인됨 | G06 초록 "tailored reference input" |
| II-C | TossingBot: 물리 모델 속도 + 잔차, 실제 착지 결과로 학습 | zeng | 확인됨 | E04 §IV "Training via self-supervision" |
| III-A | PX4 | meier2015 | 확인됨 | 도구 |
| III-B | Isaac Lab | mittal2023orbit | **내용 불일치**(경미) | §2 #6 |
| III-B | Dryden 모델을 단순화 | milspec | 확인됨 | §3.7.1.2 |
| III-B | 평균풍 + 난류 돌풍 방식은 쿼드로터 시뮬레이션에서 사용 | allison, davoudi | 확인됨 | F11 식 (31), Davoudi §III-B |
| III-B | 바람 방향 성분은 1차 필터, 저고도 길이 척도 | milspec | 확인됨 | §3.7.1.2, §3.7.3.4, 그림 10 |
| III-B | 저고도 난류 강도를 참고하여 평균풍의 10–25% | watkins | 확인됨 | 7쪽 |
| III-C | CCIP와 같은 원리 / CCIP는 정해진 경로로 접근 | antonic | **내용 불일치** | 앞부분은 맞음. 뒷부분은 원문과 다름(운용자나 경로점이 정함). §2 #1 |
| III-C | 접근 보상은 드론 레이싱처럼 거리 감소에 보상 | song, kaufmann | 확인됨 | E16 $r^{prog}$, E03 진행 보상 |
| III-C | 퍼텐셜 기반 보상 성형의 형태 | ng | 확인됨 | §2 참고 |
| III-C | 지수 형태의 착지 보상과 시간 비용 | zhai | 확인됨(표현 보완) | §2 #4 |
| III-C | 명령의 급격한 변화 비용 / 큰 기울기 비용 | kaufmann, chen / molchanov | 확인됨 | E16 $r^{cmd}$, G01 $r_{smooth}$, E02 식 (14) |
| III-C | PPO / rsl_rl | schulman / rudin | 확인됨 / **내용 불일치**(경미) | §2 #7 |
| III-D | 자세로부터 바람 추정 가능 | meier22 | 확인됨 | F08 §2.2 |
| IV | 부트스트랩 95% 구간 | efron | 확인됨 | |
| IV-A | 미세조정 | julian | 확인됨 | PMLR 초록 |
| IV-A | 추가 입력 가중치 0 초기화 | berner | 확인됨 | 부록 B 식 (9) |
| IV-A | 잔차 강화학습 | johannink, silver, zhang | 확인됨 | 잔차를 예측 착지점에 더하는 것은 본 논문의 변형이며, 문장도 그렇게 적혀 있음 |
| IV-A | 바람 보정 CCIP: 속도와 자세로 추정한 바람 | mathisen17, sineglazov | **내용 불일치** | §2 #2 |
| IV-A | 정지 후 낙하 | liuswanto | 확인됨 | F10 §4 |
| IV-A | NMPC: AeroThrow의 외란 관측기, NMPC, 낙하 시점 재평가 | li2026 | 확인됨(arXiv v1) | F02 §III |
| IV-C | GRU | cho | 확인됨 | |
| IV-D | Gazebo | koenig | 확인됨 | |

## 5. 인용이 없는 사실 주장

- I장 16행 "접근 경로와 속도를 사람이 미리 정해야 한다": §2 #9.
- I장 17행 "빠르게 비행할수록 낙하 시점의 오차가 큰 거리로 나타나므로 …": 물리적으로 자명하고 다음 문장에서 본 논문의 결과로 뒷받침하므로 인용은 필요 없다. 원한다면 Antonić 표 1(대기속도 민감도)을 인용할 수 있다.
- 그 밖에 다른 연구에 대한 서술 가운데 인용이 빠진 곳은 찾지 못하였다.

## 6. refs.bib에 있으나 인용되지 않은 항목

peng2018dynrand, kumar2021rma, tal2021indi, schoellig2012ilc, bristow2006ilc, lambert2020objective, xiao2023gap. 출력 목록에 나오지 않으므로 검증하지 않았다.
