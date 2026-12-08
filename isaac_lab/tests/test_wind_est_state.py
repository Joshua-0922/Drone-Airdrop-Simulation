"""E20o: baseline_drop.py --wind_est_state observed (wind estimator fed by the policy observation).

What is pinned here:
  * the default path is unchanged: WindEstimator.update(vel, quat) == update_bz(vel, body_z_from_quat(quat)) bit for bit,
    and WindArm.step(meas=None) reads the simulator's true velocity / attitude exactly as before;
  * body_z_from_euler (roll / pitch / yaw in isaaclab's euler_xyz_from_quat convention) == body_z_from_quat;
  * _observed_wind_meas decodes velocity [6:9] x 10 m/s and attitude [9] roll/pi, [10] pitch/pi, [11:13] sin/cos yaw;
  * fed a clean steady-flight observation, the observed path recovers the wind;
  * the flag defaults to "true", the observed call sits behind the flag, the JSON meta key appears only when set, and
    the flag is refused without --state_source observed or a wind-aware arm.
baseline_drop.py helpers are pulled out with ast (importing the script starts the Isaac app), as in test_lat_steer.py.
"""
import ast
import math
import os
import types

import torch

from test_baseline_wind import bw  # same stub-package loader

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "..", "baseline_drop.py")).read()
TREE = ast.parse(SRC)


