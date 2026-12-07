"""Unit tests for the pure-math parts of the reduced-model MPC drop arm
(``baseline_nmpc.py``): model roll-out and Jacobians, the QP solver, the MPC
on a toy closed loop, the disturbance observer, the reference generator.
No simulator needed."""

import math
import os
import sys

import torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import baseline_nmpc as bn  # noqa: E402

F64 = torch.float64
U_LO = torch.tensor([-4.0, -3.0, -1.5], dtype=F64)
U_HI = torch.tensor([4.0, 3.0, 3.0], dtype=F64)
DU = torch.tensor([0.8, 0.6, 0.6], dtype=F64)


def _model(a_max=6.87, kp=(1.8, 1.8, 4.0), tau=(0.1, 0.1, 0.1)):
    return bn.VelocityResponseModel(kp=kp, tau_f=tau, a_max_xy=a_max, dt=0.1, n_sub=10, dtype=F64)


def _mpc(model, N=12, q_p=4.0, q_v=1.0, q_u=0.1, **kw):
    return bn.ReducedMpc(model, N, q_p=[q_p] * 3, q_v=[q_v] * 3, q_u=[q_u] * 3, q_n=1.0,
                         u_lo=U_LO, u_hi=U_HI, du_max=DU, **kw)


# ---------------------------------------------------------------- model
def test_rollout_matches_first_order_closed_form():
    """With vf already at u, v relaxes to u as exp(-kp t) and p integrates it."""
    m = _model()
    x0 = torch.zeros(1, 9, dtype=F64)
    u = torch.tensor([[1.0, -0.5, 0.3]], dtype=F64)
    x0[:, 6:9] = u
    X, sat = m.rollout(x0, u.unsqueeze(1).expand(-1, 12, -1), torch.zeros(1, 3, dtype=F64))
    assert not bool(sat.any())
    t = 1.2
    for ax, kp in enumerate((1.8, 1.8, 4.0)):
        v_exact = float(u[0, ax]) * (1.0 - math.exp(-kp * t))
        p_exact = float(u[0, ax]) * (t - (1.0 - math.exp(-kp * t)) / kp)
        assert abs(float(X[0, -1, 3 + ax]) - v_exact) < 0.02 * abs(float(u[0, ax]))
        assert abs(float(X[0, -1, ax]) - p_exact) < 0.02 * abs(float(u[0, ax]))


def test_rollout_shapes_and_initial_state():
    m = _model()
    x0 = torch.randn(5, 9, dtype=F64)
    X, sat = m.rollout(x0, torch.zeros(5, 12, 3, dtype=F64), torch.zeros(5, 3, dtype=F64))
    assert X.shape == (5, 13, 9) and sat.shape == (5, 12)
    assert torch.equal(X[:, 0], x0)


def test_horizontal_acceleration_saturates_on_the_norm():
    m = _model(a_max=2.0)
    v = torch.zeros(1, 3, dtype=F64)
    vf = torch.tensor([[3.0, 4.0, 0.5]], dtype=F64)      # kp*(vf-v) = (5.4, 7.2, 2.0), norm 9
    a, sat = m.accel(v, vf)
    assert bool(sat[0])
    assert abs(float(torch.linalg.norm(a[0, :2])) - 2.0) < 1e-9
    assert abs(float(a[0, 0] / a[0, 1]) - 0.75) < 1e-9     # direction preserved
    assert abs(float(a[0, 2]) - 2.0) < 1e-9                # vertical axis untouched


def test_constant_disturbance_shifts_steady_state_velocity():
    """v' = kp (u - v) + d = 0  ->  v = u + d / kp."""
    m = _model()
    x = torch.zeros(1, 9, dtype=F64)
    u = torch.tensor([[1.0, 0.0, 0.0]], dtype=F64)
    d = torch.tensor([[0.36, -0.18, 0.0]], dtype=F64)
    for _ in range(100):
        x, _ = m.step(x, u, d)
    assert torch.allclose(x[0, 3:6], torch.tensor([1.2, -0.1, 0.0], dtype=F64), atol=1e-6)


