---
date: 2026-12-10
tags: [literature, related-work, ilc, objective-mismatch, reference-correction, paper-revision]
status: draft
type: research
---

[[research/paper_revision/00_process]]

# 53. 관련 연구 절 보강용 문헌 확인 (반복학습제어 / 목적 불일치 / 기준·목표 보정)

심사자가 요청한 세 갈래와의 관계를 밝히기 위한 서지 확인 노트이다. 앞선 조사 `47_residual_learning_literature.md`와 겹치는 항목(TossingBot, RMA, DSRL, ProxFly, silver2018, johannink2019 등)은 다시 찾지 않았다. 47에서 "전문 확인 필요"로 남긴 후보 중 이 세 갈래에 해당하는 schoellig2012ilc와 Ayubirad-Ossareh만 다시 확인했다.

확인 방법: 웹 검색과 페이지 조회(PMLR, arXiv, Crossref, 출판사 페이지). 전문(PDF 본문)을 읽은 논문은 없다. 확인 수준은 "초록만" 또는 "서지만"이다. 직접 확인하지 못한 필드는 `% 미확인`으로 표시하고 비워 두었다.

## 1. 확인한 논문

### 1.1 반복학습제어 개관: bristow2006ilc

- 확인 URL: https://scholarsmine.mst.edu/mec_aereng_facwork/1328 (초록 요약), https://api.crossref.org/works/10.1109/MCS.2006.1636313 (권·호·쪽)
- 확인 수준: 초록만(서지는 Crossref와 일치)
- 요지: 약 20년간의 ILC 연구(안정성, 성능, 학습 중 거동, 강건성)를 개관하고 널리 쓰이는 설계 방법 네 가지를 설명한다.
- 주의: 출판사 페이지(scholarsmine)에는 권·호·쪽이 없고, Crossref에서 권 26, 호 3, 쪽 96-114, 2006년 6월을 확인했다. 부제는 출처에 따라 있거나 없다(부제 있는 쪽이 전체 제목).

```bibtex
@article{bristow2006ilc,
  author  = {Bristow, Douglas A. and Tharayil, Marina and Alleyne, Andrew G.},
  title   = {A survey of iterative learning control},
  journal = {IEEE Control Systems Magazine},
  volume  = {26},
  number  = {3},
  pages   = {96--114},
  year    = {2006},
  doi     = {10.1109/MCS.2006.1636313}
}
```

(부제를 쓰려면 title을 "A survey of iterative learning control: A learning-based method for high-performance tracking control"로 한다.)

- 같은 점: 이전 시행의 측정 오차로 다음 시행의 입력(보정 신호)을 고친다. 정답이 모형 예측 오차가 아니라 실제 결과 오차이다.
- 다른 점: ILC는 같은 과제를 반복하며 한 기준 궤적을 시행마다 고친다. 이 논문은 관측으로부터 보정을 예측하는 모형을 한 번 적합하고, 낙하 지점이 시행마다 달라도 쓴다.

### 1.2 쿼드로터 ILC: schoellig2012ilc (기존 bib 항목 검증)

