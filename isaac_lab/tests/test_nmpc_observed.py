"""E21 (exp_078): --arm nmpc reads the policy observation (--state_source observed, --wind_est_state observed).

What is pinned here:
  * the hooks are pure substitutions: NmpcDropController with observed_fn / dob_meas_fn that return the simulator's
    own state gives bit-identical actions and observer state to the default controller (no hooks) over a closed loop
    with episode resets;
  * observed_fn = baseline_drop._observed_state: the MPC initial state, the blind cruise and the release rule read the
    decoded observation (position from the observed target offset once detected, velocity [6:9] x 10 m/s, altitude
    [18] x 20 m), not the simulator's state;
  * the disturbance observer reads the simulator's velocity unless dob_meas_fn is given, then the observed velocity
    (baseline_drop._observed_wind_meas()[0]);
  * baseline_drop.py: the default call passes no hook (empty kwargs), each hook sits behind its flag, the old
    "not implemented for --arm nmpc" exit is gone, --wind_est_state observed is accepted for nmpc, and the meta key
    appears only when set.
baseline_drop.py helpers are pulled out with ast (importing the script starts the Isaac app), as in test_lat_steer.py.
"""
import ast
import math
import os
import sys
import types

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import baseline_nmpc as bn  # noqa: E402
from test_baseline_wind import bw  # noqa: E402  (stub-package loader for baseline_wind)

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
        if isinstance(node, ast.FunctionDef) and node.name in ("_observed_state", "_observed_wind_meas"):
            exec(ast.get_source_segment(SRC, node), ns)
    return ns


H = _drop_helpers()
N_ENV = 8
T_FALL = math.sqrt(2 * 5.3 / 9.81)


def _fake_u(n=N_ENV, seed=0):
    g = torch.Generator().manual_seed(seed)
    act = types.SimpleNamespace(vx_scale=4.0, vy_scale=4.0, vz_scale=3.0, vz_down_max=1.5, rate_limit=0.2)
    cfg = types.SimpleNamespace(sim=types.SimpleNamespace(dt=0.01), decimation=10, action=act, action_space=7,
                                residual=types.SimpleNamespace(scale=2.0), release=types.SimpleNamespace(radius=1.5),
                                asset=types.SimpleNamespace(tilt_clamp_deg=35.0))
    pos = torch.zeros(n, 3)
    pos[:, 0] = -20.0 + torch.rand(n, generator=g)
    pos[:, 1] = torch.randn(n, generator=g)
    pos[:, 2] = 6.5
    vel = torch.zeros(n, 3)
    vel[:, 0] = 3.5
    data = types.SimpleNamespace(root_pos_w=pos, root_lin_vel_w=vel)
    u = types.SimpleNamespace(cfg=cfg, num_envs=n, device="cpu", episode_length_buf=torch.zeros(n, dtype=torch.long),
                              _robot=types.SimpleNamespace(data=data),
                              scene=types.SimpleNamespace(env_origins=torch.zeros(n, 3)),
                              _detected=torch.zeros(n, dtype=torch.bool),
                              _perceived_target_xy=0.3 * torch.randn(n, 2, generator=g))
    # nominal impact stand-in: ballistic drift of the release velocity over a fixed fall time
    u._nominal_impact = lambda p, v, vz, a: p + v * T_FALL
    return u


def _args(**kw):
    a = dict(horizon=12, pass_speed=2.5, approach_speed=4.0, nmpc_cfg=None, nmpc_predictor="mpc", nmpc_no_dob=False,
             release_alt=5.3, kp_z=0.8)
    a.update(kw)
    return types.SimpleNamespace(**a)


def _perceived(u, pos_xy):
    return u._perceived_target_xy


