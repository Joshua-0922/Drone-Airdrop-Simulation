#!/usr/bin/env python3
"""Run drop-policy episodes in Gazebo + PX4 SITL, one fresh launch per episode (run INSIDE the
drone-airdrop-harmonic container, after sourcing /root/ros2_ws and /workspace/ros2_ws installs).

  python3 run_gazebo_eval.py --out /tmp/gz_eval [--only S1_straight] [--arms T0,T2,L0,RMR] [--reps 5]

Each scenario fixes the Isaac handoff state (heading, cruise speed, altitude, distance, lateral offset)
and a constant wind -- deterministic test conditions, no domain randomization. The drone is spawned
on the ground `runup` metres before the handoff point, facing the approach heading.
Arms: T0 (hover and release), T2 (1 m/s pass + release-timing rule), L0 (RL flight policy), RMR
(L0 + running-mean residual), GRU (ablation). One result JSON per episode: <scenario>_<arm>_r<k>.json
(existing results are skipped, so an interrupted matrix resumes). Aggregate with agg_gazebo_eval.py.
Wind: one gz.msgs.Vector3d on /ocean_current 4 s after launch (drop_eval.launch.py); the Hydrodynamics
plugins of the airframe and the payload use it as the air velocity. Steady and uniform -- no gust.
"""
import argparse, json, math, os, subprocess, time

MODELS = os.environ.get("DROP_GZ_MODELS", "/workspace/gazebo_models")         # container defaults;
PKG = os.environ.get("DROP_POLICY_PKG", "/workspace/ros2_ws/src/drop_policy")  # scripts/sitl/ sets both
SCENARIOS = {  # name: heading_deg, speed, alt, marker_dist, lateral, wind (x, y) ENU m/s
    # inside the Isaac handoff ranges (task_env.HandoffCfg): alt 6-8 m, speed 2-6 m/s, heading +-30 deg,
    # marker 18-22 m, lateral +-3 m; wind inside the training range (0-6 m/s). exp_043 used alt 9-11 m.
    "S1_straight":      dict(heading=0,   speed=4.0, alt=7.0, dist=20.0, lat=0.0,  wind=(0.0, 0.0)),
    "S2_left20_slow":   dict(heading=20,  speed=3.0, alt=6.5, dist=19.0, lat=2.0,  wind=(0.0, 0.0)),
    "S3_right25_fast":  dict(heading=-25, speed=5.0, alt=7.5, dist=21.0, lat=-2.0, wind=(0.0, 0.0)),
    "W1_cross3":        dict(heading=0,   speed=4.0, alt=7.0, dist=20.0, lat=0.0,  wind=(0.0, 3.0)),
    "W2_head4":         dict(heading=0,   speed=4.0, alt=7.0, dist=20.0, lat=0.0,  wind=(-4.0, 0.0)),
    "W3_tail3":         dict(heading=0,   speed=4.0, alt=7.0, dist=20.0, lat=0.0,  wind=(3.0, 0.0)),
}
TARGET = (40.0, 10.0)
RUNUP = 18.0


VIDEO_SENSORS = '<plugin name="gz::sim::systems::Sensors" filename="gz-sim-sensors-system"><render_engine>ogre2</render_engine></plugin>'


def video_cameras(tx, ty, hx, hy, frames):
    """Two static cameras saving frames to disk: a wide side view of the whole approach and a close
    view of the drop point. Camera looks along its link +x; positive pitch tilts it down."""
    ux, uy = tx - hx, ty - hy; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L; nx, ny = -uy, ux
    mx, my = (tx + hx) / 2.0, (ty + hy) / 2.0
    wide = (mx - nx * 20.0, my - ny * 20.0, 6.0, math.atan2(ny, nx), 0.18)        # 20 m to the side of the midpoint
    cx, cy = tx - ux * 6.0 - nx * 7.0, ty - uy * 6.0 - ny * 7.0                    # 6 m short, 7 m to the side of the target
    close = (cx, cy, 3.0, math.atan2(ty - cy, tx - cx), 0.3)
    out = []
    for name, (x, y, z, yaw, pitch), hfov in (("cam_wide", wide, 1.5), ("cam_close", close, 1.1)):
        out.append(f"""<model name="{name}"><static>true</static><pose>{x:.2f} {y:.2f} {z:.2f} 0 {pitch} {yaw:.4f}</pose>
  <link name="link"><sensor name="{name}" type="camera"><always_on>1</always_on><update_rate>30</update_rate>
    <camera><horizontal_fov>{hfov}</horizontal_fov><image><width>960</width><height>540</height><format>R8G8B8</format></image>
    <clip><near>0.1</near><far>200</far></clip><save enabled="true"><path>{frames}/{name}</path></save></camera></sensor></link></model>""")
    return "\n".join(out)


def cleanup():
    for pat in ("[g]z sim", "[p]x4_sitl_default/bin/px4", "[M]icroXRCEAgent", "[p]arameter_bridge",
                "[d]rone_controller", "[d]rop_mission", "[r]os2 launch drop_policy", "[g]z topic -e"):
        subprocess.run(["pkill", "-9", "-f", pat], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)