def _fd_jac(m, x, u, d, eps=1e-6):
    A = torch.zeros(9, 9, dtype=F64)
    Bm = torch.zeros(9, 3, dtype=F64)
    for i in range(9):
        dx = torch.zeros(1, 9, dtype=F64)
        dx[0, i] = eps
        A[:, i] = (m.step(x + dx, u, d)[0] - m.step(x - dx, u, d)[0])[0] / (2 * eps)
    for i in range(3):
        du = torch.zeros(1, 3, dtype=F64)
        du[0, i] = eps
        Bm[:, i] = (m.step(x, u + du, d)[0] - m.step(x, u - du, d)[0])[0] / (2 * eps)
    return A, Bm


def test_step_jacobian_matches_finite_differences():
    torch.manual_seed(0)
    d = torch.tensor([[0.2, -0.1, 0.05]], dtype=F64)
    for a_max in (6.87, 0.5):                       # unsaturated and saturated
        m = _model(a_max=a_max)
        x = torch.randn(1, 9, dtype=F64)
        u = torch.randn(1, 3, dtype=F64)
        x_next, A, Bm = m.step_jac(x, u, d)
        assert torch.allclose(x_next, m.step(x, u, d)[0])
        A_fd, B_fd = _fd_jac(m, x, u, d)
        assert torch.allclose(A[0], A_fd, atol=1e-6), a_max
        assert torch.allclose(Bm[0], B_fd, atol=1e-6), a_max


def test_linear_AB_is_the_unsaturated_jacobian():
    m = _model()
    A, Bm = m.linear_AB()
    x = torch.randn(1, 9, dtype=F64) * 0.1
    u = torch.randn(1, 3, dtype=F64) * 0.1
    d = torch.zeros(1, 3, dtype=F64)
    assert torch.allclose(m.step(x, u, d)[0][0], A @ x[0] + Bm @ u[0], atol=1e-12)


# ---------------------------------------------------------------- QP
def _rand_qp(B=4, N=6, m=3, seed=0):
    g_ = torch.Generator().manual_seed(seed)
    n = N * m
    L = torch.randn(B, n, n, generator=g_, dtype=F64)
    H = L @ L.transpose(-1, -2) + 0.5 * torch.eye(n, dtype=F64)
    g = torch.randn(B, n, generator=g_, dtype=F64) * 3.0
    return H, g


def _obj(H, g, U):
    u = U.reshape(U.shape[0], -1)
    return 0.5 * (u.unsqueeze(1) @ H @ u.unsqueeze(-1)).squeeze() + (g * u).sum(-1)


def test_qp_unconstrained_matches_linear_solve():
    H, g = _rand_qp()
    big = torch.full((3,), 1e6, dtype=F64)
    U, info = bn.solve_box_rate_qp(H, g, -big, big, big, torch.zeros(4, 3, dtype=F64), 6)
    ref = torch.linalg.solve(H, -g)
    assert torch.allclose(U.reshape(4, -1), ref, atol=1e-9)
    assert info["iters"] == 0


def test_qp_diagonal_box_only_is_a_clamp():
    n = 18
    H = torch.eye(n, dtype=F64).unsqueeze(0)
    g = -torch.linspace(-8, 8, n, dtype=F64).unsqueeze(0)       # unconstrained optimum = linspace
    big = torch.full((3,), 1e6, dtype=F64)
    U, _ = bn.solve_box_rate_qp(H, g, U_LO, U_HI, big, torch.zeros(1, 3, dtype=F64), 6)
    ref = torch.minimum(torch.maximum(-g.view(1, 6, 3), U_LO), U_HI)
    assert torch.allclose(U, ref, atol=1e-4)


def _kkt_ok(H, g, U, u_prev, N, tol=1e-6):
    """Feasible, and the gradient is a sign-correct combination of the active rows."""
    B = U.shape[0]
    n = N * 3
    u = U.reshape(B, n)
    lo, hi = bn._qp_bounds(U_LO, U_HI, DU, u_prev, N)
    D = bn._diff_matrix(N, 3, u.device, u.dtype)
    A = torch.cat([torch.eye(n, dtype=u.dtype), D], dim=0)
    w = u @ A.T
    if not (bool((w >= lo - tol).all()) and bool((w <= hi + tol).all())):
        return False
    grad = (H @ u.unsqueeze(-1)).squeeze(-1) + g
    for i in range(B):
        at_hi = (w[i] >= hi[i] - tol)
        at_lo = (w[i] <= lo[i] + tol)
        act = at_hi | at_lo
        if not bool(act.any()):
            if float(grad[i].abs().max()) > 1e-5:
                return False
            continue
        Aa = A[act]
        lam = torch.linalg.lstsq(Aa.T, -grad[i].unsqueeze(-1)).solution.squeeze(-1)
        if float((Aa.T @ lam + grad[i]).abs().max()) > 1e-5:
            return False
        sign = torch.where(at_hi[act], 1.0, -1.0).to(u.dtype)
        if bool((lam * sign < -1e-6).any()):
            return False
    return True


