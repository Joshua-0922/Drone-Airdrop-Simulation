#!/bin/bash
# M4 (advisor memo r1, blind spot 6): re-evaluate the main-table learned arms on FRESH eval seeds {6000,7000,8000}
# (never used for method selection) and re-run the old seeds {3000,4000,5000} on this machine.
# Conditions = final_tables_v7 Table V: DR 1.0, marker_dist 18-22, 200 episodes, --paired_eval.
# Arms: L0 (--no_residual), L0+RMR (abl9/fit/<s>/mlp_gi.pt, = HAND_* of exp_056), L0+GRU (grus8/<s>/res_gru_S.pt, no EMA, = exp_059).
# One Isaac process at a time; each launch waits until >= 4.5 GiB GPU memory is free (other sessions train on this GPU).
# usage: m4_run.sh dry | main | gru
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/m4/eval; IL=$R/il.sh; cd $T/rebuild
NOTE=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/notes/experiments/exp_065_m4eval_m4_fresh_eval_seeds.md
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_bombard_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_bombard_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_bombard_ppo/*_s4)/model_final.pt )
M="--dr_scale 1.0 --marker_dist 18 22"
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; echo "wait GPU free=$((t-u)) MiB $(date +%T)" >> $R/out/m4/status; sleep 60; done; }
progress() {  # append one line per finished eval to the exp note (survives interruption)
  python3 - "$1" "$2" "$NOTE" <<'PY'
import json, statistics, sys, os, time
f, dt, note = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    ep = json.load(open(f))["episodes"]; land = [bool(x) for x in ep["landed"]]
    e = sorted(x for x, l in zip(ep["release_impact_err"], land) if l)
    q = lambda p: e[int(p * (len(e) - 1))] + (e[min(int(p * (len(e) - 1)) + 1, len(e) - 1)] - e[int(p * (len(e) - 1))]) * (p * (len(e) - 1) % 1)
    s = f"landed {sum(land)}/{len(land)}, CEP50 {q(0.5):.3f}, CEP90 {q(0.9):.3f}"
except Exception as x:
    s = f"FAILED ({x})"
line = f"- {time.strftime('%H:%M:%S')} `{os.path.basename(f)}`: {s}, {dt} s\n"
open(note, "a").write(line); print(line, end="")
PY
}
run() {  # NAME EPISODES SEED L0SEED ARMFLAGS...
  local n=$1 ep=$2 s=$3 l=$4; shift 4; local f=$O/$n.json; [ -s "$f" ] && return
  wait_gpu; echo "=== $(date +%T) $n" >> $R/out/m4/status; local t0=$(date +%s)
  $IL -p play.py --policy ${CK[$l]} --paired_eval $M --seed $s --headless --episodes $ep --num_envs $ep --out-json "$f" "$@" \
     < /dev/null > "${f%.json}.log" 2>&1 || echo "FAIL $f" >> $R/out/m4/status
  progress "$f" $(( $(date +%s) - t0 ))
}
arms() {  # SEED L0SEED  -> L0 and RMR
  run L0_$2_dr1.0_s$1 200 $1 $2 --no_residual --arm_name L0_$2
  run HAND_$2_dr1.0_s$1 200 $1 $2 --sl_residual $T/abl9/fit/$2/mlp_gi.pt --arm_name HAND_$2
}
case ${1:-main} in
  dry) run DRY_L0_s1_s6000 50 6000 s1 --no_residual --arm_name L0_s1
       run DRY_HAND_s1_s6000 50 6000 s1 --sl_residual $T/abl9/fit/s1/mlp_gi.pt --arm_name HAND_s1 ;;
  main) for S in 6000 7000 8000 3000 4000 5000; do for L in s1 s2 s4; do arms $S $L; done; done ;;
  gru) for S in 6000 7000 8000 3000 4000 5000; do for L in s1 s2 s4; do
         run GRU_${L}_dr1.0_s$S 200 $S $L --sl_residual $T/grus8/$L/res_gru_S.pt --arm_name GRU_$L; done; done ;;
esac
echo "$1 DONE $(date +%T)" >> $R/out/m4/status
