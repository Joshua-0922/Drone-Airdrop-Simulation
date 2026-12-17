"""Reduced-model MPC drop arm (``baseline_drop.py --arm nmpc``).

What this is. ``--arm argmin`` (T2) ports only AeroThrow's release-timing rule
(arXiv:2507.13903, Alg. 1) and evaluates it on a constant-velocity
extrapolation of the vehicle state. AeroThrow evaluates it on the state
sequence predicted by its NMPC, which tracks a reference trajectory and is fed
by a disturbance observer. This module rebuilds those three pieces on top of
the SAME plant interface every other arm uses -- a velocity command at the
10 Hz policy rate through the env's PX4-like cascade:

  1. a reduced prediction model of the CLOSED-LOOP velocity response,

         p' = v,   v' = sat(kp * (vf - v)) + d,   vf' = (u - vf) / tau_f

     (command ``u`` -> lagged command ``vf`` -> velocity ``v``; ``sat`` is the
     horizontal acceleration ceiling implied by the tilt limit; ``d`` is a
     disturbance acceleration held constant over the horizon),
  2. a disturbance observer in the form of AeroThrow eq. 13 -- a first-order
     update driven by the residual between the measured acceleration and the
     acceleration the model predicts -- using the vehicle's own state only,
  3. a reference-tracking MPC with the cost of AeroThrow eq. 11 (state error,
     input error, terminal state error; input bounds), plus the env's command
     rate limit as a constraint, solved by a few SQP iterations whose QP is
     handled by a batched ADMM (AeroThrow: ACADO real-time iteration +
     qpOASES),
  4. Alg. 1 evaluated on the MPC's predicted state sequence.

What this is NOT. The model is a reduced model of the velocity-command
response, not the quadrotor rigid-body model of AeroThrow eq. 2-3; the input
is a velocity setpoint, not collective thrust and body rates; the observer
estimates an acceleration residual of the closed loop, not the external force
on the airframe. The delta-arm compensation, the INDI rate loop and the MINCO
planner have no counterpart here. AeroThrow publishes no horizon, weights or
observer gain, so every number below is ours and its provenance is stated.

Pure torch, no Isaac imports: the math is unit-tested in
``tests/test_baseline_nmpc.py`` without a simulator.
"""

from __future__ import annotations

import json
import math
import os
import time
from dataclasses import asdict, dataclass

import torch

NX = 9   # [p(3), v(3), vf(3)]
NU = 3   # velocity command, world frame, m/s
NY = 6   # tracked outputs [p(3), v(3)]


# =====================================================================
# Parameters
# =====================================================================


@dataclass
class NmpcParams:
    """Every number the arm uses. ``FROZEN`` values are the ones the final
    evaluation runs with; how each was set is recorded next to it."""

    # --- prediction model: least-squares fit of the 12-step open-loop velocity
    # prediction on random command steps, ident seed 900, DR 0 (_nmpc_ident.py
    # --mode fit). kp and tau_f are EFFECTIVE values: tau_f lumps the command
    # low-pass (0.098 s from cfg) with the attitude / rate / rotor lag, and kp
    # absorbs the PX4 velocity loop's I and D terms, so neither equals its cfg
    # namesake (1.8 / 4.0, 0.098 s); the cfg-literal pair predicts 40% worse. ---
    kp_xy: float = 2.52
    kp_z: float = 5.35
    tau_f_xy: float = 0.337
    tau_f_z: float = 0.157
    a_max_xy: float = 9.80665 * math.tan(math.radians(35.0))
    """Horizontal acceleration ceiling g*tan(tilt_max); overwritten from
    ``cfg.asset.tilt_clamp_deg`` at construction (literally the same quantity
    for level flight)."""
    dt: float = 0.1
    n_sub: int = 10
    horizon: int = 12

    # --- cost (eq. 11): diagonal weights; no numbers in the paper ---
    # FROZEN 2026-12-07 (PM): cross-track error at release was the selection criterion (smallest among
    # configs with delivery >= 90 % on the 64-episode validation grids g1/g2, seed 1000); landing error was
    # printed in the same table but not used. Selected: g2_5 = dob_c 0.5, q_u 1, q_p 8.
    q_p_xy: float = 8.0
    q_p_z: float = 8.0
    q_v_xy: float = 1.0
    q_v_z: float = 1.0
    q_u: float = 1.0
    q_n: float = 1.0
    """Terminal weight as a multiple of the stage state weight (Q_N = q_n * Q)."""

    # --- disturbance observer (eq. 13): gain c in 1/s; no number in the paper ---
    dob_c: float = 0.5

    # --- release-timing reassessment (Alg. 1) ---
    alg1_window: int = 1
    """1: run Alg. 1 only while the reference release point is within one
    horizon of the vehicle (the ``while t_r - h <= t <= t_r + h`` guard of
    Alg. 1). 0: evaluate it at every step, as ``--arm argmin`` does."""

    # --- solver ---
    sqp_iters: int = 2
    qp_iters: int = 300
    """Cap on the ADMM iterations of one QP (0 when no constraint is active;
    actual counts are reported in the diagnostics)."""

    def update_from_string(self, spec: str | None) -> "NmpcParams":
        """Apply ``"key=value,key=value"`` overrides (the ``--nmpc_cfg`` flag)."""
        if not spec:
            return self
        for item in spec.split(","):
            key, val = item.split("=")
            key = key.strip()
            if not hasattr(self, key):
                raise KeyError(f"unknown nmpc parameter '{key}'")
            cur = getattr(self, key)
            setattr(self, key, type(cur)(float(val)))
        return self


# =====================================================================
# Prediction model
# =====================================================================


