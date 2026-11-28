#!/bin/bash
# exp_058: part ablations of the main method L0 + RMR (running-mean residual). DR 1.0, 18-22 m, no EMA,
# 3 L0 x eval seeds 3000/4000/5000 x 200 episodes. Outputs under /tmp/abl10; existing outputs are skipped.
#   bash _abl10_chain.sh            fits (sequential), then two eval workers in parallel
#   bash _abl10_chain.sh ev W       eval worker W (0|1): runs every second eval job
#   TS=s1 SEEDS=3000 ARMS="GATE" bash _abl10_chain.sh ev   dry run of a subset
set -u
IL=/workspace/isaaclab/isaaclab.sh; O=/tmp/abl10; mkdir -p $O/eval $O/fit; cd /tmp/rebuild
TS=${TS:-"s1 s2 s4"}; SEEDS=${SEEDS:-"3000 4000 5000"}
ARMS=${ARMS:-"DRIFT_g1 DRIFT_g0.5 N30_k0 N30_k1 N30_k2 N100_k0 N100_k1 N100_k2 N300 N1000 N100u OBS NOGI H64 H256 SEED1 SEED2 GATE OBSPATH"}
declare -A CK=( [s1]=$(ls -d /tmp/l0_s2r7/logs/drone_bombard_ppo/*_s1)/model_1000.pt [s2]=$(ls -d /tmp/l0_s2r7/logs/drone_bombard_ppo/*_s2)/model_1000.pt [s4]=$(ls -d /tmp/l0_s2r7b/logs/drone_bombard_ppo/*_s4)/model_final.pt )
st() { echo "$*" >> $O/status; }
frames() { grep -oP '^train \K[0-9]+' "$1"; }   # training frames printed by _fit_sl_residual.py

fit() {  # fit OUT.pt fitter-args...   (always: both dumps, --export OUT)
  local out=$1 t=$2; shift 2; [ -s $out ] && return
  st "=== $(date +%T) fit $out $*"
  $IL -p _fit_sl_residual.py /tmp/grus8/$t/v2_s1a.npz /tmp/grus8/$t/v2_s1b.npz "$@" --export $out > ${out%.pt}.log 2>&1 || st "FAIL fit $out"
}
fitN() {  # fitN OUT.pt T N SEED : --train_ep N with the number of minibatch updates matched to the full 300-epoch fit
  local out=$1 t=$2 n=$3 k=$4; [ -s $out ] && return
  local probe=${out%.pt}.probe
  $IL -p _fit_sl_residual.py /tmp/grus8/$t/v2_s1a.npz /tmp/grus8/$t/v2_s1b.npz --label miss --gi --train_ep $n --seed $k --epochs 1 > $probe 2>&1
  local fa=$(frames /tmp/abl9/fit/$t/mlp_gi.log) fn=$(frames $probe)
  # updates per epoch = ceil(frames/4096); target = 300 epochs of the full-data fit
  local ep=$(( (300 * ((fa + 4095) / 4096) + (fn + 4095) / 4096 / 2) / ((fn + 4095) / 4096) ))
  st "matched N=$n k=$k $t: frames $fn vs $fa -> epochs $ep ($(( ep * ((fn + 4095) / 4096) )) vs $(( 300 * ((fa + 4095) / 4096) )) updates)"
  fit $out $t --label miss --gi --export_arm tilt --train_ep $n --seed $k --epochs $ep
}

J=0
ev() {  # ev ARM T MODEL extra play.py args...
  local arm=$1 t=$2 m=$3; shift 3
  [[ " $ARMS " == *" $arm "* ]] || return
  for s in $SEEDS; do
    J=$((J + 1)); [ -n "${W:-}" ] && [ $((J % 2)) != $W ] && continue
    local f=$O/eval/${arm}_${t}_s$s.json; [ -s $f ] && continue
    [ -s $m ] || { st "MISSING model $m for $f"; continue; }
    echo "=== $(date +%T) $f"
    $IL -p play.py --policy ${CK[$t]} --paired_eval --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale 1.0 --seed $s \
      --sl_residual $m --arm_name ${arm}_$t "$@" --out-json $f > ${f%.json}.log 2>&1 || st "FAIL $f"
  done
}

if [ "${1:-}" != ev ]; then
  for t in $TS; do F=$O/fit/$t; mkdir -p $F
    fit $F/drift.pt $t --label drift --gi --export_arm tilt
    for k in 0 1 2; do for n in 30 100; do fitN $F/N${n}_k$k.pt $t $n $k; done; done
    fitN $F/N300.pt $t 300 0; fitN $F/N1000.pt $t 1000 0
    fit $F/N100u.pt $t --label miss --gi --export_arm tilt --train_ep 100          # unmatched: 300 epochs
    fit $F/nogi.pt $t --label miss --export_arm tilt                               # 10 running means, no mean acceleration
    fit $F/h64.pt $t --label miss --gi --export_arm tilt --hidden 64
    fit $F/h256.pt $t --label miss --gi --export_arm tilt --hidden 256
    fit $F/seed1.pt $t --label miss --gi --export_arm tilt --seed 1
    fit $F/seed2.pt $t --label miss --gi --export_arm tilt --seed 2
  done
  st "FITS DONE $(date +%T)"
  bash $0 ev 0 & bash $0 ev 1 & wait
  st "ALL DONE $(date +%F_%T)"; exit
fi
W=${2:-}
for t in $TS; do F=$O/fit/$t; R=/tmp/abl9/fit/$t
  ev GATE $t $R/mlp_gi.pt --residual_path gate
  ev OBSPATH $t $R/mlp_gi.pt --residual_path obs
  ev DRIFT_g1 $t $F/drift.pt; ev DRIFT_g0.5 $t $F/drift.pt --sl_gain 0.5
  ev OBS $t $R/mlp_obs.pt; ev NOGI $t $F/nogi.pt
  for k in 0 1 2; do for n in 30 100; do ev N${n}_k$k $t $F/N${n}_k$k.pt; done; done
  ev N300 $t $F/N300.pt; ev N1000 $t $F/N1000.pt; ev N100u $t $F/N100u.pt
  ev SEED1 $t $F/seed1.pt; ev SEED2 $t $F/seed2.pt
  ev H64 $t $F/h64.pt; ev H256 $t $F/h256.pt
done
st "worker ${W:-all} DONE $(date +%T)"
