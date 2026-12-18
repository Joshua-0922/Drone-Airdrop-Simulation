"""Unit tests for ``--scenario_sync`` (E5: paired scenarios across play.py and
baseline_drop.py) and the E11 signed landing-error fields.

Cause being fixed: play.py drives the env through ``RslRlVecEnvWrapper``, whose
constructor resets the env once (and the rsl_rl runner then computes one
observation) before the harness's own reset, so the scored scenarios of the
learned arms come from a later point of the RNG stream than the rule arms'
(baseline_drop.py drives the raw env and resets once). Same --seed, zero shared
scenarios.

The real env needs Isaac Sim, so the harness is exercised on a small fake env
that draws its scenarios and per-step noise from the global torch generator the
same way (fixed-size draws per step, variable-size draws at partial resets).

Run: pytest isaac_lab/tests/test_scenario_sync.py -v
"""

import ast
import math
import os
import sys
import types

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import eval_harness as H  # noqa: E402


# ----------------------------------------------------------------------------- fake env
class _Fake:
    """Raw-env stand-in: 5-tuple step, scenario drawn at reset, noise per step."""

    def __init__(self, n=16, seed=6000, sync_seed=None):
        torch.manual_seed(seed)                     # DirectRLEnv seeds at construction
        self.num_envs, self.unwrapped = n, self
        self.cfg = types.SimpleNamespace(task_reward=None, payload_physics_enabled=True,
                                         phase_cfg=types.SimpleNamespace(success_impact_radius=1.0),
                                         noise_sync_seed=sync_seed)
        self.scene = types.SimpleNamespace(env_origins=torch.zeros(n, 3))
        self._robot = types.SimpleNamespace(data=types.SimpleNamespace(
            root_pos_w=torch.zeros(n, 3), root_lin_vel_w=torch.zeros(n, 3)))
        z2 = lambda: torch.zeros(n, 2)  # noqa: E731
        self._target_xy, self._wind_mean, self._wind_xy, self._cruise_unit = z2(), z2(), z2(), z2()
        self._payload_bc_scale, self._release_delay = torch.zeros(n), torch.zeros(n)
        self._len, self._t = torch.zeros(n, dtype=torch.long), torch.zeros(n, dtype=torch.long)
        self.common_step_counter = 0
        self._last_final_snapshot = None

    @staticmethod
    def seed(s):
        torch.manual_seed(s)

    def _draw(self, ids):
        k = ids.numel()
        self._payload_bc_scale[ids] = 1.0 + 0.1 * torch.randn(k)
        self._release_delay[ids] = 0.05 + 0.01 * torch.rand(k)
        th = torch.rand(k) * 2 * math.pi
        self._cruise_unit[ids] = torch.stack([torch.cos(th), torch.sin(th)], -1)
        self._target_xy[ids] = self._cruise_unit[ids] * (18 + 4 * torch.rand(k)).unsqueeze(-1)
        self._wind_mean[ids] = torch.randn(k, 2)
        self._wind_xy[ids] = self._wind_mean[ids]
        self._robot.data.root_pos_w[ids] = torch.cat([torch.zeros(k, 2), torch.full((k, 1), 6.0)], -1)
        self._robot.data.root_lin_vel_w[ids] = torch.cat([self._cruise_unit[ids] * 4.0, torch.zeros(k, 1)], -1)
        self._len[ids] = 3 + (torch.rand(k) * 6).long()
        self._t[ids] = 0

    def _sync(self, phase):
        if self.cfg.noise_sync_seed is not None:
            torch.manual_seed(self.cfg.noise_sync_seed * 1_000_003 + 2 * self.common_step_counter + phase)

    def _obs(self):
        self._sync(1)
        return {"policy": torch.cat([self._target_xy, self._wind_xy], -1) + 0.01 * torch.randn(self.num_envs, 4)}

    def reset(self):
        self._draw(torch.arange(self.num_envs))
        return self._obs(), {}

    def step(self, action):
        self._sync(0)
        self._wind_xy = self._wind_mean + 0.3 * torch.randn(self.num_envs, 2)     # per-step gust
        self._t += 1
        self.common_step_counter += 1
        done = self._t >= self._len + action.long()                               # arm-dependent length
        ids = done.nonzero().squeeze(-1)
        if ids.numel():
            k = ids.numel()
            f = {c: torch.zeros(k, dtype=torch.bool) for c in H.CAUSES}
            f["success"] = torch.ones(k, dtype=torch.bool)
            cu = self._cruise_unit[ids]
            self._last_final_snapshot = {
                "env_ids": ids, "done_flags": f,
                "released": torch.ones(k, dtype=torch.bool), "landed": torch.ones(k, dtype=torch.bool),
                **{x: torch.rand(k) for x in ("d_xy_min", "aim_err_min", "release_impact_err",
                                              "deliver_time_s", "feasible_window_s",
                                              "release_speed_xy", "release_vz", "release_alt")},
                "final_vel_xy": torch.zeros(k, 2), "wind_xy": self._wind_xy[ids].clone(),
                "payload_bc_scale": self._payload_bc_scale[ids].clone(),
                "release_delay": self._release_delay[ids].clone(),
                "target_xy": self._target_xy[ids].clone(),
                "payload_impact_xy": self._target_xy[ids] + cu * 0.5,             # 0.5 m long
                "release_vel_xy": cu * 2.0, "release_nom_xy": self._target_xy[ids].clone(),
                "release_gate_xy": self._target_xy[ids].clone(),
            }
            self._draw(ids)                        # variable-size draw: shifts the stream
        return self._obs(), None, done, torch.zeros_like(done), {}


