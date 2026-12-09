"""Unit tests for the release-instant correction record (exp_080, E-0).

* ``math_utils.release_correction``: the correction the residual adds to the nominal
  prediction, bit-identical to (gate prediction - nominal) of a both-path arm; zero when
  the residual is disabled.
* ``task_env._resolve_release`` (source extraction, fake env): ``_release_resid_xy`` is
  latched on the firing sub-step only, from the residual action, whatever the path -- in an
  obs-only arm the gate prediction stays nominal but the correction is still recorded.
* ``eval_harness.signed_fields``: ``resid_rel_*`` / ``pred_nom_x/y``; in a both-path arm
  resid_rel_along/left == pred_gate_* - pred_nom_*; obs-only: pred_gate == pred_nom while
  resid_rel != 0; NaN when not released; without the new snapshot key the output keys and
  values are exactly the pre-exp_080 ones (regression).

Run: pytest isaac_lab/tests/test_release_resid.py -v
"""

import ast
import importlib.util
import math
import os
import sys
import textwrap
import types

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import eval_harness as H  # noqa: E402

_spec = importlib.util.spec_from_file_location("math_utils", os.path.join(HERE, "..", "drone_airdrop", "math_utils.py"))
mu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mu)
_TASK_SRC = open(os.path.join(HERE, "..", "drone_airdrop", "task_env.py")).read()

OLD_SIGNED_KEYS = {"miss_x", "miss_y", "release_vx", "release_vy", "miss_along", "miss_left", "miss_along_app",
                   "miss_left_app", "wind_along", "wind_left", "pred_nom_along", "pred_nom_left",
                   "pred_gate_along", "pred_gate_left"}


def test_release_correction_matches_gate_minus_nominal_bitwise():
    g = torch.Generator().manual_seed(0)
    nom = torch.randn(64, 2, generator=g) * 20
    r = torch.rand(64, 2, generator=g) * 2 - 1
    corr = mu.release_correction(nom, r, 2.0, True)
    gate = mu.apply_ccip_residual(nom, r, 2.0)
    assert torch.equal(corr, gate - nom)
    assert torch.equal(mu.release_correction(nom, r, 2.0, False), torch.zeros_like(nom))


def _resolve_release_fn():
    for node in ast.walk(ast.parse(_TASK_SRC)):
        if isinstance(node, ast.FunctionDef) and node.name == "_resolve_release":
            src = textwrap.dedent(" " * node.col_offset + ast.get_source_segment(_TASK_SRC, node))
            ns = {"torch": torch, "release_correction": mu.release_correction,
                  "release_gate": lambda *a, **k: torch.ones(a[0].shape[0], dtype=torch.bool)}
            exec(src, ns)
            return ns["_resolve_release"]
    raise AssertionError("_resolve_release not found")


def _fake_env(path, enabled=True, N=4):
    g = torch.Generator().manual_seed(1)
    nom = torch.randn(N, 2, generator=g) * 10
    r = torch.rand(N, 2, generator=g) * 2 - 1
    scale = 2.0
    gate_pred = mu.apply_ccip_residual(nom, r, scale) if (enabled and path in ("both", "gate")) else nom
    e = types.SimpleNamespace()
    e.cfg = types.SimpleNamespace(
        release=types.SimpleNamespace(radius=1, alt_min=0, alt_max=99, max_speed=9, max_vz=9, max_tilt=9, max_ang_vel=9),
        residual=types.SimpleNamespace(enabled=enabled, mode="aim", scale=scale, path=path))
    z = torch.zeros(N)
    e._kinematics = lambda: (torch.zeros(N, 3), torch.zeros(N, 3), torch.zeros(N, 3), z, z, z)

    def _ccip(pos, vel):
        e._ccip_last = (nom, gate_pred)
        return None, torch.zeros(N), None
    e._ccip = _ccip
    e._payload_attached = torch.ones(N, dtype=torch.bool)
    e._wants_drop = torch.tensor([True, True, False, True])[:N]
    e._released = torch.tensor([False, False, False, True])[:N]       # slot 3 already released
    e._d_impact_sub_prev = torch.full((N,), -1.0)                      # crossed = True everywhere
    e._release_nom_xy = torch.zeros(N, 2)
    e._release_gate_xy = torch.zeros(N, 2)
    prev = torch.full((N, 2), 7.0)
    e._release_resid_xy = prev.clone()
    e._residual_action = r
    e._fired_in_window = torch.zeros(N, dtype=torch.bool)
    e.request_release = lambda fire: None
    return e, nom, r, scale, prev


