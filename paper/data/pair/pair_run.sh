#!/bin/bash
# E5 (exp_070): rule arms and learned arms on the SAME scenarios (--scenario_sync), fresh eval seeds {6000,7000,8000}.
# Run copy: tmp/rebuild_pair (rsync of repo isaac_lab/). Every Isaac launch is serialised by flock on out/gpu.lock.
# Template: out/r2exp/r2_run.sh (wait_gpu >= 4.5 GiB free, hang watchdog: JSON parses but process alive > 90 s -> kill -9).
# usage: pair_run.sh regr | dry | main | e11 | e6
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/pair/eval; IL=$R/il.sh; ST=$R/out/pair/status; LOCK=$R/out/gpu.lock
mkdir -p $O; cd $T/rebuild_pair
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
NEW="6000 7000 8000"; L0S="s1 s2 s4"
st() { echo "$*" >> $ST; }
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; st "wait GPU free=$((t-u)) MiB $(date +%T)"; sleep 30; done; }
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
okjson() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))["episodes"]' "$1" 2>/dev/null; }
run() {  # NAME EPISODES SCRIPT ARGS...
  local n=$1 ep=$2; shift 2; local f=$O/$n.json; [ -s "$f" ] && return
  wait_gpu; st "=== $(date +%T) $n"; local t0=$(date +%s) tj=""
  flock $LOCK $IL -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 3
    if [ -z "$tj" ] && [ -s "$f" ] && okjson "$f"; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "HANG-KILL $n"; break; fi
    if [ -z "$tj" ] && [ $(( $(date +%s) - t0 )) -gt 1800 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "TIMEOUT-KILL $n"; break; fi
  done
  wait $pid 2>/dev/null
  okjson "$f" || { st "FAIL $f"; mv -f "$f" "$f.bad" 2>/dev/null; }
  st "done $n $(( ${tj:-$(date +%s)} - t0 )) s"
}
pl() {  # NAME EP L0SEED EVALSEED ARMFLAGS...   learned arm, s = 1
  local n=$1 ep=$2 l=$3 s=$4; shift 4
  run $n $ep play.py --policy ${CK[$l]} --paired_eval --dr_scale 1.0 --marker_dist 18 22 --seed $s "$@"
}
bd() {  # NAME EP SEED ARMFLAGS...   rule arm, s = 1, release alt 5.3 (manuscript Table V)
  local n=$1 ep=$2 s=$3; shift 3
  run $n $ep baseline_drop.py "$@" --release_alt 5.3 --dr_scale 1.0 --marker_dist 18 22 --seed $s
}
rules() {  # SEED SUFFIX EXTRA...  all rule arms of E5
  local s=$1 x=$2; shift 2
  bd SY_T0${x}_s$s 200 $s --arm hover "$@"
  bd SY_T0fix_r0.3_v0.3${x}_s$s 200 $s --arm hover --hover_radius 0.3 --hover_speed 0.3 "$@"
  for v in 1.0 1.5 2.5; do bd SY_T2v$v${x}_s$s 200 $s --arm argmin --pass_speed $v "$@"; done
  for v in 1.0 1.5 2.5; do bd SY_WCv$v${x}_s$s 200 $s --arm windccip --pass_speed $v "$@"; done
  bd SY_BDv1.0${x}_s$s 200 $s --arm bottledrop --pass_speed 1.0 "$@"
  bd SY_HW${x}_s$s 200 $s --arm hoverwind "$@"
  bd SY_HWfix_r0.5_v0.1${x}_s$s 200 $s --arm hoverwind --hover_radius 0.5 --hover_speed 0.1 "$@"
  for v in 1.0 2.5; do bd SY_NMPCv$v${x}_s$s 200 $s --arm nmpc --pass_speed $v "$@"; done
}
case ${1:-main} in
  regr)  # default behaviour must be bit-identical (no new flag)
    pl REGR_L0_s1_s6000 200 s1 6000 --no_residual --arm_name L0_s1
    bd REGR_T2v1.0_s6000 200 6000 --arm argmin --pass_speed 1.0 ;;
  dry)   # scenario check, 50 episodes, seed 6000
    pl DRY_L0_s1_s6000 50 s1 6000 --no_residual --arm_name L0_s1 --scenario_sync
    pl DRY_L0b_s1_s6000 50 s1 6000 --no_residual --arm_name L0_s1 --scenario_sync
    bd DRY_T2v1.0_s6000 50 6000 --arm argmin --pass_speed 1.0 --scenario_sync
    pl DRY_HAND_s1_s6000 50 s1 6000 --sl_residual $T/abl9/fit/s1/mlp_gi.pt --arm_name HAND_s1 --scenario_sync ;;
  main)
    for S in $NEW; do for L in $L0S; do
      pl SY_L0_${L}_s$S 200 $L $S --no_residual --arm_name L0_$L --scenario_sync
      pl SY_HAND_${L}_s$S 200 $L $S --sl_residual $T/abl9/fit/$L/mlp_gi.pt --arm_name HAND_$L --scenario_sync
    done; done
    for S in $NEW; do rules $S "" --scenario_sync; done ;;
  e11)   # signed landing error (fields come with --scenario_sync); s=1 L0/HAND reuse main. Later --dr_scale wins.
    declare -A TG=( [s1]=0.5 [s2]=0.5 [s4]=0.75 )   # TRUEW gains = exp_066 (r1_run.sh)
    for S in $NEW; do for L in $L0S; do M=$T/abl9/fit/$L/mlp_gi.pt
      pl SY_GATE_${L}_s$S 200 $L $S --sl_residual $M --residual_path gate --arm_name GATE_$L --scenario_sync
      pl SY_OBSPATH_${L}_s$S 200 $L $S --sl_residual $M --residual_path obs --arm_name OBSPATH_$L --scenario_sync
      pl SY_TRUEW_${L}_s$S 200 $L $S --wind_residual_true --wind_gain ${TG[$L]} --arm_name TRUEW_g${TG[$L]}_$L --scenario_sync
      pl SY0_L0_${L}_s$S 200 $L $S --no_residual --arm_name L0_$L --scenario_sync --dr_scale 0
      pl SY0_HAND_${L}_s$S 200 $L $S --sl_residual $M --arm_name HAND_$L --scenario_sync --dr_scale 0
      pl SY0_GATE_${L}_s$S 200 $L $S --sl_residual $M --residual_path gate --arm_name GATE_$L --scenario_sync --dr_scale 0
      pl SY0_OBSPATH_${L}_s$S 200 $L $S --sl_residual $M --residual_path obs --arm_name OBSPATH_$L --scenario_sync --dr_scale 0
      pl SY0_TRUEW_${L}_s$S 200 $L $S --wind_residual_true --wind_gain ${TG[$L]} --arm_name TRUEW_g${TG[$L]}_$L --scenario_sync --dr_scale 0
    done; done ;;
  e6)    # rule arms read the policy's perturbed observation (BaselineController arms; NMPC excluded)
    for S in $NEW; do
      O6="--scenario_sync --state_source observed"
      bd SYOB_T0_s$S 200 $S --arm hover $O6
      bd SYOB_T0fix_r0.3_v0.3_s$S 200 $S --arm hover --hover_radius 0.3 --hover_speed 0.3 $O6
      for v in 1.0 1.5 2.5; do bd SYOB_T2v${v}_s$S 200 $S --arm argmin --pass_speed $v $O6; done
      for v in 1.0 1.5 2.5; do bd SYOB_WCv${v}_s$S 200 $S --arm windccip --pass_speed $v $O6; done
      bd SYOB_BDv1.0_s$S 200 $S --arm bottledrop --pass_speed 1.0 $O6
      bd SYOB_HW_s$S 200 $S --arm hoverwind $O6
      bd SYOB_HWfix_r0.5_v0.1_s$S 200 $S --arm hoverwind --hover_radius 0.5 --hover_speed 0.1 $O6
    done ;;
  *) echo "unknown mode $1" ;;
esac
st "$1 DONE $(date +%T)"
