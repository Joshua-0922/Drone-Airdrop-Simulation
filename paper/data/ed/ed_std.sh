#!/bin/bash
# exp_084 (E-D1) exploration-std selection (0.2): policy seed 1 x 100 updates for std 0.05 and 0.1 (in parallel),
# then seed 1000 x 200 validation of model_100. Base policy validation reused from out/ec/main/val (same command).
set -u
source $(cd $(dirname $0) && pwd)/ed_common.sh
O=$R/out/ed/std; mkdir -p $O/val
st() { echo "$(date +%F_%T) $*" >> $O/status; }
cd $T/rebuild
st start
for SD in 0.05 0.1; do
  $IL -p train.py $TR --seed 1 --resume ${CK[s1]} --residual_init_std $SD --max_iterations 100 \
    --run_name ed_std_$SD --log_root $O/logs < /dev/null > $O/train_$SD.log 2>&1 &
  sleep 60
done
wait
st "TRAIN DONE"
for SD in 0.05 0.1; do D=$(ls -d $O/logs/drone_airdrop_ppo/*_ed_std_$SD | tail -1)
  flock $LOCK $IL -p play.py --policy $D/model_100.pt $RLEV $VAL --arm_name RL_std${SD}_s1 \
    --out-json $O/val/RL_std${SD}_i100_s1000.json < /dev/null > $O/val/RL_std${SD}_i100_s1000.log 2>&1 || st "FAIL val $SD"
done
st "VAL DONE"