def test_qp_constrained_satisfies_kkt():
    """Feasible, KKT-optimal, and not beaten by random feasible points."""
    H, g = _rand_qp(seed=1)
    u_prev = torch.tensor([[0.0, 0.0, 0.0], [1.0, -1.0, 0.5], [3.9, 2.9, -1.4], [-2.0, 1.0, 2.0]], dtype=F64)
    U, info = bn.solve_box_rate_qp(H, g, U_LO, U_HI, DU, u_prev, 6, max_iters=20000, tol=1e-9)
    assert info["primal_res"] < 1e-8
    assert _kkt_ok(H, g, U, u_prev, 6)
    f_ref = _obj(H, g, U)
    gen = torch.Generator().manual_seed(2)
    for _ in range(200):
        cand = bn.make_feasible(U + 0.3 * torch.randn(U.shape, generator=gen, dtype=F64), u_prev, U_LO, U_HI, DU)
        assert bool((_obj(H, g, cand) >= f_ref - 1e-7).all())


def test_qp_on_mpc_hessian_with_active_constraints():
    """The real (ill-conditioned) condensed problem, from states far off the
    reference so that both the rate limit and the descent bound bind."""
    model = _model()
    mpc = _mpc(model, q_p=20.0, q_v=2.0, q_u=0.05, sqp_iters=1)
    gen = torch.Generator().manual_seed(0)
    B = 32
    x = torch.zeros(B, 9, dtype=F64)
    x[:, 0] = -6.0
    x[:, 1] = torch.randn(B, generator=gen, dtype=F64) * 1.5
    x[:, 2] = 5.3 + torch.rand(B, generator=gen, dtype=F64) * 2.7
    x[:, 3] = 1.0 + 3.0 * torch.rand(B, generator=gen, dtype=F64)
    x[:, 4] = (torch.randn(B, generator=gen, dtype=F64) * 1.5).clamp(-3.0, 3.0)   # last command inside the box
    x[:, 6:9] = x[:, 3:6]
    P, V, _, _ = bn.straight_pass_reference(x[:, :2], torch.zeros(B, 2, dtype=F64),
                                            torch.tensor([[1.0, 0.0]], dtype=F64).expand(B, -1), 1.0, 5.3, 12, 0.1)
    d = torch.zeros(B, 3, dtype=F64)
    u_prev = x[:, 3:6].clone()
    U0 = u_prev.unsqueeze(1).expand(-1, 12, -1)
    X, sat = model.rollout(x, U0, d)
    assert not bool(sat.any())
    Sy = mpc._sensitivity(X, U0, d, sat)
    SW = Sy.transpose(-1, -2) * mpc.W
    H = (SW @ Sy + torch.diag(mpc.R)).expand(B, -1, -1)
    Y = X[:, 1:, :6].reshape(B, -1)
    r0 = Y - (Sy @ U0.reshape(B, -1).unsqueeze(-1)).squeeze(-1) - torch.cat([P, V], -1).reshape(B, -1)
    g = (SW @ r0.unsqueeze(-1)).squeeze(-1) - mpc.R * V.reshape(B, -1)
    U_ref, info = bn.solve_box_rate_qp(H, g, U_LO, U_HI, DU, u_prev, 12, max_iters=20000, tol=1e-9)
    assert info["primal_res"] < 1e-6
    U_ref = bn.make_feasible(U_ref, u_prev, U_LO, U_HI, DU)
    f_ref = _obj(H, g, U_ref)
    for scale in (0.3, 0.03, 0.003):                       # no feasible neighbour is better
        for _ in range(100):
            cand = bn.make_feasible(U_ref + scale * torch.randn(U_ref.shape, generator=gen, dtype=F64),
                                    u_prev, U_LO, U_HI, DU)
            assert bool((_obj(H, g, cand) >= f_ref - 1e-6 * f_ref.abs().clamp(min=1.0)).all())
    dU = U_ref - torch.cat([u_prev.unsqueeze(1), U_ref[:, :-1]], dim=1)
    assert bool((dU.abs() >= DU - 1e-6).any())            # the rate limit really binds
    assert bool((U_ref[:, :, 2] <= U_LO[2] + 1e-6).any())  # and so does the descent bound
    # the arm's setting (300 iterations): first input and predicted trajectory
    U, _ = bn.solve_box_rate_qp(H, g, U_LO, U_HI, DU, u_prev, 12)
    U = bn.make_feasible(U, u_prev, U_LO, U_HI, DU)
    assert float((U - U_ref)[:, 0].abs().max()) < 5e-3     # m/s
    Xa, _ = model.rollout(x, U, d)
    Xr, _ = model.rollout(x, U_ref, d)
    assert float((Xa - Xr)[:, :, :3].abs().max()) < 5e-3   # m
    assert float((Xa - Xr)[:, :, 3:6].abs().max()) < 3e-2  # m/s


