"""Wind-aware rule-based release baselines (external comparison arms C1-C3).

Three arms on top of ``baseline_drop.py``'s scripted approach controller. All of
them are fed by ONE onboard wind estimator and none of them reads the true wind,
the per-episode ballistic coefficient, the true release latency or the true
(unperceived) marker.

  ``windccip``   (C1) wind-aware CCIP. Same constant-speed pass and the same
                 release rule as T2 ``argmin``; the predicted impact point is the
                 quadratic-drag point-mass ODE integrated with the ESTIMATED wind
                 (Mathisen et al., Autonomous Robots 2020, eq. 3-4). The offset
                 from the env's nominal CCIP goes out on the residual action
                 channel and the aim point is shifted by the same amount, exactly
                 as the T3 oracle arm does.
  ``bottledrop`` (C2) port of PX4 v1.10.2 ``src/examples/bottle_drop`` (BSD-3):
                 0.01 s explicit-Euler fall with quadratic drag, logarithmic wind
                 profile (z0 = 0.03 m), vz = 0 at release, 0.084 s signal delay,
                 "release when within precision and about to get farther".
  ``hoverwind``  (C3) T0 hover drop with the hover point moved upwind by the
                 predicted drift of a drop from rest.

WIND ESTIMATOR (no anemometer). The airframe is a point mass under thrust along
its body z axis, gravity, and a horizontal aerodynamic force ``d``:

    m a = T b_z + d - m g e_z        =>   d_xy / m = a_xy - (a_z + g) b_xy / b_zz

so the drag specific force follows from the attitude (``b_z``) and the vehicle's
own acceleration alone -- no thrust measurement, no mass. In steady flight
(a = 0) this is the tilt-angle method (Neumann & Bartholmai 2015); with the
acceleration term it is the quantity PX4 EKF2's multirotor drag fusion reads off
the body x/y accelerometer. The drag model is the PX4 one,

    d / m = -M v_rel - c |v_rel| v_rel,      v_rel = v - w,

with ``M`` (1/s, momentum drag) and ``c`` (1/m, = rho / (2 B) in PX4's
ballistic-coefficient notation) IDENTIFIED from calm-air flights -- see
``fit_drag_model`` and the ``--fit`` entry point at the bottom. They are NOT
copied from the simulator's configuration. The model is inverted for ``v_rel``
every policy step and ``w = v - v_rel`` is low-passed.

This module is pure torch (no isaaclab import) so the math is unit-tested in
``tests/test_baseline_wind.py``.
"""

from __future__ import annotations

import json
import math
import os

import torch

try:
    from drone_airdrop.math_utils import integrate_payload_impact
except ImportError:
    # Outside a running Isaac app (the offline ``--fit`` entry point) the package
    # __init__ cannot import isaaclab; math_utils itself is pure torch.
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(
        "_bw_math_utils", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       "drone_airdrop", "math_utils.py"))
    _mu = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_mu)
    integrate_payload_impact = _mu.integrate_payload_impact

ARMS = ("windccip", "bottledrop", "hoverwind")
ARM_NAMES = {"windccip": "W1_wind_ccip", "bottledrop": "W2_px4_bottle_drop",
             "hoverwind": "W3_wind_hover_drop"}

# ---------------------------------------------------------------------------
# Identified airframe drag model. Least squares over 156,758 samples from four
# calm-air flights (--dr_scale 0, i.e. wind = 0): constant-speed passes at 1.0 /
# 2.5 / 4.0 m/s (seeds 900 / 901 / 902) and one hover approach (seed 903), own
# speed 0.2-4.4 m/s. Fit residual RMS 0.031 m/s^2 against a 0.310 m/s^2 signal.
# Reproduce: baseline_drop.py --wind_id_dump ... then baseline_wind.py --fit ...
# Overridable from the CLI (--wind_drag_M / --wind_drag_c).
# ---------------------------------------------------------------------------
DRAG_LIN_M = 0.00195   # 1/s
DRAG_QUAD_C = 0.03084  # 1/m
WIND_LPF_TAU_S = 1.0   # s, low-pass time constant (see WindEstimator)
WIND_LPF_DOMAIN = "wind"

