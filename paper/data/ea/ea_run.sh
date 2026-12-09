#!/bin/bash
# exp_079 (E-A): predictor-error label residual vs proposed label. Local RTX 5070 Ti, native Isaac (il.sh).
#   regr : old code (git e4cb5c1, out/ea/regr/oldcode) vs new code, same small dump -> compare keys (ea_check.py regr)
#   dry  : small dump with the new fields (policy s1), short fits, 50-episode evals on validation seed 1000
#   dump : 3 policies x collection seeds 1000/2000 x 1500 episodes, 256 envs (= original RMR dumps, _grus_s2r.sh)
#   fit  : A0 = --label miss, A1 = --label prederr (both --gi --export_arm tilt, fit seed 0, 300 epochs)
#   eval : L0, A0, A1, A2 (A1 model, --residual_path gate), R (original abl9 model) x seeds 6000/7000/8000 x 200
# One Isaac process at a time (flock out/gpu.lock, shared with other sessions). Existing outputs are skipped.
# usage: ea_run.sh regr|dry|dump|fit|eval
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ea; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O/dump $O/fit $O/eval $O/regr $O/dry
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
M="--dr_scale 1.0 --marker_dist 18 22"
st() { echo "$(date +%F_%T) $*" >> $O/status; }
isaac() {  # LOG DIR args... : one Isaac launch under the shared GPU lock
  local log=$1 dir=$2; shift 2
  ( cd $dir && flock $LOCK $IL -p "$@" < /dev/null > "$log" 2>&1 ) || { st "FAIL $log"; return 1; }
}
dump() {  # OUT.npz CODE_DIR POLICY SEED ENVS EPISODES
  local f=$1; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  isaac "${f%.npz}.log" $2 play.py --policy ${CK[$3]} --no_residual --paired_eval --unpaired --headless \
    --num_envs $5 --episodes $6 $M --seed $4 --dump_sl "$f" --arm_name dump_$3 --out-json "${f%.npz}.json"
  st "dump $f $(( $(date +%s) - t0 )) s"
}
fit() {  # OUT.pt POLICY LABEL [extra]
  local f=$1 p=$2 l=$3; shift 3; [ -s "$f" ] && { st "SKIP $f"; return; }
  ( cd $T/rebuild && flock $LOCK $IL -p _fit_sl_residual.py $O/dump/$p/v3_s1a.npz $O/dump/$p/v3_s1b.npz \
      --label $l --gi --export_arm tilt --export "$f" "$@" < /dev/null > "${f%.pt}.log" 2>&1 ) || st "FAIL fit $f"
  st "fit $f"
}
ev() {  # NAME POLICY SEED EPISODES ARGS...
  local n=$1 p=$2 s=$3 ep=$4; shift 4; local f=$O/eval/$n.json; [ -s "$f" ] && { st "SKIP $f"; return; }
  local t0=$(date +%s)
  isaac "${f%.json}.log" $T/rebuild play.py --policy ${CK[$p]} --paired_eval $M --seed $s --headless \
    --episodes $ep --num_envs $ep --out-json "$f" "$@"
  st "eval $n $(( $(date +%s) - t0 )) s"
}
MODE=${1:-}
case $MODE in
  regr)
    dump $O/regr/old_s1.npz $O/regr/oldcode/isaac_lab s1 1000 32 40
    dump $O/regr/new_s1.npz $T/rebuild s1 1000 32 40 ;;
  dry)
    mkdir -p $O/dump/dry
    dump $O/dump/dry/v3_s1a.npz $T/rebuild s1 1000 64 128
    dump $O/dump/dry/v3_s1b.npz $T/rebuild s1 2000 64 128
    # paired + --scenario_sync: the JSON carries the harness's own latched pred_nom_* / miss_* per slot
    [ -s $O/dry/sync_s1.npz ] || isaac $O/dry/sync_s1.log $T/rebuild play.py --policy ${CK[s1]} --no_residual --paired_eval \
      --scenario_sync --headless --num_envs 64 --episodes 64 $M --seed 1000 --dump_sl $O/dry/sync_s1.npz --arm_name sync_s1 \
      --out-json $O/dry/sync_s1.json
    fit $O/dry/A0_s1.pt dry miss --epochs 5
    fit $O/dry/A1_s1.pt dry prederr --epochs 5
    for A in "A0 --sl_residual $O/dry/A0_s1.pt" "A1 --sl_residual $O/dry/A1_s1.pt" "A2 --sl_residual $O/dry/A1_s1.pt --residual_path gate"; do
      set -- $A; n=$1; shift
      ev ../dry/DRY_${n}_s1_s1000 s1 1000 50 "$@" --arm_name ${n}_s1
    done ;;
  dump)
    for P in s1 s2 s4; do mkdir -p $O/dump/$P
      dump $O/dump/$P/v3_s1a.npz $T/rebuild $P 1000 256 1500
      dump $O/dump/$P/v3_s1b.npz $T/rebuild $P 2000 256 1500
    done ;;
  fit)
    for P in s1 s2 s4; do mkdir -p $O/fit/$P
      fit $O/fit/$P/A0.pt $P miss
      fit $O/fit/$P/A1.pt $P prederr
    done ;;
  eval)
    for S in 6000 7000 8000; do for P in s1 s2 s4; do
      ev L0_${P}_s$S $P $S 200 --no_residual --arm_name L0_$P
      ev A0_${P}_s$S $P $S 200 --sl_residual $O/fit/$P/A0.pt --arm_name A0_$P
      ev A1_${P}_s$S $P $S 200 --sl_residual $O/fit/$P/A1.pt --arm_name A1_$P
      ev A2_${P}_s$S $P $S 200 --sl_residual $O/fit/$P/A1.pt --residual_path gate --arm_name A2_$P
      ev R_${P}_s$S $P $S 200 --sl_residual $T/abl9/fit/$P/mlp_gi.pt --arm_name R_$P
    done; done ;;
  *) echo "usage: $0 regr|dry|dump|fit|eval"; exit 2 ;;
esac
st "$MODE DONE"
