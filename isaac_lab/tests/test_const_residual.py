"""Unit tests for the constant-bias arm (``play.py --const_residual``).

play.py launches Isaac Sim at import time, so the pieces under test are pulled
out by source extraction (same technique as test_wind_residual.py):

* ``_track_to_world``: (along, left) in the frame of the horizontal velocity ->
  world (x, y). It must be the exact inverse of the world -> track projection
  used to compute the vector from L0's landing misses
  (``out/r1exp/const_bias_vec.py``: along = c*mx + s*my, left = -s*mx + c*my),
  fall back to the held approach heading below 0.5 m/s, and keep the norm.
* the argparse defaults: ``--const_residual`` defaults to None, so every
  existing invocation keeps its behaviour (the arm is opt-in), and the frame
  defaults to ``track``.

Run: pytest isaac_lab/tests/test_const_residual.py -v
"""

import ast
import math
import os

import torch

_PLAY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "play.py")
_SRC = open(_PLAY).read()


def _fn():
    for node in ast.parse(_SRC).body:
        if isinstance(node, ast.FunctionDef) and node.name == "_track_to_world":
            ns = {"torch": torch}
            exec(ast.get_source_segment(_SRC, node), ns)
            return ns["_track_to_world"]
    raise AssertionError("_track_to_world not found in play.py")


def _arg_defaults():
    """{option: {keyword: literal}} for every parser.add_argument('--const_residual*')."""
    out = {}
    for node in ast.walk(ast.parse(_SRC)):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "add_argument"
                and node.args and isinstance(node.args[0], ast.Constant)
                and str(node.args[0].value).startswith("--const_residual")):
            out[node.args[0].value] = {k.arg: ast.literal_eval(k.value) for k in node.keywords
                                       if k.arg in ("default", "nargs", "choices", "type")
                                       and not isinstance(k.value, ast.Name)}
    return out


T2W = _fn()


def test_heading_zero_is_identity():
    d = torch.tensor([[0.3, -0.2]])
    w = T2W(d, torch.tensor([[2.0, 0.0]]), torch.tensor([1.0]))
    assert torch.allclose(w, d, atol=1e-7)


def test_heading_ninety_rotates():
    # flying +y: along -> +y, left -> -x
    w = T2W(torch.tensor([[1.0, 0.0], [0.0, 1.0]]), torch.tensor([[0.0, 3.0], [0.0, 3.0]]),
            torch.zeros(2))
    assert torch.allclose(w, torch.tensor([[0.0, 1.0], [-1.0, 0.0]]), atol=1e-6)


def test_inverse_of_projection_used_for_the_vector():
    g = torch.Generator().manual_seed(0)
    v = torch.randn(500, 2, generator=g) * 3.0
    v = v[torch.linalg.norm(v, dim=-1) > 0.6]
    m = torch.randn(len(v), 2, generator=g) * 0.4           # world-frame miss
    c, s = (v / torch.linalg.norm(v, dim=-1, keepdim=True)).unbind(-1)
    k = torch.stack([c * m[:, 0] + s * m[:, 1], -s * m[:, 0] + c * m[:, 1]], -1)
    assert torch.allclose(T2W(k, v, torch.zeros(len(v))), m, atol=1e-5)


def test_norm_preserved():
    g = torch.Generator().manual_seed(1)
    d = torch.randn(100, 2, generator=g)
    w = T2W(d, torch.randn(100, 2, generator=g) * 4.0, torch.rand(100, generator=g) * 6.28)
    assert torch.allclose(torch.linalg.norm(w, dim=-1), torch.linalg.norm(d, dim=-1), atol=1e-5)


def test_slow_falls_back_to_yaw():
    yaw = torch.tensor([math.pi / 2, -math.pi / 6])
    vel = torch.tensor([[0.3, 0.0], [0.0, 0.49]])           # below 0.5 m/s: velocity heading ignored
    w = T2W(torch.tensor([[1.0, 0.0], [1.0, 0.0]]), vel, yaw)
    assert torch.allclose(w, torch.stack([torch.cos(yaw), torch.sin(yaw)], -1), atol=1e-6)


def test_broadcast_constant_vector():
    d = torch.tensor([-0.085, 0.024]).expand(4, 2)          # how play.py calls it
    vel = torch.tensor([[2.0, 0.0], [0.0, 2.0], [-2.0, 0.0], [0.0, -2.0]])
    w = T2W(d, vel, torch.zeros(4))
    assert w.shape == (4, 2)
    assert torch.allclose(w[2], -w[0], atol=1e-6) and torch.allclose(w[3], -w[1], atol=1e-6)


def test_defaults_keep_existing_behaviour():
    a = _arg_defaults()
    assert a["--const_residual"]["default"] is None and a["--const_residual"]["nargs"] == 2
    assert a["--const_residual_frame"]["default"] == "track"
    assert set(a["--const_residual_frame"]["choices"]) == {"track", "world", "approach"}
    # the injection and the channel-enable are both gated on "is not None"
    assert _SRC.count("args_cli.const_residual is not None") >= 4


def test_approach_frame_ignores_velocity():
    """exp_085: frame 'approach' = zero velocity into _track_to_world -> rotation by the held heading only,
    whatever the drone's current velocity is."""
    d = torch.tensor([[0.3, -0.1]])
    yaw = torch.tensor([0.7, -2.0])
    w = T2W(d.expand(2, 2), torch.zeros(2, 2), yaw)
    for i in range(2):
        c, s = math.cos(yaw[i]), math.sin(yaw[i])
        assert torch.allclose(w[i], torch.tensor([c * 0.3 + s * 0.1, s * 0.3 - c * 0.1]), atol=1e-6)
    assert 'elif args_cli.const_residual_frame == "approach":' in _SRC
    seg = _SRC.split('elif args_cli.const_residual_frame == "approach":')[1].split("\n")[1:3]
    assert any("_track_to_world(d, torch.zeros_like(vel[:, :2]), u._yaw_ref)" in x for x in seg)
