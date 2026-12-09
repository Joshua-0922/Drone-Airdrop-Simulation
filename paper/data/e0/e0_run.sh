#!/bin/bash
# exp_080 (E-0): scenario-synced evaluations with the release-instant correction fields. Local RTX 5070 Ti, native Isaac.
#   regr : old code (git 19c4b4f, out/e0/regr/oldcode) vs new code, L0 s1 x seed 6000 x 50, --scenario_sync
#   dry  : new code, L0 / OBS / HAND, policy s1, validation seed 1000 x 50
#   main : L0, OBS (RMR obs path), GATE (RMR gate path), HAND (RMR both), A0, A1 (exp_079 models, both)
#          x policies s1 s2 s4 x seeds 6000 7000 8000 x 200 = 54 runs
# One Isaac process at a time (flock out/gpu.lock). Existing outputs are skipped.
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/e0; IL=$R/il.sh; LOCK=$R/out/gpu.lock; EA=$R/out/ea/fit
mkdir -p $O/eval $O/regr $O/dry
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
M="--dr_scale 1.0 --marker_dist 18 22 --scenario_sync"
st() { echo "$(date +%F_%T) $*" >> $O/status; }
ev() {  # OUT.json CODE_DIR POLICY SEED EPISODES ARGS...
  local f=$1 dir=$2 p=$3 s=$4 ep=$5; shift 5; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $dir && flock $LOCK $IL -p play.py --policy ${CK[$p]} --paired_eval $M --seed $s --headless \
      --episodes $ep --num_envs $ep --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
arm() {  # ARM POLICY -> play.py flags
  local M1=$T/abl9/fit/$2/mlp_gi.pt
  case $1 in
    L0) echo "--no_residual --arm_name L0_$2" ;;
    OBS) echo "--sl_residual $M1 --residual_path obs --arm_name OBS_$2" ;;
    GATE) echo "--sl_residual $M1 --residual_path gate --arm_name GATE_$2" ;;
    HAND) echo "--sl_residual $M1 --arm_name HAND_$2" ;;
    A0) echo "--sl_residual $EA/$2/A0.pt --arm_name A0_$2" ;;
    A1) echo "--sl_residual $EA/$2/A1.pt --arm_name A1_$2" ;;
  esac
}
MODE=${1:-}
case $MODE in
  regr)
    ev $O/regr/old_L0_s1_s6000.json $O/regr/oldcode/isaac_lab s1 6000 50 $(arm L0 s1)
    ev $O/regr/new_L0_s1_s6000.json $T/rebuild s1 6000 50 $(arm L0 s1) ;;
  dry)
    for A in L0 OBS HAND; do ev $O/dry/DRY_${A}_s1_s1000.json $T/rebuild s1 1000 50 $(arm $A s1); done ;;
  main)
    for S in 6000 7000 8000; do for P in s1 s2 s4; do for A in L0 OBS GATE HAND A0 A1; do
      ev $O/eval/${A}_${P}_s$S.json $T/rebuild $P $S 200 $(arm $A $P)
    done; done; done ;;
  *) echo "usage: $0 regr|dry|main"; exit 2 ;;
esac
st "$MODE DONE"
