"""exp_090: baseline_drop.py --request_lead K (release request ahead of the predicted minimum, instant left to the
env's 100 Hz test) and --obs_decode fused (redundant channels of the same observation).

Pinned here: both flags default to the previous behaviour and sit behind their guards; the request rule; the fused
decoder is exact without noise (own residual action included), has the predicted smaller error with the cfg's noise,
keeps the true position before detection, and ignores the error channel where it clips; --arm nmpc with lead 0 is
bit-identical to the original rule and with lead K requests a superset of steps.
Helpers are pulled out of baseline_drop.py with ast, as in test_lat_steer.py."""
import ast
import math
import os
import sys
import types

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import baseline_nmpc as bn  # noqa: E402
from test_nmpc_observed import _args, _fake_u, _perceived, _run  # noqa: E402

SRC = open(os.path.join(HERE, "..", "baseline_drop.py")).read()
TREE = ast.parse(SRC)


def _helpers():
    ns = {"torch": torch, "math": math}
    for node in TREE.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "").startswith("OBS_") or any(getattr(e, "id", "").startswith("OBS_")
                                                               for e in getattr(t, "elts", []))
                for t in node.targets):
            exec(ast.get_source_segment(SRC, node), ns)
        if isinstance(node, ast.FunctionDef) and node.name in ("_observed_state", "_observed_state_fused", "_request", "_heading_unit"):
            exec(ast.get_source_segment(SRC, node), ns)
    return ns


H = _helpers()
G = 9.81


def _default(flag):
    for node in ast.walk(TREE):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and getattr(node.args[0], "value", None) == flag):
            return {k.arg: getattr(k.value, "value", None) for k in node.keywords}["default"]
    raise AssertionError(flag)


def test_defaults_and_guards():
    assert _default("--request_lead") == 0 and _default("--obs_decode") == "direct"
    assert "if args_cli.request_lead > 0:\n            return _request(" in SRC
    assert "return (errs.argmin(dim=1) == 0) & (errs[:, 0] <= self.gate_radius)" in SRC
    assert '**({"obs_decode": args_cli.obs_decode} if args_cli.obs_decode != "direct" else {})' in SRC
    assert '**({"request_lead": args_cli.request_lead} if args_cli.request_lead != 0 else {})' in SRC


def test_blind_heading():
    assert _default("--blind_heading") == "velocity"
    assert '**({"blind_heading": args_cli.blind_heading} if args_cli.blind_heading != "velocity" else {})' in SRC
    yaw = torch.tensor([0.3, -0.5])
    H["args_cli"] = types.SimpleNamespace(state_source="observed")
    o = torch.zeros(2, 26)
    o[:, 11], o[:, 12] = torch.sin(yaw), torch.cos(yaw)
    want = torch.stack([torch.cos(yaw), torch.sin(yaw)], -1)
    assert torch.allclose(H["_heading_unit"]({"policy": o}, None), want, atol=1e-6)
    H["args_cli"].state_source = "true"
    q = torch.stack([torch.cos(yaw / 2), 0 * yaw, 0 * yaw, torch.sin(yaw / 2)], -1)
    u = types.SimpleNamespace(_robot=types.SimpleNamespace(data=types.SimpleNamespace(root_quat_w=q)))
    assert torch.allclose(H["_heading_unit"]({}, u), want, atol=1e-6)
    u = _fake_u()                                   # nmpc: undetected slots fly the given heading
    h = torch.tensor([[0.0, 1.0]]).expand(u.num_envs, 2)
    c = bn.NmpcDropController(u, _args(), _perceived, heading_fn=lambda obs, u: h)
    a = c({"policy": torch.zeros(u.num_envs, 26)}, u)
    b = bn.NmpcDropController(_fake_u(), _args(), _perceived)({"policy": torch.zeros(u.num_envs, 26)}, _fake_u())
    assert bool((a[:, 1] > b[:, 1]).all()) and bool((a[:, 0] < b[:, 0]).all())


def test_request_rule():
    errs = torch.tensor([[0.1, 0.2, 0.3], [0.2, 0.1, 0.3], [0.3, 0.2, 0.1], [2.0, 1.8, 1.9], [0.2, 0.1, 0.3]])
    det = torch.tensor([True, True, True, True, False])
    assert H["_request"](errs, 1.5, 1, det).tolist() == [True, True, False, False, False]
    assert H["_request"](errs, 1.5, 2, det).tolist() == [True, True, True, False, False]


