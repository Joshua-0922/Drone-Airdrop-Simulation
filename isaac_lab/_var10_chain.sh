#!/bin/bash
# exp_060: L0 variants (training DR strength C*, simulation fidelity B*), one training seed each.
# Train (reference command of exp_049 = _l0_s2r_run.sh + --l0_std_fix, 1000 iterations, model_final.pt;
# only the ablated item changes), then for every finished L0, on the FULL model:
#   dump x2 (DR 1.0) -> RMR fit -> paired eval L0 / L0 + RMR at DR {1.0, 0, 0.5, 1.5} x seeds {3000,4000,5000} x 200,
#   plus L0 alone in its own training environment (OWN_*), plus the wind self-compensation k (/tmp/k.py).
# Everything under $ROOT (default /tmp/var10); existing outputs are skipped, so it can be restarted any time.
#   bash _var10_chain.sh          training queue ($PAR at a time) + eval worker, both in the background
#   bash _var10_chain.sh train    training queue only        bash _var10_chain.sh eval    eval worker only
#   dry run: ROOT=/tmp/var10/dry IT=3 NE=64 PAR=1 LOGGER=tensorboard ORDER="B2" bash _var10_chain.sh train
#   seed-2 rerun of one variant: SEED=2 ORDER=B1 bash _var10_chain.sh
set -u
IL=/workspace/isaaclab/isaaclab.sh
ROOT=${ROOT:-/tmp/var10}; IT=${IT:-1000}; NE=${NE:-2048}; PAR=${PAR:-2}; SEED=${SEED:-1}; LOGGER=${LOGGER:-wandb}
ORDER=${ORDER:-"C0 C05 C15 B1 B3 B4a B2 B4b"}   # priority order
EP=${EP:-1500}; EPISODES=${EPISODES:-200}; SEEDS=${SEEDS:-"3000 4000 5000"}; DRS=${DRS:-"1.0 0 0.5 1.5"}
mkdir -p $ROOT; cd /tmp/rebuild
st() { echo "$(date +%F_%T) $*" >> $ROOT/status; }

