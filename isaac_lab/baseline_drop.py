"""Rule-based (NO learning) release baselines — Table 1 arms T0-T3 (P0-6).

These answer the question the paper cannot currently answer: *what does RL
actually buy over classical release logic?* Every arm flies the SAME env, the
SAME release envelope, and is scored by the SAME harness as the learned arms
(``eval_harness.py``), so the rows are directly comparable.

All four share one scripted approach controller (blind cruise -> steer at the
perceived target -> descend into the release altitude band) and differ ONLY in
the release rule:

  T0 ``hover``  — fly over the target, stop, drop. The degenerate vision-drop
                  strategy from the literature (detect, hover-align, release
                  from rest). Should be accurate and SLOW: it exists to make
                  the delivery-time axis mean something.
  T1 ``ccip``   — fire at the first admissible instant, i.e. as soon as the
                  CCIP impact-point error falls inside the release radius.
                  The textbook continuously-computed-impact-point rule.
  T2 ``argmin`` — port of AeroThrow's online release-timing reassessment:
                  propagate the vehicle state over a short horizon, evaluate
                  the predicted impact error at every step of it, and fire when
                  the argmin collapses to NOW. Strongest non-privileged rule.
  T3 ``oracle`` — T2 plus a PRIVILEGED residual: the payload's true fall is
                  integrated forward under the env's own drag ODE with the
                  env's own per-episode wind and ballistic coefficient, and the
                  offset from the nominal CCIP is emitted on the residual
                  action channel — i.e. the correction the learned residual is
                  trying to discover. This is the classical upper bound for the
                  residual mechanism, and it saturates exactly like the learned
                  one when the drift exceeds +-residual_scale.

                  Until 2026-08-26 this drift came from ``ballistic_impact``'s
                  analytic wind term, which assumes the payload adopts the full
                  wind speed instantly. It does not (tau ~ 2.5 s vs a ~1 s
                  fall), so the "oracle" over-corrected ~5x, flew that far
                  upwind of the marker, and scored BELOW the do-nothing hover
                  arm — an upper bound underneath its own baseline. Any Table 1
                  T3 number printed before that date is void.

Fairness notes (state them in the paper):
  * T0-T2 use only quantities the policy also observes: the PERCEIVED
    (reveal-gated, pixel-quantized) target and the vehicle's own state.
  * T3 additionally reads the true wind/drag and is labelled an oracle.
  * The success criterion is the TRUE marker for every arm, as for the policy.
  * No arm gets a widened release envelope: the same gate (impact radius,
    altitude band, speed / vertical-speed / tilt / rate limits, payload
    attached) applies to all, learned and rule-based alike.

Usage (inside isaac-verify), 200 paired episodes per arm:

    /workspace/isaaclab/isaaclab.sh -p baseline_drop.py --arm argmin \\
        --task Isaac-DroneAirdrop-V20-Direct-v0 --episodes 200 --num_envs 200 \\
        --seed 1000 --out-json /workspace/eval/T2_argmin.json
"""

import argparse

from isaaclab.app import AppLauncher

parser = argparse.ArgumentParser(description="Rule-based release baselines (T0-T3).")
parser.add_argument("--arm", type=str, default="argmin",
                    choices=["hover", "ccip", "argmin", "oracle",
                             "windccip", "bottledrop", "hoverwind", "nmpc"],
                    help="Release rule: T0 hover / T1 ccip / T2 argmin / T3 oracle; wind-aware "
                         "external arms (baseline_wind.py): windccip / bottledrop / hoverwind; nmpc (reduced-model MPC + disturbance observer + argmin on the MPC's predicted states; see baseline_nmpc.py).")
parser.add_argument("--task", type=str, default="Isaac-DroneAirdrop-Task-v0")
parser.add_argument("--wind_tau", type=float, default=None, metavar="SEC",
                    help="Ornstein-Uhlenbeck correlation time of the wind, seconds. "
                         "Omit (or 0) for the trained condition: one draw per episode, "
                         "held constant. >0 makes the wind time-varying with the SAME "
                         "stationary distribution, so the ablation isolates time "
                         "variation rather than wind strength.")
parser.add_argument("--dr_scale", type=float, default=None,
                    help="A-group DR strength. Must match the learned arm being compared against.")
parser.add_argument("--release_10hz", action="store_true",
                    help="Resolve the release on the 10 Hz policy grid instead of at "
                         "physics rate (the ablation arm for release-timing resolution).")
parser.add_argument("--episodes", type=int, default=200)
parser.add_argument("--num_envs", type=int, default=200,
                    help="Paired evaluation needs num_envs >= episodes.")
parser.add_argument("--seed", type=int, default=1000,
                    help="Eval seed. Keep DISJOINT from the training seeds (42/43/44).")
parser.add_argument("--unpaired", action="store_true",
                    help="Score every episode instead of one per env slot (loses pairing).")
parser.add_argument("--state_source", type=str, default="true", choices=["true", "observed"],
                    help="State the release rule and the approach controller read (E6). true = the "
                         "simulator's state (default, the original arms). observed = the policy's own "
                         "observation channels: velocity and altitude decoded from the perturbed "
                         "observation (odometry delay, per-step noise, per-episode bias), and the "
                         "horizontal position from the observed target offset once the marker is "
                         "detected (the true position before, when the arm flies blind anyway). "
                         "--arm nmpc (E21): the MPC, its reference, the blind cruise and the release rule read the "
                         "same decoded state; its disturbance observer follows --wind_est_state.")