# PX4 bottle_drop constants (bottle_drop.cpp / bottle_drop_params.c, v1.10.2)
BD_Z0 = 0.03          # BD_GPROPERTIES: ground roughness length, m
BD_T_SIGNAL = 0.084   # s between the drop signal and the object leaving
BD_DT = 0.01          # dt_freefall_prediction, s
BD_H_STOP = 0.05      # the fall loop runs while h > 0.05 m
BD_WIND_MIN = 0.5     # m/s; below it the source picks an arbitrary direction


# ---------------------------------------------------------------------------
# Estimator math
# ---------------------------------------------------------------------------
def body_z_from_quat(q: torch.Tensor) -> torch.Tensor:
    """World-frame body z axis from a (w, x, y, z) quaternion. [N,4] -> [N,3]."""
    w, x, y, z = q.unbind(-1)
    return torch.stack([2.0 * (x * z + w * y),
                        2.0 * (y * z - w * x),
                        1.0 - 2.0 * (x * x + y * y)], dim=-1)


def body_z_from_euler(roll: torch.Tensor, pitch: torch.Tensor, yaw: torch.Tensor) -> torch.Tensor:
    """World-frame body z axis from roll / pitch / yaw in the convention of
    ``isaaclab.utils.math.euler_xyz_from_quat`` (q = q_z(yaw) q_y(pitch) q_x(roll)),
    i.e. the third column of R_z R_y R_x. Equal to ``body_z_from_quat`` of that
    quaternion (unit-tested). [N] x 3 -> [N,3]. Used by the observed-state
    estimator (E20o), which reads the attitude from the policy observation."""
    cr, sr, cp, sp, cy, sy = (torch.cos(roll), torch.sin(roll), torch.cos(pitch),
                              torch.sin(pitch), torch.cos(yaw), torch.sin(yaw))
    return torch.stack([cy * sp * cr + sy * sr,
                        sy * sp * cr - cy * sr,
                        cp * cr], dim=-1)


def drag_specific_force(acc_w: torch.Tensor, body_z_w: torch.Tensor,
                        gravity: float = 9.81) -> torch.Tensor:
    """Horizontal aerodynamic specific force d_xy/m from acceleration + attitude.

    ``d_xy/m = a_xy - (a_z + g) * b_xy / b_zz`` -- thrust is along the body z
    axis, so whatever horizontal acceleration the tilt does not explain is the
    air. Exact for a horizontal ``d``; no thrust magnitude and no mass needed."""
    bzz = body_z_w[:, 2:3].clamp(min=0.2)
    return acc_w[:, :2] - (acc_w[:, 2:3] + gravity) * body_z_w[:, :2] / bzz


def invert_drag_model(a_xy: torch.Tensor, lin_m: float, quad_c: float) -> torch.Tensor:
    """Solve ``a = -(M + c |v_rel|) v_rel`` for the relative air velocity."""
    a = torch.linalg.norm(a_xy, dim=-1, keepdim=True)
    if quad_c > 0.0:
        s = (-lin_m + torch.sqrt(lin_m * lin_m + 4.0 * quad_c * a)) / (2.0 * quad_c)
    else:
        s = a / max(lin_m, 1e-9)
    return -s * a_xy / a.clamp(min=1e-9)


def fit_drag_model(v_rel_xy: torch.Tensor, a_xy: torch.Tensor) -> tuple[float, float]:
    """Least-squares (M, c) of ``a = -M v_rel - c |v_rel| v_rel`` from calm-air
    samples (wind = 0, so ``v_rel`` is the vehicle's own velocity). A negative
    ``M`` is unphysical (momentum drag opposes motion); the fit then falls back
    to the quadratic term alone."""
    v = v_rel_xy.double()
    a = a_xy.double()
    sp = torch.linalg.norm(v, dim=-1, keepdim=True)
    X = torch.stack([(-v).reshape(-1), (-sp * v).reshape(-1)], dim=-1)
    y = a.reshape(-1, 1)
    sol = torch.linalg.lstsq(X, y).solution.squeeze(-1)
    lin_m, quad_c = float(sol[0]), float(sol[1])
    if lin_m < 0.0 or quad_c < 0.0:
        col = 1 if lin_m < 0.0 else 0
        coef = float((X[:, col] * y[:, 0]).sum() / (X[:, col] ** 2).sum())
        lin_m, quad_c = (0.0, coef) if col == 1 else (coef, 0.0)
    return lin_m, quad_c