def test_make_feasible_respects_box_and_rate():
    U = torch.tensor([[[9.0, -9.0, -9.0], [9.0, -9.0, 9.0], [-9.0, 9.0, 9.0]]], dtype=F64)
    u_prev = torch.tensor([[3.5, 0.0, 0.0]], dtype=F64)
    out = bn.make_feasible(U, u_prev, U_LO, U_HI, DU)
    assert torch.allclose(out[0, 0], torch.tensor([4.0, -0.6, -0.6], dtype=F64))
    assert torch.allclose(out[0, 1], torch.tensor([4.0, -1.2, 0.0], dtype=F64))
    assert torch.allclose(out[0, 2], torch.tensor([3.2, -0.6, 0.6], dtype=F64))


# ---------------------------------------------------------------- MPC
def _closed_loop(mpc, model, x, d_true, steps, tgt, direction, v_pass, alt, dob=None):
    B = x.shape[0]
    u_prev = x[:, 3:6].clone()
    U_warm = u_prev.unsqueeze(1).expand(-1, mpc.N, -1).clone()
    d_hat = torch.zeros(B, 3, dtype=F64)
    hist = []
    for _ in range(steps):
        P_ref, V_ref, s, e = bn.straight_pass_reference(x[:, :2], tgt, direction, v_pass, alt, mpc.N, model.dt)
        U_ref = V_ref - (d_hat / model.kp).unsqueeze(1)
        U, X, info = mpc.solve(x, d_hat, P_ref, V_ref, U_ref, u_prev, U_warm)
        u = U[:, 0]
        assert bool(((u - u_prev).abs() <= DU + 1e-9).all())
        assert bool((u >= U_LO - 1e-9).all()) and bool((u <= U_HI + 1e-9).all())
        x_nod, _ = model.step(x, u, torch.zeros_like(d_hat))
        x, _ = model.step(x, u, d_true)
        if dob is not None:
            d_hat = dob.update(d_hat, x[:, 3:6], x_nod[:, 3:6])
        u_prev = u
        U_warm = torch.cat([U[:, 1:], U[:, -1:]], dim=1)
        hist.append((e.clone(), x.clone()))
    return x, d_hat, hist


def test_mpc_converges_to_the_pass_line_and_speed():
    """Start 4 m/s off-heading, 1 m off the line, 2 m too high: the closed loop
    on the model settles onto the line at the pass speed and altitude."""
    model = _model()
    mpc = _mpc(model)
    x = torch.zeros(2, 9, dtype=F64)
    x[:, 0:3] = torch.tensor([[-30.0, 1.0, 7.3], [-30.0, -1.0, 7.3]], dtype=F64)
    x[:, 3:6] = torch.tensor([[3.5, 2.0, 0.0], [3.5, -2.0, 0.0]], dtype=F64)
    x[:, 6:9] = x[:, 3:6]
    tgt = torch.zeros(2, 2, dtype=F64)
    direction = torch.tensor([[1.0, 0.0], [1.0, 0.0]], dtype=F64)
    x, _, _ = _closed_loop(mpc, model, x, torch.zeros(2, 3, dtype=F64), 80, tgt, direction, 1.0, 5.3)
    assert float(x[:, 1].abs().max()) < 0.02             # on the line
    assert float((x[:, 3] - 1.0).abs().max()) < 0.02     # pass speed
    assert float(x[:, 4].abs().max()) < 0.02
    assert float((x[:, 2] - 5.3).abs().max()) < 0.02     # altitude
    assert float(x[:, 5].abs().max()) < 0.02


