# Source me: environment for the second simulator (Gazebo Harmonic + PX4 SITL + ROS 2) built by build_sitl.sh.
# Everything generated lives under $SITL_OUT; the repository and the PX4 source tree are not modified.
REPO=${REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
# PX4 version: SITL_PX4=1162 (default, PX4 v1.16.2, exp_074) or 1154 (PX4 v1.15.4, exp_077 cause split).
# Each version has its own PX4 tree, px4_msgs, ROS workspace and outputs, so one never overwrites the other.
SITL_PX4=${SITL_PX4:-1162}
case $SITL_PX4 in
  1162) SITL_OUT=${SITL_OUT:-$HOME/yoonho_ws/isaac_verify_restore/out/sitl}
        PX4_DIR=${PX4_DIR:-$HOME/yoonho_ws/PX4-Autopilot}
        PX4_MSGS_INSTALL=${PX4_MSGS_INSTALL:-$HOME/yoonho_ws/ros2_ws/install} ;;  # px4_msgs release/1.16
  1154) SITL_OUT=${SITL_OUT:-$HOME/yoonho_ws/isaac_verify_restore/out/sitl_v1154}
        PX4_DIR=${PX4_DIR:-$HOME/yoonho_ws/PX4-Autopilot-v1154}                   # git worktree at tag v1.15.4
        PX4_MSGS_INSTALL=${PX4_MSGS_INSTALL:-$SITL_OUT/px4_msgs_ws/install} ;;    # msg files of the v1.15.4 tree
  *) echo "env.sh: SITL_PX4 must be 1162 or 1154" >&2; return 1 2>/dev/null || exit 1 ;;
esac
ROS_DISTRO_DIR=${ROS_DISTRO_DIR:-/opt/ros/jazzy}
export REPO SITL_OUT PX4_DIR SITL_PX4
# drop_eval.launch.py / run_gazebo_eval.py read these (container defaults otherwise)
export DROP_PX4_DIR=$PX4_DIR
export DROP_PX4_ETC=$SITL_OUT/px4/etc            # build etc + repo airframe (4900_ on v1.16.2, 4020_ on v1.15.4)
export DROP_PX4_ROOTFS=$SITL_OUT/px4/rootfs
export DROP_PX4_LOG=$SITL_OUT/px4/px4_drop.log
export DROP_POLICY_PKG=$REPO/ros2_ws/src/drop_policy
# plant: "match" = rotor drag 0 (repository value, exp_063 rerun); "drag" = default 8.06428e-05 (exp_064)
export DROP_PLANT=${DROP_PLANT:-match}
export DROP_GZ_MODELS=$SITL_OUT/models/$DROP_PLANT
# keep this simulator off the network and away from other ROS / Gazebo users (PX4 rcS copies ROS_DOMAIN_ID to UXRCE_DDS_DOM_ID)
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-77} GZ_PARTITION=${GZ_PARTITION:-drop_sitl}
export GZ_IP=127.0.0.1
set +u
source $ROS_DISTRO_DIR/setup.bash
source $PX4_MSGS_INSTALL/setup.bash
source $SITL_OUT/ws/install/setup.bash 2>/dev/null || echo "env.sh: $SITL_OUT/ws/install missing -- run build_sitl.sh"
