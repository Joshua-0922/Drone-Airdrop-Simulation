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
for S in 6000 7000 8000; do for L in s1 s2 s4; do for N in N300 N1000; do
  run ${N}_${L}_s$S ${CK[$L]} $S --sl_residual $T/abl10/fit/$L/$N.pt --arm_name ${N}_$L
done; done; done
echo ALL_DONE2 >> $ST