parser.add_argument("--obs_decode", type=str, default="direct", choices=["direct", "fused"],
                    help="How --state_source observed turns the policy observation into (position, altitude) (exp_090). "
                         "direct (default, E6/E20o/E21) = target offset [0:2] x 20 m and altitude [18] x 20 m. fused = "
                         "every channel of the same single observation that carries the same quantity: the offset is the "
                         "inverse-variance mean of [0:2] and of the offset implied by the predicted-impact error [2:4] "
                         "x 10 m (the channel the policy aims with, half the noise in metres), the altitude the mean of "
                         "[5] and [18]. Memoryless, no privileged input.")
parser.add_argument("--request_lead", type=int, default=0, metavar="K",
                    help="argmin / windccip / nmpc (exp_090): request the drop when the horizon minimum of the predicted "
                         "error is at most K policy steps ahead (and inside the release radius, marker detected), so "
                         "that the env's 100 Hz release test -- the one the learned policy's request also goes through "
                         "-- resolves the instant. 0 (default) = request only when the minimum is NOW, which lets the "
                         "10 Hz noisy estimate decide the instant; bit-identical to before.")
parser.add_argument("--blind_heading", type=str, default="velocity", choices=["velocity", "yaw"],
                    help="Direction of the blind cruise before the marker is detected, every arm (exp_090). velocity "
                         "(default, all runs before exp_090) = the current velocity direction, which keeps the handoff "
                         "velocity noise and drifts with the wind, so some passes never come within the 7 m detection "
                         "radius. yaw = the vehicle's yaw (the cruise heading; observation [11:13] when "
                         "--state_source observed), as the learned policies fly it.")
parser.add_argument("--scenario_sync", action="store_true",
                    help="Paired scenarios across SCRIPTS (E5): re-seed right before the scored reset and keep the "
                         "per-step noise in lock-step per env slot (cfg noise_sync_seed = --seed), so "
                         "play.py --paired_eval and baseline_drop.py at the same --seed/--num_envs fly the "
                         "same scenario in every slot. Also writes per-slot scenario fields and the signed "
                         "landing-error fields (E11). Off by default: without it the run is bit-identical "
                         "to before.")
parser.add_argument("--out-json", type=str, default=None)
# --- approach controller knobs (shared by every arm) ---
parser.add_argument("--approach_speed", type=float, default=4.0, help="m/s cap on the run-in.")
parser.add_argument("--release_alt", type=float, default=6.0,
                    help="Target altitude for the run-in (must sit inside the envelope band).")
parser.add_argument("--kp_xy", type=float, default=0.6, help="Approach P gain (1/s).")
parser.add_argument("--pass_speed", type=float, default=None,
                    help="Override the flight profile: fly a CONSTANT-SPEED delivery pass at "
                         "this speed instead of whatever the arm defaults to. Defaults are set "
                         "per arm (see FLIGHT PROFILE below); pass 0 to force P-control.")
parser.add_argument("--video", type=str, default=None,
                    help="Record the run to MP4 in this directory (offscreen -- no X display and "
                         "no window needed). Requires --enable_cameras; implies --show. "
                         "Isaac Sim cannot create a Vulkan surface on a TigerVNC X server, so "
                         "offscreen rendering is the reliable way to actually SEE a drop on a "
                         "headless VM. Never use on a measurement run: rendering costs time.")
parser.add_argument("--video_length", type=int, default=1200,
                    help="Frames to record (policy steps). 1200 @ 10 Hz = 120 s of sim time.")
parser.add_argument("--show", action="store_true",
                    help="Viewing mode for the livestream/GUI: turn on the target beacon and "
                         "payload markers and lock a chase camera on the PAYLOAD, so the "
                         "release and the fall read clearly. Mirrors play.py --show. Costs "
                         "render time -- never use it for measurement runs.")
parser.add_argument("--p_control", action="store_true",
                    help="Force the legacy P-control (decelerate-onto-target) profile on every "
                         "arm, reproducing the pre-2026-08-27 baselines.")
parser.add_argument("--release_descent", type=float, default=0.0,
                    metavar="RATE",
                    help="Dive-and-release: hold a constant descent of RATE m/s while above "
                         "--release_alt instead of levelling off, so the arm fires WHILE "
                         "descending. Wind drift scales with t_fall^2 and a descending release "
                         "shortens the fall, so a level baseline is handed a systematically "
                         "longer fall than a policy that dives. Needed to compare geometry-for-"
                         "geometry against L0 (which chose alt 3.53 m, vz -1.17 m/s).")
parser.add_argument("--kp_z", type=float, default=0.8, help="Altitude P gain (1/s).")
parser.add_argument("--lat_steer_gain", type=float, default=0.0, metavar="K",
                    help="E20 lateral steering (argmin / windccip constant-speed pass only). The predicted "
                         "landing-point error (the arm's own prediction: nominal CCIP for argmin, the "
                         "wind-corrected prediction for windccip, minus the perceived target) is split into "
                         "along-track and cross-track parts (track = ground velocity, commanded bearing below "
                         "0.5 m/s); a cross-track velocity -K * e_cross (1/s, capped at the pass speed) is "
                         "added to v_des and the sum is rescaled to the pass speed. 0 (default) = off, "
                         "bit-identical to before. Rejected for every other arm (nmpc included).")
parser.add_argument("--horizon", type=int, default=12,
                    help="argmin/oracle: predicted-impact horizon in policy steps.")
parser.add_argument("--hover_radius", type=float, default=0.8,
                    help="hover arm: fire once inside this horizontal distance of the perceived "
                         "target. Cannot be tighter than the perception cell (pixel_cell_k*slant, "
                         "~0.7 m at the release altitude) or the arm never fires at all.")
