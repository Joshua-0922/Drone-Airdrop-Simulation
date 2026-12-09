"""Unit tests for the predictor-error label (exp_079, E-A).

Pieces under test, pulled out by source extraction (play.py launches Isaac Sim at
import time and _fit_sl_residual.py parses argv at import time):

* ``play._release_cols`` / ``play._sl_row`` / ``play._sl_save``: the dump gains
  pred_nom_rel (nominal predicted landing point at the release instant - TRUE target),
  resid_rel (gate prediction - nominal) and released, appended AFTER every older
  column, so every older key slices back to exactly the same values (regression).
* ``_fit_sl_residual.episode_labels``: on a landed episode,
  prederr + pred_nom_rel(last frame) == miss; the episode set equals the miss set;
  the miss / wind labels are unchanged against a verbatim copy of the pre-exp_079 loop.

Run: pytest isaac_lab/tests/test_prederr_label.py -v
"""

import ast
import os
import types

import numpy as np
import pytest
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
_PLAY_SRC = open(os.path.join(_HERE, "..", "play.py")).read()
_FIT_SRC = open(os.path.join(_HERE, "..", "_fit_sl_residual.py")).read()


def _extract(src, names, ns):
    for node in ast.parse(src).body:
        if isinstance(node, (ast.FunctionDef, ast.Assign)) and (
                getattr(node, "name", None) in names
                or any(getattr(t, "id", None) in names for t in getattr(node, "targets", []))):
            exec(ast.get_source_segment(src, node), ns)
    missing = [n for n in names if n not in ns]
    assert not missing, f"not found: {missing}"
    return ns


# ---------------------------------------------------------------- dump layout (play.py)

class _Cfg:
    class model_err:
        release_delay_mean, scale = 0.05, 1.0
    payload_mount_z, payload_ground_z, payload_land_eps = 0.1, 0.0, 0.01
    payload_phys_drag_k, payload_phys_mass = 0.002, 0.2

    class drop:
        gravity = 9.81

    class sim:
        dt = 0.01


def _fake_env(N=4, n_obs=26, seed=0):
    g = torch.Generator().manual_seed(seed)
    r = lambda *s: torch.randn(*s, generator=g)  # noqa: E731
    u = types.SimpleNamespace()
    u.cfg = _Cfg
    u.num_envs = N
    u.scene = types.SimpleNamespace(env_origins=r(N, 3))
    u._robot = types.SimpleNamespace(data=types.SimpleNamespace(root_pos_w=r(N, 3), root_lin_vel_w=r(N, 3)))
    u._drift = r(N, 2)
    u.oracle_impact_residual = lambda p, v, z, vz, big, wind_only=True: u._drift / big
    u._wind_xy = r(N, 2)
    u.episode_length_buf = torch.arange(N)
    u._payload_attached = torch.tensor([True, False, True, False])[:N]
    u._detected = torch.tensor([True, True, False, False])[:N]
    u._last_miss_xy = r(N, 2)
    u._miss_count = torch.arange(N).float()
    u._released = torch.tensor([False, True, False, True])[:N]
    u._release_nom_xy = r(N, 2)
    u._release_gate_xy = r(N, 2)
    u._target_xy = r(N, 2)
    obs = r(N, n_obs)
    return u, obs


def _play_ns():
    ns = {"torch": torch, "_SL_BIG": 1000.0, "args_cli": types.SimpleNamespace(seed=1234)}
    return _extract(_PLAY_SRC, ["_release_cols", "_sl_row", "_sl_save"], ns)


def test_release_cols_zero_before_release():
    ns = _play_ns()
    u, _ = _fake_env()
    pn, rr, rel = ns["_release_cols"](u)
    for k in (0, 2):  # not released
        assert torch.equal(pn[k], torch.zeros(2)) and torch.equal(rr[k], torch.zeros(2)) and rel[k, 0] == 0.0
    for k in (1, 3):  # released
        assert torch.equal(pn[k], u._release_nom_xy[k] - u._target_xy[k])
        assert torch.equal(rr[k], u._release_gate_xy[k] - u._release_nom_xy[k])
        assert rel[k, 0] == 1.0