- 확인 URL: https://api.crossref.org/works/10.1007/s10514-012-9283-2 (Springer 페이지는 리디렉션되어 열리지 않았다)
- 확인 수준: 서지만(Crossref). 초록은 확인하지 못했다.
- 검증 결과: 기존 bib 항목(저자 Schoellig, Mueller, D'Andrea; 제목; Auton. Robots 33(1-2); 103-127; 2012; DOI)과 Crossref가 일치한다. 수정할 곳 없음. 온라인 2012-04-21, 인쇄 2012-08.
- 요지(제목에 근거, 초록 미확인): 쿼드로터의 궤적 추종을 최적화 기반 반복학습으로 개선한다.
- 같은 점: 되먹임 제어기가 있는 쿼드로터에서 측정 추종 오차로 입력을 고친다.
- 다른 점: 한 궤적의 반복이 전제이다. 새 목표에는 새로 학습해야 한다.

### 1.3 목적 불일치: lambert2020objective

- 확인 URL: https://proceedings.mlr.press/v120/lambert20a.html
- 확인 수준: 초록만(PMLR 페이지)
- 서지: Proceedings of the 2nd Conference on Learning for Dynamics and Control, PMLR 120, 761-770, 2020.
- 초록 핵심 한 문장(의역): 모형 기반 강화학습은 동역학 모형을 한 스텝 앞 예측의 우도로 학습하지만, 이 우도는 제어 성능과 항상 상관되지는 않는다. (원문 인용은 "the likelihood of one-step ahead predictions is not always correlated with control performance" 취지이며 따옴표 인용 전 원문 대조 필요.)
- 같은 점: 예측 모형 오차를 줄이는 학습 목표가 최종 제어 성능과 어긋난다는 문제의식이다.
- 다른 점: 그 논문은 동역학 모형의 학습 손실을 재가중하는 쪽으로 해결한다. 이 논문은 예측 모형을 바꾸지 않고, 정책이 실제 남긴 착지 오차를 정답으로 하는 보정 모형을 따로 둔다.

```bibtex
@inproceedings{lambert2020objective,
  author    = {Lambert, Nathan and Amos, Brandon and Yadan, Omry and Calandra, Roberto},
  title     = {Objective Mismatch in Model-based Reinforcement Learning},
  booktitle = {Proceedings of the 2nd Conference on Learning for Dynamics and Control},
  series    = {Proceedings of Machine Learning Research},
  volume    = {120},
  pages     = {761--770},
  year      = {2020},
  publisher = {PMLR}
}
```

### 1.4 가치 인지 모형 학습: farahmand2017vaml

- 확인 URL: https://proceedings.mlr.press/v54/farahmand17a.html
- 확인 수준: 초록만
- 서지: AISTATS 2017, PMLR 54, 1486-1494.
- 요지(의역): 확률적 손실(로그 손실 등)로 전이 모형을 추정하는 것은 과하며, 가치 함수의 구조를 반영한 손실이 필요하다고 주장하고, 유한 표본 상계를 보인다.
- 같은 점: 모형 정확도가 아니라 쓰임새(의사결정)에 맞는 목표로 학습해야 한다는 입장.
- 다른 점: 전이 모형의 손실 함수를 바꾼다. 이 논문은 손실이 아니라 회귀 정답을 정책의 실제 착지 오차로 바꾼다.

```bibtex
@inproceedings{farahmand2017vaml,
  author    = {Farahmand, Amir-massoud and Barreto, Andre and Nikovski, Daniel},
  title     = {Value-Aware Loss Function for Model-based Reinforcement Learning},
  booktitle = {Proceedings of the 20th International Conference on Artificial Intelligence and Statistics},
  series    = {Proceedings of Machine Learning Research},
  volume    = {54},
  pages     = {1486--1494},
  year      = {2017},
  publisher = {PMLR}
}
```

(저자 이름 표기 "Amir-massoud"의 대소문자는 PMLR 페이지에서 "Amir-Massoud"로 보였다. 어느 쪽이 원 표기인지 미확인.)

### 1.5 제어기 앞에 붙는 학습 기준 수정: li2017dnn

- 확인 URL: https://arxiv.org/abs/1610.06283
- 확인 수준: 초록만
- 서지: Q. Li, J. Qian, Z. Zhu, X. Bao, M. K. Helwa, A. P. Schoellig, ICRA 2017 (arXiv 페이지의 "to appear in proceedings of the 2017 IEEE ICRA"). 쪽·DOI 미확인.
- 요지: 기존 되먹임 제어기(예: PID) 위에 신경망 모듈을 얹어, 원하는 경로에 대해 조정된 기준 입력을 만들어 추종 오차를 약 40-50% 줄인다. 주기 궤적으로 학습하고 새 궤적에도 일반화된다고 보고한다.
- 같은 점: 고정된 제어기를 두고, 학습된 모듈이 그 제어기가 받는 기준 입력을 고친다. 쿼드로터이다.
- 다른 점: 대상 제어기가 PID 같은 고전 제어기이고 목적이 궤적 추종이다. 학습 정답은 초록에서 확인하지 못했다(추종 오차 기반으로 보이나 미확인). 이 논문은 동결된 RL 정책이 보는 예측 착지점을 고친다.

```bibtex
@inproceedings{li2017dnn,
  author    = {Li, Qiyang and Qian, Jingxing and Zhu, Zining and Bao, Xuchan and Helwa, Mohamed K. and Schoellig, Angela P.},
  title     = {Deep Neural Networks for Improved, Impromptu Trajectory Tracking of Quadrotors},
  booktitle = {IEEE International Conference on Robotics and Automation (ICRA)},
  year      = {2017},
  pages     = {},   % 미확인
  doi       = {}    % 미확인
}
```

### 1.6 학습 기준 통제기: ayubirad2025mlrg

- 확인 URL: https://arxiv.org/abs/2410.03894
- 확인 수준: 초록만
- 서지: M. Ayubirad, H. R. Ossareh, IEEE Trans. Control Systems Technology, Early Access, 2025, DOI 10.1109/TCST.2025.3579514 (arXiv 2410.03894 페이지의 표기). 권·호·쪽 미확인.
- 요지: 제약 만족을 위해 기준 신호를 고치는 예측 기반 기준 통제기(PRG)의 입출력 사상을 회귀 신경망으로 근사하고, 제약 위반 시 민감도 기반으로 최소 수정한다.
- 같은 점: 안정화된 폐루프의 기준 입력을 학습된 모듈이 바꾼다. 지도학습이다.
- 다른 점: 목적이 제약 만족이고 정답이 PRG의 출력이다. 실제 결과 오차가 정답이 아니다.

```bibtex
@article{ayubirad2025mlrg,
  author  = {Ayubirad, Mostafaali and Ossareh, Hamid R.},
  title   = {A Machine Learning-Based Reference Governor for Nonlinear Systems With Application to Automotive Fuel Cells},
  journal = {IEEE Transactions on Control Systems Technology},
  year    = {2025},
  volume  = {},   % 미확인
  pages   = {},   % 미확인
  doi     = {10.1109/TCST.2025.3579514}
}
```

## 2. 세 번째 갈래(관측·목표·기준에 학습한 보정)에 대한 결론

- 가장 가까운 것은 li2017dnn(학습 모듈이 고정 제어기의 기준 입력을 고침)과 ayubirad2025mlrg(학습 기준 통제기)이다. 두 편 모두 동결된 신경망 RL 정책의 관측 채널을 고치는 것이 아니고, 정답을 "그 정책이 실제로 남긴 과제 결과 오차"로 두는지도 초록으로는 확인되지 않았다.
- 47의 TossingBot(zeng2020tossingbot)은 이미 bib에 있으며 결과 오차로 잔차를 학습한다는 점에서 가장 가까운 선행 연구로 그대로 대조하면 된다.
- 위 두 편 외에 "동결·사전학습 정책의 목표값·관측에 학습 보정을 더하고 그 정답을 정책의 실제 결과 오차로 한다"는 구성의 논문은 이번 검색에서 찾지 못했다. 찾지 못했다는 것이지 없다는 증명은 아니다. 사용한 검색어(영문):
  - learned correction added to target or reference input of pre-trained fixed policy supervised residual on goal observation reinforcement learning controller
  - learning reference governor neural network learned set-point correction closed-loop tracking error supervised learning
  - learning to correct the reference trajectory of a quadrotor with a learned model, reference modification neural network flight controller fixed
  - learned observation correction frozen reinforcement learning policy sim-to-real, corrected state estimate fed to pretrained policy
  - 결과는 대부분 행동 공간 잔차 RL이었다.
- 미검색 검색어 후보: "learned goal offset", "target offset learning pretrained policy", "sensor-space residual", "hindsight correction of set-point".

## 3. 인용하면 안 되는 후보 (확인 실패 또는 불충분)

| 후보 | 이유 |
|---|---|
| Zhou, Schoellig, "Deep neural networks as add-on modules for enhancing robot performance in impromptu trajectory tracking", IJRR 39(12?), 2020 | 검색 스니펫과 Crossref 요약에서 제목·저자·연도·권 39만 보았다. 호·쪽·DOI(10.1177/0278364920953902로 보이는 URL)는 열어서 확인하지 못했다. 인용하려면 먼저 확인 |
| Zhou, Helwa, Schoellig, "An inversion-based learning approach ... non-minimum phase dynamics", RA-L 2018 | arXiv 초록은 확인했으나 이 논문의 주제(역모형 학습, 피드포워드)와 거리가 멀어 불필요 |
| Zhou, Helwa, Schoellig (arXiv 1705.10932, CDC 2017) | 제목은 스니펫으로만 확인. 서지 미확인 |
| Lim, Ossareh, Kolmanovsky (오프라인 학습 기준 통제기), Liu "Safe Learning Reference Governor", Masti et al. (data-driven reference governor) | 검색 요약에만 나왔고 제목·서지를 확인하지 못했다. 서지 필드 전부 미확인 |
| Wikipedia의 ILC 항목에 있는 Bristow 서지 | 저자와 DOI가 틀려 있음이 검색 결과로 확인됨. 인용 근거로 쓰지 말 것 |
| Quad-LCD (arXiv 2505.10228) | 계획 쪽 접근이라 관계가 약하고 서지 미확인 |
| Object-centric residual RL 등 행동 공간 잔차 | 관측 공간 보정이 아니고 서지 미확인 |
| "Objective mismatch" 초록의 따옴표 인용 | 도구가 요약만 돌려주어 원문 문장을 확인하지 못함. 따옴표로 쓰기 전에 PMLR 페이지에서 대조 |
| Springer의 schoellig2012ilc 초록 | 페이지가 열리지 않아 초록 미확인. 요지는 제목 수준 |

## 4. 관련 연구 절 문장에 쓸 때 주의

- "정답을 실제 결과 오차로 둔다"는 ILC와 TossingBot이 선행하므로 새롭다고 쓰지 않는다. 새로운 점은 동결된 신경망 정책이 보는 예측 착지점 채널을 고치며, 관측으로부터 일반화하는 점이다(47의 결론과 동일).
- lambert2020objective와 farahmand2017vaml은 "예측 모형의 정확도가 과제 성능과 어긋난다"는 동기만 뒷받침한다. 이 논문의 방법이 그 문제의 해법이라고 쓰지 않는다.

관련: [[research/paper_revision/47_residual_learning_literature]], [[00_index]]
