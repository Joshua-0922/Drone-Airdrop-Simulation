"""exp_084 (E-D1): the landing-error-only reward and the --fresh_critic attach of the RL landing-point residual.

  * math_utils.landing_only_reward: -min(err, cap) on landing, -cap for an undelivered ending, 0 otherwise
  * task_env wiring: mode "landing" dispatches to its own method, which reads no shaping term; "l0" stays default
  * attach_frozen_nominal(fresh_critic=True): critic NOT loaded, nominal rows = the checkpoint's actor bit for bit,
    residual rows exactly 0 at iteration 0 (deterministic action = base policy)
  * train.py wiring

Run: pytest isaac_lab/tests/test_landing_reward.py -v
"""
import importlib.util
import os
import re
import sys
from types import SimpleNamespace

import pytest
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
TRAIN = open(os.path.join(ROOT, "train.py")).read()
ENV = open(os.path.join(ROOT, "drone_airdrop", "task_env.py")).read()


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


mu = _load("math_utils_ed1", ("drone_airdrop", "math_utils.py"))
ra = _load("residual_actor_ed1", ("drone_airdrop", "residual_actor.py"))


def test_landing_only_reward_values():
    landed = torch.tensor([1.0, 1.0, 1.0, 0.0, 0.0, 0.0])
    err = torch.tensor([0.25, 2.9, 7.0, float("nan"), float("nan"), 0.4])
    undeliv = torch.tensor([0.0, 0.0, 0.0, 1.0, 0.0, 0.0])
    r = mu.landing_only_reward(landed, err, undeliv, cap=3.0)
    assert torch.allclose(r, torch.tensor([-0.25, -2.9, -3.0, -3.0, 0.0, 0.0]))
    assert torch.isfinite(r).all()
    # an undelivered ending is never better than any landing
    assert r[3] <= r[:3].min()


def test_env_landing_mode_wiring():
    assert re.search(r'mode: str = "l0"', ENV), "default reward mode must stay l0"
    assert 'if cfg.task_reward.mode not in ("l0", "zhai", "landing")' in ENV
    assert re.search(r'if rw\.mode == "landing":\s*\n\s*return self\._get_rewards_landing\(\)', ENV)
    body = ENV.split("def _get_rewards_landing(self)")[1].split("\n    def ")[0].split('"""')[2]  # code, no docstring
    assert "landing_only_reward(" in body
    for shaping in ("w_progress", "w_ccip", "w_time", "gate_reward", "drop_signal_reward", "w_loiter",
                    "reward_success", "failure_penalty", "reward_scale", "w_residual"):
        assert shaping not in body, f"landing reward must not read {shaping}"
    assert 'f["timeout"]' in body and "~f[\"landed\"]" in body
    assert "landing_cap: float = 3.0" in ENV


def _td(x):
    from tensordict import TensorDict
    return TensorDict({"policy": x}, batch_size=[x.shape[0]])


def _ac(n_obs):
    from rsl_rl.modules import ActorCritic
    return ActorCritic(_td(torch.zeros(2, n_obs)), {"policy": ["policy"], "critic": ["policy"]}, 7,
                       actor_hidden_dims=[256, 256], critic_hidden_dims=[256, 256], activation="elu",
                       init_noise_std=0.8)


@pytest.mark.parametrize("fresh", [True, False])
def test_attach_fresh_critic_and_zero_start(tmp_path, fresh):
    pytest.importorskip("rsl_rl")
    torch.manual_seed(0)
    l0 = _ac(26)
    with torch.no_grad():
        for p in l0.parameters():
            p.copy_(torch.randn_like(p) * 0.3)
        l0.std.copy_(torch.rand_like(l0.std) + 0.1)
    ck = tmp_path / "l0.pt"
    torch.save({"model_state_dict": l0.state_dict(), "iter": 999}, ck)
    pol = _ac(38)
    critic_before = {k: v.clone() for k, v in pol.critic.state_dict().items()}
    runner = SimpleNamespace(device="cpu", alg=SimpleNamespace(policy=pol, learning_rate=3e-4, optimizer=None))
    ra.attach_frozen_nominal(runner, str(ck), init_std=0.05, init_from=None, scale=2.0, nominal_std=0.01,
                             fixed_std=True, fresh_critic=fresh)
    crit = pol.critic.state_dict()
    if fresh:
        assert all(torch.equal(crit[k], critic_before[k]) for k in crit)
    else:
        assert torch.equal(crit["0.weight"][:, :26], l0.critic.state_dict()["0.weight"])
    obs = torch.randn(512, 38) * 3
    with torch.no_grad():
        a = pol.act_inference(_td(obs))
        a0 = l0.act_inference(_td(obs[:, :26].contiguous()))
    assert torch.equal(a[:, :5], a0[:, :5])
    assert torch.all(a[:, 5:7] == 0.0)
    assert torch.allclose(pol.std[:5], torch.full((5,), 0.01)) and torch.allclose(pol.std[5:7], torch.full((2,), 0.05))
    assert not pol.std.requires_grad
    trainable = {id(p) for g in runner.alg.optimizer.param_groups for p in g["params"]}
    assert all(id(p) not in trainable for p in pol.actor.nominal.parameters())
    assert all(id(p) in trainable for p in pol.critic.parameters())


def test_train_wiring():
    assert '"landing"]' in TRAIN.split('"--reward_mode"')[1].split("\n")[0]
    assert "fresh_critic=args_cli.fresh_critic" in TRAIN
    assert re.search(r'parser\.add_argument\("--fresh_critic", action="store_true"', TRAIN)
    assert "env_cfg.task_reward.landing_cap = args_cli.landing_cap" in TRAIN
    # --start_iter: set after every warm-start branch, before learn()
    i_set = TRAIN.index("runner.current_learning_iteration = int(args_cli.start_iter)")
    assert TRAIN.index("attach_frozen_nominal(runner") < i_set < TRAIN.index("runner.learn(")


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