parser.add_argument("--hover_speed", type=float, default=0.6,
                    help="hover arm: fire only below this horizontal speed (the 'stopped' test).")
parser.add_argument("--marker_dist", type=float, nargs=2, default=None,
                    metavar=("LO", "HI"),
                    help="Override handoff.marker_dist_range. Training draws [18, 22]; pass a "
                         "disjoint band (e.g. 26 30) for the UNSEEN-range evaluation condition.")
# --- moving target (must mirror training) ---
parser.add_argument("--moving_target", action="store_true")
parser.add_argument("--target_motion", type=str, default=None, choices=["gm", "cv", "ca", "ct"])
parser.add_argument("--no_handoff_dr", action="store_true")
parser.add_argument("--no_dyn_dr", action="store_true")
# --- wind-condition parity with play.py (no effect when absent) ---
parser.add_argument("--wind_gust", type=float, default=None, metavar="FRAC",
                    help="Realistic wind: keep the per-episode mean wind and add an OU gust of "
                         "FRAC x the wind std with correlation time --wind_tau (mirrors play.py).")
parser.add_argument("--model_err_set", nargs="+", default=None, metavar="KEY=VAL",
                    help="Override model_err cfg fields at evaluation (mirrors play.py), e.g. "
                         "wind_gust_model=none wind_std=2.449 wind_max=8.165 wind_speed_dist=gaussian.")
# --- wind-aware arms (baseline_wind.py) ---
parser.add_argument("--wind_source", type=str, default="est", choices=["est", "true", "zero"],
                    help="Wind fed to the wind-aware arms. est = onboard estimator (the arm). "
                         "true = the env's true wind (PRIVILEGED, DIAGNOSTIC ONLY). zero = no wind.")
parser.add_argument("--wind_lpf_tau", type=float, default=None, metavar="SEC",
                    help="Low-pass time constant of the wind estimate (default: baseline_wind.WIND_LPF_TAU_S).")
parser.add_argument("--wind_est_state", type=str, default="true", choices=["true", "observed"],
                    help="State the wind estimator of the wind-aware arms reads (E20o). true = the simulator's "
                         "velocity and attitude (default; every run before E20o, including --state_source "
                         "observed = E6). observed = the policy observation's velocity [6:9] x 10 m/s and "
                         "attitude (roll/pi [9], pitch/pi [10], sin/cos yaw [11:13]) -- the same odometry delay, "
                         "per-step noise and per-episode bias the policy sees; acceleration = difference of the "
                         "observed velocity. Requires --state_source observed and a wind-aware arm, or --arm nmpc "
                         "(E21: its disturbance observer then reads the observed velocity [6:9] x 10 m/s).")
parser.add_argument("--wind_lpf_domain", type=str, default=None, choices=["wind", "accel"],
                    help="Where the estimator's low-pass sits (default: baseline_wind.WIND_LPF_DOMAIN).")
parser.add_argument("--wind_drag_M", type=float, default=None,
                    help="Airframe linear drag coefficient, 1/s (default: identified value).")
parser.add_argument("--wind_drag_c", type=float, default=None,
                    help="Airframe quadratic drag coefficient, 1/m (default: identified value).")
parser.add_argument("--wind_id_dump", type=str, default=None, metavar="PATH",
                    help="Run the wind estimator passively on ANY arm and dump (velocity, drag "
                         "specific force) samples for calm-air identification of the drag model.")
parser.add_argument("--bd_no_wind_profile", action="store_true",
                    help="bottledrop ablation: uniform wind instead of the source's log profile.")
# --- --arm nmpc (logic in baseline_nmpc.py) ---
parser.add_argument("--nmpc_predictor", type=str, default="mpc", choices=["mpc", "cv"],
                    help="nmpc: state sequence the release rule is evaluated on. 'cv' keeps the MPC "
                         "tracking but uses argmin's constant-velocity extrapolation (ablation).")
parser.add_argument("--nmpc_no_dob", action="store_true",
                    help="nmpc: disable the disturbance observer (ablation).")
parser.add_argument("--nmpc_cfg", type=str, default=None, metavar="K=V,...",
                    help="nmpc: override NmpcParams fields, e.g. 'q_p_xy=4,dob_c=2'.")
parser.add_argument("--pass_diag", type=str, default=None, metavar="JSON",
                    help="Any arm: write pass-tracking diagnostics (cross-track / speed / altitude "
                         "error against the straight pass line) to this file. Read-only.")
AppLauncher.add_app_launcher_args(parser)
args_cli = parser.parse_args()

app_launcher = AppLauncher(args_cli)
simulation_app = app_launcher.app

import math  # noqa: E402

import gymnasium as gym  # noqa: E402
import torch  # noqa: E402
from isaaclab_tasks.utils import parse_env_cfg  # noqa: E402

import baseline_nmpc  # noqa: E402
import baseline_wind  # noqa: E402
import drone_airdrop  # noqa: F401,E402
import eval_harness  # noqa: E402
from drone_airdrop.math_utils import (  # noqa: E402
    ballistic_impact,
    integrate_payload_impact,
    predict_impact_nominal,
)


def _perceived(u: torch.nn.Module, pos_xy: torch.Tensor) -> torch.Tensor:
    """The target the POLICY would see: the pixel-quantized / reveal-gated
    estimate when the env models perception, the true marker otherwise."""
    p = getattr(u, "_perceived_target_xy", None)
    if p is None or not bool(u.cfg.perception.pixel_quantize):
        return u._target_xy
    return p


