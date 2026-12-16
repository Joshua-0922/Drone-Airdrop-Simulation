---
date: 2026-12-16
tags: [research, paper, revision, literature, reading-list]
status: active
type: research
---

# 57 — 지금까지 읽은 논문 목록(내려받기용)

관련: [[research/paper_revision/00_process]] · [[research/paper_revision/01_style_guide]] · [[research/paper_revision/26_related_work_expansion]] · [[research/paper_revision/47_residual_learning_literature]] · [[research/paper_revision/53_r6_related_work_additions]] · [[research/paper_revision/45_ccip_sources]]

사용자가 원문을 직접 내려받아 새 세션에서 초록과 논리 전개를 다시 보기 위한 목록이다. 읽은 수준은 각 노트에 적힌 대로 옮겼다.

- arXiv 번호의 출처: 앞선 노트와 `paper/refs.bib`에 적힌 번호, 그리고 2026-12-16에 arXiv API의 제목 검색으로 찾은 번호(제목 일치 확인). 내려받은 PDF의 제목을 한 번 대조할 것.
- ★는 본 논문과 가장 가까워(학습 비행 정책, 잔차 학습, 바람·외란 적응, 낙하·던지기) 초록의 본보기로 먼저 볼 만한 것이다. 이 표시는 조정자의 판단이다.
- 12-07에 내려받은 원문은 임시 경로에 있었고 지금은 없다.

## 1. 문체 지침을 만들 때 PDF로 읽은 30편 (12-07, 01번 노트)

"PDF 일부"는 초록·서론·관련 연구·실험 도입·결론만 문장 단위로 읽었다는 뜻이다. 방법 절은 제목과 분량만 봤다.

