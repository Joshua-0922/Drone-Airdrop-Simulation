#!/bin/bash
# exp_085 section 4 (G-1b): fixed-frame (approach) +0.3 m constants in full and wind-off conditions (synced), and the
# proposal-label regressor A0 at gains 1.15 / 1.3 on the E-A sample (non-synced). Evaluation only.
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/g1b; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O/eval
st() { echo "$(date +%F_%T) $*" >> $O/status; }
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
M="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --headless --episodes 200 --num_envs 200"
NW="--model_err_set wind_err_scale=0"
ev() {
  local f=$1 p=$2 s=$3; shift 3; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy $p $M --seed $s --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) \
    || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
st start
for S in 6000 7000 8000; do for P in s1 s2 s4; do
  F="--scenario_sync --const_residual_frame approach"
  ev $O/eval/Fap_${P}_s$S.json ${CK[$P]} $S $F --const_residual 0.3 0 --arm_name Fap_$P
  ev $O/eval/Flp_${P}_s$S.json ${CK[$P]} $S $F --const_residual 0 0.3 --arm_name Flp_$P
  ev $O/eval/Nap_${P}_s$S.json ${CK[$P]} $S $F $NW --const_residual 0.3 0 --arm_name Nap_$P
  ev $O/eval/Nlp_${P}_s$S.json ${CK[$P]} $S $F $NW --const_residual 0 0.3 --arm_name Nlp_$P
  for G in 1.15 1.3; do
    ev $O/eval/A0g${G}_${P}_s$S.json ${CK[$P]} $S --sl_residual $R/out/ea/fit/$P/A0.pt --sl_gain $G --arm_name A0g${G}_$P
  done
done; done
st "ALL DONE"
