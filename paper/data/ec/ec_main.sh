#!/bin/bash
# exp_083 (E-C) main fine-tuning (0.2): policy seeds 1, 2, 4 x 500 updates from the 1000-iteration base models, reward from
# reward_selected.json, in parallel; then seed 1000 x 200 validation of model_{1100..1500} + base policies.
set -u
HERE=$(cd $(dirname $0) && pwd)
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ec/main; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O/val
st() { echo "$(date +%F_%T) $*" >> $O/status; }
SEL=$(python3 -c "import json; print(json.load(open('$HERE/reward_selected.json'))['selected'])")
RW=""; [ "$SEL" = "wccip0" ] && RW="--w_ccip 0"
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
cd $T/rebuild
st "start reward=$SEL"
for P in s1 s2 s4; do S=${P#s}
  $IL -p train.py --task_env --no_residual --dr_scale 1.0 --num_envs 2048 --headless --l0_std_fix --logger tensorboard \
    --seed $S --accum_obs --resume ${CK[$P]} --resume_pad_obs --max_iterations 500 $RW \
    --run_name ec_main_$P --log_root $O/logs < /dev/null > $O/train_$P.log 2>&1 &
  sleep 60
done
wait
st "TRAIN DONE"
EV="--paired_eval --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale 1.0 --seed 1000"
for P in s1 s2 s4; do
  flock $LOCK $IL -p play.py --policy ${CK[$P]} --no_residual $EV --arm_name L0_$P --out-json $O/val/L0_${P}_s1000.json < /dev/null > $O/val/L0_${P}_s1000.log 2>&1
  D=$(ls -d $O/logs/drone_airdrop_ppo/*_ec_main_$P | tail -1)
  for C in 1100 1200 1300 1400 1500; do
    flock $LOCK $IL -p play.py --policy $D/model_$C.pt --accum_obs --no_residual $EV --arm_name FT_${P}_i$C \
      --out-json $O/val/FT_${P}_i${C}_s1000.json < /dev/null > $O/val/FT_${P}_i${C}_s1000.log 2>&1
  done
done
st "VAL DONE"