| # | 제목 | 게재처 | 링크 | 읽은 수준 | |
|---|---|---|---|---|---|
| 1 | Control of a Quadrotor with Reinforcement Learning | RA-L 2017 | https://arxiv.org/abs/1707.05110 | PDF 대부분 |  |
| 2 | Sim-to-(Multi)-Real: Transfer of Low-Level Robust Control Policies to Multiple Quadrotors | IROS 2019 | https://arxiv.org/abs/1903.04628 | PDF 일부 | ★ |
| 3 | Autonomous Drone Racing with Deep Reinforcement Learning | IROS 2021 | https://arxiv.org/abs/2103.08624 | PDF 일부 |  |
| 4 | TossingBot: Learning to Throw Arbitrary Objects with Residual Physics | T-RO 2020 | https://arxiv.org/abs/1903.11239 | PDF 일부 | ★ |
| 5 | Fast Trajectory Optimization for Agile Quadrotor Maneuvers with a Cable-Suspended Payload | RSS 2017 | https://roboticsproceedings.org/rss13/p30.pdf | PDF 일부 |  |
| 6 | Neural Lander: Stable Drone Landing Control Using Learned Dynamics | ICRA 2019 | https://arxiv.org/abs/1811.08027 | PDF 일부 | ★ |
| 7 | Residual Reinforcement Learning for Robot Control | ICRA 2019 | https://arxiv.org/abs/1812.03201 | PDF 일부 | ★ |
| 8 | Model-Based Meta-Reinforcement Learning for Flight with Suspended Payloads | RA-L 2021 | https://arxiv.org/abs/2004.11345 | PDF 일부 |  |
| 9 | Dynamic Landing of an Autonomous Quadrotor on a Moving Platform in Turbulent Wind Conditions | ICRA 2020 | https://arxiv.org/abs/1909.11071 | PDF 일부 | ★ |
| 10 | Residual Policy Learning | arXiv 2018 | https://arxiv.org/abs/1812.06298 | PDF 일부 | ★ |
| 11 | RMA: Rapid Motor Adaptation for Legged Robots | RSS 2021 | https://arxiv.org/abs/2107.04034 | PDF 일부 | ★ |
| 12 | Sim-to-Real Transfer of Robotic Control with Dynamics Randomization | ICRA 2018 | https://arxiv.org/abs/1710.06537 | PDF 일부 | ★ |
| 13 | Sim-to-Real: Learning Agile Locomotion For Quadruped Robots | RSS 2018 | https://arxiv.org/abs/1804.10332 | PDF 일부 |  |
| 14 | Neural-Fly Enables Rapid Learning for Agile Flight in Strong Winds | Science Robotics 2022 | https://arxiv.org/abs/2205.06908 | PDF 일부 | ★ |
| 15 | Reaching the Limit in Autonomous Racing: Optimal Control versus Reinforcement Learning | Science Robotics 2023 | https://arxiv.org/abs/2310.10943 | PDF 일부 |  |
| 16 | Champion-level drone racing using deep reinforcement learning | Nature 2023 | https://doi.org/10.1038/s41586-023-06419-4 | PDF 일부 |  |
| 17 | Reinforcement Learning for UAV Attitude Control | ACM TCPS 2019 | https://arxiv.org/abs/1804.04154 | PDF 일부 |  |
| 18 | Learning to Fly — a Gym Environment with PyBullet Physics for Reinforcement Learning of Multi-agent Quadcopter Control | IROS 2021 | https://arxiv.org/abs/2103.02142 | PDF 일부 |  |
| 19 | Adaptive-Control-Oriented Meta-Learning for Nonlinear Systems | RSS 2021 | https://arxiv.org/abs/2103.04490 | PDF 일부 |  |
| 20 | Geometric Tracking Control of a Quadrotor UAV on SE(3) | CDC 2010 | https://arxiv.org/abs/1003.2005 | PDF 일부 |  |
| 21 | Deep Drone Acrobatics | RSS 2020 | https://arxiv.org/abs/2006.05768 | PDF 일부 |  |
| 22 | Learning High-Speed Flight in the Wild | Science Robotics 2021 | https://arxiv.org/abs/2110.05113 | PDF 일부 |  |
| 23 | Data-Driven MPC for Quadrotors | RA-L 2021 | https://arxiv.org/abs/2102.05773 | PDF 일부 | ★ |
| 24 | NeuroBEM: Hybrid Aerodynamic Quadrotor Model | RSS 2021 | https://arxiv.org/abs/2106.08015 | PDF 일부 |  |
| 25 | Learning to Walk in Minutes Using Massively Parallel Deep Reinforcement Learning | CoRL 2021 | https://arxiv.org/abs/2109.11978 | PDF 일부 |  |
| 26 | A Benchmark Comparison of Learned Control Policies for Agile Quadrotor Flight | ICRA 2022 | https://arxiv.org/abs/2202.10796 | PDF 일부 |  |
| 27 | Low-Level Control of a Quadrotor With Deep Model-Based Reinforcement Learning | RA-L 2019 | https://arxiv.org/abs/1901.03737 | PDF 일부 |  |
| 28 | Differential Flatness of Quadrotor Dynamics Subject to Rotor Drag for Accurate Tracking of High-Speed Trajectories | RA-L 2018 | https://arxiv.org/abs/1712.02402 | PDF 일부 |  |
| 29 | EGO-Planner: An ESDF-free Gradient-based Local Planner for Quadrotors | RA-L 2021 | https://arxiv.org/abs/2008.08835 | PDF 일부 |  |
| 30 | Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World | IROS 2017 | https://arxiv.org/abs/1703.06907 | PDF 일부 |  |

## 2. 관련 연구의 사실 확인으로 본문을 본 논문 (12-07, 26번 노트)

글의 짜임을 보려고 읽은 것이 아니라, 원고가 인용한 사실이 맞는지 해당 대목만 확인했다. 1절과 겹치는 논문은 뺐다.

