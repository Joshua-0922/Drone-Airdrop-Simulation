#!/bin/bash
# exp_084 (E-D1) dry-run (0.6): (1) 0-update RL residual checkpoint (zero last layer, fresh critic, landing reward)
# evaluated vs the base policy on seed 1000 x 50, non-synced and synced; (2) 256-env x 3-iteration training;
# (3) 2048-env x 10-iteration timing run. Policy seed 1, std 0.05.
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ed/dry; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O
st() { echo "$(date +%F_%T) $*" >> $O/status; }
CK1=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt
TR="--task_env --dr_scale 1.0 --headless --seed 1 --accum_obs --residual_net --resume $CK1 --residual_scale 2.0
    --residual_fixed_std --residual_init_std 0.05 --nominal_std 0.01 --entropy_coef 0 --fresh_critic
    --reward_mode landing --logger tensorboard --log_root $O/logs"
EV="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --headless --episodes 50 --num_envs 50 --seed 1000"
cd $T/rebuild
st start
$IL -p train.py $TR --num_envs 256 --max_iterations 0 --run_name ed_dry0 < /dev/null > $O/train0.log 2>&1 || st "FAIL train0"
C0=$(ls -d $O/logs/drone_airdrop_ppo/*_ed_dry0 | tail -1)/model_final.pt
st "ckpt0 $C0"
for S in n y; do X=""; [ $S = y ] && X="--scenario_sync"
  flock $LOCK $IL -p play.py --policy $CK1 --no_residual $EV $X --arm_name L0_s1 --out-json $O/L0${S}_s1000.json < /dev/null > $O/L0${S}.log 2>&1 || st "FAIL L0$S"
  flock $LOCK $IL -p play.py --policy $C0 --accum_obs --residual_scale 2.0 $EV $X --arm_name RL0_s1 --out-json $O/RL0${S}_s1000.json < /dev/null > $O/RL0${S}.log 2>&1 || st "FAIL RL0$S"
  st "eval $S done"
done
t0=$(date +%s)
$IL -p train.py $TR --num_envs 256 --max_iterations 3 --run_name ed_dry3 < /dev/null > $O/train3.log 2>&1 || st "FAIL train3"
st "train3 $(( $(date +%s) - t0 )) s"
t0=$(date +%s)
$IL -p train.py $TR --num_envs 2048 --max_iterations 10 --run_name ed_dry10 < /dev/null > $O/train10.log 2>&1 || st "FAIL train10"
st "train10 $(( $(date +%s) - t0 )) s"
st "DRY DONE"
