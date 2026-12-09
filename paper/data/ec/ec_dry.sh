#!/bin/bash
# exp_083 (E-C) dry-run. (a) padded checkpoint with 0 updates -> play.py --accum_obs vs base policy, seed 1000 x 50
# (episode-identical expected); (b) 3 padded updates, 256 envs (losses finite, learning runs, it/s);
# (c) the same 3 updates from a plain 26-obs resume (iteration-1001 rollout statistics should match (b)'s first iteration).
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ec/dry; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O
CK1=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt
TR="--task_env --no_residual --dr_scale 1.0 --headless --l0_std_fix --logger tensorboard --seed 1"
cd $T/rebuild
flock $LOCK $IL -p train.py $TR --num_envs 256 --max_iterations 0 --accum_obs --resume $CK1 --resume_pad_obs \
  --run_name ecdry_pad0 --log_root $O/logs < /dev/null > $O/pad0.log 2>&1
P0=$(ls -d $O/logs/drone_airdrop_ppo/*_ecdry_pad0 | tail -1)/model_final.pt
EV="--paired_eval --headless --episodes 50 --num_envs 50 --marker_dist 18 22 --dr_scale 1.0 --seed 1000"
flock $LOCK $IL -p play.py --policy $CK1 --no_residual $EV --arm_name base --out-json $O/base_s1000.json < /dev/null > $O/base.log 2>&1
flock $LOCK $IL -p play.py --policy $P0 --accum_obs --no_residual $EV --arm_name pad0 --out-json $O/pad0_s1000.json < /dev/null > $O/pad0_eval.log 2>&1
flock $LOCK $IL -p train.py $TR --num_envs 256 --max_iterations 3 --accum_obs --resume $CK1 --resume_pad_obs \
  --run_name ecdry_pad3 --log_root $O/logs < /dev/null > $O/pad3.log 2>&1
flock $LOCK $IL -p train.py $TR --num_envs 256 --max_iterations 3 --resume $CK1 \
  --run_name ecdry_plain3 --log_root $O/logs < /dev/null > $O/plain3.log 2>&1
echo "DRY DONE $(date +%F_%T)" >> $O/status