class VelocityResponseModel:
    """Reduced closed-loop velocity response, integrated at ``dt / n_sub``.

    State ``x = [p, v, vf]`` (each 3-vector, world frame, z up), input ``u`` the
    velocity command held over one policy step, ``d`` a disturbance
    acceleration. Explicit Euler at the physics step (10 ms): the fastest mode
    is ``1/tau_f`` ~ 10 1/s, so ``h/tau_f`` ~ 0.1.

    The saturation acts on the horizontal acceleration NORM, which is what a
    tilt limit does; the vertical axis is left unsaturated (its limits are
    thrust limits, far outside anything a level pass asks for).
    """

    def __init__(self, kp, tau_f, a_max_xy: float, dt: float = 0.1, n_sub: int = 10,
                 device="cpu", dtype=torch.float32):
        self.kp = torch.as_tensor(kp, device=device, dtype=dtype)
        self.tau_f = torch.as_tensor(tau_f, device=device, dtype=dtype)
        self.a_max_xy = float(a_max_xy)
        self.dt, self.n_sub = float(dt), int(n_sub)
        self.h = self.dt / self.n_sub
        self.device, self.dtype = device, dtype
        self._lin = None

    # -- continuous-time pieces --
    def accel(self, v: torch.Tensor, vf: torch.Tensor):
        """Commanded acceleration ``sat(kp * (vf - v))`` and the per-env saturation flag."""
        e = self.kp * (vf - v)
        n = torch.linalg.norm(e[..., :2], dim=-1, keepdim=True).clamp(min=1e-9)
        s = torch.clamp(self.a_max_xy / n, max=1.0)
        a = torch.cat([e[..., :2] * s, e[..., 2:3]], dim=-1)
        return a, (s.squeeze(-1) < 1.0)

    def _accel_jac(self, v: torch.Tensor, vf: torch.Tensor) -> torch.Tensor:
        """d sat(e) / d e, [B, 3, 3]. Identity when unsaturated; when saturated
        the horizontal block is ``s * (I - e_hat e_hat^T)``."""
        e = self.kp * (vf - v)
        n = torch.linalg.norm(e[..., :2], dim=-1, keepdim=True).clamp(min=1e-9)
        s = torch.clamp(self.a_max_xy / n, max=1.0)
        sat = (s < 1.0).to(e.dtype)
        eh = e[..., :2] / n
        G = torch.zeros(*e.shape[:-1], 3, 3, device=e.device, dtype=e.dtype)
        eye2 = torch.eye(2, device=e.device, dtype=e.dtype)
        G[..., :2, :2] = s.unsqueeze(-1) * (eye2 - sat.unsqueeze(-1) * eh.unsqueeze(-1) * eh.unsqueeze(-2))
        G[..., 2, 2] = 1.0
        return G

    # -- one policy step --
    def step(self, x: torch.Tensor, u: torch.Tensor, d: torch.Tensor):
        """Advance ``dt``. Returns ``(x_next, saturated)``."""
        p, v, vf = x[..., 0:3], x[..., 3:6], x[..., 6:9]
        sat_any = torch.zeros(x.shape[:-1], dtype=torch.bool, device=x.device)
        h = self.h
        for _ in range(self.n_sub):
            a, sat = self.accel(v, vf)
            a = a + d
            p, v, vf = p + h * v, v + h * a, vf + (h / self.tau_f) * (u - vf)
            sat_any = sat_any | sat
        return torch.cat([p, v, vf], dim=-1), sat_any

    def step_jac(self, x: torch.Tensor, u: torch.Tensor, d: torch.Tensor):
        """Advance ``dt`` and return the exact discrete Jacobians of the Euler
        scheme: ``(x_next, A [B,9,9], B [B,9,3])``."""
        B = x.shape[0]
        p, v, vf = x[:, 0:3], x[:, 3:6], x[:, 6:9]
        h = self.h
        eye = torch.eye(NX, device=x.device, dtype=x.dtype)
        A = eye.expand(B, NX, NX).clone()
        Bm = torch.zeros(B, NX, NU, device=x.device, dtype=x.dtype)
        Bh = torch.zeros(NX, NU, device=x.device, dtype=x.dtype)
        Bh[6:9] = torch.diag(h / self.tau_f)
        Kp = torch.diag(self.kp)
        for _ in range(self.n_sub):
            GK = self._accel_jac(v, vf) @ Kp
            Ah = eye.expand(B, NX, NX).clone()
            Ah[:, 0:3, 3:6] += h * torch.eye(3, device=x.device, dtype=x.dtype)
            Ah[:, 3:6, 3:6] -= h * GK
            Ah[:, 3:6, 6:9] += h * GK
            Ah[:, 6:9, 6:9] -= torch.diag(h / self.tau_f)
            a, _ = self.accel(v, vf)
            a = a + d
            p, v, vf = p + h * v, v + h * a, vf + (h / self.tau_f) * (u - vf)
            A = Ah @ A
            Bm = Ah @ Bm + Bh
        return torch.cat([p, v, vf], dim=-1), A, Bm

    def linear_AB(self):
        """Jacobians of the unsaturated model (constant): ``A [9,9], B [9,3]``."""
        if self._lin is None:
            z = torch.zeros(1, NX, device=self.device, dtype=self.dtype)
            _, A, Bm = self.step_jac(z, torch.zeros(1, NU, device=self.device, dtype=self.dtype),
                                     torch.zeros(1, 3, device=self.device, dtype=self.dtype))
            self._lin = (A[0], Bm[0])
        return self._lin

    def rollout(self, x0: torch.Tensor, U: torch.Tensor, d: torch.Tensor):
        """``U [B,N,3]`` -> ``X [B,N+1,9]`` (X[:,0] = x0) and ``saturated [B,N]``."""
        xs, sats = [x0], []
        x = x0
        for k in range(U.shape[1]):
            x, sat = self.step(x, U[:, k], d)
            xs.append(x)
            sats.append(sat)
        return torch.stack(xs, dim=1), torch.stack(sats, dim=1)


# =====================================================================
# Disturbance observer (AeroThrow eq. 13)
# =====================================================================