def test_dump_layout_old_keys_unchanged_and_new_keys(tmp_path):
    ns = _play_ns()
    rows, envs = [], []
    for t in range(3):
        u, obs = _fake_env(seed=t)
        envs.append((u, obs))
        rows.append(ns["_sl_row"](obs, u))
    assert rows[0].shape == (4, 26 + 21)
    path = str(tmp_path / "d.npz")
    ns["_sl_save"](rows, path, envs[-1][0])
    d = np.load(path)
    for t, (u, obs) in enumerate(envs):
        pos = u._robot.data.root_pos_w - u.scene.env_origins
        vel = u._robot.data.root_lin_vel_w
        old = {  # the pre-exp_079 column order, key by key
            "obs": obs, "drift": u._drift, "wind": u._wind_xy, "ep_len": u.episode_length_buf.float(),
            "attached": u._payload_attached.float(), "detected": u._detected.float(),
            "state": torch.cat([pos[:, :2], vel[:, :2], pos[:, 2:3], vel[:, 2:3]], -1),
            "miss": u._last_miss_xy, "miss_n": u._miss_count}
        for k, v in old.items():
            np.testing.assert_allclose(d[k][t], v.float().numpy(), rtol=0, atol=1e-6, err_msg=k)
        rel = u._released.unsqueeze(-1)
        np.testing.assert_array_equal(d["pred_nom_rel"][t], torch.where(rel, u._release_nom_xy - u._target_xy, 0.0).numpy())
        np.testing.assert_array_equal(d["resid_rel"][t], torch.where(rel, u._release_gate_xy - u._release_nom_xy, 0.0).numpy())
        np.testing.assert_array_equal(d["released"][t], u._released.float().numpy())
    assert int(d["seed"]) == 1234 and d["consts"].shape == (6,)


# ---------------------------------------------------------------- labels (_fit_sl_residual.py)

def _fit_ns():
    return _extract(_FIT_SRC, ["episode_labels"], {"np": np})


def _old_loop(d, new, carried_, drift, wind, label):
    """Verbatim pre-exp_079 label loop of _fit_sl_residual.py (miss / wind)."""
    T, N = new.shape
    drift = np.zeros_like(drift); ok = np.zeros((T, N), bool)
    for n in range(N):
        starts = np.flatnonzero(new[:, n]).tolist() + [T]
        for s, e in zip(starts[:-1], starts[1:]):
            if e < T and d["miss_n"][e, n] > d["miss_n"][s, n]:
                drift[s:e, n] = d["miss"][e, n]; ok[s:e, n] = True
                if label == "wind":
                    r = np.flatnonzero(carried_[s:e, n])
                    drift[s:e, n] = wind[s + r[-1], n] if len(r) else np.nan
    ok &= np.isfinite(drift).all(-1)
    return drift, ok