def _obs_of(u, gen=None, noise=0.0):
    """Policy observation built from the simulator state (+ optional noise): [0:2] target offset / 20,
    [6:9] velocity / 10, [9]/[10] roll/pitch / pi, [11]/[12] sin/cos yaw, [18] altitude / 20."""
    n = u.num_envs
    o = torch.zeros(n, 26)
    pos, vel = u._robot.data.root_pos_w, u._robot.data.root_lin_vel_w
    rel = u._perceived_target_xy - pos[:, :2]
    if noise:
        rel = rel + noise * torch.randn(n, 2, generator=gen)
        vel = vel + noise * torch.randn(n, 3, generator=gen)
    o[:, 0:2] = rel / 20.0
    o[:, 6:9] = vel / 10.0
    o[:, 12] = 1.0
    o[:, 18] = pos[:, 2] / 20.0
    return {"policy": o}


def _advance(u, act, t, gen):
    """Crude plant: velocity follows the command, position integrates, a few envs reset, detection after step 3."""
    scale = torch.tensor([4.0, 4.0, 3.0])
    v_cmd = act[:, 0:3] * scale
    d = u._robot.data
    d.root_lin_vel_w = d.root_lin_vel_w + 0.5 * (v_cmd - d.root_lin_vel_w) + 0.02 * torch.randn(u.num_envs, 3,
                                                                                              generator=gen)
    d.root_pos_w = d.root_pos_w + 0.1 * d.root_lin_vel_w
    reset = torch.rand(u.num_envs, generator=gen) < 0.05
    u.episode_length_buf = torch.where(reset, torch.zeros_like(u.episode_length_buf), u.episode_length_buf + 1)
    u._detected = (u.episode_length_buf >= 3)


def _run(ctrl, u, steps=40, seed=3, noise=0.0):
    gen, gobs = torch.Generator().manual_seed(seed), torch.Generator().manual_seed(seed + 100)
    acts, dh = [], []
    for t in range(steps):
        obs = _obs_of(u, gobs, noise)
        a = ctrl(obs, u)
        acts.append(a.clone())
        dh.append(ctrl.d_hat.clone())
        _advance(u, a, t, gen)
    return torch.stack(acts), torch.stack(dh)


def _true_state_fn(obs, u, aim_xy, pos_xy_true):
    pos = u._robot.data.root_pos_w - u.scene.env_origins
    vel = u._robot.data.root_lin_vel_w
    return pos[:, :2], pos[:, 2], vel[:, :2], vel[:, 2]


def _true_vel_fn(obs):
    return (_U_REF[0]._robot.data.root_lin_vel_w, None)


_U_REF = [None]


def test_hooks_returning_true_state_are_bit_identical_to_default():
    u0, u1 = _fake_u(), _fake_u()
    _U_REF[0] = u1
    c0 = bn.NmpcDropController(u0, _args(), _perceived)
    c1 = bn.NmpcDropController(u1, _args(), _perceived, observed_fn=_true_state_fn, dob_meas_fn=_true_vel_fn)
    a0, d0 = _run(c0, u0)
    a1, d1 = _run(c1, u1)
    assert torch.equal(a0, a1) and torch.equal(d0, d1)
    assert torch.equal(c0.vf, c1.vf) and torch.equal(c0.u_prev, c1.u_prev) and torch.equal(c0.U_warm, c1.U_warm)


def test_default_controller_has_no_hooks():
    c = bn.NmpcDropController(_fake_u(), _args(), _perceived)
    assert c._observed is None and c._dob_meas is None