class DisturbanceObserver:
    """Acceleration-residual observer.

    AeroThrow eq. 13:  f(t+1) = f(t) + (c/m) * (m a - m g - T z_b - f(t)) * dt,
    i.e. a first-order update toward the residual between the measured specific
    force and what the model accounts for. Here the model is the reduced
    velocity response and the quantity is an acceleration (the eq. divided by
    m), so

        d(t+1) = d(t) + c * (a_meas - a_model - d(t)) * dt

    ``a_meas - a_model`` is evaluated over one policy step as
    ``(v_meas(t+1) - v_model(t+1 | d = 0)) / gamma``: the difference between
    the measured velocity and the model's one-step prediction made WITHOUT the
    disturbance term, divided by the model's one-step gain from ``d`` to ``v``
    (``gamma`` ~ dt), i.e. the constant ``d`` that would explain the step.

    AeroThrow additionally passes the estimate through a 50 Hz Butterworth
    filter at IMU rate. The arm runs at 10 Hz (Nyquist 5 Hz), so that filter
    cannot be reproduced; the first-order update is itself a low-pass with
    corner ``c`` rad/s and is the only filter here.
    """

    def __init__(self, c: float, dt: float, gamma=None):
        self.c, self.dt = float(c), float(dt)
        self.gain = min(self.c * self.dt, 1.0)
        # d(v_next)/d(d) of the model over one step. ``dt`` for a pure
        # integrator; the velocity loop feeds part of d back within the step,
        # so the model's own value (``one_step_gain``) is slightly smaller.
        self.gamma = self.dt if gamma is None else gamma

    @staticmethod
    def one_step_gain(model: "VelocityResponseModel") -> torch.Tensor:
        z = torch.zeros(1, NX, device=model.device, dtype=model.dtype)
        zu = torch.zeros(1, NU, device=model.device, dtype=model.dtype)
        one = torch.ones(1, 3, device=model.device, dtype=model.dtype) * 1e-3
        return model.step(z, zu, one)[0][0, 3:6] / 1e-3

    def update(self, d_hat: torch.Tensor, v_meas: torch.Tensor, v_model_nod: torch.Tensor) -> torch.Tensor:
        resid = (v_meas - v_model_nod) / self.gamma
        return d_hat + self.gain * (resid - d_hat)


# =====================================================================
# QP with input box and input-rate box, batched ADMM
# =====================================================================


def make_feasible(U: torch.Tensor, u_prev: torch.Tensor, u_lo: torch.Tensor, u_hi: torch.Tensor,
                  du_max: torch.Tensor) -> torch.Tensor:
    """Sequentially clamp ``U [B,N,3]`` into the input box and the rate limit
    relative to ``u_prev``. Exactly what the env does to a command stream."""
    out, prev = [], u_prev
    for k in range(U.shape[1]):
        uk = torch.minimum(torch.maximum(U[:, k], u_lo), u_hi)
        uk = torch.minimum(torch.maximum(uk, prev - du_max), prev + du_max)
        out.append(uk)
        prev = uk
    return torch.stack(out, dim=1)


def _diff_matrix(N: int, m: int, device, dtype) -> torch.Tensor:
    """D with (D U)_k = u_k - u_{k-1} (u_{-1} := 0), on the stacked vector."""
    n = N * m
    D = torch.eye(n, device=device, dtype=dtype)
    idx = torch.arange(m, n, device=device)
    D[idx, idx - m] = -1.0
    return D


def _qp_bounds(u_lo, u_hi, du_max, u_prev, N: int):
    """Stacked two-sided bounds for the rows of ``[I; D]``: ``lo, hi [B, 2n]``."""
    B, m = u_prev.shape
    n = N * m
    lo2 = (-du_max).repeat(N).expand(B, n).clone()
    hi2 = du_max.repeat(N).expand(B, n).clone()
    lo2[:, :m] += u_prev
    hi2[:, :m] += u_prev
    return (torch.cat([u_lo.repeat(N).expand(B, n), lo2], dim=-1),
            torch.cat([u_hi.repeat(N).expand(B, n), hi2], dim=-1))


def solve_box_rate_qp(H: torch.Tensor, g: torch.Tensor, u_lo: torch.Tensor, u_hi: torch.Tensor,
                      du_max: torch.Tensor, u_prev: torch.Tensor, N: int,
                      max_iters: int = 300, rho_rel: float = 3.0, tol: float = 1e-5, check_every: int = 25):
    """min 0.5 U^T H U + g^T U   s.t.  u_lo <= u_k <= u_hi,  |u_k - u_{k-1}| <= du_max.

    ``H [B or 1, n, n]`` (SPD), ``g [B, n]``, ``u_prev [B, m]`` (u_{-1}).

    Batched ADMM in OSQP form with constraint matrix ``[I; D]`` and a per-row
    penalty ``rho_rel * diag(H)`` (Jacobi scaling: the condensed Hessian spans
    ~5 orders of magnitude between the first and the last input of the horizon,
    and one scalar penalty freezes the weakly-determined late inputs). The KKT
    matrix is inverted once per call; float64 throughout.

    The iteration starts from the unconstrained optimum, which is a fixed point
    whenever no constraint is active -- the usual case once the pass has
    settled, i.e. when the release is decided -- so there the answer is exact
    after one linear solve. With active constraints convergence is linear;
    it stops when the primal residual and the last iterate change are both
    below ``tol`` (m/s) for every problem, or at ``max_iters``. (A primal-dual
    active-set iteration was tried first and cycled on this constraint set,
    whose rows become linearly dependent when the rate limit binds over several
    consecutive steps.) Returns ``(U [B,N,m], info)``.
    """
    B, m = u_prev.shape
    n = N * m
    out_dtype, dev = g.dtype, g.device
    Hd, gd = H.double(), g.double()
    D = _diff_matrix(N, m, dev, torch.float64)
    eye = torch.eye(n, device=dev, dtype=torch.float64)
    rho = rho_rel * torch.diagonal(Hd, dim1=-2, dim2=-1)              # [B or 1, n]
    M = Hd + torch.diag_embed(rho) + D.T @ (rho.unsqueeze(-1) * D)
    Minv = torch.linalg.inv(M)
    lo, hi = _qp_bounds(u_lo.double(), u_hi.double(), du_max.double(), u_prev.double(), N)
    lo1, lo2, hi1, hi2 = lo[:, :n], lo[:, n:], hi[:, :n], hi[:, n:]

    U = torch.linalg.solve(Hd, -gd.unsqueeze(-1)).squeeze(-1).expand(B, n)
    z1 = torch.minimum(torch.maximum(U, lo1), hi1)
    z2 = torch.minimum(torch.maximum(U @ D.T, lo2), hi2)
    y1 = torch.zeros_like(U)
    y2 = torch.zeros_like(U)
    res = torch.maximum((U - z1).abs().amax(dim=-1), (U @ D.T - z2).abs().amax(dim=-1))
    it = 0
    if float(res.max()) > tol:
        for it in range(1, max_iters + 1):
            U_old = U
            rhs = -gd + rho * z1 + (rho * z2) @ D - (y1 + y2 @ D)
            U = (Minv @ rhs.unsqueeze(-1)).squeeze(-1)
            w1, w2 = U, U @ D.T
            z1 = torch.minimum(torch.maximum(w1 + y1 / rho, lo1), hi1)
            z2 = torch.minimum(torch.maximum(w2 + y2 / rho, lo2), hi2)
            y1 = y1 + rho * (w1 - z1)
            y2 = y2 + rho * (w2 - z2)
            if it % check_every == 0:
                res = torch.maximum((w1 - z1).abs().amax(dim=-1), (w2 - z2).abs().amax(dim=-1))
                if float(res.max()) < tol and float((U - U_old).abs().max()) < tol:
                    break
        res = torch.maximum((U - z1).abs().amax(dim=-1), (U @ D.T - z2).abs().amax(dim=-1))
    return U.to(out_dtype).view(B, N, m), {"iters": it, "primal_res": float(res.max())}


