#!/bin/bash
# E21 (exp_078): every rule-based comparison method of the manuscript's rule table re-evaluated under the policy's
# observation (--state_source observed; wind estimator / disturbance observer --wind_est_state observed), each method
# re-tuned at seed 1000 under that condition with the pre-registered rule (exp_078 sec. 0), then the synchronised
# sample (--scenario_sync, seeds 6000/7000/8000 x 200, release altitude 5.3 and 6.1 m).
# Learned arms reused from paper/data/pair/eval (SY_L0_*, SY_HAND_*), true-state rule arms from paper/data/pair/eval
# (5.3 m) and paper/data/e20/eval (6.1 m); the missing true-state NMPC 2.5 m/s at 6.1 m is run here (mode true61).
# Template: paper/data/e20o/e20o_run.sh (flock on out/gpu.lock, wait_gpu >= 4.5 GiB free, shutdown-hang watchdog).
# exp_076 lesson: wait_gpu uses local variables only (it once clobbered a loop variable t).
# usage: e21_run.sh regr | dry | grid | ext | main | true61
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/e21/eval; IL=$R/il.sh; ST=$R/out/e21/status; LOCK=$R/out/gpu.lock
mkdir -p $O; cd $T/rebuild_e21
NEW="6000 7000 8000"
st() { echo "$*" >> $ST; }
wait_gpu() { local gu gt; while :; do
    read gu gt < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((gt-gu)) -ge 4608 ] && return; st "wait GPU free=$((gt-gu)) MiB $(date +%T)"; sleep 30; done; }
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
bd() {  # NAME EPISODES SEED ALT ARMFLAGS...   rule arm, s = 1
  local n=$1 ep=$2 s=$3 alt=$4; shift 4
  run $n $ep baseline_drop.py "$@" --release_alt $alt --dr_scale 1.0 --marker_dist 18 22 --seed $s
}
OBS="--scenario_sync --state_source observed"          # CCIP (no estimator)
OBW="$OBS --wind_est_state observed"                   # wind-corrected CCIP, PX4 bottle_drop, hover-then-drop, NMPC
TAUS="0.5 1.0 2.0 4.0 8.0"
nm() { echo "q_p_xy=$1,q_p_z=$1,q_u=$2,dob_c=$3"; }    # NMPC weights / observer gain
SEL=$R/out/e21/sel.json
sel() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["sel"][sys.argv[2]][sys.argv[3]])' $SEL "$1" "$2"; }
case ${1:-} in
  regr)  # no new flag: must be episode-identical to paper/data (new NMPC hooks off; other observed paths unchanged)
    bd REGR_SY_NMPCv1.0_s6000 200 6000 5.3 --arm nmpc --pass_speed 1.0 --scenario_sync
    bd REGR_SY_NMPCv2.5_s6000 200 6000 5.3 --arm nmpc --pass_speed 2.5 --scenario_sync
    bd REGR_SY_NMPCv1.0_alt6.1_s6000 200 6000 6.1 --arm nmpc --pass_speed 1.0 --scenario_sync
    bd REGR_SYOB_T2v1.0_s6000 200 6000 5.3 --arm argmin --pass_speed 1.0 $OBS
    bd REGR_K_WCv2.5_k0.5_t1.0_s1000 200 1000 5.3 --arm windccip --pass_speed 2.5 $OBW --lat_steer_gain 0.5 --wind_lpf_tau 1.0 ;;
  dry)   # 20 episodes, seed 1000: every method once under the observed condition (new NMPC path included)
    bd DRY_CCv1.0 20 1000 5.3 --arm argmin --pass_speed 1.0 $OBS
    bd DRY_WCv1.0 20 1000 5.3 --arm windccip --pass_speed 1.0 $OBW --wind_lpf_tau 1.0
    bd DRY_BDv1.0 20 1000 5.3 --arm bottledrop --pass_speed 1.0 $OBW --wind_lpf_tau 1.0
    bd DRY_HW 20 1000 5.3 --arm hoverwind --hover_radius 0.5 --hover_speed 0.1 $OBW --wind_lpf_tau 1.0
    bd DRY_NMv1.0 20 1000 5.3 --arm nmpc --pass_speed 1.0 $OBW --nmpc_cfg $(nm 8 1 0.5)
    bd DRY_NMv2.5 20 1000 5.3 --arm nmpc --pass_speed 2.5 $OBW --nmpc_cfg $(nm 8 1 0.5) ;;
  grid)  # pre-registered selection grid, seed 1000, 5.3 m, 200 episodes (exp_078 sec. 0.3)
    for v in 1.0 1.5 2.5; do for tau in $TAUS; do
      bd G_WCv${v}_t${tau} 200 1000 5.3 --arm windccip --pass_speed $v $OBW --wind_lpf_tau $tau; done; done
    for tau in $TAUS; do bd G_BDv1.0_t${tau} 200 1000 5.3 --arm bottledrop --pass_speed 1.0 $OBW --wind_lpf_tau $tau; done
    bd G_HWref_r0.8_v0.6_t1.0 200 1000 5.3 --arm hoverwind --hover_radius 0.8 --hover_speed 0.6 $OBW --wind_lpf_tau 1.0
    for r in 0.3 0.5; do for hs in 0.1 0.2 0.3; do for tau in $TAUS; do
      bd G_HW_r${r}_v${hs}_t${tau} 200 1000 5.3 --arm hoverwind --hover_radius $r --hover_speed $hs $OBW --wind_lpf_tau $tau
    done; done; done
    for v in 1.0 2.5; do for qp in 4 8; do for qu in 0.1 1; do for c in 0.125 0.25 0.5 1 2; do
      bd G_NMv${v}_qp${qp}_qu${qu}_c${c} 200 1000 5.3 --arm nmpc --pass_speed $v $OBW --nmpc_cfg $(nm $qp $qu $c)
    done; done; done; done ;;
  ext)   # one-time extension of the tau / observer-gain axis, only where sel.json asks for it (exp_078 sec. 0.4)
    python3 - $SEL <<'PY' > $R/out/e21/ext_list.txt