def test_observed_state_is_what_the_mpc_reads():
    """observed_fn = baseline_drop._observed_state: x0 handed to the MPC is the decoded observation."""
    u = _fake_u()
    u._detected = torch.ones(N_ENV, dtype=torch.bool)
    u.episode_length_buf = torch.full((N_ENV,), 5, dtype=torch.long)
    c = bn.NmpcDropController(u, _args(), _perceived, observed_fn=H["_observed_state"])
    seen = {}
    solve = c.mpc.solve

    def spy(x0, *a, **k):
        seen["x0"] = x0.clone()
        return solve(x0, *a, **k)
    c.mpc.solve = spy
    obs = _obs_of(u)
    o = obs["policy"]
    o[:, 0:2] += 0.05            # observed target offset off by 1 m (x20)
    o[:, 6:9] += 0.02            # observed velocity off by 0.2 m/s (x10)
    o[:, 18] += 0.01             # observed altitude off by 0.2 m (x20)
    c(obs, u)
    pos_true = u._robot.data.root_pos_w
    exp_xy = u._perceived_target_xy - o[:, 0:2] * 20.0
    assert torch.allclose(seen["x0"][:, 0:2], exp_xy, atol=1e-6)
    assert torch.allclose(seen["x0"][:, 0:2], pos_true[:, :2] - 1.0, atol=1e-5)
    assert torch.allclose(seen["x0"][:, 2], o[:, 18] * 20.0)
    assert torch.allclose(seen["x0"][:, 3:6], o[:, 6:9] * 10.0)
    assert torch.allclose(seen["x0"][:, 3:6], u._robot.data.root_lin_vel_w + 0.2, atol=1e-5)


def test_observer_reads_true_velocity_unless_dob_meas_fn():
    """state_source observed alone (E6 analogue): the observer still reads the simulator's velocity;
    with dob_meas_fn = _observed_wind_meas it reads the observed one."""
    for hook, expect_obs in ((None, False), (H["_observed_wind_meas"], True)):
        u = _fake_u()
        c = bn.NmpcDropController(u, _args(), _perceived, observed_fn=H["_observed_state"], dob_meas_fn=hook)
        got = []
        upd = c.dob.update

        def spy(d_hat, v_meas, v_nod):
            got.append(v_meas.clone())
            return upd(d_hat, v_meas, v_nod)
        c.dob.update = spy
        obs = _obs_of(u)
        obs["policy"][:, 6:9] += 0.03
        c(obs, u)
        v_true = u._robot.data.root_lin_vel_w
        if expect_obs:
            assert torch.allclose(got[0], v_true + 0.3, atol=1e-5)
        else:
            assert torch.equal(got[0], v_true)


def test_noisy_observation_changes_the_actions():
    u0, u1 = _fake_u(), _fake_u()
    c0 = bn.NmpcDropController(u0, _args(), _perceived)
    c1 = bn.NmpcDropController(u1, _args(), _perceived, observed_fn=H["_observed_state"],
                               dob_meas_fn=H["_observed_wind_meas"])
    a0, _ = _run(c0, u0, noise=0.0)
    a1, _ = _run(c1, u1, noise=0.05)
    assert not torch.equal(a0, a1)


# ---------------------------------------------------------------- baseline_drop.py wiring (ast / source)
def test_drop_script_default_call_has_no_hooks():
    calls = [n for n in ast.walk(TREE) if isinstance(n, ast.Call)
             and getattr(n.func, "attr", "") == "NmpcDropController"]
    assert len(calls) == 1
    call = calls[0]
    assert [ast.get_source_segment(SRC, a) for a in call.args] == ["u", "args_cli", "_perceived"]
    assert len(call.keywords) == 1 and call.keywords[0].arg is None            # **nmpc_obs only
    assert ast.get_source_segment(SRC, call.keywords[0].value) == "nmpc_obs"
    assert 'nmpc_obs = {}' in SRC
    assert ('        if args_cli.state_source == "observed":\n'
            '            nmpc_obs["observed_fn"] = STATE_DECODERS[args_cli.obs_decode]\n'
            '        if args_cli.wind_est_state != "true":\n'
            '            nmpc_obs["dob_meas_fn"] = _observed_wind_meas\n') in SRC


def test_drop_script_guards_and_meta():
    assert "not implemented for --arm nmpc" not in SRC
    assert 'args_cli.arm not in baseline_wind.ARMS + ("nmpc",)' in SRC
    assert ('**({"wind_est_state": args_cli.wind_est_state}\n'
            '                 if args_cli.arm == "nmpc" and args_cli.wind_est_state != "true" else {})') in SRC
