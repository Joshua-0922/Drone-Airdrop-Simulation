#!/bin/bash
# E15 (advisor r2 review, 14 / 27 sec. 3.3): constant-bias row at s = 0 with an s = 0-specific vector.
# Derived from out/r1exp/r1_run.sh (same GPU wait, progress line, pl function, checkpoints, run copy).
#   dump  : L0 alone (--no_residual), s = 0, validation seed 1000, 1500 episodes x 256 envs, --unpaired,
#           exactly as the grus8 dumps (out/e2e/code/_grus_s2r.sh) except --dr_scale 0.
#   const : s = 0, fresh seeds {6000,7000,8000} x policy {s1,s2,s4} x 200 episodes, --const_residual <s=0 vector>.
# Hang guard: once the output (JSON, and NPZ for dumps) is complete, the python child of THIS launch is killed -9
# if it is still alive 90 s later (Isaac sometimes hangs in shutdown after writing its results).
# usage: e15_run.sh dump | const
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; E=$R/out/e15; IL=$R/il.sh; cd $T/rebuild
NOTE=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/notes/experiments/exp_067_e15_const_bias_s0_vector.md
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
NEW="6000 7000 8000"
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; echo "wait GPU free=$((t-u)) MiB $(date +%T)" >> $E/status; sleep 60; done; }
progress() {  # one line per finished run, appended to the exp note
  python3 - "$1" "$2" "$NOTE" "$3" <<'PY'
import json, sys, os, time
f, dt, note, hang = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
try:
    ep = json.load(open(f))["episodes"]; land = [bool(x) for x in ep["landed"]]
    e = sorted(x for x, l in zip(ep["release_impact_err"], land) if l)
    q = lambda p: e[int(p * (len(e) - 1))] + (e[min(int(p * (len(e) - 1)) + 1, len(e) - 1)] - e[int(p * (len(e) - 1))]) * (p * (len(e) - 1) % 1)
    v = sorted(x for x, l in zip(ep["release_speed_xy"], land) if l)
    s = f"landed {sum(land)}/{len(land)}, CEP50 {q(0.5):.3f}, CEP90 {q(0.9):.3f}, release v_xy med {v[len(v)//2]:.2f}"
except Exception as x:
    s = f"FAILED ({x})"
hs = ", 종료 단계 멈춤 → kill -9" if hang == "1" else ""
line = f"- {time.strftime('%H:%M:%S')} `{os.path.basename(f)}`: {s}, {dt} s{hs}\n"
open(note, "a").write(line); print(line, end="")
PY
}
complete() {  # JSON parses (and NPZ, if given, exists with a stable size)
  python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$1" 2>/dev/null || return 1
  [ -z "${2:-}" ] && return 0
  [ -s "$2" ] || return 1; local a=$(stat -c %s "$2"); sleep 5; [ "$a" = "$(stat -c %s "$2")" ]
}
run() {  # NAME OUTDIR NPZ_OR_EMPTY EPISODES NUM_ENVS ARGS...
  local n=$1 d=$2 z=$3 ep=$4 ne=$5; shift 5; local f=$d/$n.json; [ -s "$f" ] && return
  wait_gpu; echo "=== $(date +%T) $n" >> $E/status; local t0=$(date +%s)
  $IL -p "$@" --headless --episodes $ep --num_envs $ne --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$! done_t=0 hang=0
  while kill -0 $pid 2>/dev/null; do
    sleep 5
    if [ $done_t = 0 ] && complete "$f" "$z"; then done_t=$(date +%s); fi
    if [ $done_t != 0 ] && [ $(( $(date +%s) - done_t )) -gt 90 ]; then
      for c in $(pgrep -P $pid); do kill -9 $c; done; hang=1
      echo "HANG-KILL $n $(date +%T)" >> $E/status; break
    fi
  done
  wait $pid 2>/dev/null || [ $hang = 1 ] || echo "FAIL $f" >> $E/status
  progress "$f" $(( $(date +%s) - t0 )) $hang
}
case ${1:-} in
  dump) for L in s1 s2 s4; do
         z=$E/dump/v0_${L}_seed1000.npz
         run dump_${L}_dr0_s1000 $E/dump $z 1500 256 play.py --policy ${CK[$L]} --no_residual --paired_eval --unpaired \
             --marker_dist 18 22 --dr_scale 0 --seed 1000 --dump_sl $z --arm_name dump_s0_$L
       done ;;
  const) V=$E/const_bias_vec_s0.json
         for S in $NEW; do for L in s1 s2 s4; do
           read a l < <(python3 -c "import json,sys; v=json.load(open(sys.argv[1]))[sys.argv[2]+'_s0_seed1000']['track_mean']; print('%.4f %.4f' % tuple(v))" $V $L)
           run CONST0V_${L}_dr0_s$S $E/eval "" 200 200 play.py --policy ${CK[$L]} --paired_eval --dr_scale 0 --marker_dist 18 22 \
               --seed $S --const_residual $a $l --arm_name CONST0V_$L
         done; done ;;
esac
echo "$1 DONE $(date +%T)" >> $E/status