class WindEstimator:
    """Per-env horizontal wind estimate from attitude + own velocity.

    Call once per policy step. The acceleration is the finite difference of the
    velocity over the step and the attitude is the mean of the two endpoints, so
    each measurement describes the interval that just elapsed."""

    def __init__(self, num_envs: int, device, dt: float, lin_m: float, quad_c: float,
                 tau_s: float, gravity: float = 9.81, domain: str = "wind"):
        # domain "wind":  invert the drag model per step, low-pass the wind.
        # domain "accel": low-pass (drag specific force, velocity), then invert.
        #   The inverse is a square root, so per-step inversion rectifies
        #   measurement noise into a positive speed bias at low airspeed; the
        #   second form filters first and inverts once.
        assert domain in ("wind", "accel")
        self.domain = domain
        self.dt, self.g = dt, gravity
        self.lin_m, self.quad_c = lin_m, quad_c
        self.alpha = 1.0 if tau_s <= 0.0 else 1.0 - math.exp(-dt / tau_s)
        self.w = torch.zeros(num_envs, 2, device=device)
        self._vel = torch.zeros(num_envs, 3, device=device)
        self._bz = torch.zeros(num_envs, 3, device=device)
        self._has_prev = torch.zeros(num_envs, dtype=torch.bool, device=device)
        self._init = torch.zeros(num_envs, dtype=torch.bool, device=device)
        self._a_f = torch.zeros(num_envs, 2, device=device)
        self._v_f = torch.zeros(num_envs, 2, device=device)
        # last raw measurement, for identification dumps
        self.meas_v = torch.zeros(num_envs, 2, device=device)
        self.meas_a = torch.zeros(num_envs, 2, device=device)
        self.meas_ok = torch.zeros(num_envs, dtype=torch.bool, device=device)

    def update(self, vel_w: torch.Tensor, quat_w: torch.Tensor, fresh: torch.Tensor) -> torch.Tensor:
        return self.update_bz(vel_w, body_z_from_quat(quat_w), fresh)

    def update_bz(self, vel_w: torch.Tensor, bz: torch.Tensor, fresh: torch.Tensor) -> torch.Tensor:
        """``update`` with the attitude already given as the world-frame body z axis."""
        ok = self._has_prev & ~fresh
        acc = (vel_w - self._vel) / self.dt
        bz_mid = 0.5 * (bz + self._bz)
        a_d = drag_specific_force(acc, bz_mid, self.g)
        v_mid = 0.5 * (vel_w[:, :2] + self._vel[:, :2])
        first = (ok & ~(self._init & ~fresh)).unsqueeze(-1)
        okc, frc = ok.unsqueeze(-1), fresh.unsqueeze(-1)
        if self.domain == "accel":
            a_f = torch.where(first, a_d, self._a_f + self.alpha * (a_d - self._a_f))
            v_f = torch.where(first, v_mid, self._v_f + self.alpha * (v_mid - self._v_f))
            self._a_f = torch.where(okc, a_f, self._a_f)
            self._v_f = torch.where(okc, v_f, self._v_f)
            w_new = self._v_f - invert_drag_model(self._a_f, self.lin_m, self.quad_c)
        else:
            w_raw = v_mid - invert_drag_model(a_d, self.lin_m, self.quad_c)
            w_new = torch.where(first, w_raw, self.w + self.alpha * (w_raw - self.w))
        self.w = torch.where(okc, w_new, torch.where(frc, torch.zeros_like(self.w), self.w))
        self._init = (self._init & ~fresh) | ok
        self.meas_v, self.meas_a, self.meas_ok = v_mid, a_d, ok

        self._vel, self._bz = vel_w.clone(), bz
        self._has_prev[:] = True
        return self.w