# =====================================================================
# MPC (AeroThrow eq. 11 on the reduced model)
# =====================================================================


class ReducedMpc:
    """Reference-tracking MPC over ``N`` steps.

        min  sum_{k=1}^{N-1} |y_k - y_ref,k|^2_Q + |y_N - y_ref,N|^2_{Q_N}
             + sum_{k=0}^{N-1} |u_k - u_ref,k|^2_{Q_u}
        s.t. x_{k+1} = f(x_k, u_k, d),  x_0 = x_now,
             u_lo <= u_k <= u_hi,  |u_k - u_{k-1}| <= du_max  (u_{-1} = last command)

    with ``y = [p, v]`` (the lagged command ``vf`` is an internal model state
    and is not penalised). The k = 0 state term of eq. 11 is a constant and is
    dropped. Solved by Gauss-Newton SQP: linearise the roll-out about the
    current input sequence, solve the QP with ``solve_box_rate_qp`` (ADMM),
    repeat up to ``sqp_iters`` times, warm-started from the
    previous solution shifted by one step. While no step of the roll-out is
    saturated the model is linear and the first QP is already exact.
    """

    def __init__(self, model: VelocityResponseModel, N: int, q_p, q_v, q_u, q_n: float,
                 u_lo, u_hi, du_max, sqp_iters: int = 2, qp_iters: int = 300):
        dev, dt_ = model.device, model.dtype
        self.model, self.N = model, int(N)
        t = lambda x: torch.as_tensor(x, device=dev, dtype=dt_)  # noqa: E731
        self.u_lo, self.u_hi, self.du_max = t(u_lo), t(u_hi), t(du_max)
        w_stage = torch.cat([t(q_p), t(q_v)])
        W = w_stage.repeat(self.N)
        W[-NY:] = W[-NY:] * q_n
        self.W = W                                   # [6N]
        self.R = t(q_u).repeat(self.N)               # [3N]
        self.sqp_iters, self.qp_iters = int(sqp_iters), int(qp_iters)

    def _sensitivity(self, X: torch.Tensor, U: torch.Tensor, d: torch.Tensor, sat: torch.Tensor):
        """dY/dU for Y = [y_1 .. y_N], shape [B or 1, 6N, 3N]."""
        N, n = self.N, self.N * NU
        if not bool(sat.any()):
            A, Bm = self.model.linear_AB()
            A_k = [A.unsqueeze(0)] * N
            B_k = [Bm.unsqueeze(0)] * N
            bs = 1
        else:
            A_k, B_k = [], []
            for k in range(N):
                _, A, Bm = self.model.step_jac(X[:, k], U[:, k], d)
                A_k.append(A)
                B_k.append(Bm)
            bs = X.shape[0]
        S = torch.zeros(bs, NX, n, device=X.device, dtype=X.dtype)
        rows = []
        for k in range(N):
            S = A_k[k] @ S
            S[:, :, NU * k:NU * (k + 1)] += B_k[k]
            rows.append(S[:, :NY, :])
        return torch.cat(rows, dim=1)

    def solve(self, x0: torch.Tensor, d: torch.Tensor, P_ref: torch.Tensor, V_ref: torch.Tensor,
              U_ref: torch.Tensor, u_prev: torch.Tensor, U_init: torch.Tensor):
        """Returns ``(U [B,N,3], X [B,N+1,9], info)``. References are ``[B,N,3]``
        for steps k = 1..N (state) and k = 0..N-1 (input)."""
        B, N = x0.shape[0], self.N
        n = N * NU
        U = make_feasible(U_init, u_prev, self.u_lo, self.u_hi, self.du_max)
        Y_ref = torch.cat([P_ref, V_ref], dim=-1).reshape(B, N * NY)
        Ur = U_ref.reshape(B, n)
        qp_iters, qp_res = 0, 0.0
        sat_any = False
        for _ in range(self.sqp_iters):
            X, sat = self.model.rollout(x0, U, d)
            sat_any = sat_any or bool(sat.any())
            Sy = self._sensitivity(X, U, d, sat)
            Y = X[:, 1:, :NY].reshape(B, N * NY)
            Ubar = U.reshape(B, n)
            # Y(U) ~= Y + Sy (U - Ubar)  ->  0.5 U^T H U + g^T U
            SW = Sy.transpose(-1, -2) * self.W
            H = SW @ Sy + torch.diag(self.R)
            r0 = Y - (Sy @ Ubar.unsqueeze(-1)).squeeze(-1) - Y_ref
            g = (SW @ r0.unsqueeze(-1)).squeeze(-1) - self.R * Ur
            Uqp, qp = solve_box_rate_qp(H, g, self.u_lo, self.u_hi, self.du_max, u_prev, N,
                                        max_iters=self.qp_iters)
            qp_iters += qp["iters"]
            qp_res = max(qp_res, qp["primal_res"])
            U = make_feasible(Uqp, u_prev, self.u_lo, self.u_hi, self.du_max)
            if not bool(sat.any()):
                break       # linear model: this QP was the exact problem
        X, sat = self.model.rollout(x0, U, d)
        return U, X, {"qp_iters": qp_iters, "qp_primal_res": qp_res,
                      "saturated": sat_any or bool(sat.any())}


