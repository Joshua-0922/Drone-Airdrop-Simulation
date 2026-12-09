#!/bin/bash
# exp_082 (E-E): error-source decomposition at s = 1. Evaluation only. Local, native Isaac.
#   dry  : validation seed 1000 x 50, policy s1, L0 in conditions F W B D N (factor check)
#   main : conditions F W B D N x arms L0, R (abl9 RMR, both paths), A1 (exp_079 predictor-error label)
#          x eval seeds 6000/7000/8000 x 200 x policies s1 s2 s4 = 135 runs, all --scenario_sync
# One Isaac process at a time (flock out/gpu.lock). Existing outputs are skipped.
set -u
HERE=$(cd $(dirname $0) && pwd)
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ee; IL=$R/il.sh; LOCK=$R/out/gpu.lock; F=$R/out/ea/fit
mkdir -p $O/eval $O/dry
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
declare -A CO=( [F]="" [W]="--model_err_set payload_bc_err_scale=0 release_delay_scale=0"
                [B]="--model_err_set wind_err_scale=0 release_delay_scale=0"
                [D]="--model_err_set wind_err_scale=0 payload_bc_err_scale=0"
                [N]="--model_err_set wind_err_scale=0 payload_bc_err_scale=0 release_delay_scale=0"
                [NW]="--model_err_set wind_err_scale=0" )
M="--dr_scale 1.0 --marker_dist 18 22 --scenario_sync"
st() { echo "$(date +%F_%T) $*" >> $O/status; }
ev() {  # OUT.json POLICY SEED EPISODES ARGS...
  local f=$1 p=$2 s=$3 ep=$4; shift 4; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy ${CK[$p]} --paired_eval $M --seed $s --headless \
      --episodes $ep --num_envs $ep --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
arm() {  # ARM POLICY
  case $1 in
    L0) echo "--no_residual" ;;
    R) echo "--sl_residual $T/abl9/fit/$2/mlp_gi.pt" ;;
    A1) echo "--sl_residual $F/$2/A1.pt" ;;
    A0) echo "--sl_residual $F/$2/A0.pt" ;;                       # F only (exp_079 refit = the F condition's own)
    A0c) echo "--sl_residual $O/fit/$3/$2/A0.pt" ;;               # refit on condition $3's dumps
    A1c) echo "--sl_residual $O/fit/$3/$2/A1.pt" ;;
    A3Cc) echo "--sl_residual $O/fit/$3/$2/A1.pt --sl_gain_app $(python3 -c "import json; k=json.load(open('$HERE/k_dump_$3.json'))['$2']; print(k['g_par'], k['g_perp'])")" ;;
  esac
}
dump() {  # COND POLICY SEED -> $O/dump/COND/POLICY/v3_s1{a|b}.npz (E-A dump settings: unpaired, 256 envs, 1500 ep)
  local h=$([ $3 = 1000 ] && echo a || echo b); local f=$O/dump/$1/$2/v3_s1$h.npz; mkdir -p $(dirname $f)
  [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy ${CK[$2]} --no_residual --paired_eval --unpaired --headless \
      --num_envs 256 --episodes 1500 --dr_scale 1.0 --marker_dist 18 22 --seed $3 ${CO[$1]} --dump_sl "$f" \
      --arm_name dump_$1_$2 --out-json "${f%.npz}.json" < /dev/null > "${f%.npz}.log" 2>&1 ) || { st "FAIL $f"; return; }
  st "dump $f $(( $(date +%s) - t0 )) s"
}
fit() {  # COND POLICY LABEL NAME (E-A fit settings: --gi --export_arm tilt, fit seed 0, 300 epochs)
  local f=$O/fit/$1/$2/$4.pt; mkdir -p $(dirname $f); [ -s "$f" ] && { st "SKIP $f"; return; }
  ( cd $T/rebuild && flock $LOCK $IL -p _fit_sl_residual.py $O/dump/$1/$2/v3_s1a.npz $O/dump/$1/$2/v3_s1b.npz \
      --label $3 --gi --export_arm tilt --export "$f" < /dev/null > "${f%.pt}.log" 2>&1 ) || { st "FAIL fit $f"; return; }
  st "fit $f"
}
MODE=${1:-}
case $MODE in
  dry)
    for C in F W B D N; do ev $O/dry/DRY_${C}_L0_s1_s1000.json s1 1000 50 ${CO[$C]} --no_residual --arm_name ${C}_L0_s1; done ;;
  dump)
    for C in NW W; do for P in s1 s2 s4; do for S in 1000 2000; do dump $C $P $S; done; done; done ;;
  fit)
    for C in NW W; do for P in s1 s2 s4; do fit $C $P miss A0; fit $C $P prederr A1; done; done ;;
  main)
    [ -s $HERE/k_dump_W.json ] || { echo "no k_dump_W.json"; exit 2; }
    declare -A EXTRA=( [F]="A0" [NW]="A0c A1c" [W]="A0c A1c A3Cc" [B]="" [D]="" [N]="" )
    for S in 6000 7000 8000; do for P in s1 s2 s4; do for C in F W B D N NW; do for A in L0 R A1 ${EXTRA[$C]}; do
      ev $O/eval/${C}_${A}_${P}_s$S.json $P $S 200 ${CO[$C]} $(arm $A $P $C) --arm_name ${C}_${A}_$P
    done; done; done; done ;;
  *) echo "usage: $0 dry|main"; exit 2 ;;
esac
st "$MODE DONE"