# ---------------------------------------------------------------------------
# Impact predictors
# ---------------------------------------------------------------------------
def wind_ccip_impact(cfg, pos_xy, vel_xy, alt, vz, wind_xy) -> torch.Tensor:
    """Impact point under the payload ODE with a GIVEN wind, nominal ballistic
    coefficient and nominal release latency. Term for term the computation in
    ``DroneAirdropEnv.oracle_impact_residual(wind_only=True)``, with the wind as
    an argument instead of the env's true one."""
    tau = float(cfg.model_err.release_delay_mean)
    bc = torch.full_like(alt, cfg.payload_phys_drag_k / cfg.payload_phys_mass)
    return integrate_payload_impact(
        pos_xy + vel_xy * tau, vel_xy, vz, alt + vz * tau + cfg.payload_mount_z, wind_xy,
        bc, cfg.drop.gravity,
        ground_z=cfg.payload_ground_z + cfg.payload_land_eps, dt=cfg.sim.dt)


def bottle_drop_displacement(vel_xy: torch.Tensor, h0: torch.Tensor, wind_xy: torch.Tensor,
                             drag_k: float, mass: float, gravity: float = 9.81,
                             z0: float = BD_Z0, t_signal: float = BD_T_SIGNAL,
                             dt: float = BD_DT, h_stop: float = BD_H_STOP,
                             max_steps: int = 4000) -> torch.Tensor:
    """PX4 ``bottle_drop`` free-fall prediction: horizontal displacement from the
    vehicle position at the drop SIGNAL to the predicted impact. [N,2].

    Line-for-line the DROP_STATE_TARGET_VALID loop of bottle_drop.cpp (explicit
    Euler, velocity and position advanced with the PREVIOUS step's acceleration,
    vz = 0 at release, wind scaled by ``ln(h/z0) / ln(h0/z0)``, drag
    ``Fd = 0.5 rho A cd v^2`` -- here ``drag_k = 0.5 rho A cd`` in N/(m/s)^2),
    with one generalisation: the source is one-dimensional (it flies the approach
    against the wind, ``vrx = vx + vw``), here the ground velocity and the wind
    are 2-D vectors and the relative velocity is ``v - w(h)``. For a pure
    headwind the two are identical (unit-tested).
    """
    az = torch.full_like(h0, gravity)
    vz = torch.zeros_like(h0)
    z = torch.zeros_like(h0)
    h = h0.clone()
    a = torch.zeros_like(vel_xy)
    v = vel_xy.clone()
    x = torch.zeros_like(vel_xy)
    ln_ref = torch.log((h0 / z0).clamp(min=1.0 + 1e-6))
    for step in range(max_steps):
        live = h > h_stop
        if step % 16 == 0 and not bool(live.any()):
            break
        vz_n = vz + az * dt
        z_n = z + vz_n * dt
        h_n = h0 - z_n
        # The source evaluates logf(h / z_0) with the freshly updated h, which
        # can be <= 0 on the very last pass (NaN there, but unused: the loop
        # exits). Clamped so the vectorised rows stay finite.
        vw = wind_xy * (torch.log((h_n / z0).clamp(min=1e-6)) / ln_ref).unsqueeze(-1)
        v_n = v + a * dt
        x_n = x + v_n * dt
        vr = v_n - vw
        speed = torch.sqrt(vz_n * vz_n + (vr * vr).sum(dim=-1)).clamp(min=1e-9)
        fd = drag_k * speed * speed
        az_n = gravity - fd * vz_n / speed / mass
        a_n = -(fd / speed / mass).unsqueeze(-1) * vr

        lv = live.unsqueeze(-1)
        vz, z, h, az = (torch.where(live, n, o) for n, o in
                        ((vz_n, vz), (z_n, z), (h_n, h), (az_n, az)))
        v, x, a = (torch.where(lv, n, o) for n, o in ((v_n, v), (x_n, x), (a_n, a)))
    return vel_xy * t_signal + x