# =====================================================================
# Reference: constant-speed straight pass through the target
# =====================================================================


def straight_pass_reference(pos_xy: torch.Tensor, tgt_xy: torch.Tensor, direction: torch.Tensor,
                            pass_speed: float, release_alt: float, N: int, dt: float):
    """Constant-speed straight pass along ``direction`` through ``tgt_xy`` at
    ``release_alt``.

    The along-track reference is anchored at the vehicle's current projection
    onto the line and advanced at ``pass_speed`` (a path reference: the pass has
    a speed, not a schedule), so the reference never asks the vehicle to catch
    up with a point in time. Returns ``(P_ref [B,N,3], V_ref [B,N,3], s, e)``
    with ``s`` the along-track coordinate relative to the target (negative
    before it) and ``e`` the signed cross-track error.
    """
    rel = pos_xy - tgt_xy
    s = (rel * direction).sum(dim=-1)
    normal = torch.stack([-direction[:, 1], direction[:, 0]], dim=-1)
    e = (rel * normal).sum(dim=-1)
    k = torch.arange(1, N + 1, device=pos_xy.device, dtype=pos_xy.dtype)
    s_k = s.unsqueeze(-1) + pass_speed * dt * k                      # [B,N]
    p_xy = tgt_xy.unsqueeze(1) + s_k.unsqueeze(-1) * direction.unsqueeze(1)
    p_z = torch.full_like(s_k, release_alt).unsqueeze(-1)
    v_xy = (direction * pass_speed).unsqueeze(1).expand(-1, N, -1)
    v_z = torch.zeros_like(p_z)
    return torch.cat([p_xy, p_z], dim=-1), torch.cat([v_xy, v_z], dim=-1), s, e


def constant_velocity_series(pos: torch.Tensor, vel: torch.Tensor, N: int, dt: float) -> torch.Tensor:
    """The predictor ``--arm argmin`` uses: ``[B,N+1,6]`` of ``[p, v]`` at k = 0..N."""
    k = torch.arange(0, N + 1, device=pos.device, dtype=pos.dtype).view(1, -1, 1)
    return torch.cat([pos.unsqueeze(1) + vel.unsqueeze(1) * (k * dt),
                      vel.unsqueeze(1).expand(-1, N + 1, -1)], dim=-1)


# =====================================================================
# The arm
# =====================================================================


