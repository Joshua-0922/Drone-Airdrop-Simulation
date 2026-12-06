"""Unit tests for the pure-math parts of ``baseline_wind.py`` (no isaaclab).

Run: pytest isaac_lab/tests/test_baseline_wind.py -v
"""

import importlib.util
import math
import os
import sys
import types

import torch

_HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ``baseline_wind`` does ``from drone_airdrop.math_utils import ...``; importing
# the real package pulls in isaaclab (see test_math.py's header). Load
# math_utils by path, expose it under a stub package for the duration of the
# import, then restore sys.modules so no other test sees the stub.
mu = _load("math_utils", os.path.join(_HERE, "..", "drone_airdrop", "math_utils.py"))
_saved = {k: sys.modules.get(k) for k in ("drone_airdrop", "drone_airdrop.math_utils")}
_pkg = types.ModuleType("drone_airdrop")
_pkg.math_utils = mu
sys.modules["drone_airdrop"], sys.modules["drone_airdrop.math_utils"] = _pkg, mu
try:
    bw = _load("baseline_wind", os.path.join(_HERE, "..", "baseline_wind.py"))
finally:
    for _k, _v in _saved.items():
        if _v is None:
            sys.modules.pop(_k, None)
        else:
            sys.modules[_k] = _v
integrate_payload_impact = mu.integrate_payload_impact

G = 9.81


def _quat_from_tilt(roll: float, pitch: float, yaw: float) -> torch.Tensor:
    """(w, x, y, z) of R = Rz(yaw) Ry(pitch) Rx(roll)."""
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    return torch.tensor([[cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
                          cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy]])


def test_body_z_from_quat():
    assert torch.allclose(bw.body_z_from_quat(torch.tensor([[1.0, 0, 0, 0]])),
                          torch.tensor([[0.0, 0.0, 1.0]]))
    # pitch +theta about y tips body z toward +x
    bz = bw.body_z_from_quat(_quat_from_tilt(0.0, 0.2, 0.0))
    assert torch.allclose(bz, torch.tensor([[math.sin(0.2), 0.0, math.cos(0.2)]]), atol=1e-6)
    # roll +phi about x tips body z toward -y
    bz = bw.body_z_from_quat(_quat_from_tilt(0.3, 0.0, 0.0))
    assert torch.allclose(bz, torch.tensor([[0.0, -math.sin(0.3), math.cos(0.3)]]), atol=1e-6)


def test_drag_specific_force_recovers_horizontal_force():
    """Synthesize a = (T/m) b_z + d/m - g e_z and recover d/m exactly."""
    torch.manual_seed(0)
    n = 64
    q = torch.cat([_quat_from_tilt(*(torch.rand(3) * 0.6 - 0.3).tolist()) for _ in range(n)])
    bz = bw.body_z_from_quat(q)
    thrust = 9.0 + 3.0 * torch.rand(n, 1)
    d = torch.cat([torch.randn(n, 2), torch.zeros(n, 1)], dim=-1)
    acc = thrust * bz + d - torch.tensor([0.0, 0.0, G])
    assert torch.allclose(bw.drag_specific_force(acc, bz, G), d[:, :2], atol=1e-5)


def test_drag_model_fit_and_inverse_roundtrip():
    torch.manual_seed(1)
    v = torch.randn(4000, 2) * 3.0
    sp = torch.linalg.norm(v, dim=-1, keepdim=True)
    for lin_m, quad_c in ((0.0, 0.04), (0.15, 0.02), (0.2, 0.0)):
        a = -(lin_m + quad_c * sp) * v
        m_hat, c_hat = bw.fit_drag_model(v, a)
        assert abs(m_hat - lin_m) < 1e-4 and abs(c_hat - quad_c) < 1e-4
        assert torch.allclose(bw.invert_drag_model(a, lin_m, quad_c), v, atol=1e-3)


def test_fit_falls_back_when_linear_term_is_negative():
    torch.manual_seed(2)
    v = torch.randn(4000, 2) * 2.0
    sp = torch.linalg.norm(v, dim=-1, keepdim=True)
    a = -(-0.02 + 0.05 * sp) * v
    m_hat, c_hat = bw.fit_drag_model(v, a)
    assert m_hat == 0.0 and c_hat > 0.0


def test_wind_estimator_converges_on_synthetic_point_mass():
    """Simulate m a = T b_z + d - m g e_z with a velocity P-loop that tilts the
    thrust, quadratic drag against a constant wind; the estimate must converge."""
    n, dt, c = 3, 0.1, 0.035
    wind = torch.tensor([[3.0, -2.0], [0.0, 0.0], [-5.0, 1.0]])
    v_cmd = torch.tensor([[1.0, 0.0, 0.0], [2.5, 0.0, 0.0], [0.0, 0.0, 0.0]])
    est = bw.WindEstimator(n, "cpu", dt, 0.0, c, tau_s=0.5, gravity=G)
    vel = torch.zeros(n, 3)
    integ = torch.zeros(n, 3)
    w_hat = None
    for k in range(400):
        # desired specific thrust vector; body z follows it exactly (ideal attitude loop)
        f = 2.0 * (v_cmd - vel) + integ + torch.tensor([0.0, 0.0, G])
        integ = integ + 1.0 * (v_cmd - vel) * dt
        bz = f / torch.linalg.norm(f, dim=-1, keepdim=True)
        # quaternion rotating e_z onto bz
        ez = torch.tensor([0.0, 0.0, 1.0]).expand(n, 3)
        axis = torch.linalg.cross(ez, bz, dim=-1)
        w = 1.0 + (ez * bz).sum(-1, keepdim=True)
        q = torch.cat([w, axis], dim=-1)
        q = q / torch.linalg.norm(q, dim=-1, keepdim=True)
        w_hat = est.update(vel, q, torch.full((n,), k == 0))
        # integrate the plant over the policy step with small sub-steps, thrust held
        for _ in range(10):
            v_rel = vel[:, :2] - wind
            d = -c * torch.linalg.norm(v_rel, dim=-1, keepdim=True) * v_rel
            acc = f - torch.tensor([0.0, 0.0, G])
            acc = torch.cat([acc[:, :2] + d, acc[:, 2:]], dim=-1)
            vel = vel + acc * dt / 10
    assert torch.allclose(w_hat, wind, atol=0.05)


