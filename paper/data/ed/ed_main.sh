#!/bin/bash
# exp_084 (E-D1) main run (0.9 (5)): policy seeds 1, 2, 4 x 500 updates with the selected std (std_selected.json),
# one after another; then seed 1000 x 200 validation of model_{100..500}.
set -u
source $(cd $(dirname $0) && pwd)/ed_common.sh
O=$R/out/ed/main; mkdir -p $O/val
st() { echo "$(date +%F_%T) $*" >> $O/status; }
SD=$(python3 -c "import json; print(json.load(open('$HERE_ED/std_selected.json'))['selected'])")
cd $T/rebuild
st "start std=$SD"
# sequential, not in parallel: measured 5.4 s/iteration alone vs 16.8 s with two runs at once (ed_std), so one at a
# time finishes sooner (deviation 1 in exp_084).
for P in s1 s2 s4; do S=${P#s}
  $IL -p train.py $TR --seed $S --resume ${CK[$P]} --residual_init_std $SD --max_iterations 500 \
    --run_name ed_main_$P --log_root $O/logs < /dev/null > $O/train_$P.log 2>&1 || st "FAIL train $P"
  st "train $P done"
done
st "TRAIN DONE"
for P in s1 s2 s4; do D=$(ls -d $O/logs/drone_airdrop_ppo/*_ed_main_$P | tail -1)
  for C in 100 200 300 400 500; do
    flock $LOCK $IL -p play.py --policy $D/model_$C.pt $RLEV $VAL --arm_name RL_${P}_i$C \
      --out-json $O/val/RL_${P}_i${C}_s1000.json < /dev/null > $O/val/RL_${P}_i${C}_s1000.log 2>&1 || st "FAIL val $P $C"
  done
done
st "VAL DONE"
