# Source me: environment for the second simulator (Gazebo Harmonic + PX4 SITL + ROS 2) built by build_sitl.sh.
# Everything generated lives under $SITL_OUT; the repository and the PX4 source tree are not modified.
REPO=${REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}
SITL_OUT=${SITL_OUT:-$HOME/yoonho_ws/isaac_verify_restore/out/sitl}
PX4_DIR=${PX4_DIR:-$HOME/yoonho_ws/PX4-Autopilot}
PX4_MSGS_INSTALL=${PX4_MSGS_INSTALL:-$HOME/yoonho_ws/ros2_ws/install}   # px4_msgs release/1.16 (built by build_sitl.sh if absent)
ROS_DISTRO_DIR=${ROS_DISTRO_DIR:-/opt/ros/jazzy}
export REPO SITL_OUT PX4_DIR
# drop_eval.launch.py / run_gazebo_eval.py read these (container defaults otherwise)
export DROP_PX4_DIR=$PX4_DIR
export DROP_PX4_ETC=$SITL_OUT/px4/etc            # build etc + 4900_gz_x500_drop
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
