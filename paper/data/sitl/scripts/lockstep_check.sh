#!/bin/bash
# Does CPU load change SITL results? Same fixed scenarios flown idle and under full CPU load.
#   bash scripts/sitl/lockstep_check.sh [reps=3] [busy_procs=nproc]
# Output: $SITL_OUT/runs/lockstep/{idle,load}/*.json  + summary.txt (real-time factor, error per run).
# Background: PX4 SITL runs its lockstep scheduler on the Gazebo clock (GZBridge::clockCallback sets
# CLOCK_MONOTONIC from /world/<w>/clock), so PX4 never runs ahead of or behind Gazebo time. Gazebo itself
# does NOT wait for PX4 or for the ROS 2 nodes (real_time_factor 1 target, no handshake), and the policy /
# controller nodes run on the bridged /clock (use_sim_time) but receive data through DDS. Under CPU load the
# sim slows down (RTF < 1); whether results change depends on whether those unsynchronised links keep up.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
source "$HERE/env.sh" >/dev/null
REPS=${1:-3}; NB=${2:-$(nproc)}
O=$SITL_OUT/runs/lockstep; mkdir -p "$O"/{idle,load}
M=$SITL_OUT/runs/models/models_base.npz
EVAL="python3 $REPO/ros2_ws/src/drop_policy/scripts/run_gazebo_eval.py"
$EVAL --out "$O/idle" --only S1_straight,W2_head4 --arms L0,T0 --reps "$REPS" --models "$M"
pids=(); for _ in $(seq "$NB"); do python3 -c "while True: pass" & pids+=($!); done
trap 'kill ${pids[@]} 2>/dev/null' EXIT
$EVAL --out "$O/load" --only S1_straight,W2_head4 --arms L0,T0 --reps "$REPS" --models "$M"
kill "${pids[@]}" 2>/dev/null
python3 - "$O" <<'EOF' | tee "$O/summary.txt"
import glob, json, os, sys, statistics as st
O = sys.argv[1]
print("cond  run                     err[m]  rel_v  rel_alt  deliver  sim_s/wall_s")
for c in ("idle", "load"):
    for f in sorted(glob.glob(f"{O}/{c}/*.json")):
        r = json.load(open(f))
        rtf = r["land_sim_t"] / r["wall_to_result_s"] if r.get("land_sim_t") else float("nan")
        print(f"{c:5s} {r['tag']:24s} {r.get('impact_err') or float('nan'):.3f}  {r.get('release_speed') or 0:.2f}  "
              f"{r.get('release_alt') or 0:.2f}  {r.get('deliver_time_s') or 0:.2f}  {rtf:.2f}")
for c in ("idle", "load"):
    for k in ("S1_straight_L0", "S1_straight_T0", "W2_head4_L0", "W2_head4_T0"):
        e = [json.load(open(f)).get("impact_err") for f in sorted(glob.glob(f"{O}/{c}/{k}_r*.json"))]
        e = [x for x in e if x is not None]
        if e:
            print(f"{c} {k}: n={len(e)} median {st.median(e):.3f} min {min(e):.3f} max {max(e):.3f}")
EOF
