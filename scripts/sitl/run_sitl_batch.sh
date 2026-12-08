#!/bin/bash
# Full second-simulator protocol of table tab:sitl (exp_063 rerun + exp_064), resumable, on this machine
# (PX4 v1.16.2 SITL + Gazebo Harmonic + ROS 2 Jazzy, built by build_sitl.sh). exp_074.
#
#   bash scripts/sitl/run_sitl_batch.sh start     # detached (setsid nohup); survives the shell / session
#   bash scripts/sitl/run_sitl_batch.sh status    # flights done per stage, last log lines
#   bash scripts/sitl/run_sitl_batch.sh stop
#   bash scripts/sitl/run_sitl_batch.sh run       # foreground (what `start` runs)
#
# Resume: run_gazebo_eval.py skips any <scenario>_<arm>_r<k>.json that exists, and the fine-tune / export
# steps skip existing outputs, so `start` after an interruption continues where it stopped. Each eval stage
# is passed twice (a flight with no result after 240 s is retried once); a flight still missing counts as
# not landed in agg_sitl.py.
#
# Stages (772 flights, directory names = the original server directories, under $SITL_OUT/runs):
#   match plant (rotor drag 0 = repository model, exp_063 rerun):
#     gz_ft_data      100 random scenarios (seed 7), L0 alone          -> fine-tune data
#     gz_ft           _gz_finetune.py (Adam 1e-4, 100 full-batch steps from the Isaac RMR) N = 20, 100 + export
#     gz_rand_{L0,RMR,ft20,ft100}   50 random scenarios (seed 8) x 4 arms = 200
#   default rotor drag plant (8.06428e-05, exp_064):
#     gzd_data        100 (seed 7)
#     gzd_ft          N = 20, 50, 100
#     gzd_rand_{L0,RMR,ft20,ft50,ft100}   50 (seed 8) x 5 arms = 250
#   gz_eval_exp063b   fixed six scenarios x 5 reps x {T0, T2, L0, RMR} = 120 (match plant; result A)
#   pitch_{match,drag}  S1_straight L0 once per plant, PX4 ULog kept for the cruise pitch (appendix A)
# The plant is switched only through DROP_GZ_MODELS (models/match vs models/drag); no file is edited.
#
# PX4 version and protocol (env.sh): SITL_PX4=1162 (default) runs the full protocol above into out/sitl/runs.
# SITL_PX4=1154 (PX4 v1.15.4, exp_077 / 35_advisor_decision_r4 13.3) defaults to SITL_PROTOCOL=cause: only
# gz_ft_data (match plant, seed 7, L0 alone, 100 flights) into out/sitl_v1154/runs; agg_cause_split.py judges it.
#   SITL_PX4=1154 bash scripts/sitl/run_sitl_batch.sh start | status | stop
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
source "$HERE/env.sh" >/dev/null
O=$SITL_OUT/runs; mkdir -p "$O"
LOG=$O/batch.log; PROG=$O/progress.txt; PIDF=$O/batch.pid; LOCK=$O/batch.lock
RESTORE=${RESTORE:-$HOME/yoonho_ws/isaac_verify_restore}
TPY=${TPY:-$HOME/yoonho_ws/env_isaaclab/bin/python}     # torch 2.7 / numpy 1.26 venv; run on CPU, no Isaac Sim
L0=$(ls -d "$RESTORE"/tmp/l0_s2r7/logs/drone_airdrop_ppo/*_s1 | head -1)/model_1000.pt
RMR=$RESTORE/tmp/abl9/fit/s1/mlp_gi.pt
BASE=$O/models/models_base.npz
EVAL="python3 $REPO/ros2_ws/src/drop_policy/scripts/run_gazebo_eval.py"

declare -A EXPECT=([gz_ft_data]=100 [gz_rand_L0]=50 [gz_rand_RMR]=50 [gz_rand_ft20]=50 [gz_rand_ft100]=50
  [gzd_data]=100 [gzd_rand_L0]=50 [gzd_rand_RMR]=50 [gzd_rand_ft20]=50 [gzd_rand_ft50]=50 [gzd_rand_ft100]=50
  [gz_eval_exp063b]=120 [pitch_match]=1 [pitch_drag]=1)
ORDER="gz_ft_data gz_rand_L0 gz_rand_RMR gz_rand_ft20 gz_rand_ft100 gzd_data gzd_rand_L0 gzd_rand_RMR gzd_rand_ft20 gzd_rand_ft50 gzd_rand_ft100 gz_eval_exp063b pitch_match pitch_drag"
TOTAL=772
SITL_PROTOCOL=${SITL_PROTOCOL:-$([ "$SITL_PX4" = 1154 ] && echo cause || echo full)}
[ "$SITL_PROTOCOL" = cause ] && { ORDER="gz_ft_data"; TOTAL=100; }

ndone() { ls "$O/$1"/*.json 2>/dev/null | wc -l; }
note() { echo "$(date -Is) $*" | tee -a "$PROG"; }
plant() {
  export DROP_PLANT=$1 DROP_GZ_MODELS=$SITL_OUT/models/$1
  note "plant $1: $(grep -o '<rotorDragCoefficient>[^<]*' "$DROP_GZ_MODELS/x500_drop/model.sdf" | sort -u | tr '\n' ' ')"
}
ev() {  # DIR  run_gazebo_eval args...
  local d=$1; shift
  if [ "$(ndone "$d")" -ge "${EXPECT[$d]}" ]; then return; fi
  note "stage $d start ($(ndone "$d")/${EXPECT[$d]})"
  for pass in 1 2; do $EVAL --out "$O/$d" "$@"; [ "$(ndone "$d")" -ge "${EXPECT[$d]}" ] && break; done
  note "stage $d done ($(ndone "$d")/${EXPECT[$d]})"
  rm -rf "$SITL_OUT"/px4/rootfs/log/*      # PX4 ULogs (~9 MB per flight) are not kept except for the pitch stage
}
ft() {  # DATA_DIR OUT_DIR N...
  local d=$1 o=$2; shift 2; mkdir -p "$O/$o"
  local need=0; for N in "$@"; do [ -f "$O/$o/models_ft$N.npz" ] || need=1; done
  [ $need = 0 ] && return
  note "fine-tune $o from $d: N = $*"
  (cd "$REPO/isaac_lab" && CUDA_VISIBLE_DEVICES= "$TPY" -I _gz_finetune.py "$O/$d" "$RMR" "$O/$o/rmr" "$@") > "$O/$o/finetune.log" 2>&1 \
    || { note "fine-tune FAILED, see $O/$o/finetune.log"; exit 1; }
  for N in "$@"; do
    (cd "$REPO/isaac_lab" && CUDA_VISIBLE_DEVICES= "$TPY" -I _export_deploy.py --ckpt "$L0" --rmr "$O/$o/rmr_ft$N.pt" --out "$O/$o/models_ft$N.npz") \
      >> "$O/$o/export.log" 2>&1 || { note "export FAILED N=$N"; exit 1; }
  done
  note "fine-tune $o done: $(grep -h 'R2' "$O/$o/finetune.log" | head -1)"
}
run_all() {
  exec 9>"$LOCK"; flock -n 9 || { echo "another batch is running ($(cat "$PIDF" 2>/dev/null))"; exit 1; }
  echo $$ > "$PIDF"
  # completeness (35_advisor_decision_r4 5.1 / 11.1): a result JSON without the runner's fields (interrupted while
  # writing) or a flight whose launch log has no "WIND_SET ... subscribers=2" is an infrastructure failure, not an
  # undelivered flight: move it aside so the same scenario seed is flown again (each eval stage passes twice).
  # Undelivered flights (outcome timeout_*) keep their JSON and are never re-flown.
  python3 - "$O" <<'EOF' | tee -a "$PROG"
import glob, json, os, re, sys, time
O = sys.argv[1]
for f in glob.glob(f"{O}/*/*.json"):
    if "/models/" in f or "/lockstep" in f or "/smoke/" in f:
        continue
    lg = f[:-5] + ".log"
    try:
        r = json.load(open(f)); half = "scenario" not in r
    except Exception:
        half = True
    nowind = os.path.exists(lg) and not re.search(r"WIND_SET .*subscribers=2", open(lg, errors="ignore").read())
    if half or nowind:
        d = os.path.join(os.path.dirname(f), "refly_moved"); os.makedirs(d, exist_ok=True)
        stamp = time.strftime("%Y%m%d%H%M%S")
        for x in (f, lg):
            if os.path.exists(x):
                os.rename(x, os.path.join(d, f"{os.path.basename(x)}.{stamp}"))
        print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} re-fly {os.path.relpath(f, O)}: {'half-written JSON' if half else 'no WIND_SET subscribers=2'}")