def test_mpc_prediction_is_the_model_rollout_of_its_own_inputs():
    model = _model()
    mpc = _mpc(model)
    x = torch.zeros(1, 9, dtype=F64)
    x[0, 3] = 3.0
    x[0, 6] = 3.0
    P_ref, V_ref, _, _ = bn.straight_pass_reference(
        x[:, :2], torch.tensor([[10.0, 0.5]], dtype=F64), torch.tensor([[1.0, 0.0]], dtype=F64), 1.0, 0.0, 12, 0.1)
    d = torch.tensor([[0.1, 0.0, 0.0]], dtype=F64)
    U, X, _ = mpc.solve(x, d, P_ref, V_ref, V_ref, x[:, 3:6], x[:, 3:6].unsqueeze(1).expand(-1, 12, -1))
    X2, _ = model.rollout(x, U, d)
    assert torch.equal(X, X2)


def test_mpc_one_sqp_iteration_is_exact_when_unsaturated():
    """The unsaturated model is linear: more SQP iterations must not move the answer."""
    model = _model()
    x = torch.zeros(1, 9, dtype=F64)
    x[0, 0:3] = torch.tensor([-5.0, 0.6, 5.8], dtype=F64)
    x[0, 3] = 2.0
    x[0, 6] = 2.0
    P_ref, V_ref, _, _ = bn.straight_pass_reference(
        x[:, :2], torch.zeros(1, 2, dtype=F64), torch.tensor([[1.0, 0.0]], dtype=F64), 1.0, 5.3, 12, 0.1)
    d = torch.zeros(1, 3, dtype=F64)
    U0 = x[:, 3:6].unsqueeze(1).expand(-1, 12, -1)
    sols = []
    for it in (1, 3):
        mpc = _mpc(model, sqp_iters=it)
        sols.append(mpc.solve(x, d, P_ref, V_ref, V_ref, x[:, 3:6], U0)[0])
    assert torch.allclose(sols[0], sols[1], atol=1e-6)


def test_mpc_handles_a_saturated_rollout():
    """Tight acceleration ceiling: the per-env linearisation path runs and the
    closed loop still reaches the line."""
    model = _model(a_max=0.8)
    mpc = _mpc(model, sqp_iters=3)
    x = torch.zeros(1, 9, dtype=F64)
    x[0, 0:3] = torch.tensor([-30.0, 2.0, 5.3], dtype=F64)
    x[0, 3:6] = torch.tensor([4.0, 0.0, 0.0], dtype=F64)
    x[0, 6:9] = x[0, 3:6]
    P_ref, V_ref, _, _ = bn.straight_pass_reference(
        x[:, :2], torch.zeros(1, 2, dtype=F64), torch.tensor([[1.0, 0.0]], dtype=F64), 1.0, 5.3, 12, 0.1)
    _, _, info = mpc.solve(x, torch.zeros(1, 3, dtype=F64), P_ref, V_ref, V_ref, x[:, 3:6],
                           x[:, 3:6].unsqueeze(1).expand(-1, 12, -1))
    assert info["saturated"]
    x, _, _ = _closed_loop(mpc, model, x, torch.zeros(1, 3, dtype=F64), 120,
                           torch.zeros(1, 2, dtype=F64), torch.tensor([[1.0, 0.0]], dtype=F64), 1.0, 5.3)
    assert abs(float(x[0, 1])) < 0.05 and abs(float(x[0, 3]) - 1.0) < 0.05


# ---------------------------------------------------------------- observer
def test_observer_converges_to_a_constant_disturbance():
    model = _model()
    dob = bn.DisturbanceObserver(c=2.0, dt=0.1, gamma=bn.DisturbanceObserver.one_step_gain(model))
    d_true = torch.tensor([[0.4, -0.25, 0.1]], dtype=F64)
    x = torch.zeros(1, 9, dtype=F64)
    d_hat = torch.zeros(1, 3, dtype=F64)
    u = torch.tensor([[1.0, 0.0, 0.0]], dtype=F64)
    errs = []
    for _ in range(60):
        x_nod, _ = model.step(x, u, torch.zeros(1, 3, dtype=F64))
        x, _ = model.step(x, u, d_true)
        d_hat = dob.update(d_hat, x[:, 3:6], x_nod[:, 3:6])
        errs.append(float((d_hat - d_true).abs().max()))
    assert errs[-1] < 1e-4
    # first-order: the error contracts by (1 - c dt) per step
    assert abs(errs[11] / errs[10] - 0.8) < 0.01