# Observation layout of the task env (task_env._get_observations): [0:2] target offset / 20 m,
# [6:9] velocity / 10 m/s, [18] altitude / 20 m. observe_wind inserts its channels AFTER these.
OBS_REL, OBS_VEL, OBS_ALT = slice(0, 2), slice(6, 9), 18
# Attitude channels of the same layout: [9] roll / pi, [10] pitch / pi, [11] sin yaw, [12] cos yaw
# (the channels the residual's accumulator reads, math_utils.tilt_channels).
OBS_ROLL, OBS_PITCH, OBS_SYAW, OBS_CYAW = 9, 10, 11, 12


# exp_090 (--obs_decode fused): [2:4] predicted-impact error / 10 m, [5] -altitude / 20 m.
OBS_ERR, OBS_ALT_NEG = slice(2, 4), 5


def _observed_state_fused(obs, u, aim_xy, pos_xy_true):
    """``_observed_state`` from every redundant channel of the same observation (--obs_decode fused, exp_090).

    The policy also receives the predicted-impact error e = p_nom(x, v) + r - target (x 10 m; r = the arm's own last
    residual action). With the observed velocity and altitude the same nominal predictor gives the lead
    l = p_nom(0, v), so target - x = l + r - e. Per step that has sd sqrt((10 s)^2 + (s_v t_f)^2) against 20 s for the
    direct channel (s = obs_noise_std, s_v = vel_noise_mps); the two are averaged with inverse-variance weights."""
    try:
        o = obs["policy"]
    except (TypeError, KeyError, IndexError):
        o = obs
    _, _, vel_xy, vz = _observed_state(obs, u, aim_xy, pos_xy_true)
    alt = 10.0 * (o[:, OBS_ALT] - o[:, OBS_ALT_NEG])
    lead = u._nominal_impact(torch.zeros_like(vel_xy), vel_xy, vz, alt.clamp(min=0.05))
    err = o[:, OBS_ERR] * 10.0
    own = u._residual_action * float(u.cfg.residual.scale) if bool(u.cfg.residual.enabled) else torch.zeros_like(err)
    rel_dir, rel_err = o[:, OBS_REL] * 20.0, lead + own - err
    dd = u.cfg.dyn_dr
    t_f = torch.sqrt(2.0 * alt.clamp(min=0.05) / float(u.cfg.drop.gravity))
    v_dir = (20.0 * dd.obs_noise_std) ** 2
    v_err = (10.0 * dd.obs_noise_std) ** 2 + (dd.vel_noise_mps * t_f) ** 2
    w = (v_dir / (v_dir + v_err)).unsqueeze(-1)
    w = torch.where((err.abs() < 9.5).all(-1, keepdim=True), w, torch.zeros_like(w))   # channel clips at 10 m
    rel = w * rel_err + (1.0 - w) * rel_dir
    det = getattr(u, "_detected", None)
    pos_xy = torch.where(det.unsqueeze(-1), aim_xy - rel, pos_xy_true) if det is not None else pos_xy_true
    return pos_xy, alt, vel_xy, vz


def _observed_state(obs, u, aim_xy, pos_xy_true):
    """(pos_xy, alt, vel_xy, vz) as the policy observes them (--state_source observed)."""
    try:
        o = obs["policy"]
    except (TypeError, KeyError, IndexError):
        o = obs
    det = getattr(u, "_detected", None)
    rel = o[:, OBS_REL] * 20.0
    pos_xy = (torch.where(det.unsqueeze(-1), aim_xy - rel, pos_xy_true) if det is not None else pos_xy_true)
    vel = o[:, OBS_VEL] * 10.0
    return pos_xy, o[:, OBS_ALT] * 20.0, vel[:, :2], vel[:, 2]


STATE_DECODERS = {"direct": _observed_state, "fused": _observed_state_fused}


def _observed_wind_meas(obs):
    """(vel_w [N,3], body_z_w [N,3]) for the wind estimator from the policy observation (--wind_est_state observed)."""
    try:
        o = obs["policy"]
    except (TypeError, KeyError, IndexError):
        o = obs
    vel = o[:, OBS_VEL] * 10.0
    roll, pitch = o[:, OBS_ROLL] * math.pi, o[:, OBS_PITCH] * math.pi
    yaw = torch.atan2(o[:, OBS_SYAW], o[:, OBS_CYAW])
    return vel, baseline_wind.body_z_from_euler(roll, pitch, yaw)


def _predict_series(u, pos_xy, vel_xy, alt, vz, steps, dt):
    """Constant-velocity roll-out of the CCIP prediction over a short horizon.

    The honest analogue of AeroThrow's NMPC-horizon propagation: we have no
    NMPC, so the vehicle is extrapolated at its current velocity (the run-in is
    near-constant-velocity by construction). Returns [N, steps+1] predicted
    impact points and altitudes."""
    out = []
    for k in range(steps + 1):
        t = k * dt
        p_k = pos_xy + vel_xy * t
        a_k = (alt + vz * t).clamp(min=0.05)
        # vz is carried through the roll-out (constant-velocity extrapolation),
        # so the CCIP at each horizon step uses the descent rate the vehicle
        # would actually have there — see math_utils.ballistic_impact HISTORY.
        out.append(u._nominal_impact(p_k, vel_xy, vz, a_k))
    return torch.stack(out, dim=1)  # [N, steps+1, 2]