| # | 제목 | 게재처 | 링크 | 읽은 수준 | |
|---|---|---|---|---|---|
| 1 | Learning to Throw: Agile and Accurate Cable-Suspended Payload Delivery with a Quadrotor (Zhai 외) | arXiv 2026, RA-L 게재 예정 | https://arxiv.org/abs/2606.27603 | 본문 | ★ |
| 2 | AeroThrow: An Autonomous Aerial Throwing System for Precise Payload Delivery (Li 외) | RA-L 2026 | https://arxiv.org/abs/2507.13903 | 본문(v1) | ★ |
| 3 | DOB-based Wind Estimation of a UAV Using Its Onboard Sensor (Yu 외) | IROS 2024 | https://arxiv.org/abs/2409.01549 | 본문 |  |
| 4 | Accurate Tracking of Aggressive Quadrotor Trajectories Using Incremental Nonlinear Dynamic Inversion and Differential Flatness (Tal, Karaman) | IEEE TCST 2021 | https://arxiv.org/abs/1809.04048 | 본문 |  |
| 5 | Data efficient Robotic Object Throwing with Model-Based Reinforcement Learning (Turcato 외) | arXiv 2025 | https://arxiv.org/abs/2502.05595 | 본문 |  |
| 6 | Approach Methods for Autonomous Precision Aerial Drop from a Small Unmanned Aerial Vehicle (Mathisen 외) | IFAC-PapersOnLine 2017 | https://doi.org/10.1016/j.ifacol.2017.08.624 | 본문(저장소 수락본) |  |
| 7 | Autonomous ballistic airdrop of objects from a small fixed-wing unmanned aerial vehicle (Mathisen 외) | Autonomous Robots 2020 | https://doi.org/10.1007/s10514-020-09902-3 | 본문 |  |
| 8 | Wind Estimation with Multirotor UAVs (Meier 외) | Atmosphere 2022 | https://doi.org/10.3390/atmos13040551 | 본문 |  |
| 9 | Learning Accurate Whole-body Throwing with High-frequency Residual Policy and Pullback Tube Acceleration (Ma 외) | IROS 2025 | https://arxiv.org/abs/2506.16986 | 본문 | ★ |
| 10 | Modelling and design of flight control for quadcopter in ballistic airdrop mission under wind perturbation (Liuswanto, Jenie) | IOP Conf. Ser. MSE 2021 | https://doi.org/10.1088/1757-899X/1173/1/012064 | 본문 |  |
| 11 | Wind estimation using quadcopter motion: A machine learning approach (Allison 외) | Aerosp. Sci. Technol. 2020 | https://arxiv.org/abs/1907.05720 | 본문 |  |
| 12 | Optimization-based iterative learning for precise quadrocopter trajectory tracking (Schoellig 외) | Autonomous Robots 2012 | https://doi.org/10.1007/s10514-012-9283-2 | 본문(연구실 PDF) |  |
| 13 | DATT: Deep Adaptive Trajectory Tracking for Quadrotor Control (Huang 외) | CoRL 2023 | https://arxiv.org/abs/2310.09053 | 초록·서론·실험 조건 | ★ |

## 3. 초록이나 서지만 본 논문 (47번, 53번, 45번 노트, refs.bib)