def _synthetic(seed=0, T=60, N=5):
    """A dump-shaped dict that follows the env's rules: per slot, episodes of random
    length; inside an episode the payload is carried, then released (latched pred_nom_rel,
    released=1); a landed episode bumps miss_n and writes miss on the next episode's first
    frame; some episodes end without landing (crash/timeout); the last one is cut by T."""
    rng = np.random.default_rng(seed)
    ep_len = np.zeros((T, N), np.float32)
    att = np.zeros((T, N), np.float32)
    rel = np.zeros((T, N), np.float32)
    pnr = np.zeros((T, N, 2), np.float32)
    miss = np.zeros((T, N, 2), np.float32)
    miss_n = np.zeros((T, N), np.float32)
    wind = rng.normal(size=(T, N, 2)).astype(np.float32)
    truth = []  # (slot, s, e, miss, pred_nom_rel) for landed episodes
    for n in range(N):
        t, cnt, last_miss = 0, 0.0, np.zeros(2, np.float32)
        while t < T:
            L = int(rng.integers(6, 15))
            fire = int(rng.integers(2, L - 2))
            landed = rng.random() < 0.75
            a = rng.normal(size=2).astype(np.float32)
            m = rng.normal(size=2).astype(np.float32)
            e = min(t + L, T)
            for k in range(t, e):
                ep_len[k, n] = k - t
                att[k, n] = 1.0 if k - t <= fire else 0.0
                rel[k, n] = 1.0 if k - t > fire else 0.0
                pnr[k, n] = a if k - t > fire else 0.0
                miss[k, n] = last_miss
                miss_n[k, n] = cnt
            if landed:
                cnt += 1.0
                last_miss = (a + m).astype(np.float32)
                if t + L < T:
                    truth.append((n, t, t + L, last_miss.copy(), a.copy()))
            t += L
    d = dict(ep_len=ep_len, attached=att, released=rel, pred_nom_rel=pnr, miss=miss, miss_n=miss_n, wind=wind)
    new = np.ones((T, N), bool)
    new[1:] = ep_len[1:] <= ep_len[:-1]
    return d, new, att > 0.5, truth


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_prederr_plus_nominal_error_is_miss(seed):
    f = _fit_ns()["episode_labels"]
    d, new, carried, truth = _synthetic(seed)
    drift0 = np.zeros_like(d["miss"])
    lab, ok = f(d, new, carried, drift0, d["wind"], "prederr")
    lm, okm = f(d, new, carried, drift0, d["wind"], "miss")
    assert len(truth) > 5
    for n, s, e, miss, a in truth:
        assert ok[s:e, n].all()
        np.testing.assert_allclose(lab[s:e, n] + a, np.broadcast_to(miss, (e - s, 2)), rtol=0, atol=1e-6)  # prederr + a = miss
        np.testing.assert_allclose(lab[s:e, n] + d["pred_nom_rel"][e - 1, n], lm[s:e, n], rtol=0, atol=1e-6)
    np.testing.assert_array_equal(ok, okm)          # same episode set -> same split downstream
    assert ok.sum() == sum(e - s for _, s, e, _, _ in truth)


@pytest.mark.parametrize("label", ["miss", "wind"])
@pytest.mark.parametrize("seed", [0, 3])
def test_miss_and_wind_labels_bit_identical_to_pre_exp079(label, seed):
    f = _fit_ns()["episode_labels"]
    d, new, carried, _ = _synthetic(seed)
    old = {k: v for k, v in d.items() if k not in ("pred_nom_rel", "released")}   # an old-format dump
    drift0 = np.random.default_rng(seed).normal(size=d["miss"].shape).astype(np.float32)
    a, oa = f(old, new, carried, drift0, d["wind"], label)
    b, ob = _old_loop(old, new, carried, drift0, d["wind"], label)
    assert a.dtype == b.dtype and a.tobytes() == b.tobytes()
    np.testing.assert_array_equal(oa, ob)


def test_prederr_needs_new_dump_fields():
    f = _fit_ns()["episode_labels"]
    d, new, carried, _ = _synthetic(0)
    old = {k: v for k, v in d.items() if k not in ("pred_nom_rel", "released")}
    with pytest.raises(SystemExit):
        f(old, new, carried, np.zeros_like(d["miss"]), d["wind"], "prederr")


def test_prederr_refuses_landed_episode_without_release():
    f = _fit_ns()["episode_labels"]
    d, new, carried, truth = _synthetic(0)
    n, s, e, _, _ = truth[0]
    d["released"][e - 1, n] = 0.0
    with pytest.raises(SystemExit):
        f(d, new, carried, np.zeros_like(d["miss"]), d["wind"], "prederr")


def test_label_argument_default_unchanged():
    for node in ast.walk(ast.parse(_FIT_SRC)):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "add_argument"
                and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == "--label"):
            kw = {k.arg: ast.literal_eval(k.value) for k in node.keywords if k.arg in ("default", "choices")}
            assert kw["default"] == "drift"
            assert kw["choices"] == ["drift", "miss", "wind", "prederr"]
            return
    raise AssertionError("--label not found")