def _drop_helpers():
    ns = {"torch": torch, "math": math, "baseline_wind": bw}
    for node in TREE.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "").startswith("OBS_") or any(getattr(e, "id", "").startswith("OBS_")
                                                               for e in getattr(t, "elts", []))
                for t in node.targets):
            exec(ast.get_source_segment(SRC, node), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "_observed_wind_meas":
            exec(ast.get_source_segment(SRC, node), ns)
    return ns


H = _drop_helpers()


def _qmul(a, b):
    aw, ax, ay, az = a.unbind(-1)
    bw_, bx, by, bz = b.unbind(-1)
    return torch.stack([aw * bw_ - ax * bx - ay * by - az * bz,
                        aw * bx + ax * bw_ + ay * bz - az * by,
                        aw * by - ax * bz + ay * bw_ + az * bx,
                        aw * bz + ax * by - ay * bx + az * bw_], dim=-1)


def _quat_zyx(roll, pitch, yaw):
    z = torch.zeros_like(roll)
    qx = torch.stack([torch.cos(roll / 2), torch.sin(roll / 2), z, z], -1)
    qy = torch.stack([torch.cos(pitch / 2), z, torch.sin(pitch / 2), z], -1)
    qz = torch.stack([torch.cos(yaw / 2), z, z, torch.sin(yaw / 2)], -1)
    return _qmul(qz, _qmul(qy, qx))


def _angles(n, seed=0):
    g = torch.Generator().manual_seed(seed)
    r = lambda lo, hi: lo + (hi - lo) * torch.rand(n, generator=g, dtype=torch.float64)  # noqa: E731
    return r(-0.6, 0.6), r(-0.6, 0.6), r(-math.pi, math.pi)


def test_body_z_from_euler_matches_quaternion():
    roll, pitch, yaw = _angles(500)
    q = _quat_zyx(roll, pitch, yaw)
    assert torch.allclose(bw.body_z_from_euler(roll, pitch, yaw), bw.body_z_from_quat(q), atol=1e-12)


def test_quaternion_helper_is_isaaclab_euler_convention():
    """_quat_zyx inverts isaaclab.utils.math.euler_xyz_from_quat (formulas copied), so the test above pins the
    convention the task env uses for the observed roll / pitch / yaw channels."""
    roll, pitch, yaw = _angles(500, seed=5)
    w, x, y, z = _quat_zyx(roll, pitch, yaw).unbind(-1)
    r = torch.atan2(2.0 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    p = torch.asin(2.0 * (w * y - z * x))
    yw = torch.atan2(2.0 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    assert torch.allclose(r, roll, atol=1e-12) and torch.allclose(p, pitch, atol=1e-12)
    assert torch.allclose(yw, yaw, atol=1e-12)


def test_update_is_update_bz_bit_for_bit():
    torch.manual_seed(1)
    n, T = 64, 40
    a = bw.WindEstimator(n, "cpu", 0.1, bw.DRAG_LIN_M, bw.DRAG_QUAD_C, 1.0)
    b = bw.WindEstimator(n, "cpu", 0.1, bw.DRAG_LIN_M, bw.DRAG_QUAD_C, 1.0)
    for t in range(T):
        vel = torch.randn(n, 3)
        q = torch.nn.functional.normalize(torch.tensor([1.0, 0, 0, 0]) + 0.1 * torch.randn(n, 4), dim=-1)
        fresh = torch.rand(n) < (0.05 if t else 1.0)
        wa = a.update(vel, q, fresh).clone()
        wb = b.update_bz(vel, bw.body_z_from_quat(q), fresh).clone()
        assert torch.equal(wa, wb)


def _fake_u(n):
    cfg = types.SimpleNamespace(sim=types.SimpleNamespace(dt=0.01), decimation=10,
                                residual=types.SimpleNamespace(scale=1.0), drop=types.SimpleNamespace(gravity=9.81))
    data = types.SimpleNamespace(root_lin_vel_w=torch.zeros(n, 3), root_quat_w=torch.tensor([[1.0, 0, 0, 0]] * n))
    return types.SimpleNamespace(cfg=cfg, num_envs=n, device="cpu", episode_length_buf=torch.zeros(n),
                                 _robot=types.SimpleNamespace(data=data), _wind_xy=torch.zeros(n, 2))


def test_windarm_step_default_reads_true_state():
    """meas=None == meas=(true velocity, body z of the true quaternion); a different meas changes the estimate."""
    torch.manual_seed(2)
    n = 16
    u1, u2, u3 = _fake_u(n), _fake_u(n), _fake_u(n)
    # arm "argmin" is not a wind-aware arm -> passive: the estimator runs, step() returns zeros
    w1, w2, w3 = (bw.WindArm(u, "argmin") for u in (u1, u2, u3))
    z = torch.zeros(n)
    for t in range(30):
        vel = torch.randn(n, 3)
        q = torch.nn.functional.normalize(torch.tensor([1.0, 0, 0, 0]) + 0.1 * torch.randn(n, 4), dim=-1)
        for u in (u1, u2, u3):
            u.episode_length_buf = torch.full((n,), float(t))
            u._robot.data.root_lin_vel_w, u._robot.data.root_quat_w = vel, q
        w1.step(z[:, None].repeat(1, 2), z[:, None].repeat(1, 2), z, z)
        w2.step(z[:, None].repeat(1, 2), z[:, None].repeat(1, 2), z, z, meas=(vel, bw.body_z_from_quat(q)))
        w3.step(z[:, None].repeat(1, 2), z[:, None].repeat(1, 2), z, z, meas=(vel + 0.3, bw.body_z_from_quat(q)))
        assert torch.equal(w1.w_hat, w2.w_hat)
    assert not torch.allclose(w1.w_hat, w3.w_hat)


def _obs(vel, roll, pitch, yaw, width=26):
    o = torch.zeros(vel.shape[0], width, dtype=vel.dtype)
    o[:, 6:9] = vel / 10.0
    o[:, 9], o[:, 10] = roll / math.pi, pitch / math.pi
    o[:, 11], o[:, 12] = torch.sin(yaw), torch.cos(yaw)
    return o


def test_observed_wind_meas_decodes_channels():
    roll, pitch, yaw = _angles(200, seed=3)
    vel = torch.randn(200, 3, dtype=torch.float64) * 2.0
    o = _obs(vel, roll, pitch, yaw)
    for wrapped in (o, {"policy": o}):
        v, bz = H["_observed_wind_meas"](wrapped)
        assert torch.allclose(v, vel, atol=1e-12)
        assert torch.allclose(bz, bw.body_z_from_quat(_quat_zyx(roll, pitch, yaw)), atol=1e-12)
    # sin / cos yaw read through atan2: a common scale (noise on the norm) does not move the yaw
    o2 = o.clone()
    o2[:, 11:13] *= 0.97
    assert torch.allclose(H["_observed_wind_meas"](o2)[1], H["_observed_wind_meas"](o)[1], atol=1e-12)


def test_observed_path_recovers_wind_in_steady_flight():
    """Clean observation of steady flight in wind: tilt balances the drag of v - w; the estimate converges to w."""
    n, g = 8, 9.81
    gen = torch.Generator().manual_seed(4)
    w = (torch.rand(n, 2, generator=gen, dtype=torch.float64) - 0.5) * 6.0
    v = torch.cat([(torch.rand(n, 2, generator=gen, dtype=torch.float64) - 0.5) * 4.0,
                   torch.zeros(n, 1, dtype=torch.float64)], -1)
    vr = v[:, :2] - w
    d = -(bw.DRAG_LIN_M + bw.DRAG_QUAD_C * vr.norm(dim=-1, keepdim=True)) * vr       # drag specific force
    b = torch.nn.functional.normalize(torch.cat([-d / g, torch.ones(n, 1, dtype=torch.float64)], -1), dim=-1)
    yaw = (torch.rand(n, generator=gen, dtype=torch.float64) - 0.5) * 2 * math.pi
    cy, sy = torch.cos(yaw), torch.sin(yaw)
    bx_ = cy * b[:, 0] + sy * b[:, 1]          # body z in the yaw frame: (sp cr, -sr, cp cr)
    by_ = -sy * b[:, 0] + cy * b[:, 1]
    roll, pitch = -torch.asin(by_), torch.atan2(bx_, b[:, 2])
    est = bw.WindEstimator(n, "cpu", 0.1, bw.DRAG_LIN_M, bw.DRAG_QUAD_C, 1.0)
    fresh = torch.ones(n, dtype=torch.bool)
    for t in range(80):
        vel, bz = H["_observed_wind_meas"](_obs(v, roll, pitch, yaw))
        est.update_bz(vel, bz, fresh if t == 0 else torch.zeros(n, dtype=torch.bool))
    assert torch.allclose(est.w, w, atol=1e-6)


def _add_argument(flag):
    for node in ast.walk(TREE):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and getattr(node.args[0], "value", None) == flag):
            return {k.arg: k.value for k in node.keywords}
    raise AssertionError(f"{flag} not found")


def test_flag_default_true_and_observed_call_only_behind_it():
    kw = _add_argument("--wind_est_state")
    assert kw["default"].value == "true"
    assert [e.value for e in kw["choices"].elts] == ["true", "observed"]
    calls = [n for n in ast.walk(TREE) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_observed_wind_meas"]
    assert len(calls) == 1
    guards = [n for n in ast.walk(TREE) if isinstance(n, ast.If)
              and ast.get_source_segment(SRC, n.test) == 'args_cli.wind_est_state == "observed"']
    assert len(guards) == 1
    inside = [n for n in ast.walk(guards[0]) if n in calls]
    in_body = [n for s in guards[0].body for n in ast.walk(s) if n in calls]
    assert inside and in_body          # in the if-branch, not the else-branch
    # the else-branch is the pre-E20o call with no meas
    else_calls = [n for s in guards[0].orelse for n in ast.walk(s)
                  if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "step"]
    assert len(else_calls) == 1 and not else_calls[0].keywords


def test_meta_key_and_guard():
    assert '**({"wind_est_state": args_cli.wind_est_state} if args_cli.wind_est_state != "true" else {})' in SRC
    # E21 (exp_078): --arm nmpc added to the accepted arms (its disturbance observer, test_nmpc_observed.py)
    assert ('if args_cli.wind_est_state != "true" and (args_cli.state_source != "observed"\n'
            '                                              or args_cli.arm not in baseline_wind.ARMS + ("nmpc",)):') in SRC
    assert "--wind_est_state observed needs --state_source observed and a wind-aware arm" in SRC
