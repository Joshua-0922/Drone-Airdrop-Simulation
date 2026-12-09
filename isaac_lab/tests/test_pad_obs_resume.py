"""exp_083 (E-C): residual_actor.pad_obs_columns -- a 26-obs actor-critic loaded into a 38-obs one acts and
values identically (bit for bit) right after the expansion; train.py wiring.
Run: pytest isaac_lab/tests/test_pad_obs_resume.py -v
"""
import importlib.util
import os
import re
import sys

import pytest
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
TRAIN = open(os.path.join(HERE, "..", "train.py")).read()


def _ra():
    spec = importlib.util.spec_from_file_location("residual_actor", os.path.join(HERE, "..", "drone_airdrop", "residual_actor.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _td(x):
    from tensordict import TensorDict
    return TensorDict({"policy": x}, batch_size=[x.shape[0]])


def _ac(n_obs):
    """Same construction as the runner: actor and critic both read the 'policy' group (no critic-only obs)."""
    from rsl_rl.modules import ActorCritic
    return ActorCritic(_td(torch.zeros(2, n_obs)), {"policy": ["policy"], "critic": ["policy"]}, 7,
                       actor_hidden_dims=[256, 256], critic_hidden_dims=[256, 256], activation="elu",
                       init_noise_std=0.8)


@pytest.mark.parametrize("dev", ["cpu"] + (["cuda"] if torch.cuda.is_available() else []))
def test_expanded_policy_bit_identical(dev):
    ra = _ra()
    torch.manual_seed(0)
    old, new = _ac(26).to(dev), _ac(38).to(dev)
    with torch.no_grad():
        for p in old.parameters():
            p.copy_(torch.randn_like(p) * 0.3)
        old.std.copy_(torch.rand_like(old.std) + 0.1)
    sd = ra.pad_obs_columns(old.state_dict(), new.state_dict())
    new.load_state_dict(sd)
    obs = torch.randn(4096, 38, device=dev) * 3
    with torch.no_grad():
        o_new, o_old = _td(obs), _td(obs[:, :26].contiguous())
        assert torch.equal(new.act_inference(o_new), old.act_inference(o_old))
        assert torch.equal(new.evaluate(o_new), old.evaluate(o_old))
        new.act(o_new)
        old.act(o_old)
        assert torch.equal(new.distribution.mean, old.distribution.mean)
        assert torch.equal(new.distribution.stddev, old.distribution.stddev)
    for k in ("actor.0.weight", "critic.0.weight"):
        assert torch.equal(sd[k][:, 26:], torch.zeros(256, 12, device=dev))
        assert torch.equal(sd[k][:, :26], old.state_dict()[k])


def test_pad_rejects_bad_shapes():
    ra = _ra()
    a, b = _ac(38).state_dict(), _ac(26).state_dict()
    with pytest.raises(ValueError):
        ra.pad_obs_columns(a, b)          # wider checkpoint into a narrower policy
    bad = dict(_ac(26).state_dict())
    bad["actor.2.weight"] = torch.zeros(3, 3)
    with pytest.raises(ValueError):
        ra.pad_obs_columns(bad, _ac(38).state_dict())
    missing = {k: v for k, v in _ac(26).state_dict().items() if k != "std"}
    with pytest.raises(KeyError):
        ra.pad_obs_columns(missing, _ac(38).state_dict())


def test_inputs_untouched():
    ra = _ra()
    old = _ac(26).state_dict()
    before = {k: v.clone() for k, v in old.items()}
    ra.pad_obs_columns(old, _ac(38).state_dict())
    assert all(torch.equal(before[k], old[k]) for k in old)


def test_train_wiring():
    assert '"--resume_pad_obs"' in TRAIN and '"--w_ccip"' in TRAIN
    i = TRAIN.index("elif args_cli.resume and args_cli.resume_pad_obs:")
    j = TRAIN.index("elif args_cli.resume:", i + 10)
    blk = TRAIN[i:j]
    assert "pad_obs_columns" in blk and "load_optimizer" not in blk and "optimizer" not in blk.replace("optimizer fresh", "")
    assert "// 1000 * 1000 + 1" in blk
    # counter: s1/s2 ckpt iter 1000 and s4 ckpt iter 999 both -> 1001 (model_{1000+k} = k updates)
    f = lambda it: (it + 1) // 1000 * 1000 + 1  # noqa: E731
    assert f(1000) == 1001 and f(999) == 1001
    assert re.search(r"env_cfg\.task_reward\.w_ccip = args_cli\.w_ccip", TRAIN)
    # l0_std_fix must still run after the padded load (it reads the loaded std)
    assert TRAIN.index("pin_l0_noise(runner.alg.policy") > i


def test_fit_obs_cols_flag():
    src = open(os.path.join(HERE, "..", "_fit_sl_residual.py")).read()
    assert '"--obs_cols", type=int, default=None' in src
    i = src.index('obs, drift, wind = d["obs"], d["drift"], d["wind"]')
    assert "if a.obs_cols is not None:\n        obs = obs[..., :a.obs_cols]" in src[i:i + 200]
