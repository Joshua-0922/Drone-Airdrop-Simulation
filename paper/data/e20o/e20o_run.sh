#!/bin/bash
# E20o (exp_073): wind-aware lateral-steering rule arm under the policy's observation (--state_source observed
# --wind_est_state observed), k and wind low-pass tau re-selected at seed 1000 under that condition (pre-registered
# rule, exp_073 sec. 0.2), then the synchronised sample (--scenario_sync, seeds 6000/7000/8000 x 200).
# Learned arms are reused from paper/data/pair/eval (same seeds, same options).
# Template: paper/data/e20/e20_run.sh (flock on out/gpu.lock, wait_gpu >= 4.5 GiB free, shutdown-hang watchdog:
# JSON parses but the process is alive > 90 s -> kill -9 that eval's process tree only).
# usage: e20o_run.sh regr | ksel | main
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/e20o/eval; IL=$R/il.sh; ST=$R/out/e20o/status; LOCK=$R/out/gpu.lock
mkdir -p $O; cd $T/rebuild_pair
NEW="6000 7000 8000"
st() { echo "$*" >> $ST; }
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; st "wait GPU free=$((t-u)) MiB $(date +%T)"; sleep 30; done; }
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
okjson() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))["episodes"]' "$1" 2>/dev/null; }
run() {  # NAME EPISODES SCRIPT ARGS...
  local n=$1 ep=$2; shift 2; local f=$O/$n.json; [ -s "$f" ] && return
  wait_gpu; st "=== $(date +%T) $n"; local t0=$(date +%s) tj="" started=""
  flock $LOCK $IL -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 3
    if [ -z "$started" ]; then   # time limits count from lock acquisition (first log line)
      if [ -s "${f%.json}.log" ]; then started=1; t0=$(date +%s); else t0=$(date +%s); continue; fi; fi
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
bd() {  # NAME SEED ALT ARMFLAGS...   rule arm, s = 1, 200 episodes
  local n=$1 s=$2 alt=$3; shift 3
  run $n 200 baseline_drop.py "$@" --release_alt $alt --dr_scale 1.0 --marker_dist 18 22 --seed $s
}
OBS="--scenario_sync --state_source observed --wind_est_state observed"
sel() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["sel"][sys.argv[2]][sys.argv[3]])' $R/out/e20o/kt_selected.json "$1" "$2"; }
case ${1:-} in
  regr)  # no new flag: must be episode-identical to paper/data
    bd REGR_T2v1.0_s6000 6000 5.3 --arm argmin --pass_speed 1.0                                              # r1exp T2v1.0 s6000
    bd REGR_E20_WCv1.0_k1_alt5.3_s6000 6000 5.3 --arm windccip --pass_speed 1.0 --scenario_sync --lat_steer_gain 1  # e20 E20_WCv1.0_k1
    bd REGR_SYOB_WCv1.0_s6000 6000 5.3 --arm windccip --pass_speed 1.0 --scenario_sync --state_source observed ;;  # pair SYOB (E6 path)
  ksel)  # k x tau selection, validation seed 1000, synchronised, 5.3 m, observed state + observed estimator
    for v in 1.0 2.5; do
      bd K_WCv${v}_k0_t1.0_s1000 1000 5.3 --arm windccip --pass_speed $v $OBS --wind_lpf_tau 1.0
      for k in 0.5 1 2; do for t in 0.5 1.0 2.0; do
        bd K_WCv${v}_k${k}_t${t}_s1000 1000 5.3 --arm windccip --pass_speed $v $OBS --lat_steer_gain $k --wind_lpf_tau $t
      done; done; done ;;
  main)  # selected (k, tau) per speed, both altitudes
    for S in $NEW; do for a in 5.3 6.1; do for v in 1.0 2.5; do
      k=$(sel WCv$v k); t=$(sel WCv$v tau)
      bd E20o_WCv${v}_k${k}_t${t}_alt${a}_s$S $S $a --arm windccip --pass_speed $v $OBS --lat_steer_gain $k --wind_lpf_tau $t
    done; done; done ;;
  *) echo "unknown mode $1"; exit 1 ;;
esac
st "$1 DONE $(date +%T)"