# variant -> FLAGS (CLI flags that exist in both train.py and play.py), SETS (cfg overrides via _var10_run.py), DR (own scale)
variant() {
  FLAGS=""; SETS=""; DR=1.0
  case $1 in
    REF) ;;   # unmodified reference (dry-run probe only)
    C0) DR=0;; C05) DR=0.5;; C15) DR=1.5;;
    B1) FLAGS="--controller p";;   # P velocity loop; the flag also sets controller.motor_model=False (legacy plant)
    B2) SETS="controller.motor_model=False";;   # PX4 PID kept; no mixer / per-rotor saturation / rotor lag
    B3) SETS="dyn_dr.cmd_delay_max_s=0.0 dyn_dr.obs_delay_max_s=0.0 dyn_dr.detect_delay_range_s=(0.0,0.0) model_err.release_delay_model=gaussian model_err.release_delay_mean=0.0 model_err.release_delay_std=0.0";;
    B4a) SETS="model_err.wind_gust_model=none";;   # mean wind only
    B4b) SETS="model_err.wind_speed_max=0.0 model_err.wind_gust_model=none";;   # no wind
    *) echo "unknown variant $1"; exit 2;;
  esac
}
ck() { ls $ROOT/logs/drone_airdrop_ppo/*_var10_${1}_s$SEED/model_final.pt 2>/dev/null | tail -1; }
gpuwait() { while [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -gt 18000 ]; do sleep 60; done; }

train() {
  local V=$1 L=$ROOT/train_${1}_s$SEED.log; variant $V
  st "TRAIN START $V s$SEED flags[--dr_scale $DR $FLAGS] sets[$SETS] gpu_mib=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)"
  $IL -p _var10_run.py train.py $SETS -- --task_env --no_residual --dr_scale $DR --num_envs $NE \
    --max_iterations $IT --seed $SEED --headless --run_name var10_${V}_s$SEED --log_root $ROOT/logs --l0_std_fix \
    --logger $LOGGER $FLAGS > $L 2>&1
  local m
  m=$(grep -a "Episode_Termination/success\|Episode_Metric/release_rate\|Mean action noise std\|Mean reward" $L | tail -4 | tr -s ' ' | tr '\n' ';')
  [ -n "$(ck $V)" ] && st "TRAIN DONE $V s$SEED wandb=$(grep -a -o 'runs/[a-z0-9]*' $L | head -1) last:$m" || st "TRAIN FAIL $V s$SEED (no model_final.pt) last:$m"
}

run() { local f=$1; shift; [ -s "$f" ] && return; echo "=== $(date +%T) $f"; "$@" --out-json $f > ${f%.json}.log 2>&1 || st "FAIL $f"; }

pipeline() {
  local V=$1 CK=$2 T=${1}_s$SEED; local D=$ROOT/$T; mkdir -p $D/eval; variant $V
  st "PIPE START $T $CK"
  for P in "a 1000" "b 2000"; do set -- $P   # full model, DR 1.0 = the environment the residual is used in
    [ -s $D/dump_$1.npz ] || $IL -p play.py --policy $CK --no_residual --paired_eval --unpaired --headless --num_envs 256 --episodes $EP \
      --marker_dist 18 22 --dr_scale 1.0 --seed $2 --dump_sl $D/dump_$1.npz --arm_name dump_$T --out-json $D/dump_$1.json > $D/dump_$1.log 2>&1 || st "FAIL dump $T $1"
  done
  [ -s $D/k.txt ] || /workspace/isaaclab/_isaac_sim/python.sh /tmp/k.py $D/dump_a.npz $D/dump_b.npz > $D/k.txt 2>&1
  [ -s $D/rmr.pt ] || $IL -p _fit_sl_residual.py $D/dump_a.npz $D/dump_b.npz --label miss --gi --export_arm tilt --export $D/rmr.pt > $D/fit.log 2>&1 || st "FAIL fit $T"
  local B="--policy $CK --paired_eval --headless --episodes $EPISODES --num_envs $EPISODES --marker_dist 18 22"
  for E in $DRS; do for S in $SEEDS; do
    run $D/eval/L0_${T}_dr${E}_s$S.json $IL -p play.py $B --dr_scale $E --seed $S --no_residual --arm_name L0_$T
    [ -s $D/rmr.pt ] && run $D/eval/RMR_${T}_dr${E}_s$S.json $IL -p play.py $B --dr_scale $E --seed $S --sl_residual $D/rmr.pt --arm_name RMR_$T
  done; done
  # L0 alone in its own training environment (for C* this is the diagonal cell above, not repeated)
  if [ -n "$FLAGS$SETS" ]; then for S in $SEEDS; do
    run $D/eval/OWN_${T}_dr${DR}_s$S.json $IL -p _var10_run.py play.py $SETS -- $B --dr_scale $DR --seed $S --no_residual --arm_name OWN_$T $FLAGS
  done; fi
  st "PIPE DONE $T"; touch $D/DONE
}

case ${1:-all} in
  train)
    for V in $ORDER; do
      [ -n "$(ck $V)" ] && { st "TRAIN SKIP $V s$SEED (checkpoint exists)"; continue; }
      while [ "$(jobs -rp | wc -l)" -ge $PAR ]; do sleep 30; done
      gpuwait; train $V & sleep 90   # stagger Kit startup
    done; wait; st "TRAIN QUEUE DONE s$SEED [$ORDER]";;
  eval)
    while :; do
      left=0
      for V in $ORDER; do
        [ -e $ROOT/${V}_s$SEED/DONE ] && continue
        CK=$(ck $V); [ -n "$CK" ] && pipeline $V $CK >> $ROOT/eval_chain.log 2>&1 || left=1
      done
      [ $left = 0 ] && break
      grep -q "TRAIN QUEUE DONE s$SEED \[$ORDER\]" $ROOT/status 2>/dev/null && [ -z "$(pgrep -f 'train.py')" ] && { st "EVAL: some variants have no checkpoint"; break; }
      sleep 120
    done; st "EVAL WORKER DONE s$SEED [$ORDER]";;
  all) bash $0 train & bash $0 eval & wait; st "ALL DONE s$SEED [$ORDER]";;
esac
