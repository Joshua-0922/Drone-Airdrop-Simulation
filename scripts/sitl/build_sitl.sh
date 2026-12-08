#!/bin/bash
# Build the second simulator of the paper (table tab:sitl) natively from repository files:
#   PX4 SITL (built in place only if the tree is clean) + Gazebo Harmonic + ROS 2 (Jazzy) + uXRCE-DDS.
# PX4 version by SITL_PX4 (same defaults as env.sh; each version has its own tree, px4_msgs, workspace, outputs):
#   SITL_PX4=1162 (default) PX4 v1.16.2, ~/yoonho_ws/PX4-Autopilot, out/sitl              (exp_074)
#   SITL_PX4=1154           PX4 v1.15.4, ~/yoonho_ws/PX4-Autopilot-v1154, out/sitl_v1154  (exp_077)
#     tree: git -C ~/yoonho_ws/PX4-Autopilot worktree add --detach ~/yoonho_ws/PX4-Autopilot-v1154 v1.15.4
#           && git -C ~/yoonho_ws/PX4-Autopilot-v1154 submodule update --init --recursive
# The repo is not modified.
#   [SITL_PX4=1154] bash scripts/sitl/build_sitl.sh      # then: [SITL_PX4=1154] source scripts/sitl/env.sh
# What it does
#   1. PX4: check version / clean tree, `make px4_sitl_default` (incremental).
#   2. PX4 etc copy with the repo airframe gazebo_models/px4_airframes/4020_gz_x500_drop, installed as
#      4900_gz_x500_drop on v1.16.2 (4020 is gz_tiltrotor there; rcS finds the airframe by the name suffix)
#      and under its own name 4020_gz_x500_drop on v1.15.4 (4020 is free there, as on the original server).
#   3. Gazebo model sets: models/match (rotorDragCoefficient 0 = repo, exp_063 rerun) and models/drag
#      (8.06428e-05 = Gazebo x500 default, exp_064). Only x500_drop differs.
#   4. px4_msgs if $PX4_MSGS_INSTALL is missing (px4_msgs release/<major.minor> with msg/*.msg taken from the
#      PX4 tree itself, so the ROS types match the firmware); colcon build drop_policy + drone_controller.
#   5. Offline tests of the numpy policy core (golden data from the Isaac code).
set -eo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
SITL_PX4=${SITL_PX4:-1162}
case $SITL_PX4 in
  1162) SITL_OUT=${SITL_OUT:-$HOME/yoonho_ws/isaac_verify_restore/out/sitl}
        PX4_DIR=${PX4_DIR:-$HOME/yoonho_ws/PX4-Autopilot}
        PX4_MSGS_INSTALL=${PX4_MSGS_INSTALL:-$HOME/yoonho_ws/ros2_ws/install}
        PX4_TAG=v1.16.2; MSGS_BRANCH=release/1.16; AF=4900 ;;
  1154) SITL_OUT=${SITL_OUT:-$HOME/yoonho_ws/isaac_verify_restore/out/sitl_v1154}
        PX4_DIR=${PX4_DIR:-$HOME/yoonho_ws/PX4-Autopilot-v1154}
        PX4_MSGS_INSTALL=${PX4_MSGS_INSTALL:-$SITL_OUT/px4_msgs_ws/install}
        PX4_TAG=v1.15.4; MSGS_BRANCH=release/1.15; AF=4020 ;;
  *) echo "SITL_PX4 must be 1162 or 1154"; exit 1 ;;
esac
mkdir -p "$SITL_OUT"; LOG=$SITL_OUT/build_sitl.log; exec > >(tee -a "$LOG") 2>&1
echo "== build_sitl $(date -Is)"
for c in gz MicroXRCEAgent colcon; do command -v $c >/dev/null || { echo "missing: $c (needs a system install, sudo)"; exit 1; }; done
gz sim --version | head -1
[ -f /opt/ros/jazzy/setup.bash ] || { echo "ROS 2 Jazzy not found"; exit 1; }

# 1. PX4
cd "$PX4_DIR"
echo "PX4 $(git describe --tags --always) $(git rev-parse --short HEAD) (SITL_PX4=$SITL_PX4, out $SITL_OUT)"
[ "$(git describe --tags --exact-match 2>/dev/null)" = "$PX4_TAG" ] || { echo "PX4_DIR is not at $PX4_TAG"; exit 1; }
if [ -n "$(git status --porcelain --ignore-submodules=none)" ]; then
  echo "PX4 tree has uncommitted changes -- not building in it. Use a separate worktree (PX4_DIR=...)"; git status --short | head; exit 1
fi
make px4_sitl_default > "$SITL_OUT/px4_make.log" 2>&1 || { tail -20 "$SITL_OUT/px4_make.log"; exit 1; }
test -x build/px4_sitl_default/bin/px4