def test_wind_estimator_resets_on_fresh_episode():
    est = bw.WindEstimator(2, "cpu", 0.1, 0.0, 0.03, tau_s=1.0)
    q = torch.tensor([[1.0, 0, 0, 0]]).expand(2, 4)
    v = torch.zeros(2, 3)
    est.update(v, q, torch.tensor([True, True]))
    est.w = torch.ones(2, 2)
    w = est.update(v, q, torch.tensor([False, True]))
    assert torch.all(w[1] == 0.0)
    assert not bool(est.meas_ok[1]) and bool(est.meas_ok[0])


def _px4_bottle_drop_x(groundspeed: float, h_0: float, windspeed: float, k: float, m: float,
                       z_0: float = 0.03, t_signal: float = 0.084, dt: float = 0.01) -> float:
    """Scalar transcription of bottle_drop.cpp DROP_STATE_TARGET_VALID (1-D,
    headwind), with 0.5*rho*A*cd collapsed into k."""
    g = G
    az, vz, z, h = g, 0.0, 0.0, h_0
    ax, vx, x = 0.0, groundspeed, 0.0
    while h > 0.05:
        vz = vz + az * dt
        z = z + vz * dt
        h = h_0 - z
        vw = windspeed * math.log(max(h / z_0, 1e-6)) / math.log(h_0 / z_0)
        vx = vx + ax * dt
        x = x + vx * dt
        vrx = vx + vw
        v = math.sqrt(vz * vz + vrx * vrx)
        fd = k * (v * v)
        fdx = fd * vrx / v
        fdz = fd * vz / v
        az = g - fdz / m
        ax = -fdx / m
    return groundspeed * t_signal + x


def test_bottle_drop_matches_scalar_px4_loop_in_headwind():
    k, m = 0.005, 0.1
    cases = [(1.0, 5.3, 0.0), (2.5, 5.3, 4.0), (1.5, 6.0, 6.0), (4.0, 8.0, 2.0)]
    vel = torch.tensor([[c[0], 0.0] for c in cases])
    h0 = torch.tensor([c[1] for c in cases])
    wind = torch.tensor([[-c[2], 0.0] for c in cases])   # headwind: blows toward -x
    out = bw.bottle_drop_displacement(vel, h0, wind, k, m, G)
    ref = torch.tensor([_px4_bottle_drop_x(*c, k, m) for c in cases])
    assert torch.allclose(out[:, 0], ref, atol=1e-4)
    assert torch.all(out[:, 1].abs() < 1e-7)


def test_bottle_drop_is_rotation_equivariant():
    k, m = 0.005, 0.1
    vel = torch.tensor([[2.0, 0.0]])
    wind = torch.tensor([[-3.0, 1.5]])
    h0 = torch.tensor([5.3])
    a = bw.bottle_drop_displacement(vel, h0, wind, k, m, G)
    th = 0.7
    rot = torch.tensor([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    b = bw.bottle_drop_displacement(vel @ rot.T, h0, wind @ rot.T, k, m, G)
    assert torch.allclose(b, a @ rot.T, atol=1e-5)


def test_bottle_drop_close_to_plant_ode_without_profile():
    """With the log profile disabled the port is the same physics as the plant
    integrator; they differ only by integrator, fall plane and the delay term."""
    k, m = 0.005, 0.1
    vel = torch.tensor([[1.0, 0.0], [2.5, 0.0]])
    wind = torch.tensor([[2.0, 3.0], [-4.0, 1.0]])
    h0 = torch.tensor([5.3, 5.3])
    port = bw.bottle_drop_displacement(vel, h0, wind, k, m, G, z0=1e-30, t_signal=0.0)
    plant = integrate_payload_impact(torch.zeros(2, 2), vel, torch.zeros(2), h0, wind,
                                     torch.full((2,), k / m), G, ground_z=0.05)
    assert torch.allclose(port, plant, atol=0.05)


class _Cfg:
    class model_err:
        release_delay_mean = 0.0813

    class drop:
        gravity = G

    class sim:
        dt = 0.01

    payload_phys_drag_k = 0.005
    payload_phys_mass = 0.1
    payload_mount_z = -0.14
    payload_ground_z = 0.0
    payload_land_eps = 0.10


def test_wind_ccip_impact_drifts_downwind_and_reduces_to_no_wind():
    pos = torch.zeros(2, 2)
    vel = torch.tensor([[1.0, 0.0], [1.0, 0.0]])
    alt = torch.full((2,), 5.3)
    vz = torch.zeros(2)
    wind = torch.tensor([[0.0, 0.0], [0.0, 5.0]])
    imp = bw.wind_ccip_impact(_Cfg, pos, vel, alt, vz, wind)
    assert abs(float(imp[0, 1])) < 1e-6
    assert 0.2 < float(imp[1, 1]) < 1.5          # partial entrainment, downwind
    assert abs(float(imp[0, 0]) - float(imp[1, 0])) < 0.05
