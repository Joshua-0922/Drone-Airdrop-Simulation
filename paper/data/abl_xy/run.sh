#!/bin/bash
# exp_091: the flights of the ablation table (tab:ablation, 9 rows x 3 policies x eval seeds 6000/7000/8000 x 200),
# re-run with play.py --log_xy so that every flight's landing coordinates and mean-wind vector are in the JSON.
# Each command = the command that produced the stored file (ea_run.sh `ev`, r1_run.sh `pl`, m4_run.sh `run`) + --log_xy.
# NO --scenario_sync (that is a different sample: exp_088, paper/data/abl_sc). File names = the stored files' names.
# One Isaac process at a time under the shared GPU lock; existing outputs are skipped. usage: run.sh dry|main
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; H=$R/out/abl_xy; ST=$H/status; LOCK=$R/out/gpu.lock; cd $T/rebuild
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
ok() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["episodes"]; assert len(d["miss_x"])==int(sys.argv[2])' "$1" $2 2>/dev/null; }
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
go() {  # OUT.json POLICY SEED ARMFLAGS...   (watchdog: only this script's own process, if it hangs > 90 s after the JSON is complete)
  local f=$1 p=$2 s=$3 n=$(basename $1 .json); shift 3; ok "$f" 200 && return; mkdir -p $(dirname $f); local t0=$(date +%s)
  flock $LOCK $R/il.sh -p play.py --policy ${CK[$p]} --paired_eval --dr_scale 1.0 --marker_dist 18 22 --seed $s --headless \
    --episodes 200 --num_envs 200 --out-json $f --log_xy "$@" < /dev/null > ${f%.json}.log 2>&1 &
  local pid=$! tj=""
  while kill -0 $pid 2>/dev/null; do sleep 1
    if [ -z "$tj" ] && ok "$f" 200; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then kill -9 $(desc $pid) $pid 2>/dev/null; echo "HANG-KILL $n" >> $ST; break; fi
  done; wait $pid 2>/dev/null
  ok "$f" 200 && echo "$(date +%T) done $n $(( $(date +%s) - t0 )) s" >> $ST || echo "$(date +%T) FAIL $n" >> $ST; }
arms() {  # DIR POLICY SEED : the nine table rows
  local d=$1 P=$2 S=$3 M=$T/abl9/fit/$2 F=$T/abl10/fit/$2
  go $d/L0_${P}_s$S.json $P $S --no_residual --arm_name L0_$P                                   # 기반 정책 (ea/eval)
  go $d/R_${P}_s$S.json $P $S --sl_residual $M/mlp_gi.pt --arm_name R_$P                        # 제안 (ea/eval)
  go $d/OBSPATH_${P}_dr1.0_s$S.json $P $S --sl_residual $M/mlp_gi.pt --residual_path obs --arm_name OBSPATH_$P   # r1exp
  go $d/GATE_${P}_dr1.0_s$S.json $P $S --sl_residual $M/mlp_gi.pt --residual_path gate --arm_name GATE_$P        # r1exp
  go $d/OBS_${P}_dr1.0_s$S.json $P $S --sl_residual $M/mlp_obs.pt --arm_name OBS_$P             # 누적 평균 없음 (r1exp)
  go $d/GRU_${P}_dr1.0_s$S.json $P $S --sl_residual $T/grus8/$P/res_gru_S.pt --arm_name GRU_$P  # m4_fresh
  go $d/N300_${P}_dr1.0_s$S.json $P $S --sl_residual $F/N300.pt --arm_name N300_$P              # r1exp
  go $d/N1000_${P}_dr1.0_s$S.json $P $S --sl_residual $F/N1000.pt --arm_name N1000_$P           # r1exp
  go $d/A1_${P}_s$S.json $P $S --sl_residual $R/out/ea/fit/$P/A1.pt --arm_name A1_$P            # 정답: 예측기의 오차 (ea/eval)
}
case ${1:-} in
  dry)  go $H/dry/L0_s1_s6000.json s1 6000 --no_residual --arm_name L0_s1 ;;
  main) for S in 6000 7000 8000; do for P in s1 s2 s4; do arms $H/eval $P $S; done; done ;;
  *) echo "usage: $0 dry|main"; exit 2 ;;
esac
echo "$(date +%T) $1 ALL_DONE" >> $ST