# ---------------------------------------------------------------------------
# Arm glue (called from baseline_drop.BaselineController)
# ---------------------------------------------------------------------------
class WindArm:
    """Estimator + the per-arm impact correction.

    ``passive=True`` runs the estimator without touching the control path (used
    for calm-air identification dumps on top of an existing arm)."""

    def __init__(self, u, arm: str, *, lin_m: float | None = None, quad_c: float | None = None,
                 tau_s: float | None = None, domain: str | None = None, wind_source: str = "est",
                 id_dump: str | None = None, bd_wind_profile: bool = True):
        self.u, self.arm = u, arm
        self.passive = arm not in ARMS
        self.dt = u.cfg.sim.dt * u.cfg.decimation
        self.res_scale = float(u.cfg.residual.scale)
        self.wind_source = wind_source
        self.bd_wind_profile = bd_wind_profile
        self.lin_m = DRAG_LIN_M if lin_m is None else float(lin_m)
        self.quad_c = DRAG_QUAD_C if quad_c is None else float(quad_c)
        self.tau_s = WIND_LPF_TAU_S if tau_s is None else float(tau_s)
        self.domain = WIND_LPF_DOMAIN if domain is None else domain
        N, dev = u.num_envs, u.device
        self.est = WindEstimator(N, dev, self.dt, self.lin_m, self.quad_c, self.tau_s,
                                 float(u.cfg.drop.gravity), domain=self.domain)
        self._elb_prev = torch.full((N,), float("inf"), device=dev)
        self.w_hat = torch.zeros(N, 2, device=dev)
        self.hover_offset = torch.zeros(N, 2, device=dev)
        self._checked = False
        self._id_dump = id_dump
        self._id_rows: list[torch.Tensor] = []
        self.diag = WindDiagnostics(u)

    # -- control path: NEVER reads u._wind_xy unless the diagnostic is asked for --
    def _wind_for_control(self) -> torch.Tensor:
        if self.wind_source == "true":
            return self.u._wind_xy.clone()   # DIAGNOSTIC ONLY (--wind_source true)
        if self.wind_source == "zero":
            return torch.zeros_like(self.w_hat)
        return self.w_hat

    def step(self, pos_xy, vel_xy, alt, vz, meas=None) -> torch.Tensor:
        """Advance the estimator and return the residual-channel action [N,2]
        (impact correction / residual scale, clamped to +-1).

        ``meas`` = None (default): the estimator reads the simulator's true
        velocity and attitude (all arms before E20o, bit-identical).
        ``meas`` = (vel_w [N,3], body_z_w [N,3]): the estimator reads these
        instead -- baseline_drop.py ``--wind_est_state observed`` passes the
        policy observation's velocity and attitude (E20o)."""
        u = self.u
        elb = u.episode_length_buf.float()
        fresh = elb <= self._elb_prev   # DirectRLEnv resets inside step()
        self._elb_prev = elb.clone()
        if meas is None:
            self.w_hat = self.est.update(u._robot.data.root_lin_vel_w, u._robot.data.root_quat_w, fresh)
        else:
            self.w_hat = self.est.update_bz(meas[0], meas[1], fresh)
        if self._id_dump is not None:
            ok = self.est.meas_ok
            self._id_rows.append(torch.cat([self.est.meas_v[ok], self.est.meas_a[ok]], dim=-1).cpu())
        self.diag.update(self.w_hat, fresh)
        if self.passive:
            return torch.zeros(u.num_envs, 2, device=u.device)

        wind = self._wind_for_control()
        nominal = u._nominal_impact(pos_xy, vel_xy, vz, alt)
        if self.arm == "bottledrop":
            w_bd = wind
            h0 = alt.clamp(min=BD_H_STOP + 1e-3)
            if not self.bd_wind_profile:
                # ablation: uniform wind (ln ratio == 1) by an unreachable z0
                disp = bottle_drop_displacement(
                    vel_xy, h0, w_bd, float(u.cfg.payload_phys_drag_k),
                    float(u.cfg.payload_phys_mass), float(u.cfg.drop.gravity), z0=1e-30)
            else:
                disp = bottle_drop_displacement(
                    vel_xy, h0, w_bd, float(u.cfg.payload_phys_drag_k),
                    float(u.cfg.payload_phys_mass), float(u.cfg.drop.gravity))
            impact = pos_xy + disp
        else:
            impact = wind_ccip_impact(u.cfg, pos_xy, vel_xy, alt, vz, wind)
        if self.arm == "hoverwind":
            # Hover point = target - (drift of a drop FROM REST at this altitude).
            zero = torch.zeros_like(vel_xy)
            rest = wind_ccip_impact(u.cfg, pos_xy, zero, alt, torch.zeros_like(vz), wind)
            self.hover_offset = rest - pos_xy
        if self.res_scale <= 0.0:
            return torch.zeros_like(nominal)
        res = torch.clamp((impact - nominal) / self.res_scale, -1.0, 1.0)
        if self.wind_source == "true" and self.arm != "bottledrop" and not self._checked:
            # DIAGNOSTIC run only: with the true wind this must be the env's own
            # wind-only oracle, or the predictor here has drifted from it.
            ref = u.oracle_impact_residual(pos_xy, vel_xy, alt, vz, self.res_scale, wind_only=True)
            assert torch.allclose(res, ref, atol=1e-5), "wind_ccip_impact != oracle(wind_only)"
            self._checked = True
        return res

    def finish(self, out_json: str | None) -> None:
        if self._id_dump is not None and self._id_rows:
            rows = torch.cat(self._id_rows)
            os.makedirs(os.path.dirname(os.path.abspath(self._id_dump)) or ".", exist_ok=True)
            torch.save({"v_xy": rows[:, :2], "a_xy": rows[:, 2:4]}, self._id_dump)
            print(f"[wind] identification dump: {rows.shape[0]} samples -> {self._id_dump}", flush=True)
        summary = self.diag.summary()
        summary["estimator"] = {"lin_M_per_s": self.lin_m, "quad_c_per_m": self.quad_c,
                                "lpf_tau_s": self.tau_s, "lpf_domain": self.domain, "wind_source": self.wind_source}
        print("[wind][DIAGNOSTIC] estimate vs true wind at release: "
              + json.dumps({k: summary[k] for k in ("n", "rmse_vec_mps", "bias_xy_mps",
                                                    "rmse_vs_mean_mps", "speed_bias_mps")}), flush=True)
        if out_json:
            path = os.path.splitext(out_json)[0] + ".windest.json"
            with open(path, "w") as fh:
                json.dump(summary, fh, indent=1)
            print(f"[wind] wrote {path}", flush=True)


