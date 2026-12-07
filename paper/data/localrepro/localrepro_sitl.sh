#!/bin/bash
# 초안(DRAFT, 2026-12-08) — 실행하지 않았고, 이대로는 돌지 않는다. 계획: notes/research/paper_revision/34_local_reproduction_plan.md 의 D-가.
#
# 목적: 표 tab:sitl과 부록 A "두 번째 시뮬레이터의 정합"의 수치(exp_063 재실행·exp_064)를 이 컴퓨터에서 다시 만든다.
#       원래 실행: 서버 호스트의 drone-airdrop-harmonic 컨테이너(PX4 v1.15.4 SITL, Gazebo Harmonic, ROS 2 Humble) +
#       잔차 미세조정은 isaac-verify 컨테이너. 원자료(gz_eval_exp063b, gz_rand_*, gzd_rand_*)는 서버 호스트에만 있었다.
#       복원본 tmp/에는 미세조정 기록(gz_ft_data, gzd_data 각 100회)·미세조정 가중치(gz_ft, gzd_ft)·첫 실행(gz_eval_exp062)만 있다.
#       한 컴퓨터 원칙이면 미세조정 기록도 이 컴퓨터에서 다시 모은다(아래 순서).
# 이 컴퓨터: Gazebo Harmonic(gz sim 8.15.0), ROS 2 Jazzy, ~/yoonho_ws/PX4-Autopilot = v1.16.2(px4_sitl_default 빌드 있음).
#
# 먼저 해야 할 것(사용자 결정·코드 수정 — 이 초안의 범위 밖):
#   (1) PX4 판: v1.15.4로 맞추려면 별도 작업본에서 checkout 후 px4_sitl_default 빌드(CPU 약 30–60분).
#       v1.16.2를 쓰면 원고 09절·부록 A의 판 번호를 바꾸고, 기본 자세 이득 차이를 부록 A의 "맞추지 않은 항목"에 적는다.
#   (2) run_gazebo_eval.py의 컨테이너 경로(MODELS=/workspace/gazebo_models, PKG=/workspace/ros2_ws/src/drop_policy)를
#       환경변수로 받게 고치고, drop_eval.launch.py가 이 컴퓨터의 PX4 빌드를 찾게 한다. px4_msgs는 PX4 판에 맞춰 빌드.
#   (3) 1개 시나리오 dry-run으로 결과 JSON·착지 판정·rotorDragCoefficient 토글을 확인.
set -u
REPO=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; IL=$R/il.sh; O=$R/out/localrepro/sitl; mkdir -p $O
SDF=$REPO/gazebo_models/x500_drop/model.sdf
L0=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt
RMR=$T/abl9/fit/s1/mlp_gi.pt
EVAL="python3 $REPO/ros2_ws/src/drop_policy/scripts/run_gazebo_eval.py"     # (2)의 경로 수정 뒤
src() { source /opt/ros/jazzy/setup.bash; source ~/yoonho_ws/ros2_ws/install/setup.bash; }   # 실제 작업공간은 (2)에서 확정
drag() {  # on | off  (exp_064: 기본 회전자 항력 8.06428e-05, 정합 = 0. 끝나면 0으로 되돌린다)
  if [ $1 = on ]; then sed -i 's#<rotorDragCoefficient>0</rotorDragCoefficient>#<rotorDragCoefficient>8.06428e-05</rotorDragCoefficient>#g' $SDF
  else sed -i 's#<rotorDragCoefficient>8.06428e-05</rotorDragCoefficient>#<rotorDragCoefficient>0</rotorDragCoefficient>#g' $SDF; fi
  grep -c "rotorDragCoefficient" $SDF; }
trap "drag off" EXIT
ft() {  # DATA_DIR OUT_DIR Ns...  잔차 미세조정(_gz_finetune.py, Adam 1e-4, 전체 배치 100 스텝) → 배포 npz
  local d=$1 o=$2; shift 2; mkdir -p $o; cd $T/rebuild
  $IL -p _gz_finetune.py $d $RMR $o/rmr "$@" | tee $o/finetune.log        # 이 로그가 부록 A의 결정계수(0.351 / −0.064)
  for N in "$@"; do $IL -p _export_deploy.py --ckpt $L0 --rmr $o/rmr_ft$N.pt --out $o/models_ft$N.npz; done
  $IL -p _export_deploy.py --ckpt $L0 --rmr $RMR --out $o/models_base.npz    # 재학습하지 않은 잔차의 배포 파일도 이 컴퓨터에서
}
stage_fixed() {  # 결과 A: 고정 6개 × 5회, 회전자 항력 정합(0). 원고 인용 = T0·T2·L0·잔차(4팔 × 30 = 120회)
  drag off; src; $EVAL --out $O/fixed --reps 5 --arms T0,T2,L0,RMR --models $O/ft_match/models_base.npz; }
stage_match() {  # 결과 B: 정합 플랜트. 기록 100회(seed 7) → 미세조정 20·100 → 평가 50개(seed 8) × 4팔 = 300회
  drag off; src
  $EVAL --out $O/match_data --random 100 --seed 7 --arms L0 --reps 1
  ft $O/match_data $O/ft_match 20 100
  $EVAL --out $O/match_L0  --random 50 --seed 8 --arms L0 --reps 1
  $EVAL --out $O/match_RMR --random 50 --seed 8 --arms RMR --reps 1 --models $O/ft_match/models_base.npz
  for N in 20 100; do $EVAL --out $O/match_ft$N --random 50 --seed 8 --arms RMR --reps 1 --models $O/ft_match/models_ft$N.npz; done
}
stage_mismatch() {  # exp_064: 기본 회전자 항력. 기록 100회 → 미세조정 20·50·100 → 평가 50개 × 5팔 = 350회
  drag on; src
  $EVAL --out $O/mis_data --random 100 --seed 7 --arms L0 --reps 1
  ft $O/mis_data $O/ft_mis 20 50 100
  $EVAL --out $O/mis_L0  --random 50 --seed 8 --arms L0 --reps 1
  $EVAL --out $O/mis_RMR --random 50 --seed 8 --arms RMR --reps 1 --models $O/ft_mis/models_base.npz
  for N in 20 50 100; do $EVAL --out $O/mis_ft$N --random 50 --seed 8 --arms RMR --reps 1 --models $O/ft_mis/models_ft$N.npz; done
  drag off
}
stage_pitch() {  # 부록 A 순항 피치(기본 항력 / 정합): S1 직선 시나리오 각 1회, 로그에서 순항 구간 피치 평균
  drag on;  src; $EVAL --out $O/pitch_drag --only S1 --reps 1 --arms L0
  drag off; src; $EVAL --out $O/pitch_match --only S1 --reps 1 --arms L0
}
# 집계(CPU): scripts/agg_gazebo_eval.py(시나리오별 짝 재표집 5000회)로 표 tab:sitl의 두 묶음과 "작은 수" 열,
#   탑재 노드 대조(exp_062: 기록 에피소드의 노드 잔차 대 학습 코드 잔차 최대 차이)는 match_*·fixed 로그로 다시 계산.
# 실행 시간(실시간, 에피소드당 약 45–47 s): 120 + 300 + 350 + 2 = 772회 ≈ 10 h. GPU는 미세조정·배포 변환 몇 분뿐.
case ${1:-} in fixed|match|mismatch|pitch) stage_$1 ;; *) echo "usage: $0 match | mismatch | fixed | pitch  (match가 fixed의 models_base.npz를 만든다)"; exit 1 ;; esac
