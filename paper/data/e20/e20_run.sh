#!/bin/bash
# E20 + E4p (exp_071): lateral-steering rule arms (--lat_steer_gain) and the 6.1 m rule arms on the synchronised
# sample (--scenario_sync). Learned arms are reused from paper/data/pair/eval (same seeds, same options).
# Run copy: tmp/rebuild_pair (rsync -a --delete of repo isaac_lab/). Every Isaac launch is serialised by flock on
# out/gpu.lock. Template: paper/data/pair/pair_run.sh (wait_gpu >= 4.5 GiB free, shutdown-hang watchdog: JSON parses
# but the process is alive > 90 s -> kill -9 that eval's process tree only).
# usage: e20_run.sh regr | ksel | main | k0 | e4p
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/e20/eval; IL=$R/il.sh; ST=$R/out/e20/status; LOCK=$R/out/gpu.lock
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
kof() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["k"][sys.argv[2]])' $R/out/e20/k_selected.json "$1"; }
case ${1:-} in
  regr)  # no new flag: must be episode-identical to paper/data (r1exp T2v1.0 seed 6000; pair SY_T2v1.0 seed 6000)
    bd REGR_T2v1.0_s6000 6000 5.3 --arm argmin --pass_speed 1.0
    bd REGR_SY_T2v1.0_s6000 6000 5.3 --arm argmin --pass_speed 1.0 --scenario_sync ;;
  ksel)  # gain selection, validation seed 1000, synchronised, 5.3 m
    for v in 1.0 2.5; do
      bd K_T2v${v}_k0_s1000 1000 5.3 --arm argmin --pass_speed $v --scenario_sync
      bd K_WCv${v}_k0_s1000 1000 5.3 --arm windccip --pass_speed $v --scenario_sync
      for k in 0.5 1 2; do
        bd K_T2v${v}_k${k}_s1000 1000 5.3 --arm argmin --pass_speed $v --scenario_sync --lat_steer_gain $k
        bd K_WCv${v}_k${k}_s1000 1000 5.3 --arm windccip --pass_speed $v --scenario_sync --lat_steer_gain $k
      done; done ;;
  main)  # E20 arms with the selected gain, both altitudes
    for S in $NEW; do for a in 5.3 6.1; do for v in 1.0 1.5 2.5; do
      kt=$(kof T2v$v); kw=$(kof WCv$v)
      bd E20_T2v${v}_k${kt}_alt${a}_s$S $S $a --arm argmin --pass_speed $v --scenario_sync --lat_steer_gain $kt
      bd E20_WCv${v}_k${kw}_alt${a}_s$S $S $a --arm windccip --pass_speed $v --scenario_sync --lat_steer_gain $kw
    done; done; done ;;
  k0)    # k = 0 partners at 6.1 m (5.3 m partners are exp_070's SY_T2v*/SY_WCv*)
    for S in $NEW; do for v in 1.0 1.5 2.5; do
      bd SY_T2v${v}_alt6.1_s$S $S 6.1 --arm argmin --pass_speed $v --scenario_sync
      bd SY_WCv${v}_alt6.1_s$S $S 6.1 --arm windccip --pass_speed $v --scenario_sync
    done; done ;;
  e4p)   # 6.1 m rule arms on the synchronised sample (WC 1.0/1.5 come from k0)
    for S in $NEW; do
      bd SY_BDv1.0_alt6.1_s$S $S 6.1 --arm bottledrop --pass_speed 1.0 --scenario_sync
      bd SY_HWfix_r0.5_v0.1_alt6.1_s$S $S 6.1 --arm hoverwind --hover_radius 0.5 --hover_speed 0.1 --scenario_sync
      bd SY_NMPCv1.0_alt6.1_s$S $S 6.1 --arm nmpc --pass_speed 1.0 --scenario_sync
    done ;;
  *) echo "unknown mode $1"; exit 1 ;;
esac
st "$1 DONE $(date +%T)"