class NmpcDropController:
    """``--arm nmpc``: blind cruise -> (on acquisition) MPC-tracked straight
    pass -> Alg. 1 on the MPC's predicted state sequence.

    Reads exactly what ``--arm argmin`` reads: the vehicle's own position and
    velocity, the perceived target once it is acquired, and the env's nominal
    impact predictor. It does not read the wind, the per-episode ballistic
    coefficient, the release latency, the env's internal command filter state
    or its perturbed previous action.

    E21 (exp_078), both optional and off by default (the default path is unchanged bit for bit):
      ``observed_fn(obs, u, aim_xy, pos_xy_true) -> (pos_xy, alt, vel_xy, vz)`` replaces the vehicle state the MPC,
      the reference, the blind cruise and the release rule read (``baseline_drop._observed_state``,
      ``--state_source observed``);
      ``dob_meas_fn(obs) -> (vel [N,3], ...)`` replaces the measured velocity the disturbance observer reads
      (``baseline_drop._observed_wind_meas``, ``--wind_est_state observed``). Without it the observer reads the
      simulator's velocity, as before.
    """

    def __init__(self, u, args, perceived_fn, params: NmpcParams | None = None, observed_fn=None, dob_meas_fn=None,
                 heading_fn=None):
        self.u, self.args, self._perceived = u, args, perceived_fn
        self._observed, self._dob_meas = observed_fn, dob_meas_fn
        self._heading = heading_fn   # exp_090 (--blind_heading yaw): (obs, u) -> unit heading of the blind cruise
        self.arm = "nmpc"
        a = u.cfg.action
        dev = u.device
        prm = params if params is not None else NmpcParams()
        prm.dt = float(u.cfg.sim.dt * u.cfg.decimation)
        prm.horizon = int(args.horizon)
        prm.a_max_xy = 9.80665 * math.tan(math.radians(float(u.cfg.asset.tilt_clamp_deg)))
        prm.update_from_string(getattr(args, "nmpc_cfg", None))
        self.prm = prm
        self.dt, self.N = prm.dt, prm.horizon
        self.act_dim = int(u.cfg.action_space)
        self.res_scale = float(u.cfg.residual.scale)
        self.gate_radius = float(u.cfg.release.radius)
        self.pass_speed = float(args.pass_speed if args.pass_speed is not None else args.approach_speed)
        if self.pass_speed <= 0.0:
            raise ValueError("--arm nmpc flies a constant-speed pass; --pass_speed must be > 0")
        self.predictor = getattr(args, "nmpc_predictor", "mpc")
        self.use_dob = not bool(getattr(args, "nmpc_no_dob", False))

        # Input limits = what the env lets a command be (action clip x scale,
        # the descent cap, and rate_limit per policy step on the normalised action).
        self.scale = torch.tensor([a.vx_scale, a.vy_scale, a.vz_scale], device=dev)
        u_hi = self.scale.clone()
        u_lo = -self.scale.clone()
        u_lo[2] = -float(a.vz_down_max)
        du = float(a.rate_limit) * self.scale
        self.u_lo, self.u_hi, self.du_max = u_lo, u_hi, du

        self.model = VelocityResponseModel(
            kp=[prm.kp_xy, prm.kp_xy, prm.kp_z], tau_f=[prm.tau_f_xy, prm.tau_f_xy, prm.tau_f_z],
            a_max_xy=prm.a_max_xy, dt=prm.dt, n_sub=prm.n_sub, device=dev)
        self.mpc = ReducedMpc(
            self.model, self.N,
            q_p=[prm.q_p_xy, prm.q_p_xy, prm.q_p_z], q_v=[prm.q_v_xy, prm.q_v_xy, prm.q_v_z],
            q_u=[prm.q_u] * 3, q_n=prm.q_n, u_lo=u_lo, u_hi=u_hi, du_max=du,
            sqp_iters=prm.sqp_iters, qp_iters=prm.qp_iters)
        self.dob = DisturbanceObserver(prm.dob_c, prm.dt, DisturbanceObserver.one_step_gain(self.model))
        self.extra_meta = {"nmpc": {**asdict(prm), "predictor": self.predictor, "dob": self.use_dob}}

        n = u.num_envs
        z3 = lambda: torch.zeros(n, 3, device=dev)  # noqa: E731
        self.vf, self.u_prev, self.d_hat, self.v_model_nod = z3(), z3(), z3(), z3()
        self.U_warm = torch.zeros(n, self.N, 3, device=dev)
        self.direction = torch.zeros(n, 2, device=dev)
        self.latched = torch.zeros(n, dtype=torch.bool, device=dev)
        self.mpc_was_on = torch.zeros(n, dtype=torch.bool, device=dev)

        # diagnostics (first episode of every env slot only, like the paired eval)
        self.ep_index = torch.full((n,), -1, dtype=torch.long, device=dev)
        self._hist_k = (1, 6, self.N)
        self._pred_hist = [None] * (self.N + 1)      # ring of (X_pred_pos, cv_pos, valid, ep_len)
        self._err = {name: {k: [0.0, 0] for k in self._hist_k} for name in ("mpc", "cv")}
        self._solve_ms: list[float] = []
        self._solve_batch: list[int] = []
        self._sat_steps = 0
        self._mpc_steps = 0
        self._qp_iters: list[int] = []
        self._qp_res_max = 0.0
        self._relatches = 0

    # ------------------------------------------------------------------
    def _blind_or_p_command(self, vel_xy, alt):
        """The shared pre-acquisition law of every arm: hold the handoff
        heading at ``approach_speed`` and P-control the altitude."""
        a = self.args
        v_now = vel_xy / torch.linalg.norm(vel_xy, dim=-1, keepdim=True).clamp(min=1e-6)
        vz_des = torch.clamp(a.kp_z * (a.release_alt - alt), -2.0, 2.0)
        return torch.cat([v_now * a.approach_speed, vz_des.unsqueeze(-1)], dim=-1)

    def _record_prediction_error(self, pos, fresh, first_ep, mpc_on_now):
        """Compare the positions predicted k steps ago with where the vehicle is."""
        for k in self._hist_k:
            h = self._pred_hist[k - 1] if k - 1 < len(self._pred_hist) else None
            if h is None:
                continue
            P_mpc, P_cv, valid = h
            ok = valid & first_ep & mpc_on_now & (self.u.episode_length_buf >= k) & ~fresh
            if bool(ok.any()):
                e_m = (P_mpc[:, k] - pos)[ok]
                e_c = (P_cv[:, k] - pos)[ok]
                self._err["mpc"][k][0] += float((e_m ** 2).sum())
                self._err["cv"][k][0] += float((e_c ** 2).sum())
                self._err["mpc"][k][1] += int(ok.sum())
                self._err["cv"][k][1] += int(ok.sum())

    # ------------------------------------------------------------------
    def __call__(self, obs, u):
        prm, args, N, dt = self.prm, self.args, self.N, self.dt
        pos = u._robot.data.root_pos_w - u.scene.env_origins
        vel = u._robot.data.root_lin_vel_w
        pos_xy, alt, vel_xy, vz = pos[:, :2], pos[:, 2], vel[:, :2], vel[:, 2]
        n = u.num_envs

        fresh = u.episode_length_buf == 0
        self.ep_index = self.ep_index + fresh.long()
        first_ep = self.ep_index == 0

        aim_xy = self._perceived(u, pos_xy)
        v_dob = vel
        if self._observed is not None:
            pos_xy, alt, vel_xy, vz = self._observed(obs, u, aim_xy, pos_xy)
            pos = torch.cat([pos_xy, alt.unsqueeze(-1)], dim=-1)
            vel = torch.cat([vel_xy, vz.unsqueeze(-1)], dim=-1)
        if self._dob_meas is not None:
            v_dob = self._dob_meas(obs)[0]
        detected = getattr(u, "_detected", None)
        if detected is None:
            detected = torch.ones(n, dtype=torch.bool, device=u.device)

        # ---- observer + model-state bookkeeping --------------------------------
        if bool(fresh.any()):
            f = fresh.unsqueeze(-1)
            # At handoff the vehicle has been cruising at its own velocity: seed the
            # lagged command and the "last command" there (vertical command at rest).
            v0 = torch.cat([vel_xy, torch.zeros_like(vz).unsqueeze(-1)], dim=-1)
            v0 = torch.minimum(torch.maximum(v0, self.u_lo), self.u_hi)
            self.vf = torch.where(f, v0, self.vf)
            self.u_prev = torch.where(f, v0, self.u_prev)
            self.d_hat = torch.where(f, torch.zeros_like(self.d_hat), self.d_hat)
            self.U_warm = torch.where(f.unsqueeze(1), v0.unsqueeze(1).expand(-1, N, -1), self.U_warm)
            self.latched = self.latched & ~fresh
            self.mpc_was_on = self.mpc_was_on & ~fresh
        if self.use_dob:
            d_new = self.dob.update(self.d_hat, v_dob, self.v_model_nod)
            self.d_hat = torch.where(fresh.unsqueeze(-1), self.d_hat, d_new)
        d_hat = self.d_hat

        # ---- reference line: latch the bearing at acquisition -------------------
        to_tgt = aim_xy - pos_xy
        brg = to_tgt / torch.linalg.norm(to_tgt, dim=-1, keepdim=True).clamp(min=1e-6)
        new_latch = detected & ~self.latched
        if bool(self.latched.any()):
            # Flew past the target by more than the release radius without a
            # release: the impact point leads the vehicle, so the gate cannot open
            # on this line any more. Plan a new straight pass from here (the
            # bearing-steered arms get this for free by turning around).
            s_now = ((pos_xy - aim_xy) * self.direction).sum(dim=-1)
            over = self.latched & detected & (s_now > self.gate_radius)
            self._relatches += int((over & first_ep).sum())
            new_latch = new_latch | over
        self.direction = torch.where(new_latch.unsqueeze(-1), brg, self.direction)
        self.latched = self.latched | new_latch
        mpc_on = detected & self.latched

        # ---- MPC -----------------------------------------------------------------
        P_ref, V_ref, s_along, e_cross = straight_pass_reference(
            pos_xy, aim_xy, torch.where(mpc_on.unsqueeze(-1), self.direction, brg),
            self.pass_speed, float(args.release_alt), N, dt)
        # Input reference: the command that HOLDS the reference velocity under the
        # model with the estimated disturbance (v' = 0 -> u = v_ref - d / kp).
        U_ref = torch.minimum(torch.maximum(V_ref - (d_hat / self.model.kp).unsqueeze(1), self.u_lo), self.u_hi)
        x0 = torch.cat([pos, vel, self.vf], dim=-1)
        # Solve only for the envs that have a reference (acquired target).
        U_sol = self.U_warm.clone()
        X_pred = x0.unsqueeze(1).repeat(1, N + 1, 1)
        idx = mpc_on.nonzero().squeeze(-1)
        if idx.numel() > 0:
            if str(u.device).startswith("cuda"):
                torch.cuda.synchronize()
            t0 = time.perf_counter()
            U_i, X_i, info = self.mpc.solve(x0[idx], d_hat[idx], P_ref[idx], V_ref[idx], U_ref[idx],
                                            self.u_prev[idx], self.U_warm[idx])
            if str(u.device).startswith("cuda"):
                torch.cuda.synchronize()
            self._solve_ms.append((time.perf_counter() - t0) * 1e3)
            self._solve_batch.append(int(idx.numel()))
            U_sol[idx] = U_i
            X_pred[idx] = X_i
            self._sat_steps += int(info["saturated"])
            self._qp_iters.append(info["qp_iters"])
            self._qp_res_max = max(self._qp_res_max, info["qp_primal_res"])

        u_blind = self._blind_or_p_command(vel_xy, alt)
        if self._heading is not None:
            u_blind = torch.cat([self._heading(obs, u) * args.approach_speed, u_blind[:, 2:]], dim=-1)
        u_des = torch.where(mpc_on.unsqueeze(-1), U_sol[:, 0], u_blind)
        u_cmd = make_feasible(u_des.unsqueeze(1), self.u_prev, self.u_lo, self.u_hi, self.du_max)[:, 0]

        # ---- release rule: Alg. 1 on the predicted state sequence -----------------
        cv = constant_velocity_series(pos, vel, N, dt)
        if self.predictor == "mpc":
            seq = torch.where(mpc_on.view(-1, 1, 1), X_pred[:, :, :NY], cv)
        else:
            seq = cv
        B = n
        flat = seq.reshape(B * (N + 1), NY)
        impact = u._nominal_impact(flat[:, 0:2], flat[:, 3:5], flat[:, 5], flat[:, 2].clamp(min=0.05))
        errs = torch.linalg.norm(impact.view(B, N + 1, 2) - aim_xy.unsqueeze(1), dim=-1)
        lead_k = int(getattr(args, "request_lead", 0))   # exp_090; 0 = the original rule, unchanged
        if lead_k > 0:
            m_err, i_err = errs.min(dim=1)
            drop = (i_err <= lead_k) & (m_err <= self.gate_radius) & detected
        else:
            drop = (errs.argmin(dim=1) == 0) & (errs[:, 0] <= self.gate_radius) & detected
        if prm.alg1_window:
            # Alg. 1 runs "while t_r - h <= t <= t_r + h", t_r the reference release
            # time. On a constant-speed path reference that is a window in the
            # along-track coordinate: the reference release point s_r is where the
            # nominal impact of the REFERENCE state meets the target, and the
            # vehicle is within one horizon of it when |s - s_r| <= v_pass * h.
            # Without the guard the rule fires on the local minimum that the
            # predicted deceleration after acquisition creates (the impact point
            # retreats while the vehicle slows down) -- at 3-4 m/s, not at v_pass.
            zero = torch.zeros_like(alt)
            lead = (u._nominal_impact(torch.zeros_like(pos_xy), self.direction * self.pass_speed, zero,
                                      torch.full_like(alt, float(args.release_alt))) * self.direction).sum(dim=-1)
            reach = self.pass_speed * N * dt
            drop = drop & mpc_on & ((s_along + lead).abs() <= reach)

        # ---- diagnostics ----------------------------------------------------------
        self._record_prediction_error(pos, fresh, first_ep, mpc_on & self.mpc_was_on)
        self._pred_hist = [(X_pred[:, :, :3].clone(), cv[:, :, :3].clone(), (mpc_on & first_ep).clone())] \
            + self._pred_hist[:-1]
        self._mpc_steps += int((mpc_on & first_ep).sum())

        # ---- advance the controller's own model state ------------------------------
        x_next_nod, _ = self.model.step(x0, u_cmd, torch.zeros_like(d_hat))
        self.v_model_nod = x_next_nod[:, 3:6]
        self.vf = x_next_nod[:, 6:9]
        self.u_prev = u_cmd
        # warm start: shift the solution by one step, repeat the last input
        shifted = torch.cat([U_sol[:, 1:], U_sol[:, -1:]], dim=1)
        self.U_warm = torch.where(mpc_on.view(-1, 1, 1), shifted, u_cmd.unsqueeze(1).expand(-1, N, -1))
        self.mpc_was_on = mpc_on

        act = torch.zeros(n, self.act_dim, device=u.device)
        act[:, 0:3] = torch.clamp(u_cmd / self.scale, -1.0, 1.0)
        if self.act_dim >= 5:
            act[:, 4] = torch.where(drop, torch.ones_like(alt), -torch.ones_like(alt))
        return act

    # ------------------------------------------------------------------
    def diag_summary(self) -> dict:
        ms = torch.tensor(self._solve_ms[5:] if len(self._solve_ms) > 10 else (self._solve_ms or [0.0]))
        pred = {}
        for name, d in self._err.items():
            pred[name] = {f"k{k}": (math.sqrt(s / c) if c else None) for k, (s, c) in d.items()}
            pred[name]["n"] = {f"k{k}": c for k, (s, c) in d.items()}
        return {
            "params": asdict(self.prm), "predictor": self.predictor, "dob": self.use_dob,
            "u_lo": self.u_lo.tolist(), "u_hi": self.u_hi.tolist(), "du_max": self.du_max.tolist(),
            "solve_ms": {"mean": float(ms.mean()), "p50": float(ms.median()), "max": float(ms.max()),
                         "n_calls": len(self._solve_ms),
                         "batch_mean": sum(self._solve_batch) / max(len(self._solve_batch), 1),
                         "batch_max": max(self._solve_batch) if self._solve_batch else 0},
            "pos_pred_rmse_m": pred,
            "mpc_env_steps": self._mpc_steps, "calls_with_saturation": self._sat_steps,
            "qp_admm_iters_per_step": {"mean": sum(self._qp_iters) / max(len(self._qp_iters), 1),
                                       "max": max(self._qp_iters) if self._qp_iters else 0,
                                       "steps_with_zero": sum(1 for i in self._qp_iters if i == 0)},
            "qp_primal_res_max_mps": self._qp_res_max, "relatches": self._relatches,
        }


