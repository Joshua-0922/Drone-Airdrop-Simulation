#!/bin/bash
# exp_090: learned and rule-based methods under one condition (policy observation, the same 100 Hz release test, 6.1 m).
# Template: paper/data/e21/e21_run.sh (flock on out/gpu.lock, GPU wait, shutdown-hang watchdog; kills only its own PIDs).
# usage: e90_run.sh regr | diag | grid1 | ext | grid2 | main | oldblind | true | lat | sweep | sweep_rmr
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/e90/eval; IL=$R/il.sh; ST=$R/out/e90/status; LOCK=$R/out/gpu.lock
E=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/e90; PY=~/yoonho_ws/env_isaaclab/bin/python
COPY=${COPY:-rebuild_e90}; mkdir -p $O; cd $T/$COPY
NEW="6000 7000 8000"; L0S="s1 s2 s4"
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
OU="wind_std=2.449 wind_max=8.165"     # wind conditions = m1_run.sh / r2_run.sh
declare -A W=(
  [steady]="--model_err_set wind_gust_model=none"
  [realA]="--wind_tau 10 --wind_gust 0.2 --model_err_set $OU"
  [realB]="--wind_tau 3 --wind_gust 0.3 --model_err_set $OU"
  [tau10]="--wind_tau 10 --model_err_set wind_speed_dist=gaussian $OU"
  [tau3]="--wind_tau 3 --model_err_set wind_speed_dist=gaussian $OU"
  [tau1]="--wind_tau 1 --model_err_set wind_speed_dist=gaussian $OU"
  [tau0.3]="--wind_tau 0.3 --model_err_set wind_speed_dist=gaussian $OU" )