def test_observer_gain_is_capped_at_one():
    dob = bn.DisturbanceObserver(c=1000.0, dt=0.1)
    d = dob.update(torch.zeros(1, 3, dtype=F64), torch.full((1, 3), 0.1, dtype=F64), torch.zeros(1, 3, dtype=F64))
    assert torch.allclose(d, torch.full((1, 3), 1.0, dtype=F64))


def test_observer_makes_the_mpc_offset_free():
    """A constant unmodelled acceleration leaves a cross-track offset without
    the observer and none with it."""
    model = _model()
    mpc = _mpc(model)
    d_true = torch.tensor([[0.0, 0.5, 0.0]], dtype=F64)
    tgt = torch.zeros(1, 2, dtype=F64)
    direction = torch.tensor([[1.0, 0.0]], dtype=F64)

    def run(dob):
        x = torch.zeros(1, 9, dtype=F64)
        x[0, 0:3] = torch.tensor([-40.0, 0.0, 5.3], dtype=F64)
        x[0, 3] = 1.0
        x[0, 6] = 1.0
        x, d_hat, _ = _closed_loop(mpc, model, x, d_true, 150, tgt, direction, 1.0, 5.3, dob=dob)
        return float(x[0, 1]), d_hat

    off_no, _ = run(None)
    off_yes, d_hat = run(bn.DisturbanceObserver(c=2.0, dt=0.1, gamma=bn.DisturbanceObserver.one_step_gain(model)))
    assert abs(off_no) > 0.03
    assert abs(off_yes) < 0.005
    assert torch.allclose(d_hat, d_true, atol=1e-3)


# ---------------------------------------------------------------- reference
def test_straight_pass_reference_geometry():
    pos = torch.tensor([[-3.0, 1.0]], dtype=F64)
    tgt = torch.tensor([[1.0, 1.0]], dtype=F64)
    th = math.radians(30.0)
    direction = torch.tensor([[math.cos(th), math.sin(th)]], dtype=F64)
    P, V, s, e = bn.straight_pass_reference(pos, tgt, direction, 2.5, 5.3, 12, 0.1)
    assert abs(float(s) - (-4.0 * math.cos(th))) < 1e-12
    assert abs(float(e) - (4.0 * math.sin(th))) < 1e-12
    # every reference point lies on the line through the target
    rel = P[0, :, :2] - tgt
    cross = rel[:, 0] * direction[0, 1] - rel[:, 1] * direction[0, 0]
    assert float(cross.abs().max()) < 1e-12
    # spaced at pass_speed * dt, starting one step ahead of the projection
    along = (rel * direction).sum(-1)
    assert torch.allclose(along, s + 0.25 * torch.arange(1, 13, dtype=F64))
    assert torch.allclose(P[0, :, 2], torch.full((12,), 5.3, dtype=F64))
    assert torch.allclose(V[0, :, :2], (direction * 2.5).expand(12, -1))
    assert float(V[0, :, 2].abs().max()) == 0.0


def test_constant_velocity_series_is_the_argmin_predictor():
    pos = torch.tensor([[1.0, 2.0, 6.0]], dtype=F64)
    vel = torch.tensor([[2.0, -1.0, -0.3]], dtype=F64)
    seq = bn.constant_velocity_series(pos, vel, 12, 0.1)
    assert seq.shape == (1, 13, 6)
    for k in (0, 5, 12):
        assert torch.allclose(seq[0, k, :3], pos[0] + vel[0] * (k * 0.1))
        assert torch.allclose(seq[0, k, 3:], vel[0])


def test_params_override_string():
    p = bn.NmpcParams().update_from_string("q_p_xy=8, dob_c=1.5,qp_iters=60")
    assert p.q_p_xy == 8.0 and p.dob_c == 1.5 and p.qp_iters == 60 and isinstance(p.qp_iters, int)
    try:
        bn.NmpcParams().update_from_string("nope=1")
    except KeyError:
        return
    raise AssertionError("unknown key must raise")