def _heading_unit(obs, u):
    """Unit vector of the vehicle's yaw (--blind_heading yaw): observed [sin, cos] or the simulator's attitude."""
    if args_cli.state_source == "observed":
        try:
            o = obs["policy"]
        except (TypeError, KeyError, IndexError):
            o = obs
        h = torch.stack([o[:, OBS_CYAW], o[:, OBS_SYAW]], dim=-1)
    else:
        w, x, y, z = u._robot.data.root_quat_w.unbind(-1)
        h = torch.stack([1.0 - 2.0 * (y * y + z * z), 2.0 * (w * z + x * y)], dim=-1)
    return h / torch.linalg.norm(h, dim=-1, keepdim=True).clamp(min=1e-6)


def _request(errs, radius, lead, detected):
    """--request_lead K > 0: the minimum of the predicted error over the horizon lies at most K steps ahead and is
    admissible. The request is then held while the env's 100 Hz test waits for the crossing (exp_090)."""
    m, i = errs.min(dim=1)
    return (i <= lead) & (m <= radius) & detected


LEAD_ARMS = ("argmin", "windccip", "nmpc")
LAT_STEER_ARMS = ("argmin", "windccip")


def _lat_steer(v_des, err_xy, vel_xy, k, speed, v_min=0.5):
    """E20: steer on the cross-track part of the predicted landing-point error.

    v_des  [N,2] constant-speed pass command (|v_des| = speed);
    err_xy [N,2] predicted landing point - target (the arm's own predictor);
    vel_xy [N,2] ground velocity. Track direction = vel_xy / |vel_xy| when
    |vel_xy| >= v_min, else the commanded bearing. The release timing can only
    slide the landing point ALONG the track, so the cross-track part is what is
    left for steering: v_lat = -k * e_cross (capped at +-speed) along the left
    normal of the track. The sum is rescaled to ``speed``, so the term turns the
    pass without changing the pass speed (the arm stays a constant-speed pass).
    Returns (new v_des, e_cross)."""
    s = torch.linalg.norm(vel_xy, dim=-1, keepdim=True)
    d_cmd = v_des / torch.linalg.norm(v_des, dim=-1, keepdim=True).clamp(min=1e-6)
    d = torch.where(s >= v_min, vel_xy / s.clamp(min=1e-6), d_cmd)
    left = torch.stack([-d[:, 1], d[:, 0]], dim=-1)
    e_cross = (err_xy * left).sum(-1, keepdim=True)
    v = v_des + torch.clamp(-k * e_cross, -speed, speed) * left
    return v / torch.linalg.norm(v, dim=-1, keepdim=True).clamp(min=1e-6) * speed, e_cross.squeeze(-1)


def _check_lat_steer(arm, k, pass_speed):
    """--lat_steer_gain is defined only on the constant-speed pass of argmin / windccip."""
    if k == 0.0:
        return
    if k < 0.0:
        raise SystemExit(f"[baseline] --lat_steer_gain must be >= 0 (got {k})")
    if arm not in LAT_STEER_ARMS:
        raise SystemExit(f"[baseline] --lat_steer_gain is only for --arm {'/'.join(LAT_STEER_ARMS)} (got {arm})")
    if pass_speed is None or pass_speed <= 0.0:
        raise SystemExit("[baseline] --lat_steer_gain needs a constant-speed pass (pass_speed > 0)")