import json, sys
for m, x in json.load(open(sys.argv[1]))["extend"].items():
    for pt in x: print(m, pt)
PY
    while read m pt; do
      case $m in
        WCv*) v=${m#WCv}; bd G_WCv${v}_t${pt} 200 1000 5.3 --arm windccip --pass_speed $v $OBW --wind_lpf_tau $pt ;;
        BDv1.0) bd G_BDv1.0_t${pt} 200 1000 5.3 --arm bottledrop --pass_speed 1.0 $OBW --wind_lpf_tau $pt ;;
        HW) for r in 0.3 0.5; do for hs in 0.1 0.2 0.3; do
              bd G_HW_r${r}_v${hs}_t${pt} 200 1000 5.3 --arm hoverwind --hover_radius $r --hover_speed $hs $OBW --wind_lpf_tau $pt
            done; done ;;
        NMv*) v=${m#NMv}; for qp in 4 8; do for qu in 0.1 1; do
              bd G_NMv${v}_qp${qp}_qu${qu}_c${pt} 200 1000 5.3 --arm nmpc --pass_speed $v $OBW --nmpc_cfg $(nm $qp $qu $pt)
            done; done ;;
      esac
    done < $R/out/e21/ext_list.txt ;;
  main)  # selected settings, synchronised sample, both altitudes
    for S in $NEW; do for a in 5.3 6.1; do
      for v in 1.0 1.5 2.5; do bd E21_CCv${v}_alt${a}_s$S 200 $S $a --arm argmin --pass_speed $v $OBS; done
      for v in 1.0 1.5 2.5; do local_t=$(sel WCv$v tau)
        bd E21_WCv${v}_t${local_t}_alt${a}_s$S 200 $S $a --arm windccip --pass_speed $v $OBW --wind_lpf_tau $local_t; done
      local_t=$(sel BDv1.0 tau)
      bd E21_BDv1.0_t${local_t}_alt${a}_s$S 200 $S $a --arm bottledrop --pass_speed 1.0 $OBW --wind_lpf_tau $local_t
      hr=$(sel HW r); hv=$(sel HW v); local_t=$(sel HW tau)
      bd E21_HW_r${hr}_v${hv}_t${local_t}_alt${a}_s$S 200 $S $a --arm hoverwind --hover_radius $hr --hover_speed $hv $OBW --wind_lpf_tau $local_t
      for v in 1.0 2.5; do qp=$(sel NMv$v qp); qu=$(sel NMv$v qu); c=$(sel NMv$v c)
        bd E21_NMv${v}_qp${qp}_qu${qu}_c${c}_alt${a}_s$S 200 $S $a --arm nmpc --pass_speed $v $OBW --nmpc_cfg $(nm $qp $qu $c); done
    done; done ;;
  true61)  # true-state NMPC 2.5 m/s at 6.1 m (absent from paper/data/e20/eval), reference for observed - true
    for S in $NEW; do bd T_SY_NMPCv2.5_alt6.1_s$S 200 $S 6.1 --arm nmpc --pass_speed 2.5 --scenario_sync; done ;;
  *) echo "unknown mode $1"; exit 1 ;;
esac
st "$1 DONE $(date +%T)"
