#!/bin/bash
# exp_086 (G-3): payload mass / observation noise / target distance, evaluation only (no training, no refit).
# Template: paper/data/pair/pair_run.sh (flock on out/gpu.lock, wait_gpu >= 4.5 GiB free, hang watchdog).
# Overrides go through isaac_lab/_var10_run.py (KEY=VAL on the env cfg); the repository code is not edited.
# usage: g3_run.sh regr | dry | main
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; G=$R/out/g3; IL=$R/il.sh; ST=$G/status; LOCK=$R/out/gpu.lock
mkdir -p $G/eval $G/dry $G/regr; cd $T/rebuild
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
NEW="6000 7000 8000"; L0S="s1 s2 s4"
CONDS="m0.05 m0.075 m0.15 m0.2 n0 n2 n4 d14-18 d22-26 d26-30"
st() { echo "$*" >> $ST; }
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; st "wait GPU free=$((t-u)) MiB $(date +%T)"; sleep 30; done; }
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
okjson() { python3 -c 'import json,sys; assert len(json.load(open(sys.argv[1]))["episodes"]["landed"])==int(sys.argv[2])' "$1" "$2" 2>/dev/null; }
once() {  # FILE EPISODES SCRIPT ARGS...
  local f=$1 ep=$2 n=$(basename "$1" .json); shift 2
  wait_gpu; st "=== $(date +%T) $n"; local t0=$(date +%s) tj=""
  flock $LOCK $IL -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 2
    if [ -z "$tj" ] && [ -s "$f" ] && okjson "$f" $ep; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "HANG-KILL $n (JSON ok)"; break; fi
    if [ -z "$tj" ] && [ $(( $(date +%s) - t0 )) -gt 1800 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "TIMEOUT-KILL $n"; break; fi
  done
  wait $pid 2>/dev/null
  okjson "$f" $ep && { st "done $n $(( $(date +%s) - t0 )) s"; return 0; }
  st "FAIL $n"; mv -f "$f" "$f.bad" 2>/dev/null; cp -f "${f%.json}.log" "${f%.json}.log.bad" 2>/dev/null; return 1
}
run() {  # one retry, both outcomes logged in status
  [ -s "$1" ] && return; once "$@" || { st "RETRY $(basename "$1" .json)"; once "$@" || st "GAVE-UP $(basename "$1" .json)"; }
}
cond() {  # CONDITION -> OV (cfg overrides), MD (marker distance). Everything not named keeps its trained value.
  OV=(); MD="18 22"
  case $1 in
    base) ;;
    m*) local m=${1#m} tw; tw=$(python3 -c "print(2.09*1.8955/(1.7955+$m))")   # max thrust stays 2.09 x 1.8955 kg x g
        OV=(payload_phys_mass=$m asset.payload_mass=$m asset.thrust_to_weight_unloaded=$tw) ;;
    n0) OV=(dyn_dr.obs_noise_std=1e-9 dyn_dr.obs_bias_std=1e-9 dyn_dr.vel_noise_mps=1e-9 dyn_dr.vel_bias_mps=1e-9) ;;
    n2) OV=(dyn_dr.obs_noise_std=0.02 dyn_dr.obs_bias_std=0.002 dyn_dr.vel_noise_mps=0.1 dyn_dr.vel_bias_mps=0.1) ;;
    n4) OV=(dyn_dr.obs_noise_std=0.04 dyn_dr.obs_bias_std=0.004 dyn_dr.vel_noise_mps=0.2 dyn_dr.vel_bias_mps=0.2) ;;
    d*) MD="${1#d}"; MD="${MD/-/ }" ;;
    *) echo "unknown condition $1"; exit 1 ;;
  esac
}
ev() {  # DIR ARM(L0|HAND) POLICY COND EVALSEED EPISODES [WRAPPER]
  local d=$1 a=$2 l=$3 c=$4 s=$5 ep=$6 w=${7:-_var10_run.py}; cond $c
  local arm=(--no_residual); [ $a = HAND ] && arm=(--sl_residual $T/abl9/fit/$l/mlp_gi.pt)
  run $G/$d/${a}_${l}_${c}_s$s.json $ep $w play.py ${OV[@]+"${OV[@]}"} -- --policy ${CK[$l]} --paired_eval --dr_scale 1.0 \
      --marker_dist $MD --seed $s "${arm[@]}" --arm_name ${a}_$l
}
case ${1:-} in
  regr)  # trained condition, no override: must equal out/m4/eval episode by episode
    run $G/regr/PLAIN_L0_s1_base_s6000.json 200 play.py --policy ${CK[s1]} --paired_eval --dr_scale 1.0 --marker_dist 18 22 --seed 6000 --no_residual --arm_name L0_s1
    ev regr L0 s1 base 6000 200; ev regr HAND s1 base 6000 200 ;;
  dry)   # 20 episodes, override readback from PhysX and from the observation stream (g3_probe.py)
    for c in base m0.2 n4 d26-30; do ev dry HAND s1 $c 6000 20 $G/g3_probe.py; done ;;
  main)
    for c in $CONDS; do for s in $NEW; do for l in $L0S; do for a in L0 HAND; do ev eval $a $l $c $s 200; done; done; done; done ;;
  *) echo "usage: g3_run.sh regr|dry|main"; exit 1 ;;
esac
st "$1 DONE $(date +%F\ %T)"