EOF
  note "batch start ($SITL_PROTOCOL, PX4 $(cd "$PX4_DIR" && git describe --tags), gz $(gz sim --version | head -1 | awk '{print $NF}'), ROS $ROS_DISTRO)"
  if [ ! -f "$BASE" ]; then
    mkdir -p "$O/models"
    (cd "$REPO/isaac_lab" && CUDA_VISIBLE_DEVICES= "$TPY" -I _export_deploy.py --ckpt "$L0" --rmr "$RMR" --out "$BASE") > "$O/models/export_base.log" 2>&1 || exit 1
  fi
  plant match
  ev gz_ft_data --random 100 --seed 7 --arms L0 --reps 1 --models "$BASE"
  if [ "$SITL_PROTOCOL" = cause ]; then note "batch done (cause): $(ndone gz_ft_data) / 100 flights with a result"; rm -f "$PIDF"; return; fi
  ft gz_ft_data gz_ft 20 100
  ev gz_rand_L0    --random 50 --seed 8 --arms L0  --reps 1 --models "$BASE"
  ev gz_rand_RMR   --random 50 --seed 8 --arms RMR --reps 1 --models "$BASE"
  ev gz_rand_ft20  --random 50 --seed 8 --arms RMR --reps 1 --models "$O/gz_ft/models_ft20.npz"
  ev gz_rand_ft100 --random 50 --seed 8 --arms RMR --reps 1 --models "$O/gz_ft/models_ft100.npz"
  plant drag
  ev gzd_data --random 100 --seed 7 --arms L0 --reps 1 --models "$BASE"
  ft gzd_data gzd_ft 20 50 100
  ev gzd_rand_L0    --random 50 --seed 8 --arms L0  --reps 1 --models "$BASE"
  ev gzd_rand_RMR   --random 50 --seed 8 --arms RMR --reps 1 --models "$BASE"
  for N in 20 50 100; do ev gzd_rand_ft$N --random 50 --seed 8 --arms RMR --reps 1 --models "$O/gzd_ft/models_ft$N.npz"; done
  plant match
  ev gz_eval_exp063b --reps 5 --arms T0,T2,L0,RMR --models "$BASE"
  for p in match drag; do
    plant $p
    if [ "$(ndone pitch_$p)" -lt 1 ]; then
      rm -rf "$SITL_OUT"/px4/rootfs/log/*; mkdir -p "$O/pitch_$p"
      $EVAL --out "$O/pitch_$p" --only S1_straight --arms L0 --reps 1 --models "$BASE"
      cp "$(ls -t "$SITL_OUT"/px4/rootfs/log/*/*.ulg | head -1)" "$O/pitch_$p/S1_straight_L0_r0.ulg"
      note "stage pitch_$p done"
    fi
  done
  plant match
  local tot=0; for d in $ORDER; do tot=$((tot + $(ndone "$d"))); done
  note "batch done: $tot / $TOTAL flights with a result"
  rm -f "$PIDF"
}

case ${1:-} in
  start)
    if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "running (pid $(cat "$PIDF"))"; exit 0; fi
    setsid nohup bash "$0" run >> "$LOG" 2>&1 < /dev/null &
    sleep 1; echo "started; log $LOG, progress $PROG" ;;
  run) run_all ;;
  status)
    tot=0; for d in $ORDER; do n=$(ndone "$d"); tot=$((tot + n)); printf "%-18s %4d / %d\n" "$d" "$n" "${EXPECT[$d]}"; done
    echo "total $tot / $TOTAL (PX4 $SITL_PX4, $SITL_PROTOCOL)"; [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null && echo "batch running (pid $(cat "$PIDF"))" || echo "batch not running"
    tail -3 "$LOG" 2>/dev/null ;;
  stop)
    [ -f "$PIDF" ] && pkill -TERM -s "$(ps -o sid= -p "$(cat "$PIDF")" | tr -d ' ')" 2>/dev/null
    python3 -c "import sys; sys.path.insert(0, '$REPO/ros2_ws/src/drop_policy/scripts'); import run_gazebo_eval as r; r.cleanup()"
    rm -f "$PIDF"; echo stopped ;;
  *) echo "usage: $0 start | status | stop | run"; exit 1 ;;
esac
