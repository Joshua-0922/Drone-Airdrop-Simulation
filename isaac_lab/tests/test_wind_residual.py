"""Unit test for the analytic wind -> impact-point conversion of the
wind-regression arm (``play.py --wind_residual``).

The conversion is ``DroneBombardEnv.oracle_impact_residual(wind_only=True,
wind_xy=<estimate>)``: the drag-ballistics ODE with the supplied wind, the
NOMINAL ballistic coefficient and the NOMINAL release latency, minus the
nominal CCIP prediction. What must hold for the arm to mean what it says:

* fed the TRUE wind it IS the wind-only oracle (same numbers, bit for bit);
* it never reads the env's true wind, latency or ballistic coefficient when an
  estimate is supplied -- otherwise the arm would be privileged;
* a zero wind estimate gives (up to the nominal closed form's own few-cm
  approximation of the ODE) no correction, and the correction grows along the
  estimated wind.

Runs WITHOUT isaaclab: drone_bombard_env.py imports isaaclab at module scope,
so the two methods under test are pulled out by source extraction and bound to
a stub (same technique as test_residual_head.py).

Run: pytest isaac_lab/tests/test_wind_residual.py -v
"""

import ast
import importlib.util
import os
import types

import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
_ENV_PY = os.path.join(_HERE, "..", "drone_bombard", "drone_bombard_env.py")
_MATH_PY = os.path.join(_HERE, "..", "drone_bombard", "math_utils.py")

_spec = importlib.util.spec_from_file_location("math_utils", _MATH_PY)
mu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mu)

BIG = 1000.0   # play.py's _SL_BIG: metres out, clamp never active


def _load_methods():
    src = open(_ENV_PY).read()
    wanted = {"_nominal_impact", "oracle_impact_residual"}
    out = []
    for node in ast.parse(src).body:
        if isinstance(node, ast.ClassDef) and node.name == "DroneBombardEnv":
            out = [ast.get_source_segment(src, n) for n in node.body
                   if isinstance(n, ast.FunctionDef) and n.name in wanted]
    assert len(out) == len(wanted)
    ns = {"torch": torch, "ballistic_impact": mu.ballistic_impact,
          "integrate_payload_impact": mu.integrate_payload_impact}
    body = "\n\n".join("    " + s for s in out)   # first line of each lost its indent
    exec("class Stub:\n" + body, ns)
    return ns["Stub"]


def _env(n, true_wind, delay=0.0813, bc_scale=1.0):
    """Stub with the shipped cfg numbers (drone_bombard_env.py defaults)."""
    cfg = types.SimpleNamespace(
        drop=types.SimpleNamespace(gravity=9.81, payload_drag_coef_nominal=0.07),
        model_err=types.SimpleNamespace(release_delay_mean=0.0813),
        sim=types.SimpleNamespace(dt=0.01),
        payload_physics_enabled=True,
        payload_mount_z=-0.14, payload_ground_z=0.0, payload_land_eps=0.10,
        payload_phys_drag_k=0.005, payload_phys_mass=0.1,
    )
    u = _load_methods()()
    u.cfg = cfg
    u._wind_xy = true_wind
    u._release_delay = torch.full((n,), delay)
    u.payload_bc_over_m = torch.full((n,), 0.05 * bc_scale)
    return u


def _state(n, seed=0):
    g = torch.Generator().manual_seed(seed)
    pos = torch.randn(n, 2, generator=g) * 5.0
    vel = torch.randn(n, 2, generator=g) * 2.0
    # L0 releases at 2-4 m/s horizontal (validation runs: median 2.2-2.7, max 4.2)
    vel = vel * torch.clamp(4.0 / vel.norm(dim=-1, keepdim=True), max=1.0)
    alt = 5.0 + 3.0 * torch.rand(n, generator=g)
    vz = -1.0 * torch.rand(n, generator=g)
    return pos, vel, alt, vz


def test_true_wind_reproduces_the_wind_only_oracle():
    n = 64
    w = torch.randn(n, 2, generator=torch.Generator().manual_seed(1)) * 3.0
    u = _env(n, w)
    s = _state(n)
    oracle = u.oracle_impact_residual(*s, BIG, wind_only=True)
    conv = u.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=w)
    assert torch.equal(oracle, conv)
    # and through the real action scale / clamp
    assert torch.equal(u.oracle_impact_residual(*s, 2.0, wind_only=True),
                       u.oracle_impact_residual(*s, 2.0, wind_only=True, wind_xy=w.clone()))


def test_estimate_path_reads_nothing_privileged():
    """Same estimate, different TRUE wind / latency / ballistic coefficient ->
    same correction."""
    n = 32
    s = _state(n, seed=2)
    w_hat = torch.randn(n, 2, generator=torch.Generator().manual_seed(3)) * 3.0
    a = _env(n, torch.zeros(n, 2))
    b = _env(n, torch.full((n, 2), 7.0), delay=0.2, bc_scale=1.6)
    da = a.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=w_hat) * BIG
    db = b.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=w_hat) * BIG
    assert torch.equal(da, db)
    # ... and it does respond to the estimate (metres)
    dc = a.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=-w_hat) * BIG
    far = w_hat.norm(dim=-1) > 1.0
    assert float((da - dc).norm(dim=-1)[far].min()) > 0.05


def test_zero_wind_gives_no_wind_correction():
    """With a zero estimate only the nominal closed form's approximation of the
    drag ODE is left (centimetres), and it is the oracle's calm-air value."""
    n = 256
    s = _state(n, seed=4)
    u = _env(n, torch.zeros(n, 2))
    d0 = u.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=torch.zeros(n, 2)) * BIG
    mag = d0.norm(dim=-1)
    print(f"zero-wind correction: median {float(mag.median()):.4f} m  max {float(mag.max()):.4f} m")
    assert float(mag.median()) < 0.03 and float(mag.max()) < 0.15
    assert torch.equal(d0, u.oracle_impact_residual(*s, BIG, wind_only=True) * BIG)


def test_correction_points_downwind_and_grows_with_the_wind():
    n = 128
    s = _state(n, seed=5)
    u = _env(n, torch.zeros(n, 2))
    zero = torch.zeros(n, 2)
    d0 = u.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=zero) * BIG
    prev = torch.zeros(n)
    for speed in (1.0, 3.0, 6.0):
        w = zero.clone()
        w[:, 0] = speed
        d = u.oracle_impact_residual(*s, BIG, wind_only=True, wind_xy=w) * BIG - d0
        assert bool((d[:, 0] > prev).all())          # further downwind, monotonically
        assert bool((d[:, 1].abs() < 0.25 * d[:, 0]).all())
        prev = d[:, 0]
    # partial entrainment: far below "wind speed x fall time" (~1.2 s)
    assert float(prev.max()) < 0.5 * 6.0 * 1.2
