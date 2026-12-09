#!/bin/bash
# exp_083 (E-C) reward selection (0.2): policy seed 1, 200 fine-tune iterations each, reward {orig, w_ccip 0}, in
# parallel; then seed 1000 x 200 validation of model_1200 of each + base policy s1 (non-synced, as the base-policy val).
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ec/rsel; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O/val
st() { echo "$(date +%F_%T) $*" >> $O/status; }
CK1=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt
TR="--task_env --no_residual --dr_scale 1.0 --num_envs 2048 --headless --l0_std_fix --logger tensorboard --seed 1 --accum_obs --resume $CK1 --resume_pad_obs --max_iterations 200"
cd $T/rebuild
st "start"
$IL -p train.py $TR --run_name ec_rsel_orig --log_root $O/logs < /dev/null > $O/train_orig.log 2>&1 &
sleep 60
$IL -p train.py $TR --w_ccip 0 --run_name ec_rsel_wccip0 --log_root $O/logs < /dev/null > $O/train_wccip0.log 2>&1 &
wait
st "TRAIN DONE"
EV="--paired_eval --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale 1.0 --seed 1000"
flock $LOCK $IL -p play.py --policy $CK1 --no_residual $EV --arm_name L0_s1 --out-json $O/val/L0_s1_s1000.json < /dev/null > $O/val/L0_s1_s1000.log 2>&1
for V in orig wccip0; do
  D=$(ls -d $O/logs/drone_airdrop_ppo/*_ec_rsel_$V | tail -1)
  for C in 1100 1200; do
    flock $LOCK $IL -p play.py --policy $D/model_$C.pt --accum_obs --no_residual $EV --arm_name FT_${V}_i$C \
      --out-json $O/val/FT_${V}_i${C}_s1000.json < /dev/null > $O/val/FT_${V}_i${C}_s1000.log 2>&1
  done
done
st "VAL DONE"