def _world(n, noise, seed=0):
    g = torch.Generator().manual_seed(seed)
    r = lambda *s: torch.rand(*s, generator=g)  # noqa: E731
    z = lambda *s: torch.randn(*s, generator=g) * noise  # noqa: E731
    pos, vel = torch.cat([r(n, 2) * 4 - 2, 6.0 + r(n, 1)], 1), torch.cat([r(n, 2) * 3, r(n, 1) * 0.4 - 0.2], 1)
    tgt, res = r(n, 2) * 2 + 1.0, r(n, 2) * 0.4 - 0.2
    nom = lambda p, v, vz, a: p + v * torch.sqrt(2.0 * a / G).unsqueeze(-1)  # noqa: E731
    cfg = types.SimpleNamespace(residual=types.SimpleNamespace(scale=2.0, enabled=True),
                                drop=types.SimpleNamespace(gravity=G),
                                dyn_dr=types.SimpleNamespace(obs_noise_std=0.01, vel_noise_mps=0.05))
    u = types.SimpleNamespace(cfg=cfg, _detected=torch.ones(n, dtype=torch.bool), _residual_action=res,
                              _nominal_impact=nom)
    o = torch.zeros(n, 26)
    o[:, 0:2] = (tgt - pos[:, :2]) / 20.0 + z(n, 2)
    o[:, 2:4] = (nom(pos[:, :2], vel[:, :2], vel[:, 2], pos[:, 2]) + 2.0 * res - tgt) / 10.0 + z(n, 2)
    o[:, 5] = -pos[:, 2] / 20.0 + z(n)
    o[:, 18] = pos[:, 2] / 20.0 + z(n)
    o[:, 6:9] = vel / 10.0 + z(n, 3) * 0.5          # 0.05 m/s at noise = 0.01
    return u, {"policy": o}, pos, vel, tgt


def test_fused_decoder_is_exact_without_noise():
    u, obs, pos, vel, tgt = _world(64, 0.0)
    p, alt, v, vz = H["_observed_state_fused"](obs, u, tgt, pos[:, :2])
    assert torch.allclose(p, pos[:, :2], atol=2e-5) and torch.allclose(alt, pos[:, 2], atol=2e-5)
    assert torch.allclose(v, vel[:, :2], atol=1e-5) and torch.allclose(vz, vel[:, 2], atol=1e-5)


def test_fused_decoder_halves_the_position_noise():
    u, obs, pos, vel, tgt = _world(20000, 0.01)
    sd = {}
    for k in ("_observed_state", "_observed_state_fused"):
        p, alt, *_ = H[k](obs, u, tgt, pos[:, :2])
        sd[k] = (float((p - pos[:, :2]).std()), float((alt - pos[:, 2]).std()))
    assert abs(sd["_observed_state"][0] - 0.2) < 0.005 and abs(sd["_observed_state"][1] - 0.2) < 0.005
    assert 0.09 < sd["_observed_state_fused"][0] < 0.11        # 1 / sqrt(1/0.2^2 + 1/(0.1^2 + 0.055^2)) = 0.10
    assert abs(sd["_observed_state_fused"][1] - 0.1414) < 0.005


def test_fused_decoder_before_detection_and_on_clip():
    u, obs, pos, vel, tgt = _world(8, 0.0)
    u._detected = torch.zeros(8, dtype=torch.bool)
    assert torch.equal(H["_observed_state_fused"](obs, u, tgt, pos[:, :2])[0], pos[:, :2])
    u._detected[:] = True
    obs["policy"][:, 2] = 1.0                                   # clipped channel: direct decoding only
    assert torch.allclose(H["_observed_state_fused"](obs, u, tgt, pos[:, :2])[0], pos[:, :2], atol=2e-5)


def test_nmpc_lead_zero_is_the_original_rule_and_lead_k_asks_earlier():
    runs = {}
    for k in (None, 0, 2):
        u = _fake_u()
        a = _args() if k is None else _args(request_lead=k)
        runs[k] = _run(bn.NmpcDropController(u, a, _perceived), u, steps=80)[0]
    assert torch.equal(runs[None], runs[0])
    assert torch.equal(runs[0][..., :4], runs[2][..., :4])       # flight unchanged (the toy plant never releases)
    d0, d2 = runs[0][..., 4] > 0.5, runs[2][..., 4] > 0.5
    assert bool((d2 | ~d0).all()) and int(d2.sum()) > int(d0.sum()) > 0
