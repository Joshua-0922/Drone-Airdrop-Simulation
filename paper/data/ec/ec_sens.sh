#!/bin/bash
# exp_083 post-hoc (advisor E-C review instruction 1): FT policy 2 at the 400-update checkpoint (model_1400) on the
# E-A sample (non-synced), seeds 6000-8000 x 200, for the R - FT sensitivity. Not a selection; verdict unchanged.
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ec; IL=$R/il.sh; LOCK=$R/out/gpu.lock
C=$(ls -d $O/main/logs/drone_airdrop_ppo/*_ec_main_s2 | tail -1)/model_1400.pt
M="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --headless --episodes 200 --num_envs 200"
cd $T/rebuild
for S in 6000 7000 8000; do f=$O/evaln/FT1400_s2_s$S.json; [ -s $f ] && continue
  flock $LOCK $IL -p play.py --policy $C $M --seed $S --accum_obs --no_residual --arm_name FT1400_s2 --out-json $f \
    < /dev/null > ${f%.json}.log 2>&1 || echo "$(date +%F_%T) FAIL $f" >> $O/status
  echo "$(date +%F_%T) sens $(basename $f)" >> $O/status
done
echo "$(date +%F_%T) SENS DONE" >> $O/status
