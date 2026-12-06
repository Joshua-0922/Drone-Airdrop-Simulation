"""Numpy deployment core of the Isaac Lab drop policy -- no ROS, no torch.

Mirrors, line for line, what the Isaac task env (isaac_lab/drone_airdrop/task_env.py) computes:
  * observation (26 ch)            -> TaskEnv._get_observations (no sensor noise at deployment;
                                      marker acquired DETECT_DELAY after entering the reveal radius)
  * action processing              -> TaskEnv._pre_physics_step (clip, rate limit 0.2, scale 4/3/3/1,
                                      descent command floor -1.5 m/s)
  * nominal impact predictor       -> DroneAirdropEnv._nominal_impact (latency-propagated, drag 0.07)
  * learned residual               -> play.py _SLResidual, impact = nominal + clip(d, +-2 m), no smoothing.
                                      RMR (running-mean residual MLP, the main method) or GRU (ablation)
  * release decision               -> TaskEnv._resolve_release (gate & wants_drop & first crossing)
  * scripted baselines T0 / T2     -> baseline_drop.py arms ``hover`` / ``argmin`` (same action path and gate)
World frame is ENU (x East, y North, z Up), body frame FLU -- the Isaac convention. ``frames``
converts from PX4 NED/FRD. Golden tests: test/test_policy_core.py (vs the torch originals; the
constants below are asserted against the cfg defaults parsed by isaac_lab/_export_deploy.py).
Audit of 2026-11-28 (F450 / PX4-PID plant, L0 l0_s2r7): notes/experiments/exp_062_sitl_rmr_port_prep.md
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

# ---------------------------------------------------------------- constants (Isaac cfg values)
G = 9.81
ACT_SCALE = np.array([4.0, 3.0, 3.0, 1.0])     # ActionCfg vx/vy/vz/yaw scales
VZ_DOWN_MAX = 1.5                               # ActionCfg.vz_down_max: descent command floor (PX4 MPC_Z_VEL_MAX_DN)
RATE_LIMIT = 0.2                                # ActionCfg.rate_limit
DROP_THRESHOLD = 0.5                            # action[4] > 0.5 -> wants drop
RELEASE_DELAY_MEAN = 0.0813                     # ModelErrCfg.release_delay_mean (predictor models the mean; bench 2026-11-08)
PAYLOAD_MOUNT_Z = -0.14                         # payload hangs 0.14 m below the body origin
PAYLOAD_GROUND_Z, PAYLOAD_LAND_EPS = 0.0, 0.10  # landing latch plane
DRAG_COEF_NOMINAL = 0.07                        # DropCfg.payload_drag_coef_nominal
RESIDUAL_SCALE = 2.0                            # ResidualCfg.oracle_scale (play.py SL injection)
REVEAL_RADIUS = 7.0                             # PerceptionCfg.reveal_radius
POLICY_DT = 0.1                                 # sim.dt 0.01 * decimation 10
DETECT_DELAY = 0.093                            # mean of DynDRCfg.detect_delay_range_s (0.076, 0.110): camera -> detector latency
EPISODE_STEPS = 200                             # TaskCfg.episode_length_s 20 s at 10 Hz (time-left channel)
GATE = dict(radius=1.5, alt_min=5.0, alt_max=8.0, max_speed=5.0, max_vz=0.5, max_tilt=0.35, max_ang_vel=4.0)
# baseline_drop.py as run for the paper tables (_b9_chain.sh): T0 = --arm hover --release_alt 5.3,
# T2 = --arm argmin --pass_speed 1.0 --release_alt 5.3; everything else is that script's default.
BASELINE = dict(approach_speed=4.0, release_alt=5.3, kp_xy=0.6, kp_z=0.8, pass_speed=1.0, horizon=12,
                hover_radius=0.8, hover_speed=0.6)


# ---------------------------------------------------------------- frames
_NED2ENU = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])
_FLU2FRD = np.diag([1.0, -1.0, -1.0])


def quat_to_rot(q_wxyz) -> np.ndarray:
    w, x, y, z = q_wxyz
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def euler_xyz(R: np.ndarray) -> tuple[float, float, float]:
    """Isaac Lab euler_xyz_from_quat on a rotation matrix (roll, pitch, yaw in (-pi, pi])."""
    roll = math.atan2(R[2, 1], R[2, 2])
    pitch = math.asin(max(-1.0, min(1.0, -R[2, 0])))
    yaw = math.atan2(R[1, 0], R[0, 0])
    return roll, pitch, yaw


def px4_to_enu(pos_ned, vel_ned, q_ned_frd_wxyz, angvel_frd):
    """PX4 vehicle_odometry (NED world, FRD body) -> ENU world / FLU body, as the Isaac env sees it."""
    pos = _NED2ENU @ np.asarray(pos_ned, float)
    vel = _NED2ENU @ np.asarray(vel_ned, float)
    R = _NED2ENU @ quat_to_rot(q_ned_frd_wxyz) @ _FLU2FRD
    ang = _FLU2FRD @ np.asarray(angvel_frd, float)
    return pos, vel, R, ang


def enu_vel_to_ned(v_enu_xyz, yaw_rate_enu):
    """ENU velocity + CCW yaw rate -> PX4 NED velocity + yaw rate (CW positive)."""
    v = _NED2ENU @ np.asarray(v_enu_xyz, float)   # the swap matrix is its own inverse
    return v, -float(yaw_rate_enu)


# ---------------------------------------------------------------- networks
def _elu(x):
    return np.where(x > 0, x, np.expm1(np.minimum(x, 0.0)))


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


class _MLP:
    """Linear/ELU stack stored as ``<prefix>_<2i>_weight`` / ``_bias`` (torch Sequential indices)."""

    def __init__(self, m, prefix):
        idx = sorted(int(k.split("_")[1]) for k in m if k.startswith(prefix + "_") and k.endswith("_weight"))
        self.W = [np.asarray(m[f"{prefix}_{i}_weight"], float) for i in idx]
        self.b = [np.asarray(m[f"{prefix}_{i}_bias"], float) for i in idx]

    def __call__(self, x):
        for W, b in zip(self.W[:-1], self.b[:-1]):
            x = _elu(W @ x + b)
        return self.W[-1] @ x + self.b[-1]


class Actor(_MLP):
    """rsl_rl actor (26 -> 256 -> 256 -> 7 for l0_s2r7; sizes come from the npz), ELU. Mean action."""

    def __init__(self, m):
        super().__init__(m, "actor")


_TILT_IDX = (9, 10, 11, 12, 6, 7, 21, 22)  # roll, pitch, sin yaw, cos yaw, vx, vy, cmd vx, cmd vy


def tilt_channels(obs):
    """math_utils.tilt_channels: the 10 channels whose running mean carries the wind."""
    roll, pitch, sy, cy, vx, vy, cx, cyaw = (obs[i] for i in _TILT_IDX)
    return np.array([roll, pitch, roll * cy, roll * sy, pitch * cy, pitch * sy, vx, vy, cx, cyaw], float)


class RMRResidual:
    """Running-Mean Residual (_fit_sl_residual._Exported + play.py _SLResidual, use_gi branch):
    [obs 26 | mean since handoff of tilt_channels 10 | (v_xy - v_xy at the first step) / count 2]
    -> standardize -> MLP -> impact-point correction in metres."""

    def __init__(self, m):
        self.net = _MLP(m, "rmr")
        self.mu, self.sd = np.asarray(m["rmr_mu"], float), np.asarray(m["rmr_sd"], float)
        self.reset()

    def reset(self):
        self.acc, self.cnt, self.v0 = np.zeros(10), 0.0, None

    def features(self, obs):
        obs = np.asarray(obs, float)
        if self.v0 is None:
            self.v0 = obs[6:8].copy()
        self.acc += tilt_channels(obs)
        self.cnt += 1.0
        return np.concatenate([obs, self.acc / self.cnt, (obs[6:8] - self.v0) / self.cnt])

    def __call__(self, obs):
        return self.net((self.features(obs) - self.mu) / self.sd)


class GRUResidual:
    """Ablation arm. _fit_sl_seq Exported: standardize -> GRUCell(26->64) -> Linear(64->2). Metres."""

    def __init__(self, m):
        self.w_ih, self.w_hh = m["gru_w_ih"], m["gru_w_hh"]
        self.b_ih, self.b_hh = m["gru_b_ih"], m["gru_b_hh"]
        self.hw, self.hb = m["gru_head_w"], m["gru_head_b"]
        self.mu, self.sd = m["gru_mu"], m["gru_sd"]
        self.h = np.zeros(self.w_hh.shape[1])

    def reset(self):
        self.h[:] = 0.0

    def __call__(self, obs):
        x = (obs - self.mu) / self.sd
        H = self.h.shape[0]
        gi, gh = self.w_ih @ x + self.b_ih, self.w_hh @ self.h + self.b_hh
        r = _sigmoid(gi[:H] + gh[:H])
        z = _sigmoid(gi[H:2 * H] + gh[H:2 * H])
        n = np.tanh(gi[2 * H:] + r * gh[2 * H:])
        self.h = (1.0 - z) * n + z * self.h
        return self.hw @ self.h + self.hb


# ---------------------------------------------------------------- ballistics
def time_to_fall(alt, vz, g=G):
    h = max(alt, 0.0)
    return max((vz + math.sqrt(vz * vz + 2.0 * g * h)) / g, 0.0)


def nominal_impact(pos_xy, vel_xy, vz, alt):
    """DroneAirdropEnv._nominal_impact: propagate over the mean release latency, fall the payload's
    geometry, first-order drag on the inherited velocity. No wind (that is the residual's job)."""
    tau = RELEASE_DELAY_MEAN
    p = np.asarray(pos_xy, float) + np.asarray(vel_xy, float) * tau
    a = alt + vz * tau
    fall = a + PAYLOAD_MOUNT_Z - (PAYLOAD_GROUND_Z + PAYLOAD_LAND_EPS)
    tf = time_to_fall(fall, vz)
    return p + np.asarray(vel_xy, float) * tf - DRAG_COEF_NOMINAL * np.asarray(vel_xy, float) * tf * tf


def release_gate(d_impact, alt, speed_xy, vz, roll, pitch, ang_norm, attached):
    c = GATE
    return bool(d_impact <= c["radius"] and c["alt_min"] <= alt <= c["alt_max"] and speed_xy <= c["max_speed"]
                and abs(vz) <= c["max_vz"] and abs(roll) <= c["max_tilt"] and abs(pitch) <= c["max_tilt"]
                and ang_norm <= c["max_ang_vel"] and attached)


def make_residual(models, kind):
    """kind: "none" | "rmr" | "gru" | "auto" (RMR when its weights are in the npz, else GRU)."""
    if kind == "auto":
        kind = "rmr" if "rmr_mu" in models else "gru"
    return {"none": lambda m: None, "rmr": RMRResidual, "gru": GRUResidual}[kind](models)


# ---------------------------------------------------------------- scripted baselines (baseline_drop.py)
def baseline_action(arm, pos, vel, target_xy, detected):
    """Raw 7-D action of BaselineController.__call__ for T0 (``hover``) or T2 (``argmin``); it goes
    through the same clip / rate limit / scaling and the same release gate as the learned policy."""
    b = BASELINE
    pos_xy, alt, vel_xy, vz = np.asarray(pos[:2], float), float(pos[2]), np.asarray(vel[:2], float), float(vel[2])
    to = np.asarray(target_xy, float) - pos_xy
    if arm == "T2":     # constant-speed pass along the bearing to the target
        v_des = to / max(np.linalg.norm(to), 1e-6) * b["pass_speed"]
    else:               # T0: P-control onto the target and stop
        v_des = np.clip(b["kp_xy"] * to, -b["approach_speed"], b["approach_speed"])
    if not detected:    # blind cruise: hold the current direction at approach_speed
        v_des = vel_xy / max(np.linalg.norm(vel_xy), 1e-6) * b["approach_speed"]
    vz_des = float(np.clip(b["kp_z"] * (b["release_alt"] - alt), -2.0, 2.0))
    if arm == "T0":
        drop = (np.linalg.norm(to) <= b["hover_radius"] and np.linalg.norm(vel_xy) <= b["hover_speed"]
                and abs(vz) <= 1.0)
    else:               # fire when the predicted-impact error over the horizon is smallest NOW
        errs = [np.linalg.norm(nominal_impact(pos_xy + vel_xy * k * POLICY_DT, vel_xy, vz,
                                              max(alt + vz * k * POLICY_DT, 0.05)) - target_xy)
                for k in range(b["horizon"] + 1)]
        drop = int(np.argmin(errs)) == 0 and errs[0] <= GATE["radius"]
    return np.array([np.clip(v_des[0] / ACT_SCALE[0], -1, 1), np.clip(v_des[1] / ACT_SCALE[1], -1, 1),
                     np.clip(vz_des / ACT_SCALE[2], -1, 1), 0.0, 1.0 if drop else -1.0, 0.0, 0.0])


ARMS = {"L0": ("none", ""), "RMR": ("rmr", ""), "GRU": ("gru", ""), "RES": ("auto", ""),
        "T0": ("none", "T0"), "T2": ("none", "T2")}   # arm -> (residual kind, scripted baseline)


# ---------------------------------------------------------------- policy state machine piece
@dataclass
class DropPolicy:
    """One episode of the Isaac policy loop. Call ``reset`` at handoff, ``step`` at 10 Hz,
    ``release_check`` at the state-estimate rate (Isaac resolves the release at 100 Hz).
    ``arm``: L0 (actor only) | RMR | GRU | RES (RMR if exported, else GRU) | T0 | T2 (scripted)."""
    models: dict
    target_xy: np.ndarray
    arm: str = "L0"
    prev_action: np.ndarray = field(default_factory=lambda: np.zeros(4))
    residual_m: np.ndarray = field(default_factory=lambda: np.zeros(2))

    def __post_init__(self):
        kind, self.baseline = ARMS[self.arm]
        self.actor = Actor(self.models)
        self.res = make_residual(self.models, kind)
        self.reset(np.zeros(3))

    def reset(self, cruise_vel_enu):
        """Handoff. Isaac seeds prev_action (and the LPF) at the cruise velocity command."""
        self.prev_action = np.clip(np.array([cruise_vel_enu[0] / ACT_SCALE[0], cruise_vel_enu[1] / ACT_SCALE[1], 0.0, 0.0]), -1, 1)
        if self.res is not None:
            self.res.reset()
        self.residual_m = np.zeros(2)
        self.step_count = 0
        self.detected = False
        self._within_age = 0.0
        self.wants_drop = False
        self.released = False
        self.attached = True
        self._d_prev = math.inf

    # -- aiming solution: (corrected impact - target), |.|, t_fall
    def ccip(self, pos, vel):
        nom = nominal_impact(pos[:2], vel[:2], vel[2], pos[2])
        imp = nom + np.clip(self.residual_m, -RESIDUAL_SCALE, RESIDUAL_SCALE)   # zeros without a residual
        err = imp - self.target_xy
        return err, float(np.linalg.norm(err)), time_to_fall(pos[2], vel[2])

    def observation(self, pos, vel, R, ang, det):
        roll, pitch, yaw = euler_xyz(R)
        alt = pos[2]
        err, d_imp, tf = self.ccip(pos, vel)
        rel = self.target_xy - pos[:2]
        c = lambda x, s: float(np.clip(x / s, -1.0, 1.0))  # noqa: E731
        m = 1.0 if det else 0.0
        marker = [c(rel[0], 20.0) * m, c(rel[1], 20.0) * m, c(err[0], 10.0) * m, c(err[1], 10.0) * m,
                  float(np.clip(d_imp / 10.0, 0.0, 1.0)) * m]
        own = [c(0.0 - alt, 20.0), c(vel[0], 10.0), c(vel[1], 10.0), c(vel[2], 10.0),
               float(np.clip(roll / math.pi, -1, 1)), float(np.clip(pitch / math.pi, -1, 1)),
               math.sin(yaw), math.cos(yaw),
               c(ang[0], math.pi), c(ang[1], math.pi), c(ang[2], math.pi),
               float(np.clip(tf / 5.0, 0.0, 1.0)), float(np.clip(np.linalg.norm(vel[:2]) / 10.0, 0.0, 1.0)),
               float(np.clip(alt / 20.0, 0.0, 1.0)), 1.0 if self.attached else 0.0,
               float(np.clip(1.0 - self.step_count / EPISODE_STEPS, 0.0, 1.0))]
        return np.array(marker + own + list(self.prev_action) + [1.0 if det else 0.0], dtype=np.float32)

    def step(self, pos, vel, R, ang):
        """10 Hz policy step -> (velocity cmd ENU [vx,vy,vz], yaw rate). Updates residual and drop intent."""
        # marker acquisition: inside the reveal radius for at least the detector latency
        within = float(np.linalg.norm(self.target_xy - pos[:2])) <= REVEAL_RADIUS
        self.detected = within and self._within_age >= DETECT_DELAY
        self._within_age = self._within_age + POLICY_DT if within else 0.0
        obs = self.observation(pos, vel, R, ang, self.detected)
        raw = baseline_action(self.baseline, pos, vel, self.target_xy, self.detected) if self.baseline else self.actor(obs)
        a = np.clip(raw, -1.0, 1.0)
        lim = np.clip(a[:4], self.prev_action - RATE_LIMIT, self.prev_action + RATE_LIMIT)
        self.wants_drop = bool(a[4] > DROP_THRESHOLD)
        if self.res is not None:
            self.residual_m = self.res(obs)     # metres, raw (no EMA); used from the next sub-step on
        self.prev_action = lim
        self.step_count += 1
        cmd = lim * ACT_SCALE
        cmd[2] = max(cmd[2], -VZ_DOWN_MAX)
        return cmd[:3], float(cmd[3]), obs

    def release_check(self, pos, vel, R, ang) -> bool:
        """TaskEnv._resolve_release at the estimate rate. True exactly once: when to command the drop."""
        if self.released:
            return False
        roll, pitch, _ = euler_xyz(R)
        _, d_imp, _ = self.ccip(pos, vel)
        gate = release_gate(d_imp, pos[2], float(np.linalg.norm(vel[:2])), vel[2], roll, pitch,
                            float(np.linalg.norm(ang)), self.attached)
        crossed = d_imp >= self._d_prev
        self._d_prev = d_imp
        if self.wants_drop and gate and crossed:
            self.released = True
            return True
        return False
