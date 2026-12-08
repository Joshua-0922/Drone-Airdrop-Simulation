#!/bin/bash
# exp_076 (E20o-x1, E20o-x2): reviewer r4 M1/M2, pre-registered in notes/research/paper_revision/35_advisor_decision_r4.md
# sec. 11.2-11.3 (commit 3cc090b) before any of these runs.
# Code: `git archive 3cc090b isaac_lab` -> $T/rebuild_m1/isaac_lab (baseline_drop.py / baseline_wind.py byte-identical
# to the E20o copy tmp/rebuild_pair). Template: paper/data/e20o/e20o_run.sh (same run/bd functions, same watchdog:
# JSON parses but the process is alive > 90 s -> kill -9 that eval's process tree only).
# usage: m1r4_run.sh regr | ksel | main | dec
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/m1r4/eval; IL=$R/il.sh; ST=$R/out/m1r4/status; LOCK=$R/out/gpu.lock
mkdir -p $O; cd $T/rebuild_m1/isaac_lab
NEW="6000 7000 8000"
st() { echo "$*" >> $ST; }
wait_gpu() { local u t; while :; do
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
sel() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["sel"][sys.argv[2]][sys.argv[3]])' $R/out/m1r4/kt_selected_x1.json "$1" "$2"; }
case ${1:-} in
  regr)  # new code copy must reproduce an existing E20o grid run episode-for-episode
    bd REGR_K_WCv1.0_k1_t2.0_s1000 1000 5.3 --arm windccip --pass_speed 1.0 $OBS --lat_steer_gain 1 --wind_lpf_tau 2.0 ;;
  ksel)  # E20o-x1: 1.0 m/s, k in {0.5,1,2} x tau in {4,8} s, seed 1000, 5.3 m, observed state + observed estimator
    for k in 0.5 1 2; do for t in 4.0 8.0; do
      bd K_WCv1.0_k${k}_t${t}_s1000 1000 5.3 --arm windccip --pass_speed 1.0 $OBS --lat_steer_gain $k --wind_lpf_tau $t
    done; done ;;
  main)  # only if the x1 selection changed: new (k, tau), seeds 6000-8000 x 5.3/6.1 m
    [ "$(python3 -c 'import json; print(json.load(open("'$R'/out/m1r4/kt_selected_x1.json"))["changed"])')" = "True" ] || { st "main: selection unchanged -> no main eval"; exit 0; }
    for S in $NEW; do for a in 5.3 6.1; do
      k=$(sel WCv1.0 k); t=$(sel WCv1.0 tau)   # re-read each time (exp_076: a global t was clobbered once, see notes)
      bd E20o_WCv1.0_k${k}_t${t}_alt${a}_s$S $S $a --arm windccip --pass_speed 1.0 $OBS --lat_steer_gain $k --wind_lpf_tau $t
    done; done ;;
  dec)  # E20o-x2: 2.5 m/s, k 0.5, tau 1.0; approach/release from observation, wind estimator on true state (default)
    for S in $NEW; do for a in 5.3 6.1; do
      bd E20oA_WCv2.5_k0.5_t1.0_alt${a}_s$S $S $a --arm windccip --pass_speed 2.5 --scenario_sync --state_source observed --lat_steer_gain 0.5 --wind_lpf_tau 1.0
    done; done ;;
  *) echo "unknown mode $1"; exit 1 ;;
esac
st "$1 DONE $(date +%T)"