# 2. etc copy + airframe
rm -rf "$SITL_OUT/px4/etc"; mkdir -p "$SITL_OUT/px4/rootfs"
cp -a build/px4_sitl_default/etc "$SITL_OUT/px4/etc"
ls "$SITL_OUT/px4/etc/init.d-posix/airframes" | grep -q "^${AF}_" && { echo "airframe number $AF is taken in this tree"; exit 1; }
cp "$REPO/gazebo_models/px4_airframes/4020_gz_x500_drop" "$SITL_OUT/px4/etc/init.d-posix/airframes/${AF}_gz_x500_drop"
ls "$SITL_OUT/px4/etc/init.d-posix/airframes" | grep -c "_gz_x500_drop$" | grep -qx 1

# 3. model sets
for plant in match drag; do
  d=$SITL_OUT/models/$plant; rm -rf "$d"; mkdir -p "$d"
  cp -a "$REPO"/gazebo_models/{x500_drop,payload_drop,x_marker,worlds} "$d"/
done
sed -i 's#<rotorDragCoefficient>[^<]*</rotorDragCoefficient>#<rotorDragCoefficient>0</rotorDragCoefficient>#g' "$SITL_OUT/models/match/x500_drop/model.sdf"
sed -i 's#<rotorDragCoefficient>[^<]*</rotorDragCoefficient>#<rotorDragCoefficient>8.06428e-05</rotorDragCoefficient>#g' "$SITL_OUT/models/drag/x500_drop/model.sdf"
echo "rotor drag: match=$(grep -o '<rotorDragCoefficient>[^<]*' "$SITL_OUT/models/match/x500_drop/model.sdf" | sort -u | tr '\n' ' ') drag=$(grep -o '<rotorDragCoefficient>[^<]*' "$SITL_OUT/models/drag/x500_drop/model.sdf" | sort -u | tr '\n' ' ')"

# 4. ROS 2 workspace
set +u; source /opt/ros/jazzy/setup.bash
if [ ! -f "$PX4_MSGS_INSTALL/setup.bash" ]; then
  PX4_MSGS_INSTALL=$SITL_OUT/px4_msgs_ws/install
  mkdir -p "$SITL_OUT/px4_msgs_ws/src"
  M=$SITL_OUT/px4_msgs_ws/src/px4_msgs
  [ -d "$M" ] || git clone -b $MSGS_BRANCH --depth 1 https://github.com/PX4/px4_msgs.git "$M"
  # message definitions from the PX4 tree itself (v1.16: msg/ + msg/versioned; v1.15: msg/)
  n=0; for f in $(ls "$PX4_DIR"/msg/*.msg "$PX4_DIR"/msg/versioned/*.msg 2>/dev/null); do
    cmp -s "$f" "$M/msg/$(basename "$f")" || { cp "$f" "$M/msg/"; n=$((n+1)); }; done
  echo "px4_msgs $MSGS_BRANCH ($(git -C "$M" rev-parse --short HEAD)): $n msg files replaced by the PX4 tree's"
  (cd "$SITL_OUT/px4_msgs_ws" && colcon build --event-handlers console_cohesion- > "$SITL_OUT/px4_msgs_build.log" 2>&1)
fi
source "$PX4_MSGS_INSTALL/setup.bash"
# px4_msgs must match the firmware's msg definitions (v1.16: VehicleStatus is message version 1)
diff -q "$(ls "$PX4_DIR"/msg/versioned/VehicleStatus.msg "$PX4_DIR"/msg/VehicleStatus.msg 2>/dev/null | head -1)" "$(dirname "$PX4_MSGS_INSTALL")/src/px4_msgs/msg/VehicleStatus.msg" \
  && echo "px4_msgs VehicleStatus.msg == PX4 tree" || echo "WARNING: px4_msgs differs from the PX4 tree"
cd "$SITL_OUT/ws" 2>/dev/null || { mkdir -p "$SITL_OUT/ws"; cd "$SITL_OUT/ws"; }
colcon --log-base "$SITL_OUT/ws/log" build --base-paths "$REPO/ros2_ws/src/drop_policy" "$REPO/ros2_ws/src/drone_controller" \
  --build-base "$SITL_OUT/ws/build" --install-base "$SITL_OUT/ws/install" --event-handlers console_cohesion- > "$SITL_OUT/colcon.log" 2>&1 \
  || { tail -30 "$SITL_OUT/colcon.log"; exit 1; }
source "$SITL_OUT/ws/install/setup.bash"
ros2 pkg prefix drop_policy; ros2 pkg prefix drone_controller

# 5. offline tests (numpy core = torch original on Isaac golden data / replayed Isaac episodes)
cd "$REPO/ros2_ws/src/drop_policy"
python3 -m pytest test/test_policy_core.py -q -p no:cacheprovider 2>&1 | tail -3
echo "== build_sitl done. source $HERE/env.sh"