def run(name, sc, arm, out, video=False, rep=0, models=f"{PKG}/models/drop_policy_models.npz"):
    h = math.radians(sc["heading"]); u = (math.cos(h), math.sin(h)); n = (-u[1], u[0])
    back = sc["dist"] + RUNUP
    sx = TARGET[0] - u[0] * back + n[0] * sc["lat"]
    sy = TARGET[1] - u[1] * back + n[1] * sc["lat"]
    tag = f"{name}_{arm}_r{rep}"
    world = f"/tmp/drop_world_{tag}.sdf"
    tpl = open(f"{MODELS}/worlds/drop_world.sdf.in").read()
    open(world, "w").write(tpl.replace("@TX@", str(TARGET[0])).replace("@TY@", str(TARGET[1]))
                           .replace("@SX@", f"{sx:.3f}").replace("@SY@", f"{sy:.3f}").replace("@SYAW@", f"{h:.5f}"))
    if video:
        hx, hy = TARGET[0] - u[0] * sc["dist"], TARGET[1] - u[1] * sc["dist"]
        frames = f"{out}/frames_{tag}"
        w = open(world).read().replace("</world>", VIDEO_SENSORS + "\n" + video_cameras(TARGET[0], TARGET[1], hx, hy, frames) + "\n  </world>")
        open(world, "w").write(w)
    res = f"{out}/{tag}.json"
    params = f"/tmp/drop_params_{tag}.yaml"
    open(params, "w").write(f"""drop_mission_node:
  ros__parameters:
    models_path: {models}
    target_x: {TARGET[0]}
    target_y: {TARGET[1]}
    spawn_x: {sx:.3f}
    spawn_y: {sy:.3f}
    heading_deg: {float(sc['heading'])}
    cruise_speed: {sc['speed']}
    cruise_alt: {sc['alt']}
    marker_dist: {sc['dist']}
    arm: {arm}
    result_path: {res}
    tag: {tag}
""")
    if os.path.exists(res):
        print(f"{tag}: result exists, skipped", flush=True)
        return json.load(open(res))
    cleanup()
    t0 = time.time()
    log = open(f"{out}/{tag}.log", "w")
    p = subprocess.Popen(["ros2", "launch", "drop_policy", "drop_eval.launch.py", f"world:={world}",
                          f"params:={params}", f"wind_x:={sc['wind'][0]:.3f}", f"wind_y:={sc['wind'][1]:.3f}"],
                         stdout=log, stderr=subprocess.STDOUT)
    if video:   # gz-sensors renders (and saves) a camera only while its image topic has a subscriber
        subs = " & ".join(f"gz topic -e -t /world/drop_world/model/{c}/link/link/sensor/{c}/image > /dev/null"
                          for c in ("cam_wide", "cam_close"))
        subprocess.Popen(["bash", "-c", f"sleep 6; {subs}; wait"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while time.time() - t0 < 240 and not os.path.exists(res):
        time.sleep(1)
    wall_to_result = time.time() - t0   # land_sim_t / this = real-time factor (sim clock starts with gz sim)
    time.sleep(3)
    p.terminate()
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
    cleanup()
    if not os.path.exists(res):
        print(f"{tag}: NO RESULT after {time.time()-t0:.0f}s (see {out}/{tag}.log, /tmp/px4_drop.log)", flush=True)
        return None
    r = json.load(open(res))
    rel = r.get("release") or {}
    r.update(scenario=name, rep=rep, wind_enu=list(sc["wind"]), wind_steady=True, wall_s=round(time.time() - t0, 1),
             wall_to_result_s=round(wall_to_result, 1),
             release_speed=rel.get("speed_xy"), release_alt=rel.get("alt"), release_vz=rel.get("vz"))
    json.dump(r, open(res, "w"), indent=1)
    print(f"{tag}: {r['outcome']} err={r.get('impact_err')} release v={rel.get('speed_xy')} alt={rel.get('alt')} "
          f"deliver={r.get('deliver_time_s')} wall={r['wall_s']}s", flush=True)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/gz_eval")
    ap.add_argument("--only", default="")
    ap.add_argument("--arms", default="T0,T2,L0,RMR")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--video", action="store_true", help="add two cameras and save frames (needs GPU rendering)")
    ap.add_argument("--models", default=f"{PKG}/models/drop_policy_models.npz", help="model npz (e.g. a fine-tuned RMR)")
    ap.add_argument("--random", type=int, default=0, help="N random scenarios R000.. drawn from the Isaac handoff / wind "
                    "ranges instead of the fixed six (data for fitting or fine-tuning the residual; use --arms L0 --reps 1)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.random:   # task_env.HandoffCfg ranges, wind speed U[0, 6] m/s in a uniform direction, steady
        import random
        g = random.Random(a.seed); SCENARIOS = {}
        for k in range(a.random):
            w, d = g.uniform(0.0, 6.0), g.uniform(-math.pi, math.pi)
            SCENARIOS[f"R{k:03d}"] = dict(heading=g.uniform(-30, 30), speed=g.uniform(2, 6), alt=g.uniform(6, 8),
                                          dist=g.uniform(18, 22), lat=g.uniform(-3, 3), wind=(w * math.cos(d), w * math.sin(d)))
    for name, sc in SCENARIOS.items():
        if a.only and name not in a.only.split(","):
            continue
        for arm in a.arms.split(","):
            for k in range(a.reps):
                run(name, sc, arm, a.out, a.video, k, a.models)
