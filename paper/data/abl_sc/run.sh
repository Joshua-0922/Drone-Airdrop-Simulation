#!/bin/bash
# exp_088: missing ablation arms on the matched sample (--scenario_sync), eval only. GPU shared through flock.
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/abl_sc/eval; ST=$R/out/abl_sc/status; LOCK=$R/out/gpu.lock; cd $T/rebuild
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
ok() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["episodes"]; assert len(d["miss_x"])==200' "$1" 2>/dev/null; }
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
run() { local n=$1 ck=$2 s=$3; shift 3; local f=$O/$n.json; ok "$f" && return
  flock $LOCK $R/il.sh -p play.py --policy $ck --paired_eval --scenario_sync --dr_scale 1.0 --marker_dist 18 22 --seed $s "$@" --headless --episodes 200 --num_envs 200 --out-json $f < /dev/null > $O/$n.log 2>&1 &
  local pid=$! tj=""
  while kill -0 $pid 2>/dev/null; do sleep 3
    if [ -z "$tj" ] && ok "$f"; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then kill -9 $(desc $pid) $pid 2>/dev/null; echo "HANG-KILL $n" >> $ST; break; fi
  done; wait $pid 2>/dev/null
  ok "$f" && echo "$(date +%T) done $n" >> $ST || echo "$(date +%T) FAIL $n" >> $ST; }
run REGR_HAND_s1_s6000 ${CK[s1]} 6000 --sl_residual $T/abl9/fit/s1/mlp_gi.pt --arm_name HAND_s1
for S in 6000 7000 8000; do
  for L in s1 s2 s4; do
    run NOMEAN_${L}_s$S ${CK[$L]} $S --sl_residual $T/abl9/fit/$L/mlp_obs.pt --arm_name NOMEAN_$L
    run GRU_${L}_s$S ${CK[$L]} $S --sl_residual $T/grus8/$L/res_gru_S.pt --arm_name GRU_$L; done
  for V in B3_s1 B2_s1 B4b_s1; do c=$(ls -d $T/var10/logs/*/*_var10_$V | head -1)/model_final.pt
    run L0_${V}_s$S $c $S --no_residual --arm_name L0_$V
    run R_${V}_s$S $c $S --sl_residual $T/var10/$V/rmr.pt --arm_name R_$V; done
done
echo ALL_DONE >> $ST
