#!/bin/bash
# exp_089: repeated drops under one fixed condition. Eval only; GPU shared through flock. usage: run.sh dry|main
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; H=$R/out/abl_fix; ST=$H/status; LOCK=$R/out/gpu.lock; cd $T/rebuild
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
for V in B3_s1 B2_s1 B4b_s1; do CK[$V]=$(ls -d $T/var10/logs/*/*_var10_$V | head -1)/model_final.pt; done
declare -A WIND=( [XL]=0,5 [XR]=0,-5 [T]=5,0 [H]=-5,0 )
FIX="handoff.marker_disk_radius=0.0 model_err.payload_bc_err_scale=0.0 dyn_dr.thrust_scale_down=0.0 dyn_dr.thrust_scale_up=0.0 dyn_dr.motor_tau_up_range=(0.08,0.08) dyn_dr.motor_tau_down_ratio_range=(1.5,1.5)"
ok() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["episodes"]; assert len(d["miss_x"])==int(sys.argv[2])' "$1" $2 2>/dev/null; }
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
arm() { case $1 in L0) echo --no_residual ;; HAND) echo --sl_residual $T/abl9/fit/$2/mlp_gi.pt ;; GATE) echo --sl_residual $T/abl9/fit/$2/mlp_gi.pt --residual_path gate ;;
  NOMEAN) echo --sl_residual $T/abl9/fit/$2/mlp_obs.pt ;; A1) echo --sl_residual $R/out/ea/fit/$2/A1.pt ;; R) echo --sl_residual $T/var10/$2/rmr.pt ;; esac; }
go() { local f=$1 ep=$2 n=$(basename $1 .json); shift 2; ok "$f" $ep && return; mkdir -p $(dirname $f)
  flock $LOCK $R/il.sh -p "$@" --paired_eval --scenario_sync --dr_scale 1.0 --headless --episodes $ep --num_envs $ep --out-json $f < /dev/null > ${f%.json}.log 2>&1 &
  local pid=$! tj=""
  while kill -0 $pid 2>/dev/null; do sleep 2
    if [ -z "$tj" ] && ok "$f" $ep; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then kill -9 $(desc $pid) $pid 2>/dev/null; echo "HANG-KILL $n" >> $ST; break; fi
  done; wait $pid 2>/dev/null; ok "$f" $ep && echo "$(date +%T) done $n" >> $ST || echo "$(date +%T) FAIL $n" >> $ST; }
fx() { # DIR COND ARM POLICY SEED EPISODES
  go $H/$1/$2_$3_$4_s$5.json $6 $H/fix_run.py play.py wind=${WIND[$2]} $FIX -- --no_handoff_dr --policy ${CK[$4]} --marker_dist 20 20 --seed $5 $(arm $3 $4) --arm_name $2_$3_$4; }
case $1 in
 dry) go $H/dry/REGR_HAND_s1_s6000.json 200 $H/fix_run.py play.py -- --policy ${CK[s1]} --marker_dist 18 22 --seed 6000 $(arm HAND s1) --arm_name HAND_s1
      fx dry XL L0 s1 1000 50; fx dry XL HAND s1 1000 50 ;;
 main) for A in HAND L0 NOMEAN A1 GATE; do for P in s1 s2 s4; do fx eval XL $A $P 6000 200; done; done
      for P in B3_s1 B2_s1 B4b_s1; do fx eval XL R $P 6000 200; done
      for C in XR T H; do for A in HAND L0 NOMEAN A1; do for P in s1 s2 s4; do fx eval $C $A $P 6000 200; done; done; done ;;
esac; echo "$(date +%T) $1 ALL_DONE" >> $ST