class BaselineController:
    """Scripted approach + one of the four release rules."""

    def __init__(self, u, arm: str):
        self.u, self.arm = u, arm
        self.dt = u.cfg.sim.dt * u.cfg.decimation
        self.act_dim = int(u.cfg.action_space)
        self.res_scale = float(u.cfg.residual.scale)
        self.has_residual = self.act_dim >= 7 and bool(u.cfg.residual.enabled)
        self.gate_radius = float(u.cfg.release.radius)

        # FLIGHT PROFILE -- part of what each arm IS, not a tuning knob.
        #
        #   T0 hover  -> P-control. Decelerating onto the target and stopping is
        #                the whole point of this arm: it is the degenerate
        #                "place" strategy the delivery-time axis exists to expose.
        #   T1/T2/T3  -> constant-speed pass. These are RELEASE-TIMING rules, and
        #                a timing rule is only meaningful on a trajectory that
        #                actually flies through; the computer picks the instant.
        #
        # Why this is not optional (measured 2026-08-27): under P-control the
        # commanded speed is proportional to the remaining range, so speed and
        # range go to zero TOGETHER and the predicted impact meets the target
        # only overhead at a standstill. Every arm therefore released at walking
        # pace -- T2 at 0.76 m/s against a 4 m/s cruise -- which is a PLACE, not
        # a throw. That matters because every error the learned residual exists
        # to remove (release-delay drift, self-velocity drag, wind carry) scales
        # with release speed and is identically zero at a standstill. Comparing
        # a learned throw against scripted places would beat our own approach
        # controller rather than the published release rule.
        #
        # Note this is NOT a gain-tuning problem: v = kp * range makes both
        # vanish together for ANY kp, so no P gain produces a throw.
        if args_cli.p_control:
            self.pass_speed = 0.0
        elif args_cli.pass_speed is not None:
            self.pass_speed = float(args_cli.pass_speed)
        else:
            self.pass_speed = (0.0 if self.arm in ("hover", "hoverwind")
                               else float(args_cli.approach_speed))
        self.lat_k = float(args_cli.lat_steer_gain)
        _check_lat_steer(self.arm, self.lat_k, self.pass_speed)

        # Wind-aware arms (and the passive identification dump) -- baseline_wind.py.
        self.wind = None
        if self.arm in baseline_wind.ARMS or args_cli.wind_id_dump:
            self.wind = baseline_wind.WindArm(
                u, self.arm, lin_m=args_cli.wind_drag_M, quad_c=args_cli.wind_drag_c,
                tau_s=args_cli.wind_lpf_tau, domain=args_cli.wind_lpf_domain,
                wind_source=args_cli.wind_source,
                id_dump=args_cli.wind_id_dump, bd_wind_profile=not args_cli.bd_no_wind_profile)

    # -------- privileged residual (T3 only) --------
    def _oracle_residual(self, pos_xy, vel_xy, alt, vz):
        """Delegates to ``DroneAirdropEnv.oracle_impact_residual`` — the single
        definition, shared with ``play.py --oracle_residual``. Keeping a second
        copy here is how the predictor and the plant drifted apart before
        (Rule 30/31)."""
        return self.u.oracle_impact_residual(pos_xy, vel_xy, alt, vz, self.res_scale)

    # -------- release rules --------
    def _want_drop(self, pos_xy, vel_xy, alt, vz, aim_xy, residual):
        u, dc = self.u, self.u.cfg.drop
        speed_xy = torch.linalg.norm(vel_xy, dim=-1)

        def err_of(impact):
            return torch.linalg.norm(impact + residual * self.res_scale - aim_xy, dim=-1)

        if self.arm in ("hover", "hoverwind"):
            # T0: over the target and stopped. CCIP at rest reduces to "am I
            # above it", so this is the classical detect -> hover -> drop.
            # hoverwind: same test against the upwind-shifted hover point.
            hover_xy = aim_xy - self.wind.hover_offset if self.arm == "hoverwind" else aim_xy
            d_xy = torch.linalg.norm(hover_xy - pos_xy, dim=-1)
            return ((d_xy <= args_cli.hover_radius) & (speed_xy <= args_cli.hover_speed)
                    & (vz.abs() <= 1.0))

        nominal = u._nominal_impact(pos_xy, vel_xy, vz, alt)
        if self.arm == "ccip":
            # T1: first admissible instant.
            return err_of(nominal) <= self.gate_radius
        if self.arm == "bottledrop":
            # PX4 bottle_drop: drop when distance_real < precision AND
            # distance_real < future_distance, the latter one loop period ahead
            # at the current ground velocity (here: one policy step). The env
            # gate then resolves the instant at 100 Hz on the same distance.
            # (Holding the pickle on the precision test alone fired on the first
            # 10 Hz step of the correction, ~1.4 m out -- tried, see report.)
            now = err_of(nominal)
            return (now <= self.gate_radius) & (now < err_of(nominal + vel_xy * self.dt))

        # T2/T3: fire when the predicted-impact error is at its horizon minimum
        # NOW (AeroThrow Alg. 1) and that minimum is admissible.
        series = _predict_series(u, pos_xy, vel_xy, alt, vz, args_cli.horizon, self.dt)
        errs = torch.linalg.norm(
            series + (residual * self.res_scale).unsqueeze(1) - aim_xy.unsqueeze(1), dim=-1)
        if args_cli.request_lead > 0:
            return _request(errs, self.gate_radius, args_cli.request_lead, u._detected)
        return (errs.argmin(dim=1) == 0) & (errs[:, 0] <= self.gate_radius)

    # -------- one policy step --------
    def __call__(self, obs, u):
        a = u.cfg.action
        pos = u._robot.data.root_pos_w - u.scene.env_origins
        vel = u._robot.data.root_lin_vel_w
        pos_xy, alt, vel_xy, vz = pos[:, :2], pos[:, 2], vel[:, :2], vel[:, 2]

        aim_xy = _perceived(u, pos_xy)
        if args_cli.state_source == "observed":
            pos_xy, alt, vel_xy, vz = STATE_DECODERS[args_cli.obs_decode](obs, u, aim_xy, pos_xy)
        detected = getattr(u, "_detected", None)
        if detected is None:
            detected = torch.ones_like(alt, dtype=torch.bool)

        residual = (self._oracle_residual(pos_xy, vel_xy, alt, vz) if self.arm == "oracle"
                    else torch.zeros(u.num_envs, 2, device=u.device))
        if self.wind is not None:
            # Returns zeros in passive (identification-dump) mode.
            if args_cli.wind_est_state == "observed":
                residual = residual + self.wind.step(pos_xy, vel_xy, alt, vz, meas=_observed_wind_meas(obs))
            else:
                residual = residual + self.wind.step(pos_xy, vel_xy, alt, vz)

        # --- approach: P-control toward the target, capped at approach_speed.
        # Before acquisition the marker position is not observable, so hold the
        # handoff velocity (blind cruise) exactly as the policy must.
        steer_xy = aim_xy
        if self.arm == "oracle":
            # A wind-corrected RELEASE RULE is useless if the vehicle still flies
            # straight at the marker: hovering over the marker puts the REAL
            # impact a full drift downwind of it, so the gate (which now tests
            # the real impact) never opens. The oracle therefore also flies the
            # upwind offset — target - drift — so that the real impact and the
            # marker coincide. Both halves are needed; either alone is worse
            # than doing nothing.
            steer_xy = aim_xy - residual * self.res_scale
        elif self.arm in ("windccip", "bottledrop"):
            # Same two-halves argument as the oracle, with the ESTIMATED drift.
            steer_xy = aim_xy - residual * self.res_scale
        elif self.arm == "hoverwind":
            steer_xy = aim_xy - self.wind.hover_offset
        to_target = steer_xy - pos_xy
        if self.pass_speed > 0.0:
            # Constant-speed delivery pass: hold speed along the bearing to the
            # aim point and let the release rule pick the instant. This is what a
            # CARP/CCIP pass actually is -- you do not decelerate onto the target,
            # you fly through and the computer picks the moment.
            brg = to_target / torch.linalg.norm(to_target, dim=-1, keepdim=True).clamp(min=1e-6)
            v_des = brg * self.pass_speed
            if self.lat_k > 0.0:
                # E20: the same predicted landing point the release rule tests (err_of in _want_drop).
                pred = u._nominal_impact(pos_xy, vel_xy, vz, alt) + residual * self.res_scale
                v_des, _ = _lat_steer(v_des, pred - aim_xy, vel_xy, self.lat_k, self.pass_speed)
        else:
            v_des = torch.clamp(args_cli.kp_xy * to_target,
                                -args_cli.approach_speed, args_cli.approach_speed)
        blind = ~detected
        if bool(blind.any()):
            v_now = vel_xy / torch.linalg.norm(vel_xy, dim=-1, keepdim=True).clamp(min=1e-6)
            if args_cli.blind_heading == "yaw":
                v_now = _heading_unit(obs, u)
            v_des = torch.where(blind.unsqueeze(-1), v_now * args_cli.approach_speed, v_des)
        vz_des = torch.clamp(args_cli.kp_z * (args_cli.release_alt - alt), -2.0, 2.0)
        if args_cli.release_descent > 0.0:
            # Above the target altitude, command the descent rate outright; the P
            # law only takes over as a floor once the band is reached. The arm is
            # therefore still moving down when the release rule fires.
            vz_des = torch.where(alt > args_cli.release_alt,
                                 torch.full_like(alt, -abs(args_cli.release_descent)),
                                 vz_des)

        drop = self._want_drop(pos_xy, vel_xy, alt, vz, aim_xy, residual)

        act = torch.zeros(u.num_envs, self.act_dim, device=u.device)
        act[:, 0] = torch.clamp(v_des[:, 0] / a.vx_scale, -1.0, 1.0)
        act[:, 1] = torch.clamp(v_des[:, 1] / a.vy_scale, -1.0, 1.0)
        act[:, 2] = torch.clamp(vz_des / a.vz_scale, -1.0, 1.0)
        act[:, 3] = 0.0
        if self.act_dim >= 5:
            act[:, 4] = torch.where(drop, torch.ones_like(alt), -torch.ones_like(alt))
        if self.has_residual:
            act[:, 5:7] = residual
        return act