class WindDiagnostics:
    """DIAGNOSTIC ONLY -- compares the estimate with the env's true wind.

    This is the one place in this module that reads ``u._wind_xy`` besides the
    explicitly requested ``--wind_source true`` run. Nothing here feeds back into
    any arm's control path. Scores each env slot's FIRST episode (the paired
    harness's convention), at the policy step on which the drop was commanded."""

    def __init__(self, u):
        self.u = u
        N, dev = u.num_envs, u.device
        self._ep = torch.zeros(N, dtype=torch.long, device=dev)
        self._done = torch.zeros(N, dtype=torch.bool, device=dev)
        self._w_prev = torch.zeros(N, 2, device=dev)
        self._true_prev = torch.zeros(N, 2, device=dev)
        self._mean_prev = torch.zeros(N, 2, device=dev)
        self.est, self.true, self.mean = [], [], []

    def update(self, w_hat: torch.Tensor, fresh: torch.Tensor) -> None:
        u = self.u
        self._ep += fresh.long()
        released = getattr(u, "_released", None)
        if released is not None:
            # `_released` flipped during the step that followed the PREVIOUS
            # call, so the estimate that drove the release is the previous one.
            hit = released & ~fresh & (self._ep == 1) & ~self._done
            if bool(hit.any()):
                self.est.append(self._w_prev[hit].cpu())
                self.true.append(self._true_prev[hit].cpu())
                self.mean.append(self._mean_prev[hit].cpu())
                self._done |= hit
        self._w_prev = w_hat.clone()
        self._true_prev = u._wind_xy.clone()
        self._mean_prev = getattr(u, "_wind_mean", u._wind_xy).clone()

    def summary(self) -> dict:
        if not self.est:
            return {"n": 0, "rmse_vec_mps": None, "bias_xy_mps": None,
                    "rmse_vs_mean_mps": None, "speed_bias_mps": None}
        e, t, m = torch.cat(self.est), torch.cat(self.true), torch.cat(self.mean)
        err = e - t
        en = torch.linalg.norm(err, dim=-1)
        return {
            "n": int(e.shape[0]),
            "rmse_vec_mps": float(torch.sqrt((err ** 2).sum(dim=-1).mean())),
            "rmse_per_axis_mps": [float(x) for x in torch.sqrt((err ** 2).mean(dim=0))],
            "bias_xy_mps": [float(x) for x in err.mean(dim=0)],
            "err_norm_p50_mps": float(torch.quantile(en, 0.5)),
            "err_norm_p90_mps": float(torch.quantile(en, 0.9)),
            "rmse_vs_mean_mps": float(torch.sqrt(((e - m) ** 2).sum(dim=-1).mean())),
            "speed_bias_mps": float((torch.linalg.norm(e, dim=-1) - torch.linalg.norm(t, dim=-1)).mean()),
            "true_speed_mean_mps": float(torch.linalg.norm(t, dim=-1).mean()),
            "est_xy": e.tolist(), "true_xy": t.tolist(), "true_mean_xy": m.tolist(),
        }