class _Wrapper:
    """RslRlVecEnvWrapper stand-in: resets in its constructor, 4-tuple step."""

    def __init__(self, env):
        self.env, self.unwrapped = env, env
        self.env.reset()
        self.env._obs()                            # rsl_rl runner: get_observations()

    def reset(self):
        return self.env.reset()

    def step(self, a):
        o, r, te, tr, i = self.env.step(a)
        return o, r, te | tr, i


def _scenarios(rec):
    return sorted(zip([round(float(x), 6) for x in rec["payload_bc_scale"]],
                      [round(float(x), 6) for x in rec["release_delay"]]))


def _zero(obs, u):
    return torch.zeros(u.num_envs)


def _one(obs, u):           # a different "arm": every episode one step longer
    return torch.ones(u.num_envs)


# ----------------------------------------------------------------------------- tests
def test_default_reproduces_the_bug_and_keeps_the_schema():
    raw = H.collect(_Fake(), _zero, 16, verbose=False)
    wrp = H.collect(_Wrapper(_Fake()), _zero, 16, verbose=False)
    assert not set(_scenarios(raw)) & set(_scenarios(wrp)), "fake env should show 0 shared scenarios"
    # default output: exactly the original columns, nothing added
    assert set(raw) == set(H._FIELDS + H._FLAGS + ("cause",))


def test_sync_pairs_scenarios_across_the_two_paths():
    raw = H.collect(_Fake(sync_seed=6000), _zero, 16, verbose=False, scenario_seed=6000)
    wrp = H.collect(_Wrapper(_Fake(sync_seed=6000)), _one, 16, verbose=False, scenario_seed=6000)
    assert _scenarios(raw) == _scenarios(wrp)
    o1, o2 = torch.argsort(raw["slot"]), torch.argsort(wrp["slot"])
    for k in ("scn_target_x", "scn_wind_x", "scn_bc", "scn_delay", "scn_obs0"):
        assert torch.equal(raw[k][o1], wrp[k][o2]), k
    # per-step noise in lock-step: the step-CHK wind of every slot still in its first episode
    # (here every episode is shorter than CHK_STEP, so the check is all-NaN -> skipped)
    assert raw["chk_wind_x"].shape == raw["slot"].shape