# =====================================================================
# Pass-tracking diagnostics (any arm)
# =====================================================================


class PassDiagnostics:
    """Wraps any arm's controller and measures how the pass was flown.

    Defined identically for every arm so the numbers are comparable: the pass
    line is the bearing from the vehicle to the perceived target at the first
    acquired step, through the (current) perceived target. Accumulated from
    acquisition until the release command (or until the vehicle is more than
    the release radius past the target), first episode of every env slot only.

      * ``xtrack``   cross-track distance to the pass line,
      * ``dspeed``   along-track speed minus ``pass_speed``,
      * ``dalt``     altitude minus ``release_alt``.

    Reported as RMS over the whole window and over its last second (10 steps),
    which is the part the release actually sees. Reads ``u._released`` to close
    the window; nothing here feeds back into the controller.
    """

    LAST = 10

    def __init__(self, u, ctrl, pass_speed: float, release_alt: float, perceived_fn):
        self.u, self.ctrl, self._perceived = u, ctrl, perceived_fn
        self.pass_speed, self.release_alt = float(pass_speed), float(release_alt)
        self.margin = float(u.cfg.release.radius)
        n, dev = u.num_envs, u.device
        self.ep_index = torch.full((n,), -1, dtype=torch.long, device=dev)
        self.latched = torch.zeros(n, dtype=torch.bool, device=dev)
        self.closed = torch.zeros(n, dtype=torch.bool, device=dev)
        self.released = torch.zeros(n, dtype=torch.bool, device=dev)
        self.direction = torch.zeros(n, 2, device=dev)
        self.sum2 = torch.zeros(n, 3, device=dev)
        self.cnt = torch.zeros(n, device=dev)
        self.ring = torch.full((n, self.LAST, 3), float("nan"), device=dev)

    def __call__(self, obs, u):
        pos = u._robot.data.root_pos_w - u.scene.env_origins
        vel = u._robot.data.root_lin_vel_w
        pos_xy, vel_xy = pos[:, :2], vel[:, :2]
        fresh = u.episode_length_buf == 0
        self.ep_index = self.ep_index + fresh.long()
        first = self.ep_index == 0
        detected = getattr(u, "_detected", None)
        if detected is None:
            detected = torch.ones_like(first)
        aim = self._perceived(u, pos_xy)
        rel = aim - pos_xy
        brg = rel / torch.linalg.norm(rel, dim=-1, keepdim=True).clamp(min=1e-6)
        new = first & detected & ~self.latched
        self.direction = torch.where(new.unsqueeze(-1), brg, self.direction)
        self.latched = self.latched | new

        rel_t = pos_xy - aim
        s = (rel_t * self.direction).sum(dim=-1)
        normal = torch.stack([-self.direction[:, 1], self.direction[:, 0]], dim=-1)
        rel_now = u._released.clone() & first
        self.released = self.released | (rel_now & self.latched & ~self.closed)
        self.closed = self.closed | (first & self.latched & (rel_now | (s > self.margin)))
        live = first & self.latched & ~self.closed
        m = torch.stack([(rel_t * normal).sum(dim=-1),
                         (vel_xy * self.direction).sum(dim=-1) - self.pass_speed,
                         pos[:, 2] - self.release_alt], dim=-1)
        lf = live.float()
        self.sum2 += (m ** 2) * lf.unsqueeze(-1)
        self.cnt += lf
        rolled = torch.cat([self.ring[:, 1:], m.unsqueeze(1)], dim=1)
        self.ring = torch.where(live.view(-1, 1, 1), rolled, self.ring)
        return self.ctrl(obs, u)

    def summary(self) -> dict:
        ok = self.released & (self.cnt > 0)
        names = ("xtrack_m", "dspeed_mps", "dalt_m")
        out = {"episodes_with_release_in_window": int(ok.sum()), "episodes": int((self.ep_index >= 0).sum())}
        if not bool(ok.any()):
            return out
        rms_all = torch.sqrt(self.sum2[ok] / self.cnt[ok].unsqueeze(-1))
        ring = self.ring[ok]
        valid = torch.isfinite(ring)
        rms_last = torch.sqrt(torch.where(valid, ring, torch.zeros_like(ring)).pow(2).sum(dim=1)
                              / valid.float().sum(dim=1).clamp(min=1.0))
        at_rel = ring[:, -1].abs()

        def stat(t):
            return {"rms": float(torch.sqrt((t ** 2).mean())), "med": float(t.median()),
                    "p90": float(torch.quantile(t, 0.9))}

        for i, nm in enumerate(names):
            out[nm] = {"window_rms": stat(rms_all[:, i]), "last1s_rms": stat(rms_last[:, i]),
                       "abs_at_release": stat(at_rel[:, i])}
        out["window_steps_med"] = float(self.cnt[ok].median())
        out["per_episode"] = {"env": ok.nonzero().squeeze(-1).tolist(),
                              "last1s_rms": rms_last.tolist(), "abs_at_release": at_rel.tolist()}
        return out

    def write(self, path: str, extra: dict | None = None) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        with open(path, "w") as fh:
            json.dump({"pass_tracking": self.summary(), "controller": extra or {}}, fh, indent=1)
        print(f"[pass_diag] wrote {path}")
