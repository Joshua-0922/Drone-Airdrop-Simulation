#!/bin/bash
# Host-side entry point for the Gazebo + PX4 SITL matrix of paper outline IV-B "experiment 2":
# 6 fixed scenarios x REPS repetitions x arms {T0, T2, L0, RMR}, one result JSON per episode.
# Heavy (Gazebo + PX4 per episode, ~1 min each): do NOT run while the machine is busy with Isaac.
#
#   bash run_sitl_matrix.sh                                   # full matrix (120 episodes at REPS=5)
#   bash run_sitl_matrix.sh --only S1_straight                # one scenario
#   REPS=1 ARMS=L0 bash run_sitl_matrix.sh --only S1_straight # smoke test: do this first
#
# Results stay in the container ($OUT) and are copied to $HOST_OUT; existing results are skipped (resume).
set -eu
C=drone-bombard-harmonic
OUT=${OUT:-/tmp/gz_eval_exp062}; REPS=${REPS:-5}; ARMS=${ARMS:-T0,T2,L0,RMR}
HOST_OUT=${HOST_OUT:-/opt/drone-bombard/gz_eval_exp062}
docker start $C > /dev/null
docker exec $C bash -c "
  set -e
  cp /workspace/gazebo_models/px4_airframes/4020_gz_x500_drop /opt/PX4-Autopilot/build/px4_sitl_default/etc/init.d-posix/airframes/
  source /opt/ros/humble/setup.bash && source /root/ros2_ws/install/setup.bash
  cd /workspace/ros2_ws && colcon build --packages-select drone_controller drop_policy --symlink-install && source install/setup.bash
  python3 -m pytest src/drop_policy/test -q"
# separate exec: the runner's cleanup does pkill -f on names like drone_controller, which would match the shell above
docker exec $C bash -c "
  set -e
  source /opt/ros/humble/setup.bash && source /root/ros2_ws/install/setup.bash
  cd /workspace/ros2_ws && source install/setup.bash
  python3 src/drop_policy/scripts/run_gazebo_eval.py --out $OUT --reps $REPS --arms $ARMS $*
  python3 src/drop_policy/scripts/agg_gazebo_eval.py $OUT --json $OUT/summary.json"
mkdir -p "$HOST_OUT" && docker cp $C:$OUT/. "$HOST_OUT"/
echo "results: $HOST_OUT"