def test_per_step_noise_is_slot_locked_with_sync():
    """Two arms with different episode lengths: with the noise sync the gust of a slot at a
    given step is identical even after OTHER slots have reset (variable-size draws)."""
    a, b = _Fake(n=8, sync_seed=7), _Fake(n=8, sync_seed=7)
    for e in (a, b):
        e.seed(7)
        e.reset()
    a._len[:] = 100
    b._len[:] = 100
    b._len[0] = 1                       # slot 0 of arm b resets after step 1 -> extra draws
    for _ in range(3):
        a.step(torch.zeros(8))
        b.step(torch.zeros(8))
    assert torch.equal(a._wind_xy[1:], b._wind_xy[1:])
    a2, b2 = _Fake(n=8), _Fake(n=8)     # without the sync the same thing desynchronises
    for e in (a2, b2):
        e.reset()
    a2._len[:] = 100
    b2._len[:] = 100
    b2._len[0] = 1
    for _ in range(3):
        a2.step(torch.zeros(8))
        b2.step(torch.zeros(8))
    assert not torch.equal(a2._wind_xy[1:], b2._wind_xy[1:])


def test_log_xy_adds_columns_without_touching_the_run():
    """--log_xy (exp_091): the original columns are bit-identical to the run without the flag
    (no re-seed, no extra draw), the scenario + signed-error columns are added, and no
    --scenario_sync-only column (chk_wind_*) appears."""
    base = H.collect(_Wrapper(_Fake()), _one, 16, verbose=False)
    xy = H.collect(_Wrapper(_Fake()), _one, 16, verbose=False, log_xy=True)
    for k in base:
        assert torch.equal(base[k], xy[k]) or (torch.isnan(base[k]) == torch.isnan(xy[k])).all() and \
            torch.equal(torch.nan_to_num(base[k]), torch.nan_to_num(xy[k])), k
    assert list(xy)[:len(base)] == list(base)            # original columns first, same order
    for k in ("slot", "scn_wind_x", "scn_wind_y", "scn_cruise_yaw", "miss_x", "miss_y", "miss_along", "wind_along"):
        assert k in xy and xy[k].shape[0] == 16, k
    assert "chk_wind_x" not in xy and "chk_wind_y" not in xy
    assert sorted(xy["slot"].tolist()) == list(range(16))
    # the flag does not sync anything: a differently-seeded stream is still a different sample
    sync = H.collect(_Wrapper(_Fake(sync_seed=6000)), _one, 16, verbose=False, scenario_seed=6000)
    assert _scenarios(sync) != _scenarios(xy)


def test_log_xy_requires_paired():
    try:
        H.collect(_Fake(), _zero, 4, paired=False, verbose=False, log_xy=True)
    except ValueError:
        return
    raise AssertionError("unpaired + log_xy must raise")


def test_sync_requires_paired():
    try:
        H.collect(_Fake(), _zero, 4, paired=False, verbose=False, scenario_seed=1)
    except ValueError:
        return
    raise AssertionError("unpaired + scenario_seed must raise")


def test_signed_fields_frames():
    k = 3
    cu = torch.tensor([[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]])
    snap = {"target_xy": torch.zeros(k, 2),
            "payload_impact_xy": torch.tensor([[0.5, 0.2], [0.5, 0.2], [0.3, -0.4]]),
            "release_vel_xy": torch.tensor([[2.0, 0.0], [0.0, 2.0], [0.1, 0.0]]),   # slot 2 slow -> approach axis
            "release_nom_xy": torch.tensor([[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]]),
            "release_gate_xy": torch.zeros(k, 2),
            "landed": torch.tensor([True, True, False]), "released": torch.tensor([True, True, True]),
            "wind_mean_xy": torch.tensor([[0.0, 1.0], [0.0, 1.0], [1.0, 0.0]])}
    f = H.signed_fields(snap, cu)
    assert torch.allclose(f["miss_along"][:2], torch.tensor([0.5, 0.2]))
    assert torch.allclose(f["miss_left"][:2], torch.tensor([0.2, -0.5]))     # +y is left of +x travel
    assert math.isnan(float(f["miss_along"][2]))                              # not landed
    assert torch.allclose(f["wind_along"], torch.tensor([0.0, 1.0, 1.0]))
    assert torch.allclose(f["pred_nom_along"], torch.tensor([1.0, 1.0, 0.0]))
    # norm preserved by the rotation
    m = torch.stack([f["miss_along"][:2], f["miss_left"][:2]], -1)
    assert torch.allclose(torch.linalg.norm(m, dim=-1), torch.linalg.norm(snap["payload_impact_xy"][:2], dim=-1))


