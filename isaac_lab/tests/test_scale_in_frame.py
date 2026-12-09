"""exp_081 (A3C): math_utils.scale_in_frame and the play.py --sl_gain_app wiring.
Run: pytest isaac_lab/tests/test_scale_in_frame.py -v
"""
import importlib.util
import math
import os
import re

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("math_utils", os.path.join(HERE, "..", "drone_airdrop", "math_utils.py"))
mu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mu)
PLAY = open(os.path.join(HERE, "..", "play.py")).read()


def _units(n, seed=0):
    g = torch.Generator().manual_seed(seed)
    yaw = (torch.rand(n, generator=g) - 0.5) * math.radians(60)
    return torch.stack([torch.cos(yaw), torch.sin(yaw)], -1), g


def test_equal_gains_equal_scalar_gain():
    u, g = _units(256)
    d = torch.randn(256, 2, generator=g)
    for k in (0.0, 0.25, 0.6, 1.0):
        assert torch.allclose(mu.scale_in_frame(d, u, k, k), k * d, atol=1e-6)


def test_unit_gains_identity():
    u, g = _units(64, 1)
    d = torch.randn(64, 2, generator=g) * 3
    assert torch.allclose(mu.scale_in_frame(d, u, 1.0, 1.0), d, atol=1e-6)


def test_component_wise():
    u, _ = _units(32, 2)
    left = torch.stack([-u[:, 1], u[:, 0]], -1)
    d = 2.0 * u - 0.5 * left
    out = mu.scale_in_frame(d, u, 0.4, 0.8)
    assert torch.allclose(out, 0.8 * u - 0.4 * left, atol=1e-6)


def test_world_axis_frame():
    u = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    d = torch.tensor([[1.0, 2.0], [1.0, 2.0]])
    out = mu.scale_in_frame(d, u, 0.5, 0.25)
    assert torch.allclose(out, torch.tensor([[0.5, 0.5], [0.25, 1.0]]))


def test_play_default_path_unchanged():
    # absent flag -> the residual line is the pre-exp_081 expression applied to the unmodified prediction
    assert re.search(r'add_argument\("--sl_gain_app", type=float, nargs=2, default=None', PLAY)
    blk = PLAY[PLAY.index("d_sl = sl(obs, u)"):PLAY.index("d_sl = sl(obs, u)") + 400]
    assert "if args_cli.sl_gain_app is not None:" in blk
    assert "torch.clamp(args_cli.sl_gain * d_sl / float(u.cfg.residual.scale), -1.0, 1.0)" in blk
