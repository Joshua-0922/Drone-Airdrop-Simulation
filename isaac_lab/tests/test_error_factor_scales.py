"""exp_082 (E-E): domain_rand.apply_error_factor_scales and its wiring in the env reset.
Run: pytest isaac_lab/tests/test_error_factor_scales.py -v
"""
import importlib.util
import os
import re

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("domain_rand", os.path.join(HERE, "..", "drone_airdrop", "mdp", "domain_rand.py"))
dr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dr)
ENV = open(os.path.join(HERE, "..", "drone_airdrop", "drone_airdrop_env.py")).read()

MECH = (0.0549, 0.0593, 0.0638)
ARGS = dict(mech_values=MECH, mech_widen=1.0, mech_jitter=0.002, link_max=0.010, px4_max=0.004,
            pwm_max=0.020, servo_max=0.010)
COND = {"F": (1.0, 1.0, 1.0), "W": (1.0, 0.0, 0.0), "B": (0.0, 1.0, 0.0), "D": (0.0, 0.0, 1.0), "N": (0.0, 0.0, 0.0)}


def _draw(n=4000, seed=0, tail=True):
    """The reset's draw order (wind, gust intensity, payload factor, latency) at scale 1."""
    torch.manual_seed(seed)
    w = dr.sample_wind_uniform(n, "cpu", 6.0, True)
    rho, sig = dr.sample_dryden_gust(w, 0.01, 5.0, (0.1, 0.2), True)
    c = dr.sample_scale(n, "cpu", 0.2, True)
    d = dr.sample_release_delay_composite(n, "cpu", ARGS["mech_values"], ARGS["mech_widen"], ARGS["mech_jitter"],
                                          ARGS["link_max"], ARGS["px4_max"], ARGS["pwm_max"], ARGS["servo_max"], 1.0, True)
    return w, c, d, (torch.rand(1) if tail else None)


def _mean():
    return dr.release_delay_composite_mean(MECH, ARGS["link_max"], ARGS["px4_max"], ARGS["pwm_max"], ARGS["servo_max"])


def test_default_is_identity_bitwise():
    w, c, d, _ = _draw()
    w2, c2, d2 = dr.apply_error_factor_scales(w, c, d, _mean())
    assert w2 is w and c2 is c and d2 is d


def test_only_intended_factor_varies():
    w, c, d, _ = _draw()
    for name, (wm, bm, dm) in COND.items():
        w2, c2, d2 = dr.apply_error_factor_scales(w, c, d, _mean(), wm, bm, dm)
        # spread = number of distinct values (a constant float32 column can show var ~1e-17)
        nd = (torch.unique(torch.linalg.norm(w2, dim=-1)).numel(), torch.unique(c2).numel(), torch.unique(d2).numel())
        for k, m in zip(nd, (wm, bm, dm)):
            assert (k > 1) == (m > 0), (name, nd)
        assert all(float(x.var()) > 0 for x, m in zip((torch.linalg.norm(w2, dim=-1), c2, d2), (wm, bm, dm)) if m > 0)
        if wm == 0:
            assert torch.equal(w2.abs(), torch.zeros_like(w2))
        if bm == 0:
            assert torch.equal(c2, torch.ones_like(c2))
        if dm == 0:
            assert torch.allclose(d2, torch.full_like(d2, _mean()), atol=0, rtol=0)


def test_kept_factor_unchanged_and_rng_stream_independent():
    w, c, d, nxt = _draw(seed=3)
    for wm, bm, dm in COND.values():
        w2, c2, d2 = dr.apply_error_factor_scales(w, c, d, _mean(), wm, bm, dm)
        if wm == 1.0:
            assert torch.equal(w2, w)
        if bm == 1.0:
            assert torch.equal(c2, c)
        if dm == 1.0:
            assert torch.equal(d2, d)
    # the function draws nothing: the next number in the stream is the same after calling it
    _draw(seed=3, tail=False)
    dr.apply_error_factor_scales(w, c, d, _mean(), 0.0, 0.0, 0.0)
    assert torch.equal(torch.rand(1), nxt)


def test_zero_gust_when_wind_off():
    torch.manual_seed(1)
    w = dr.sample_wind_uniform(500, "cpu", 6.0, True)
    w0 = dr.apply_error_factor_scales(w, torch.ones(500), torch.zeros(500), 0.0, wind_mult=0.0)[0]
    _, sig = dr.sample_dryden_gust(w0, 0.01, 5.0, (0.1, 0.2), True)
    assert torch.equal(sig, torch.zeros_like(sig))


def test_env_wiring_and_defaults():
    for k in ("wind_err_scale", "payload_bc_err_scale", "release_delay_scale"):
        assert re.search(rf"^    {k}: float = 1\.0$", ENV, re.M), k
    # wind switch sits before the gust draw; bc / latency switch after both draws; both guarded by != 1.0
    i_w = ENV.index("if me.wind_err_scale != 1.0:")
    assert i_w < ENV.index("rho, sig = sample_dryden_gust(", i_w)
    i_bd = ENV.index("if me.payload_bc_err_scale != 1.0 or me.release_delay_scale != 1.0:")
    assert ENV.index("self._payload_bc_scale[env_ids] = sample_scale(") < i_bd
    assert ENV.index("sample_release_delay_composite(\n", ENV.index("me.release_delay_model == \"measured\":")) < i_bd