| # | 제목 | 게재처 | 링크 | 읽은 수준 | |
|---|---|---|---|---|---|
| 1 | What Matters in Learning a Zero-Shot Sim-to-Real RL Policy for Quadrotor Control? A Comprehensive Study (Chen 외) | RA-L 2025 | https://arxiv.org/abs/2412.11764 | 서지만 | ★ |
| 2 | ProxFly: Robust Control for Close Proximity Quadcopter Flight via Residual Reinforcement Learning (Zhang 외) | ICRA 2025 | https://arxiv.org/abs/2409.13193 | 초록 | ★ |
| 3 | Steering Your Diffusion Policy with Latent Space Reinforcement Learning (Wagenmaker 외) | CoRL 2025 | https://arxiv.org/abs/2506.15799 | 초록 |  |
| 4 | A Machine Learning-Based Reference Governor for Nonlinear Systems With Application to Automotive Fuel Cells (Ayubirad, Ossareh) | IEEE TCST 2025 | https://arxiv.org/abs/2410.03894 | 초록 |  |
| 5 | Objective Mismatch in Model-based Reinforcement Learning (Lambert 외) | L4DC 2020 | https://arxiv.org/abs/2002.04523 | 초록 |  |
| 6 | Deep Neural Networks for Improved, Impromptu Trajectory Tracking of Quadrotors (Li 외) | ICRA 2017 | https://arxiv.org/abs/1610.06283 | 초록 |  |
| 7 | A survey of iterative learning control (Bristow 외) | IEEE Control Systems Magazine 2006 | https://doi.org/10.1109/MCS.2006.1636313 | 초록 |  |
| 8 | Value-Aware Loss Function for Model-based Reinforcement Learning (Farahmand 외) | AISTATS 2017, PMLR 54:1486–1494 | PMLR v54 (arXiv 없음) | 초록, 원고에 인용 안 함 |  |
| 9 | Algorithm for Precise Payload Drop From FPV Drone with Account of Wind Strength and Automatic Parameter Calculation (Sineglazov 외) | Electronics and Control Systems 2024 | https://doi.org/10.18372/1990-5548.81.18993 | 초록 |  |
| 10 | Task-level robot learning: juggling a tennis ball more accurately (Aboaf, Drucker, Atkeson) | ICRA 1989, pp. 1290–1295 | IEEE Xplore (링크 기록 없음) | 초록·검색 요약, 인용 안 함 |  |
| 11 | Control for Throwing Manipulation by One Joint Robot (Miyashita 외) | ICRA 2009 | IEEE Xplore (서지 세부 미확인) | 검색 요약, 인용 안 함 |  |

## 4. 도구·기법 출처로만 인용한 것 (글쓰기 본보기로는 쓰지 않음)

| 제목 | 게재처 | 링크 |
|---|---|---|
| Proximal Policy Optimization Algorithms | arXiv 2017 | https://arxiv.org/abs/1707.06347 |
| Orbit: A Unified Simulation Framework for Interactive Robot Learning Environments | RA-L 2023 | https://arxiv.org/abs/2301.04195 |
| Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation | EMNLP 2014 | https://arxiv.org/abs/1406.1078 |
| PX4: A node-based multithreaded open source robotics framework for deeply embedded platforms | ICRA 2015 | https://doi.org/10.1109/ICRA.2015.7140074 |
| Design and use paradigms for Gazebo, an open-source multi-robot simulator | IROS 2004 | https://doi.org/10.1109/IROS.2004.1389727 |
| An Introduction to the Bootstrap (Efron, Tibshirani) | 책, 1993 | — |
| Military Specification: Flying Qualities of Piloted Airplanes | MIL-F-8785C | — |

## 5. 후보였으나 읽지 않은 논문 (01번 노트 2.3절, 링크 기록 없음)

- 내려받았으나 읽지 못함: Deep Drone Racing: From Simulation to Reality with Domain Randomization (T-RO) · Time-optimal planning for quadrotor waypoint flight (Science Robotics) · Learning quadrupedal locomotion over challenging terrain (Science Robotics) · Flightmare: A Flexible Quadrotor Simulator (CoRL) · Policy Search for Model Predictive Control with Application to Agile Drone Flight (T-RO) · Agilicious (Science Robotics)
- 원문을 구하지 못함: Cooperative quadrocopter ball throwing and catching (IROS 2012) · Aggressive Flight With Suspended Payloads Using Vision-Based Control (RA-L 2018) · Automated aerial suspended cargo delivery through reinforcement learning (Artificial Intelligence) · Trajectory generation for swing-free maneuvers of a quadrotor with suspended payload (ICRA 2012) · Geometric control and differential flatness of a quadrotor UAV with a cable-suspended load (CDC 2013) · Design, modeling, estimation and control for aerial grasping and manipulation (IROS 2011) · Minimum snap trajectory generation and control for quadrotors (ICRA 2011)
- 피인용이 적어 제외: Learning to Fly in Seconds (RA-L 2024) · Learning Minimum-Time Flight in Cluttered Environments (RA-L 2022) · Meta-Learning-Based Robust Adaptive Flight Control Under Uncertain Wind Conditions (arXiv)