WC="steady realA realB tau10 tau3 tau1 tau0.3"; DRS="0 0.5 1.5 2.0 2.5"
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
    sleep 1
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
ALT=6.1; DR=1.0; BH="--blind_heading yaw"   # blind cruise along the cruise heading (note sec. 0.2, item 3); "" = old law
bd() {  # NAME EPISODES SEED ARMFLAGS...   rule arm at $ALT, outside strength $DR
  local n=$1 ep=$2 s=$3; shift 3
  run $n $ep baseline_drop.py "$@" --release_alt $ALT --dr_scale $DR --marker_dist 18 22 --seed $s --scenario_sync $BH
}
pl() {  # NAME EPISODES POLICY SEED FLAGS...   learned arm (pair_run.sh), --scenario_sync
  local n=$1 ep=$2 l=$3 s=$4; shift 4
  run $n $ep play.py --policy ${CK[$l]} --paired_eval --dr_scale $DR --marker_dist 18 22 --seed $s --scenario_sync "$@"
}
OBS="--state_source observed"; OBW="$OBS --wind_est_state observed"
nm() { echo "q_p_xy=$1,q_p_z=$1,q_u=$2,dob_c=$3"; }
sel() { $PY $E/e90_check.py flags "$@"; }    # METHOD [true]: command-line flags of the selected setting (sel.json)
case ${1:-} in
  regr)  # new flags off: episode-identical to the stored files
    BH=""
    bd REGR_E21_CCv1.0_alt6.1_s6000 200 6000 --arm argmin --pass_speed 1.0 $OBS
    bd REGR_E21_WCv1.0_t2.0_alt6.1_s6000 200 6000 --arm windccip --pass_speed 1.0 $OBW --wind_lpf_tau 2.0
    bd REGR_E21_HW_r0.3_v0.1_t1.0_alt6.1_s6000 200 6000 --arm hoverwind --hover_radius 0.3 --hover_speed 0.1 $OBW --wind_lpf_tau 1.0
    bd REGR_E21_NMv1.0_qp4_qu1_c0.0625_alt6.1_s6000 200 6000 --arm nmpc --pass_speed 1.0 $OBW --nmpc_cfg $(nm 4 1 0.0625)
    pl REGR_SY_HAND_s1_s6000 200 s1 6000 --sl_residual $T/abl9/fit/s1/mlp_gi.pt --arm_name HAND_s1 ;;
  diag)  # COPY=rebuild_e90_diag: how the release instant is decided (seed 1000)
    BH=""
    d() { export E90_DIAG=$O/$1.diag.jsonl; rm -f $E90_DIAG; }
    for L in $L0S; do
      d D_L0_$L; pl D_L0_$L 200 $L 1000 --no_residual --arm_name L0_$L
      d D_HAND_$L; pl D_HAND_$L 200 $L 1000 --sl_residual $T/abl9/fit/$L/mlp_gi.pt --arm_name HAND_$L; done
    for v in 1.0 2.5; do
      d D_CCv${v}_true; bd D_CCv${v}_true 200 1000 --arm argmin --pass_speed $v
      for x in "0 direct" "1 direct" "1 fused" "2 fused"; do read k dc <<< "$x"
        d D_CCv${v}_K${k}_$dc; bd D_CCv${v}_K${k}_$dc 200 1000 --arm argmin --pass_speed $v $OBS --request_lead $k --obs_decode $dc; done; done
    d D_HW; bd D_HW 200 1000 --arm hoverwind --hover_radius 0.3 --hover_speed 0.1 $OBW --wind_lpf_tau 1.0 ;;
  grid1)  # seed 1000, 6.1 m, request lead 1, fused decoding
    X="--obs_decode fused --request_lead 1"
    for v in 1.0 1.5 2.5; do for t in 0.5 1.0 2.0 4.0 8.0; do
      bd G_WCv${v}_t${t} 200 1000 --arm windccip --pass_speed $v $OBW $X --wind_lpf_tau $t; done; done
    bd G_HWref_r0.8_v0.6_t1.0 200 1000 --arm hoverwind --hover_radius 0.8 --hover_speed 0.6 $OBW --obs_decode fused --wind_lpf_tau 1.0
    for r in 0.2 0.3 0.5; do for hs in 0.1 0.2 0.3; do for t in 0.5 1.0 2.0 4.0 8.0; do
      bd G_HW_r${r}_v${hs}_t${t} 200 1000 --arm hoverwind --hover_radius $r --hover_speed $hs $OBW --obs_decode fused --wind_lpf_tau $t
    done; done; done
    for v in 1.0 1.5 2.5; do for qp in 2 4 8; do for qu in 1 4; do for c in 0.0625 0.125 0.25 0.5 1 2; do
      bd G_NMv${v}_qp${qp}_qu${qu}_c${c} 200 1000 --arm nmpc --pass_speed $v $OBW $X --nmpc_cfg $(nm $qp $qu $c)
    done; done; done; done ;;
  ext)   # one-time extension of the tau / observer-gain axis where sel1.json asks for it
    X="--obs_decode fused --request_lead 1"
    $PY $E/e90_check.py extlist > $R/out/e90/ext_list.txt
    while read m pt; do
      case $m in
        WCv*) v=${m#WCv}; bd G_WCv${v}_t${pt} 200 1000 --arm windccip --pass_speed $v $OBW $X --wind_lpf_tau $pt ;;
        HW) for r in 0.2 0.3 0.5; do for hs in 0.1 0.2 0.3; do
              bd G_HW_r${r}_v${hs}_t${pt} 200 1000 --arm hoverwind --hover_radius $r --hover_speed $hs $OBW --obs_decode fused --wind_lpf_tau $pt
            done; done ;;
        NMv*) v=${m#NMv}; for qp in 2 4 8; do for qu in 1 4; do
              bd G_NMv${v}_qp${qp}_qu${qu}_c${pt} 200 1000 --arm nmpc --pass_speed $v $OBW $X --nmpc_cfg $(nm $qp $qu $pt)
            done; done ;;
      esac
    done < $R/out/e90/ext_list.txt ;;
  grid2)  # seed 1000: request lead x decoding at the setting chosen in grid1
    for m in CCv1.0 CCv1.5 CCv2.5 WCv1.0 WCv1.5 WCv2.5 NMv1.0 NMv1.5 NMv2.5; do for k in 0 1 2; do for d in direct fused; do
      bd H_${m}_K${k}_$d 200 1000 $(sel $m stage1) --request_lead $k --obs_decode $d; done; done; done
    for d in direct fused; do bd H_HW_K0_$d 200 1000 $(sel HW stage1) --obs_decode $d; done ;;
  main)  # selected settings, synchronised sample, 6.1 m, policy observation
    for S in $NEW; do for m in CCv1.0 CCv1.5 CCv2.5 WCv1.0 WCv1.5 WCv2.5 HW NMv1.0 NMv1.5 NMv2.5; do
      bd E90_${m}_s$S 200 $S $(sel $m); done; done ;;
  oldblind)  # reference: the selected settings with the old blind cruise (current velocity direction)
    BH=""; for S in $NEW; do for m in CCv1.0 CCv1.5 CCv2.5 WCv1.0 WCv1.5 WCv2.5 HW NMv1.0 NMv1.5 NMv2.5; do
      bd B_${m}_s$S 200 $S $(sel $m); done; done ;;
  true)  # true-state reference, 6.1 m: the missing NMPC 1.5 (old frozen setting) and every method at the new setting
    for S in $NEW; do BH=""; bd T0_NMv1.5_s$S 200 $S --arm nmpc --pass_speed 1.5; BH="--blind_heading yaw"
      for m in CCv1.0 CCv1.5 CCv2.5 WCv1.0 WCv1.5 WCv2.5 HW NMv1.0 NMv1.5 NMv2.5; do
        bd T1_${m}_s$S 200 $S $(sel $m true); done; done ;;
  lat)   # reference only: lateral steering (exp_073 k, tau) with the request lead / decoding chosen for the same speed
    for S in $NEW; do
      bd L_WCv1.0_s$S 200 $S $(sel WCv1.0) --wind_lpf_tau 2.0 --lat_steer_gain 1
      bd L_WCv2.5_s$S 200 $S $(sel WCv2.5) --wind_lpf_tau 1.0 --lat_steer_gain 0.5; done ;;
  sweep)  # figure 7: wind structure (s = 1) and disturbance strength, CCIP 1.0 and wind-corrected CCIP 1.0
    for S in $NEW; do for m in CCv1.0 WCv1.0; do
      for c in $WC; do bd S_${m}_${c}_s$S 200 $S $(sel $m) ${W[$c]}; done
      for D in $DRS; do DR=$D; bd S_${m}_dr${D}_s$S 200 $S $(sel $m); done; DR=1.0; done; done ;;
  sweep_rmr)  # the proposed method on the same synchronised scenarios (s = 0 exists: pair/eval SY0_HAND)
    for S in $NEW; do for L in $L0S; do M="--sl_residual $T/abl9/fit/$L/mlp_gi.pt --arm_name HAND_$L"
      for c in $WC; do pl S_RMR_${L}_${c}_s$S 200 $L $S $M ${W[$c]}; done
      for D in 0.5 1.5 2.0 2.5; do DR=$D; pl S_RMR_${L}_dr${D}_s$S 200 $L $S $M; done; DR=1.0; done; done ;;
  *) echo "unknown mode $1"; exit 1 ;;
esac
st "$1 DONE $(date +%T)"