def _run(path, enabled=True):
    fn = _resolve_release_fn()
    e, nom, r, scale, prev = _fake_env(path, enabled)
    fn(e)
    return e, nom, r, scale, prev


def test_latch_both_path_equals_gate_minus_nominal():
    e, nom, r, scale, prev = _run("both")
    fired = torch.tensor([True, True, False, False])
    assert torch.equal(e._release_resid_xy[fired], (e._release_gate_xy - e._release_nom_xy)[fired])
    assert torch.equal(e._release_resid_xy[~fired], prev[~fired])          # no fire -> untouched latch


def test_latch_obs_path_records_correction_although_gate_is_nominal():
    e, nom, r, scale, prev = _run("obs")
    fired = torch.tensor([True, True, False, False])
    assert torch.equal(e._release_gate_xy[fired], e._release_nom_xy[fired])
    assert torch.equal(e._release_resid_xy[fired], mu.apply_ccip_residual(nom, r, scale)[fired] - nom[fired])
    assert (e._release_resid_xy[fired].abs() > 0).all()


def test_latch_disabled_residual_is_zero():
    e, *_ = _run("both", enabled=False)
    assert torch.equal(e._release_resid_xy[:2], torch.zeros(2, 2))


def _snap(path, with_resid=True):
    k = 3
    nom = torch.tensor([[1.0, 0.5], [0.2, 1.0], [0.3, -0.2]])
    r = torch.tensor([[0.3, -0.2], [-0.5, 0.1], [0.2, 0.2]])
    corr = mu.release_correction(nom, r, 2.0, True)
    gate = nom + corr if path == "both" else nom.clone()
    s = {"target_xy": torch.tensor([[0.1, 0.0], [0.0, 0.0], [0.0, 0.0]]),
         "payload_impact_xy": torch.tensor([[0.5, 0.2], [0.5, 0.2], [0.3, -0.4]]),
         "release_vel_xy": torch.tensor([[2.0, 0.0], [0.0, 2.0], [0.1, 0.0]]),
         "release_nom_xy": nom, "release_gate_xy": gate,
         "landed": torch.tensor([True, True, False]), "released": torch.tensor([True, True, False]),
         "wind_mean_xy": torch.tensor([[0.0, 1.0], [0.0, 1.0], [1.0, 0.0]])}
    if with_resid:
        s["release_resid_xy"] = corr
    return s, corr, k


CU = torch.tensor([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])


def test_signed_fields_both_path_identity():
    s, corr, _ = _snap("both")
    f = H.signed_fields(s, CU)
    for c in ("along", "left"):
        d = f[f"pred_gate_{c}"][:2] - f[f"pred_nom_{c}"][:2]
        assert torch.allclose(f[f"resid_rel_{c}"][:2], d, atol=1e-6)
    assert torch.equal(f["resid_rel_x"][:2], corr[:2, 0]) and torch.equal(f["resid_rel_y"][:2], corr[:2, 1])
    assert torch.allclose(f["pred_nom_x"][:2], (s["release_nom_xy"] - s["target_xy"])[:2, 0])
    for k in ("resid_rel_along", "resid_rel_left", "resid_rel_x", "resid_rel_y", "pred_nom_x", "pred_nom_y"):
        assert math.isnan(float(f[k][2]))                                   # not released


def test_signed_fields_obs_path_gate_nominal_but_resid_recorded():
    s, corr, _ = _snap("obs")
    f = H.signed_fields(s, CU)
    for c in ("along", "left"):
        assert torch.equal(f[f"pred_gate_{c}"][:2], f[f"pred_nom_{c}"][:2])
    assert (torch.stack([f["resid_rel_along"][:2], f["resid_rel_left"][:2]]).abs() > 0).all()
    # norm preserved by the rotation
    n = torch.linalg.norm(torch.stack([f["resid_rel_along"][:2], f["resid_rel_left"][:2]], -1), dim=-1)
    assert torch.allclose(n, torch.linalg.norm(corr[:2], dim=-1), atol=1e-6)


def test_signed_fields_without_new_key_is_unchanged():
    s_old, _, _ = _snap("both", with_resid=False)
    s_new, _, _ = _snap("both", with_resid=True)
    fo, fn = H.signed_fields(s_old, CU), H.signed_fields(s_new, CU)
    assert set(fo) == OLD_SIGNED_KEYS
    for k in OLD_SIGNED_KEYS:
        assert torch.equal(torch.nan_to_num(fo[k], nan=-999.0), torch.nan_to_num(fn[k], nan=-999.0)), k
