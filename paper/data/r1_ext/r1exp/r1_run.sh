#!/bin/bash
# r1 advisor-review experiments (11_advisor_review_plan_r1.md 4.2/4.3/4.5) on the FRESH eval seeds {6000,7000,8000}.
# Same machine, same run copy and same conditions as out/m4 (exp_065): DR s, marker_dist 18-22, 200 episodes, --paired_eval.
# Reuses m4_run.sh's GPU wait (>= 4.5 GiB free) and per-eval progress line; ONE Isaac process at a time.
# usage: r1_run.sh regr | dry | abl | truew | base | hoverval | hoverfinal | const0 | const
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/r1exp/eval; IL=$R/il.sh; mkdir -p $O; cd $T/rebuild
NOTE=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/notes/experiments/exp_066_r1exp_r1_table3_baselines_constbias.md
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
# constant bias vector per policy (track frame: along, left; m) = mean L0 landing miss, validation seed 1000 dump (const_bias_vec.json)
declare -A CB=( [s1]="-0.0848 0.0236" [s2]="-0.0605 -0.0657" [s4]="-0.0512 -0.0542" )
# true-wind reference gain per policy, chosen on validation seed 1000 (out/windreg/val_tables.md, min CEP50 over g in {0.25,0.5,0.75,1.0})
declare -A TG=( [s1]=0.5 [s2]=0.5 [s4]=0.75 )
NEW="6000 7000 8000"
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; echo "wait GPU free=$((t-u)) MiB $(date +%T)" >> $R/out/r1exp/status; sleep 60; done; }
progress() {  # one line per finished eval, appended to the exp note (survives interruption)
  python3 - "$1" "$2" "$NOTE" <<'PY'
import json, sys, os, time
f, dt, note = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    ep = json.load(open(f))["episodes"]; land = [bool(x) for x in ep["landed"]]
    e = sorted(x for x, l in zip(ep["release_impact_err"], land) if l)
    q = lambda p: e[int(p * (len(e) - 1))] + (e[min(int(p * (len(e) - 1)) + 1, len(e) - 1)] - e[int(p * (len(e) - 1))]) * (p * (len(e) - 1) % 1)
    v = sorted(x for x, l in zip(ep["release_speed_xy"], land) if l)
    s = f"landed {sum(land)}/{len(land)}, CEP50 {q(0.5):.3f}, CEP90 {q(0.9):.3f}, release v_xy med {v[len(v)//2]:.2f}"
except Exception as x:
    s = f"FAILED ({x})"
line = f"- {time.strftime('%H:%M:%S')} `{os.path.basename(f)}`: {s}, {dt} s\n"
open(note, "a").write(line); print(line, end="")
PY
}
run() {  # NAME EPISODES SCRIPT ARGS...   (play.py runs get --policy via the caller)
  local n=$1 ep=$2; shift 2; local f=$O/$n.json; [ -s "$f" ] && return
  wait_gpu; echo "=== $(date +%T) $n" >> $R/out/r1exp/status; local t0=$(date +%s)
  $IL -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 || echo "FAIL $f" >> $R/out/r1exp/status
  progress "$f" $(( $(date +%s) - t0 ))
}
pl() {  # NAME EP L0SEED EVALSEED DR ARMFLAGS...
  local n=$1 ep=$2 l=$3 s=$4 dr=$5; shift 5
  run $n $ep play.py --policy ${CK[$l]} --paired_eval --dr_scale $dr --marker_dist 18 22 --seed $s "$@"
}
bd() {  # NAME SEED ARMFLAGS...   rule baselines, flags as out/run_rule_final.sh / run_ref.sh
  local n=$1 s=$2; shift 2
  run $n 200 baseline_drop.py "$@" --release_alt 5.3 --dr_scale 1.0 --marker_dist 18 22 --seed $s
}
case ${1:-} in
  # default path unchanged by the --const_residual edit: must reproduce out/m4 bit for bit
  regr) pl REGR_L0_s1_dr1.0_s6000 200 s1 6000 1.0 --no_residual --arm_name L0_s1
        pl REGR_HAND_s1_dr1.0_s6000 200 s1 6000 1.0 --sl_residual $T/abl9/fit/s1/mlp_gi.pt --arm_name HAND_s1 ;;
  dry)  pl DRY_CONST_s1_dr1.0_s6000 50 s1 6000 1.0 --const_residual ${CB[s1]} --arm_name CONST_s1 ;;
  # Table III rows (weights unchanged from exp_058 / abl10, eval only)
  abl) for S in $NEW; do for L in s1 s2 s4; do F=$T/abl10/fit/$L; M=$T/abl9/fit/$L
         pl DRIFT_g1_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $F/drift.pt --arm_name DRIFT_g1_$L
         pl DRIFT_g0.5_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $F/drift.pt --sl_gain 0.5 --arm_name DRIFT_g0.5_$L
         pl GATE_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $M/mlp_gi.pt --residual_path gate --arm_name GATE_$L
         pl OBSPATH_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $M/mlp_gi.pt --residual_path obs --arm_name OBSPATH_$L
         pl OBS_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $M/mlp_obs.pt --arm_name OBS_$L
         pl N300_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $F/N300.pt --arm_name N300_$L
         pl N1000_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $F/N1000.pt --arm_name N1000_$L
       done; done ;;
  truew) for S in $NEW; do for L in s1 s2 s4; do
         pl TRUEW_${L}_dr1.0_s$S 200 $L $S 1.0 --wind_residual_true --wind_gain ${TG[$L]} --arm_name TRUEW_g${TG[$L]}_$L
       done; done ;;
  base) for S in $NEW; do
         bd T0_dr1.0_s$S $S --arm hover
         for V in 1.0 1.5 2.5; do bd T2v${V}_dr1.0_s$S $S --arm argmin --pass_speed $V; done
       done ;;
  # hover-rule threshold, validation seed 1000 only (advisor 4.2: speed {0.1,0.2,0.3} x radius {0.3,0.5}, + current 0.8/0.6)
  hoverval) for A in hover hoverwind; do
         bd VAL_${A}_r0.8_v0.6_s1000 1000 --arm $A
         for V in 0.1 0.2 0.3; do for RAD in 0.3 0.5; do bd VAL_${A}_r${RAD}_v${V}_s1000 1000 --arm $A --hover_radius $RAD --hover_speed $V; done; done
       done ;;
  hoverfinal) # chosen on seed 1000 (args: T0_RAD T0_V HW_RAD HW_V); also the unmodified hoverwind for before/after
       for S in $NEW; do
         bd T0fix_r${2}_v${3}_dr1.0_s$S $S --arm hover --hover_radius $2 --hover_speed $3
         bd HWfix_r${4}_v${5}_dr1.0_s$S $S --arm hoverwind --hover_radius $4 --hover_speed $5
         bd HW_dr1.0_s$S $S --arm hoverwind
       done ;;
  # constant-bias row, s = 1 (L0 / RMR references: out/m4/eval) and s = 0 (+ L0 / RMR at s = 0)
  const) for S in $NEW; do for L in s1 s2 s4; do
         pl CONST_${L}_dr1.0_s$S 200 $L $S 1.0 --const_residual ${CB[$L]} --arm_name CONST_$L
       done; done ;;
  const0) for S in $NEW; do for L in s1 s2 s4; do
         pl L0_${L}_dr0_s$S 200 $L $S 0 --no_residual --arm_name L0_$L
         pl HAND_${L}_dr0_s$S 200 $L $S 0 --sl_residual $T/abl9/fit/$L/mlp_gi.pt --arm_name HAND_$L
         pl CONST_${L}_dr0_s$S 200 $L $S 0 --const_residual ${CB[$L]} --arm_name CONST_$L
       done; done ;;
esac
echo "$1 DONE $(date +%T)" >> $R/out/r1exp/status
