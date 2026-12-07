"""E20: baseline_drop.py --lat_steer_gain (cross-track steering on the predicted landing-point error).

The helpers are pulled out of baseline_drop.py with ast (importing the script starts the Isaac app), as in
test_scenario_sync.py. What is pinned here:
  * the flag defaults to 0 and the controller only touches v_des behind `if self.lat_k > 0.0` (default path unchanged),
    and the JSON meta key appears only when the gain is non-zero;
  * sign: a landing point LEFT of the target steers RIGHT, and vice versa; an along-track error does not steer;
  * the term turns the pass but keeps the pass speed; the cross-track command saturates at the pass speed;
  * track = ground velocity (commanded bearing below 0.5 m/s); rotation equivariance;
  * only argmin / windccip with a constant-speed pass accept the flag (nmpc, bottledrop, ... are rejected).
"""
import ast
import math
import os

import pytest
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PATH = os.path.join(HERE, "..", "baseline_drop.py")
SRC = open(SRC_PATH).read()
TREE = ast.parse(SRC)


def _helpers():
    ns = {"torch": torch}
    for node in TREE.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "LAT_STEER_ARMS" for t in node.targets):
            exec(ast.get_source_segment(SRC, node), ns)
        if isinstance(node, ast.FunctionDef) and node.name in ("_lat_steer", "_check_lat_steer"):
            exec(ast.get_source_segment(SRC, node), ns)
    return ns


H = _helpers()
steer, check = H["_lat_steer"], H["_check_lat_steer"]


def _cmd(d, speed):
    d = torch.tensor(d, dtype=torch.float32)
    return (d / d.norm(dim=-1, keepdim=True) * speed)


def test_flag_default_is_zero():
    for node in ast.walk(TREE):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and getattr(node.args[0], "value", None) == "--lat_steer_gain"):
            kw = {k.arg: getattr(k.value, "value", None) for k in node.keywords}
            assert kw["default"] == 0.0
            return
    raise AssertionError("--lat_steer_gain not found")


def test_controller_only_steers_behind_a_positive_gain_guard():
    """The single call of _lat_steer in the script sits inside `if self.lat_k > 0.0:` -> default path untouched."""
    def is_call(n):
        return isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_lat_steer"
    total = [n for n in ast.walk(TREE) if is_call(n)]
    guards = [n for n in ast.walk(TREE) if isinstance(n, ast.If)
              and ast.get_source_segment(SRC, n.test) == "self.lat_k > 0.0"]
    inside = [n for g in guards for b in g.body for n in ast.walk(b) if is_call(n)]
    assert len(total) == 1 and inside == total


def test_meta_key_only_when_gain_is_nonzero():
    assert '**({"lat_steer_gain": args_cli.lat_steer_gain} if args_cli.lat_steer_gain != 0.0 else {})' in SRC


def test_sign_left_landing_point_steers_right():
    v_des = _cmd([[1.0, 0.0], [1.0, 0.0]], 1.0)
    vel = torch.tensor([[1.0, 0.0], [1.0, 0.0]])
    err = torch.tensor([[0.0, 0.3], [0.0, -0.3]])      # landing point left / right of the target (track +x)
    v, e = steer(v_des, err, vel, 1.0, 1.0)
    assert torch.allclose(e, torch.tensor([0.3, -0.3]))
    assert v[0, 1] < 0 and v[1, 1] > 0                  # steer right / left
    assert torch.allclose(v[:, 0], torch.full((2,), 1.0 / math.sqrt(1 + 0.09)))


def test_along_track_error_does_not_steer():
    v_des = _cmd([[1.0, 0.0]], 2.5)
    v, e = steer(v_des, torch.tensor([[0.8, 0.0]]), torch.tensor([[2.5, 0.0]]), 2.0, 2.5)
    assert float(e) == 0.0 and torch.allclose(v, v_des)


def test_pass_speed_is_kept():
    g = torch.Generator().manual_seed(0)
    v_des = _cmd(torch.randn(64, 2, generator=g).tolist(), 1.5)
    vel = torch.randn(64, 2, generator=g) * 2
    err = torch.randn(64, 2, generator=g)
    for k in (0.5, 1.0, 2.0):
        v, _ = steer(v_des, err, vel, k, 1.5)
        assert torch.allclose(v.norm(dim=-1), torch.full((64,), 1.5), atol=1e-5)


def test_cross_track_command_saturates_at_pass_speed():
    v_des = _cmd([[1.0, 0.0]], 1.0)
    v, _ = steer(v_des, torch.tensor([[0.0, 50.0]]), torch.tensor([[1.0, 0.0]]), 2.0, 1.0)
    assert torch.allclose(v, torch.tensor([[1.0, -1.0]]) / math.sqrt(2), atol=1e-6)   # at most 45 deg off the bearing


def test_track_is_ground_velocity_and_falls_back_to_bearing():
    v_des = _cmd([[1.0, 0.0], [1.0, 0.0]], 1.0)
    err = torch.tensor([[0.3, 0.0], [0.3, 0.0]])
    vel = torch.tensor([[0.0, 1.0], [0.0, 0.2]])        # flying +y (fast) / creeping (< 0.5 m/s)
    _, e = steer(v_des, err, vel, 1.0, 1.0)
    # track +y: left normal = -x, so an error of +0.3 m in x is 0.3 m to the RIGHT; slow row: track = bearing +x -> 0
    assert torch.allclose(e, torch.tensor([-0.3, 0.0]))


def test_rotation_equivariance():
    g = torch.Generator().manual_seed(1)
    v_des = _cmd(torch.randn(16, 2, generator=g).tolist(), 1.0)
    vel, err = torch.randn(16, 2, generator=g) + 1.0, torch.randn(16, 2, generator=g) * 0.4
    a = 0.7
    R = torch.tensor([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    v0, e0 = steer(v_des, err, vel, 1.0, 1.0)
    v1, e1 = steer(v_des @ R.T, err @ R.T, vel @ R.T, 1.0, 1.0)
    assert torch.allclose(v0 @ R.T, v1, atol=1e-5) and torch.allclose(e0, e1, atol=1e-5)


def test_arm_gate():
    for arm in ("argmin", "windccip"):
        check(arm, 1.0, 1.0)                              # accepted
    for arm in ("nmpc", "bottledrop", "hover", "hoverwind", "ccip", "oracle"):
        check(arm, 0.0, 1.0)                              # default: nothing to check
        with pytest.raises(SystemExit):
            check(arm, 1.0, 1.0)
    with pytest.raises(SystemExit):
        check("argmin", -0.5, 1.0)
    with pytest.raises(SystemExit):
        check("windccip", 1.0, 0.0)                       # P-control profile: no pass to steer
