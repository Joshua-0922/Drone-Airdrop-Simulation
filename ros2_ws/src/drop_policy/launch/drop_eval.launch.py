"""One drop episode in Gazebo Harmonic + PX4 SITL (v1.15.4 container; v1.16.2 native via scripts/sitl) with the Isaac Lab policy.

  ros2 launch drop_policy drop_eval.launch.py world:=/tmp/drop_world.sdf params:=/tmp/ep.yaml wind_x:=0 wind_y:=0

Processes: MicroXRCEAgent, gz sim (server, real time), ros_gz_bridge, PX4 SITL attached to the
pre-spawned x500_drop (airframe *_gz_x500_drop: 4020 in v1.15.4, 4900 in v1.16.2 where 4020 is gz_tiltrotor), drone_controller (LPF alpha 0.4 = Isaac),
drop_mission_node. The launch ends when drop_mission_node exits (result written).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, ExecuteProcess, RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# Paths default to the original container layout; scripts/sitl/ (repo root) sets them for a native build:
#   DROP_PX4_DIR    PX4-Autopilot tree with build/px4_sitl_default (v1.15.4 in the container, v1.16.2 native)
#   DROP_PX4_ETC    optional etc/ dir (copy of build/.../etc with the drop airframe added; empty = build etc)
#   DROP_PX4_ROOTFS optional PX4 working dir (parameters, dataman, logs; empty = build rootfs)
#   DROP_GZ_MODELS  gazebo_models dir (x500_drop, payload_drop, x_marker); DROP_PX4_LOG PX4 console log
PX4 = os.environ.get("DROP_PX4_DIR", "/opt/PX4-Autopilot")
PX4_ETC = os.environ.get("DROP_PX4_ETC", "")
PX4_ROOTFS = os.environ.get("DROP_PX4_ROOTFS", "") or f"{PX4}/build/px4_sitl_default/rootfs"
GZ_MODELS = os.environ.get("DROP_GZ_MODELS", "/workspace/gazebo_models")
PX4_LOG = os.environ.get("DROP_PX4_LOG", "/tmp/px4_drop.log")


def generate_launch_description():
    share = get_package_share_directory("drop_policy")
    world = LaunchConfiguration("world")
    params = LaunchConfiguration("params")
    wx, wy = LaunchConfiguration("wind_x"), LaunchConfiguration("wind_y")
    res_path = ":".join([GZ_MODELS, f"{PX4}/Tools/simulation/gz/models"])
    env = f"mkdir -p /tmp/runtime-root && export XDG_RUNTIME_DIR=/tmp/runtime-root && export GZ_SIM_RESOURCE_PATH={res_path} && "

    gz = ExecuteProcess(cmd=["bash", "-c", [env, "gz sim -s -r --headless-rendering ", world]], name="gz_sim", output="log")
    # Steady wind: one constant gz.msgs.Vector3d on /ocean_current, read by the Hydrodynamics plugins of the
    # airframe and the payload. 2026-12-08 (exp_074): the single `gz topic -p` at 4 s was sometimes lost and the
    # flight ran without wind (2 of 3 headwind flights under full CPU load here, apparently once in the original
    # server run). Both subscribers already existed at 4 s, so the loss is the one-shot publisher exiting before
    # the gz-transport connection is made. Now: wait (up to 30 s) until both subscribers exist, publish the same
    # value 3 times, and log the subscriber count ("WIND_SET ..." in the launch log) so every flight can be audited.
    wind = TimerAction(period=4.0, actions=[ExecuteProcess(
        cmd=["bash", "-c", ["n=0; for i in $(seq 60); do n=$(gz topic -i -t /ocean_current 2>/dev/null | grep -c 'gz.msgs.Vector3d'); "
                            "[ \"$n\" -ge 2 ] && break; sleep 0.5; done; for k in 1 2 3; do "
                            "gz topic -t /ocean_current -m gz.msgs.Vector3d -p 'x: ", wx, " y: ", wy, " z: 0'; sleep 0.5; done; "
                            "echo \"WIND_SET x=", wx, " y=", wy, " subscribers=$n checks=$i\""]],
        name="set_wind", output="screen")])
    agent = ExecuteProcess(cmd=["MicroXRCEAgent", "udp4", "-p", "8888"], name="xrce_agent", output="log")
    bridge = Node(package="ros_gz_bridge", executable="parameter_bridge", name="drop_bridge", output="log",
                  parameters=[{"config_file": os.path.join(share, "config", "gz_bridge.yaml")}])
    px4 = TimerAction(period=6.0, actions=[ExecuteProcess(
        cmd=["bash", "-c",
             env + f"mkdir -p {PX4_ROOTFS}; rm -f {PX4_ROOTFS}/parameters*.bson; "
             f"cd {PX4_ROOTFS} && PX4_GZ_STANDALONE=1 PX4_GZ_WORLD=drop_world "
             f"PX4_GZ_MODEL_NAME=x500_drop PX4_SIM_MODEL=gz_x500_drop "
             f"{PX4}/build/px4_sitl_default/bin/px4 -d" + (f" -w {PX4_ROOTFS} {PX4_ETC}" if PX4_ETC else "")
             + f" > {PX4_LOG} 2>&1"],
        name="px4_sitl", output="log")])
    ctrl = TimerAction(period=10.0, actions=[Node(package="drone_controller", executable="controller",
                                                    name="drone_controller", output="log",
                                                    parameters=[{"velocity_lpf_alpha": 0.4, "use_sim_time": True}])])
    mission = Node(package="drop_policy", executable="drop_mission", name="drop_mission_node",
                   output="screen", parameters=[params, {"use_sim_time": True}])
    mission_t = TimerAction(period=10.0, actions=[mission])
    return LaunchDescription([
        DeclareLaunchArgument("world"), DeclareLaunchArgument("params"),
        DeclareLaunchArgument("wind_x", default_value="0"), DeclareLaunchArgument("wind_y", default_value="0"),
        agent, gz, wind, bridge, px4, ctrl, mission_t,
        RegisterEventHandler(OnProcessExit(target_action=mission, on_exit=[EmitEvent(event=Shutdown())])),
    ])