# ---------------------------------------------------------------------------
# Offline identification:  isaaclab.sh -p baseline_wind.py --fit dump1.pt dump2.pt
# ---------------------------------------------------------------------------
def _fit_main(paths: list[str]) -> None:
    v, a = [], []
    for p in paths:
        d = torch.load(p)
        v.append(d["v_xy"])
        a.append(d["a_xy"])
        m_i, c_i = fit_drag_model(d["v_xy"], d["a_xy"])
        sp = torch.linalg.norm(d["v_xy"], dim=-1)
        print(f"{os.path.basename(p)}: n={sp.numel()} speed p5/p50/p95="
              f"{float(torch.quantile(sp, 0.05)):.2f}/{float(torch.quantile(sp, 0.5)):.2f}/"
              f"{float(torch.quantile(sp, 0.95)):.2f} m/s  M={m_i:.5f} 1/s  c={c_i:.5f} 1/m")
    v, a = torch.cat(v), torch.cat(a)
    lin_m, quad_c = fit_drag_model(v, a)
    sp = torch.linalg.norm(v, dim=-1, keepdim=True)
    res = a - (-(lin_m + quad_c * sp) * v)
    print(f"ALL: n={v.shape[0]}  M={lin_m:.5f} 1/s  c={quad_c:.5f} 1/m  "
          f"residual RMS={float(torch.sqrt((res ** 2).mean())):.4f} m/s^2  "
          f"signal RMS={float(torch.sqrt((a ** 2).mean())):.4f} m/s^2")
    # unconstrained two-term fit, for the record
    X = torch.stack([(-v).reshape(-1), (-sp * v).reshape(-1)], dim=-1).double()
    sol = torch.linalg.lstsq(X, a.reshape(-1, 1).double()).solution.squeeze(-1)
    print(f"ALL (unconstrained 2-term): M={float(sol[0]):.5f} 1/s  c={float(sol[1]):.5f} 1/m")


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "--fit":
        _fit_main(sys.argv[2:])
    else:
        print("usage: baseline_wind.py --fit dump.pt [dump.pt ...]")