def _argparse_flag(path):
    src = open(os.path.join(HERE, "..", path)).read()
    for node in ast.walk(ast.parse(src)):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and getattr(node.args[0], "value", None) == "--scenario_sync"):
            return {kw.arg: getattr(kw.value, "value", None) for kw in node.keywords}
    raise AssertionError(f"--scenario_sync not found in {path}")


def test_flag_is_opt_in_in_both_scripts():
    for p in ("play.py", "baseline_drop.py"):
        assert _argparse_flag(p)["action"] == "store_true"


def test_env_noise_sync_is_a_noop_by_default():
    src = open(os.path.join(HERE, "..", "drone_airdrop", "task_env.py")).read()
    tree = ast.parse(src)
    fn = cfg_default = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_noise_sync":
            fn = node
        if (isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "noise_sync_seed"):
            cfg_default = node.value
    assert fn is not None and isinstance(cfg_default, ast.Constant) and cfg_default.value is None
    ns = {"torch": torch}
    exec(ast.get_source_segment(src, fn), ns)
    me = types.SimpleNamespace(cfg=types.SimpleNamespace(noise_sync_seed=None), common_step_counter=5)
    torch.manual_seed(123)
    st = torch.get_rng_state()
    ns["_noise_sync"](me, 0)
    assert torch.equal(st, torch.get_rng_state()), "default must not touch the RNG"
    me.cfg.noise_sync_seed = 6000
    ns["_noise_sync"](me, 1)
    x = torch.rand(3)
    ns["_noise_sync"](me, 1)
    assert torch.equal(x, torch.rand(3)), "same (seed, step, phase) -> same draws"


# ----------------------------------------------------------------------------- E6
def _bd_observed_state():
    src = open(os.path.join(HERE, "..", "baseline_drop.py")).read()
    ns = {"torch": torch}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "OBS_REL" for t in
                                                 getattr(node.targets[0], "elts", [])):
            exec(ast.get_source_segment(src, node), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "_observed_state":
            exec(ast.get_source_segment(src, node), ns)
    return ns["_observed_state"]


def test_state_source_default_is_true_state():
    src = open(os.path.join(HERE, "..", "baseline_drop.py")).read()
    for node in ast.walk(ast.parse(src)):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and getattr(node.args[0], "value", None) == "--state_source"):
            kw = {k.arg: getattr(k.value, "value", None) for k in node.keywords}
            assert kw["default"] == "true"
            return
    raise AssertionError("--state_source not found")


def test_observed_state_decodes_the_policy_channels():
    f = _bd_observed_state()
    o = torch.zeros(2, 26)
    o[:, 0:2] = torch.tensor([[0.1, -0.05], [0.3, 0.3]])     # offset / 20 m
    o[:, 6:9] = torch.tensor([[0.2, 0.0, -0.1], [0.1, 0.1, 0.0]])
    o[:, 18] = torch.tensor([0.3, 0.25])
    u = types.SimpleNamespace(_detected=torch.tensor([True, False]))
    aim = torch.tensor([[10.0, 0.0], [5.0, 5.0]])
    true_xy = torch.tensor([[7.9, 1.1], [1.0, 1.0]])
    pos, alt, vxy, vz = f({"policy": o}, u, aim, true_xy)
    assert torch.allclose(pos[0], torch.tensor([8.0, 1.0]))  # detected: aim - offset
    assert torch.equal(pos[1], true_xy[1])                   # not detected: true position
    assert torch.allclose(alt, torch.tensor([6.0, 5.0]))
    assert torch.allclose(vxy[0], torch.tensor([2.0, 0.0])) and abs(float(vz[0]) + 1.0) < 1e-6