ARM_NAMES = {"hover": "T0_hover_drop", "ccip": "T1_ccip_threshold",
             "argmin": "T2_predictive_argmin", "oracle": "T3_model_oracle_residual",
             "nmpc": "T2n_reduced_mpc_argmin",
             **baseline_wind.ARM_NAMES}  # not "wind": drag on the payload's OWN velocity dominates


def main():
    env_cfg = parse_env_cfg(args_cli.task, num_envs=args_cli.num_envs)
    env_cfg.seed = args_cli.seed
    if args_cli.moving_target:
        env_cfg.moving_target_force = True
    if args_cli.target_motion is not None:
        env_cfg.phase_cfg.target_motion_model = args_cli.target_motion
    if args_cli.no_handoff_dr:
        env_cfg.handoff.randomize = False
    if args_cli.marker_dist is not None:
        env_cfg.handoff.marker_dist_range = tuple(args_cli.marker_dist)
    if args_cli.no_dyn_dr:
        env_cfg.dyn_dr.enabled = False
    if args_cli.release_10hz:
        env_cfg.release.decide_at_physics_rate = False
    if args_cli.dr_scale is not None:
        env_cfg.model_err.scale = args_cli.dr_scale
    if args_cli.wind_tau is not None:
        env_cfg.model_err.wind_tau_s = args_cli.wind_tau
    if args_cli.wind_gust is not None:
        env_cfg.model_err.wind_gust_frac = args_cli.wind_gust
    for kv in args_cli.model_err_set or []:
        k, v = kv.split("=", 1)
        old = getattr(env_cfg.model_err, k)  # AttributeError on a typo
        setattr(env_cfg.model_err, k, type(old)(v))
        print(f"[baseline] model_err.{k}: {old} -> {getattr(env_cfg.model_err, k)}")
    if args_cli.arm in baseline_wind.ARMS:
        # Same authority as the oracle arm and the supervised residual (2.0 m),
        # so the correction saturates in the same regime as the learned arms.
        env_cfg.residual.scale = env_cfg.residual.oracle_scale
    if args_cli.arm == "oracle":
        # The oracle keeps the wider authority it was measured with; tightening
        # the LEARNED residual's range must not silently saturate T3 and move
        # the baseline. _ccip scales the action channel by residual.scale, so
        # raising that one number is the whole change.
        env_cfg.residual.scale = env_cfg.residual.oracle_scale
    if args_cli.show or args_cli.video:
        # Same viewing setup play.py uses. The camera tracks the PAYLOAD rather
        # than the drone: while carried it rides underneath (so the drone is in
        # frame anyway), and after release it follows the payload down to the
        # ground, which is the part worth watching.
        env_cfg.show_markers = True
        env_cfg.viewer.origin_type = "asset_root"
        env_cfg.viewer.asset_name = "payload"
        env_cfg.viewer.env_index = 0
        env_cfg.viewer.eye = (-2.5, -2.0, 1.1)
        env_cfg.viewer.lookat = (0.0, 0.0, 0.0)

    env_cfg.__post_init__()
    if args_cli.scenario_sync:
        if not hasattr(env_cfg, "noise_sync_seed"):
            raise SystemExit("[baseline] --scenario_sync is task-env only")
        env_cfg.noise_sync_seed = int(args_cli.seed)

    env = gym.make(args_cli.task, cfg=env_cfg,
                   render_mode="rgb_array" if args_cli.video else None)
    if args_cli.video:
        import os as _os
        _os.makedirs(args_cli.video, exist_ok=True)
        env = gym.wrappers.RecordVideo(
            env, video_folder=args_cli.video, step_trigger=lambda step: step == 0,
            video_length=args_cli.video_length, disable_logger=True)
        print(f"[baseline] recording {args_cli.video_length} frames -> {args_cli.video}", flush=True)
    u = env.unwrapped
    if args_cli.wind_est_state != "true" and (args_cli.state_source != "observed"
                                              or args_cli.arm not in baseline_wind.ARMS + ("nmpc",)):
        raise SystemExit("[baseline] --wind_est_state observed needs --state_source observed and a wind-aware arm "
                         "or --arm nmpc")
    if args_cli.obs_decode != "direct" and args_cli.state_source != "observed":
        raise SystemExit("[baseline] --obs_decode needs --state_source observed")
    if args_cli.request_lead < 0 or (args_cli.request_lead > 0 and args_cli.arm not in LEAD_ARMS):
        raise SystemExit(f"[baseline] --request_lead K > 0 is only for --arm {'/'.join(LEAD_ARMS)}")
    if args_cli.lat_steer_gain != 0.0 and args_cli.arm not in LAT_STEER_ARMS:
        _check_lat_steer(args_cli.arm, args_cli.lat_steer_gain, args_cli.pass_speed)  # raises (nmpc included)
    if args_cli.arm == "nmpc":
        nmpc_obs = {}   # E21: empty (= the pre-E21 call) unless the observed flags are set
        if args_cli.state_source == "observed":
            nmpc_obs["observed_fn"] = STATE_DECODERS[args_cli.obs_decode]
        if args_cli.wind_est_state != "true":
            nmpc_obs["dob_meas_fn"] = _observed_wind_meas
        if args_cli.blind_heading == "yaw":
            nmpc_obs["heading_fn"] = _heading_unit
        ctrl = baseline_nmpc.NmpcDropController(u, args_cli, _perceived, **nmpc_obs)
    else:
        ctrl = BaselineController(u, args_cli.arm)
    act_fn = ctrl
    if args_cli.pass_diag:
        act_fn = baseline_nmpc.PassDiagnostics(u, ctrl, ctrl.pass_speed, args_cli.release_alt, _perceived)
    print(f"[baseline] arm={ARM_NAMES[args_cli.arm]} task={args_cli.task} seed={args_cli.seed} "
          f"profile={'p_control' if ctrl.pass_speed <= 0.0 else f'pass@{ctrl.pass_speed:.1f}m/s'} "
          f"gate_radius={ctrl.gate_radius:.2f} residual_scale={ctrl.res_scale:.2f} "
          f"{'(PRIVILEGED wind/drag)' if args_cli.arm == 'oracle' else ''}", flush=True)
    wind_priv = args_cli.arm in baseline_wind.ARMS and args_cli.wind_source == "true"
    wind_meta = {}
    if getattr(ctrl, "wind", None) is not None:
        wind_meta = {"wind_source": args_cli.wind_source, "wind_drag_M": ctrl.wind.lin_m,
                     "wind_drag_c": ctrl.wind.quad_c, "wind_lpf_tau": ctrl.wind.tau_s, "wind_lpf_domain": ctrl.wind.domain,
                     "bd_wind_profile": not args_cli.bd_no_wind_profile,
                     **({"wind_est_state": args_cli.wind_est_state} if args_cli.wind_est_state != "true" else {})}
        print(f"[baseline] wind arm: {wind_meta} "
              f"{'(PRIVILEGED true wind, DIAGNOSTIC)' if wind_priv else ''}", flush=True)

    eval_harness.run_and_report(
        env, act_fn,
        name=ARM_NAMES[args_cli.arm],
        episodes=args_cli.episodes,
        paired=not args_cli.unpaired,
        meta={"task": args_cli.task, "seed": args_cli.seed, "learned": False,
              "privileged": args_cli.arm == "oracle" or wind_priv,
              "approach_speed": args_cli.approach_speed,
              "release_alt": args_cli.release_alt, "horizon": args_cli.horizon,
              "pass_speed": ctrl.pass_speed,
              "flight_profile": "p_control" if ctrl.pass_speed <= 0.0 else "constant_speed_pass",
              "hover_radius": args_cli.hover_radius, "hover_speed": args_cli.hover_speed,
              **({"state_source": args_cli.state_source} if args_cli.state_source != "true" else {}),
              **({"lat_steer_gain": args_cli.lat_steer_gain} if args_cli.lat_steer_gain != 0.0 else {}),
              **({"blind_heading": args_cli.blind_heading} if args_cli.blind_heading != "velocity" else {}),
              **({"obs_decode": args_cli.obs_decode} if args_cli.obs_decode != "direct" else {}),
              **({"request_lead": args_cli.request_lead} if args_cli.request_lead != 0 else {}),
              **wind_meta, **getattr(ctrl, "extra_meta", {}),
              **({"wind_est_state": args_cli.wind_est_state}
                 if args_cli.arm == "nmpc" and args_cli.wind_est_state != "true" else {})},
        out_json=args_cli.out_json,
        scenario_seed=args_cli.seed if args_cli.scenario_sync else None,
    )
    if getattr(ctrl, "wind", None) is not None:
        ctrl.wind.finish(args_cli.out_json)
    if args_cli.pass_diag:
        act_fn.write(args_cli.pass_diag, getattr(ctrl, "diag_summary", dict)())
    env.close()


if __name__ == "__main__":
    main()
    simulation_app.close()
