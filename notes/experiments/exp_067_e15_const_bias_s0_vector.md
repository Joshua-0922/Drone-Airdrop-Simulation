---
date: 2026-12-07
tags: [experiment, evaluation, constant-bias, rmr, l0, bootstrap, local, r2, e15]
status: completed
type: experiment
wandb_run: "none (local eval)"
---

# exp_067 — E15: $s=0$ 전용 상수 편향 벡터로 상수 편향 보정 행 재평가

관련: [[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] · [[research/paper_revision/27_r1_results_and_next_experiments]] (3.3절 E15) · [[research/paper_revision/14_advisor_review_draft_r2]] · [[experiments/training_history]] · [[00_index]]

## 목적

exp_066의 상수 편향 보정 행은 $s=0$ 조건에도 $s=1$ 검증 덤프에서 구한 정책별 평균 착지 오차 벡터를 썼다. 지도교수 r2 검토(14번)는 이 점을 지적하고 E15를 권고했다. 바람이 없는 조건($s=0$)의 기반 정책(L0) 단독 덤프에서 정책별 평균 착지 오차를 다시 구해 그 벡터로 상수 편향 행을 평가하고, "잔차(RMR)는 고정 편향 보정이 아니다"라는 결론이 $s=0$에서도 유지되는지 확인한다.

## 진행 기록 (평가 하나마다 자동 추가)

- 15:29:43 `dump_s1_dr0_s1000.json`: landed 1465/1500, CEP50 0.199, CEP90 0.396, release v_xy med 2.20, 41 s
- 15:30:18 `dump_s2_dr0_s1000.json`: landed 1488/1500, CEP50 0.187, CEP90 0.377, release v_xy med 2.67, 35 s
- 15:30:53 `dump_s4_dr0_s1000.json`: landed 1489/1500, CEP50 0.183, CEP90 0.362, release v_xy med 2.63, 35 s
- 15:31:12 `CONST0V_s1_dr0_s6000.json`: landed 196/200, CEP50 0.191, CEP90 0.349, release v_xy med 2.15, 10 s
- 15:31:28 `CONST0V_s2_dr0_s6000.json`: landed 197/200, CEP50 0.162, CEP90 0.307, release v_xy med 2.66, 15 s
- 15:31:38 `CONST0V_s4_dr0_s6000.json`: landed 200/200, CEP50 0.161, CEP90 0.326, release v_xy med 2.62, 10 s
- 15:31:53 `CONST0V_s1_dr0_s7000.json`: landed 192/200, CEP50 0.185, CEP90 0.416, release v_xy med 2.20, 15 s
- 15:32:08 `CONST0V_s2_dr0_s7000.json`: landed 198/200, CEP50 0.190, CEP90 0.395, release v_xy med 2.67, 15 s
- 15:32:23 `CONST0V_s4_dr0_s7000.json`: landed 198/200, CEP50 0.185, CEP90 0.350, release v_xy med 2.62, 15 s
- 15:32:38 `CONST0V_s1_dr0_s8000.json`: landed 194/200, CEP50 0.190, CEP90 0.398, release v_xy med 2.23, 15 s
- 15:32:48 `CONST0V_s2_dr0_s8000.json`: landed 198/200, CEP50 0.173, CEP90 0.327, release v_xy med 2.68, 10 s
- 15:32:58 `CONST0V_s4_dr0_s8000.json`: landed 199/200, CEP50 0.187, CEP90 0.351, release v_xy med 2.59, 10 s

종료 단계 멈춤(결과를 쓴 뒤 90 s 넘게 살아 있는 프로세스): 12회 실행 중 **0회**. 실패 0회.

## 조건

- 실행 사본 `~/yoonho_ws/isaac_verify_restore/tmp/rebuild`(exp_066과 같음, 코드 수정 없음), 로컬 RTX 5070 Ti, GPU 단독 사용(실행 전 여유 4.5 GiB 이상 확인, 한 번에 1개).
- 기반 정책: 학습 seed 1·2·4, exp_065/066과 같은 체크포인트(`l0_s2r7/.../*_s1`, `*_s2`의 `model_1000.pt`, `l0_s2r7b/.../*_s4`의 `model_final.pt`).
- **덤프(1단계)**: grus8 덤프(`out/e2e/code/_grus_s2r.sh`)와 같은 방식에서 외란 세기만 바꿈 — L0 단독(`--no_residual`), `--paired_eval --unpaired`(모든 에피소드 기록), 256 envs, 1500 에피소드, 목표 지점 거리 18–22 m, **$s=0$**(`--dr_scale 0`), 검증 seed 1000.
- **벡터(2단계)**: `const_bias_vec.py`와 같은 정의 — 착지한 에피소드의 실제 착지 오차(`miss`)를 페이로드 분리 순간의 수평 속도 방향(진행, 왼쪽 횡) 좌표로 돌려 평균. 소수 넷째 자리로 반올림해 주입(exp_066과 같음).
- **평가(3단계)**: $s=0$, 새 평가 seed {6000, 7000, 8000} × 정책 3 × 200 에피소드, `--paired_eval`, `--const_residual <s=0 벡터>`(track 좌표, 잔차와 같은 주입 경로). 팔 이름 `CONST0V`.
- 비교 팔(재사용, 같은 기계): exp_066의 $s=0$ JSON — L0 단독(`L0_*_dr0_*`), L0 + RMR(`HAND_*_dr0_*`), $s=1$ 벡터 상수 편향(`CONST_*_dr0_*`, 아래 `CONST1`).
- **쌍 구성 불가 → 비쌍 부트스트랩**: $s=0$에서는 시나리오 식별값(`payload_bc_scale`, `release_delay`)이 모든 에피소드에서 상수이고, 평가 도구는 에피소드를 끝난 순서로 저장하므로 팔 사이에 행을 맞출 방법이 없다. exp_066(`agg_r1_ext.py` A2절)과 같이 팔마다 독립 재표집(10,000회, 시나리오 600개, 한 재표집이 정책 seed 3개를 함께 운반, 난수 seed 20261207, 백분위 95%)을 썼다. 지시서의 "쌍 부트스트랩"은 이 조건에서 구성할 수 없다.

## 명령

```bash
R=~/yoonho_ws/isaac_verify_restore
$R/out/e15/e15_run.sh dump     # 덤프 3회 (정책당 35–41 s)
~/yoonho_ws/env_isaaclab/bin/python $R/out/e15/const_bias_vec_s0.py   # 벡터 (CPU)
$R/out/e15/e15_run.sh const    # 평가 9회 (10–15 s/회)
~/yoonho_ws/env_isaaclab/bin/python paper/data/e15/agg_e15.py > paper/data/e15/agg_e15.md   # 집계 약 3 s (CPU)
```

`e15_run.sh`는 `r1_run.sh`에서 GPU 대기·진행 기록·체크포인트 경로를 그대로 가져왔고, 결과(JSON, 덤프는 NPZ도)가 완성된 뒤 90 s 넘게 살아 있으면 그 실행의 python 자식 프로세스만 `kill -9` 하는 감시를 더했다(발동 0회). 덤프 단위 명령(정책 s1 예):

```bash
cd $R/tmp/rebuild; $R/il.sh -p play.py --policy <s1 ckpt> --no_residual --paired_eval --unpaired --marker_dist 18 22 \
  --dr_scale 0 --seed 1000 --dump_sl $R/out/e15/dump/v0_s1_seed1000.npz --arm_name dump_s0_s1 \
  --headless --episodes 1500 --num_envs 256 --out-json $R/out/e15/dump/dump_s1_dr0_s1000.json
```

평가 단위 명령: `play.py --policy <ckpt> --paired_eval --dr_scale 0 --marker_dist 18 22 --seed S --const_residual A L --arm_name CONST0V_<정책> --headless --episodes 200 --num_envs 200 --out-json ...`.

## 결과 1 — $s=0$ 전용 벡터와 $s=1$ 벡터

진행 방향 좌표(진행 / 왼쪽, m), L0 단독, 검증 seed 1000, 착지 에피소드 평균. z = (차이) / (두 표준오차의 제곱합 제곱근).

| 정책 | $s=0$ 평균 | 표준오차 | n | $s=1$ 평균 (exp_066) | 차이 $s=0-s=1$ | z | $\lVert s=0 \rVert$ |
|---|---|---|---|---|---|---|---|
| s1 | (−0.0117, −0.0209) | (0.0057, 0.0054) | 1463 | (−0.0848, +0.0236) | (+0.0730, −0.0445) | (+6.0, −4.2) | 0.024 |
| s2 | (+0.0239, −0.0464) | (0.0048, 0.0047) | 1482 | (−0.0605, −0.0657) | (+0.0844, +0.0193) | (+7.4, +1.7) | 0.052 |
| s4 | (+0.0268, −0.0356) | (0.0043, 0.0044) | 1488 | (−0.0512, −0.0542) | (+0.0780, +0.0186) | (+6.5, +1.7) | 0.045 |

- 두 벡터는 진행 성분에서 뚜렷하게 다르다(z 6.0–7.4). $s=1$의 진행 방향 부족분(−0.05 ~ −0.08 m)은 바람이 만든 몫이고, $s=0$에서는 진행 성분이 거의 0이거나 약간 넘친다(+0.02 m). 왼쪽 횡 성분은 정책 2·4에서 비슷하다(z 1.7).
- $s=0$ 벡터의 크기 0.02–0.05 m는 $s=0$ L0 착지 오차 중앙값(0.18–0.20 m)의 약 1/4 이하다. 덤프에서 평균을 빼도 착지 오차 노름의 중앙값은 줄지 않는다(s1 0.199 → 0.200, s2 0.187 → 0.190, s4 0.183 → 0.182). 참고로 세계 좌표 평균은 s1에서 (−0.092, +0.029)로 track 평균보다 크며, 세계 평균을 빼면 중앙값이 s1 0.199 → 0.186, s2 0.187 → 0.172로 조금 준다(s4 변화 없음). 상수 편향 행의 정의(track 좌표)는 바꾸지 않았다.
- 덤프 자체의 L0 성능(1500 에피소드): 착지 1465 / 1488 / 1489, CEP50 0.199 / 0.187 / 0.183 m.

## 결과 2 — 상수 편향 행($s=0$ 벡터), $s=0$, 새 seed, 1800 에피소드 (비쌍)

| 팔 | 배달률 % | CEP50 m | CEP90 m | ≤0.5 m % |
|---|---|---|---|---|
| L0 단독 | 98.4 | 0.186 [0.180, 0.193] | 0.368 [0.348, 0.385] | 95.3 |
| L0 + RMR | 98.4 | 0.158 [0.153, 0.164] | 0.300 [0.288, 0.311] | 97.7 |
| 상수 편향, $s=1$ 벡터 (exp_066, `CONST1`) | 98.4 | 0.188 [0.181, 0.192] | 0.360 [0.344, 0.379] | 95.8 |
| **상수 편향, $s=0$ 벡터 (`CONST0V`)** | 98.4 | **0.181 [0.174, 0.187]** | 0.355 [0.343, 0.375] | 95.6 |

| 비교 | ΔCEP50 % | ΔCEP90 % |
|---|---|---|
| CONST0V − L0 | **−2.7 [−8.0, +2.3]** (n.s.) | −3.4 [−8.5, +4.5] (n.s.) |
| RMR − CONST0V | **−13.0 [−17.2, −8.1]** (유의) | −15.6 [−20.9, −11.2] (유의) |
| RMR − L0 | −15.3 [−19.6, −10.9] | −18.5 [−22.9, −12.8] |
| CONST1 − L0 (exp_066 재계산) | +0.8 [−4.3, +5.4] | −2.3 [−8.3, +5.4] |
| CONST0V − CONST1 | −3.4 [−8.1, +1.4] (n.s.) | −1.1 [−7.2, +6.4] |
| RMR 이득(L0 − RMR) 가운데 CONST0V의 몫 | +17.4% [−19.0, +47.8] | — |

정책 seed별(600 에피소드, CEP50 m와 ΔCEP50 %):

| 정책 | L0 | RMR | CONST1 | CONST0V | CONST0V − L0 | RMR − CONST0V | RMR − L0 |
|---|---|---|---|---|---|---|---|
| s1 | 0.189 | 0.158 | 0.192 | 0.188 | −0.6 [−7.0, +8.0] | −16.2 [−22.5, −10.1] | −16.7 [−22.8, −9.5] |
| s2 | 0.190 | 0.152 | 0.177 | 0.177 | −6.7 [−13.5, +2.7] | −14.6 [−22.7, −6.6] | −20.3 [−26.6, −12.9] |
| s4 | 0.181 | 0.165 | 0.193 | 0.176 | −2.7 [−11.8, +5.5] | −6.0 [−13.5, +2.4] (n.s.) | −8.5 [−16.6, −1.7] |

L0·RMR·CONST1의 점추정은 exp_066(`agg_r1_ext.md` A2)과 같고, 구간 끝은 재표집 난수 순서 차이로 0.2 %p 안에서 다르다.

## 판정

**"잔차는 고정 편향 보정이 아니다"는 $s=0$에서도 유지된다.** 사전 기준(지시서 4항)의 두 조건을 모두 충족한다.

1. $s=0$ 전용 벡터의 상수 편향 행은 기반 정책과 구별되지 않는다: CEP50 −2.7% [−8.0, +2.3], CEP90 −3.4% [−8.5, +4.5]. 정책 3개 각각도 모두 0을 포함한다.
2. 잔차는 이 행보다 유의하게 좋다: RMR − CONST0V CEP50 −13.0% [−17.2, −8.1], CEP90 −15.6% [−20.9, −11.2]. 정책 1·2에서 각각 유의하고, 정책 4는 RMR 자체의 이득이 작아(−8.5%) 0을 포함한다.

벡터를 $s=0$ 전용으로 바꾸면 점추정은 L0 대비 +0.8%에서 −2.7%로 조금 나아지지만(두 상수 행의 차이 −3.4% [−8.1, +1.4], n.s.), 잔차 이득(15.3%)의 대부분은 남는다. 잔차 이득에 대한 상수 행의 몫은 점추정 17% [−19, +48]이다. 구간 위쪽 끝이 48%라 "몫이 0"이라고까지는 말할 수 없으며, 원고에는 "구별되지 않음"과 "잔차가 유의하게 좋음" 두 문장만 쓰는 것이 맞다. 지도교수와 별도로 논의할 만큼 잔차 이득을 재현하지는 않았다.

## 한계

- 비쌍 비교다($s=0$은 시나리오 식별값이 상수이고 저장 순서가 끝난 순서). 쌍 비교였다면 구간이 더 좁았을 것이다. 쌍으로 만들려면 평가 도구가 환경 슬롯 번호를 기록해야 한다(코드 수정, 이번 범위 밖).
- 벡터는 검증 seed 1000 한 덤프에서 구했다(정책당 약 1,480 에피소드, 표준오차 0.004–0.006 m). seed 2000 덤프는 만들지 않았다.
- 상수 편향은 track 좌표로만 시험했다. $s=0$에서는 세계 좌표 평균이 더 크고(s1 0.097 m) 덤프 안에서 빼면 중앙값이 최대 8% 줄어, 세계 좌표 상수 행(`--const_residual_frame world`)은 시험하지 않은 대안으로 남는다.
- 정책 seed 3개, 한 기계(로컬 RTX 5070 Ti)의 값이다.

## 결과 자료

- 원본: `~/yoonho_ws/isaac_verify_restore/out/e15/` (`dump/` NPZ 3개 각 약 12.5 MB와 JSON, `eval/` JSON 9개, `const_bias_vec_s0.{py,json}`, `e15_run.sh`, `status`).
- 저장소 사본(문자열의 옛 용어 치환): `paper/data/e15/` — `eval/CONST0V_*_dr0_s*.json`(9), `dump/dump_*_dr0_s1000.json`(3, NPZ는 크기 때문에 원본에만), `const_bias_vec_s0.py`, `const_bias_vec_s0.json`, `e15_run.sh`, 집계 `agg_e15.py` → `agg_e15.md`, `e15_stats.json`.
- 비교 팔: `paper/data/r1_ext/r1exp/eval/{L0,HAND,CONST}_*_dr0_*.json`(exp_066).

## 실행 시간

덤프 3회 15:29–15:31(35–41 s/회), 평가 9회 15:31–15:33(10–15 s/회), 벡터 계산·집계 CPU 수 초. 종료 단계 멈춤 0회.

## 관련 노트

[[experiments/exp_066_r1exp_r1_table3_baselines_constbias]] · [[research/time_accuracy_tradeoff_and_bias_check]] · [[research/paper_revision/27_r1_results_and_next_experiments]] · [[research/paper_revision/14_advisor_review_draft_r2]] · [[experiments/training_history]] · [[00_index]]
