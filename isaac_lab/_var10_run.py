"""exp_060: run train.py / play.py with env-cfg overrides, without editing either script.

  isaaclab.sh -p _var10_run.py train.py controller.motor_model=False dyn_dr.cmd_delay_max_s=0.0 -- <train.py args>

Every KEY=VAL before "--" is a dotted path into the env cfg handed to gym.make (the scripts have
already called cfg.__post_init__ by then, so nothing re-derives over it). VAL is a Python literal
and must have the type of the value it replaces. After the first full reset one "[var10] probe"
line prints the cfg values and the per-env plant buffers actually sampled -- the proof that an
override took effect (with no overrides it prints the full-model reference).
"""
import ast
import runpy
import sys

import gymnasium as gym

script, rest = sys.argv[1], sys.argv[2:]
cut = rest.index("--")
sets, sys.argv = rest[:cut], [script] + rest[cut + 1:]
_make = gym.make


def _apply(cfg):
    for kv in sets:
        key, val = kv.split("=", 1)
        *path, leaf = key.split(".")
        obj = cfg
        for p in path:
            obj = getattr(obj, p)
        old = getattr(obj, leaf)  # AttributeError on a typo
        new = val if isinstance(old, str) else ast.literal_eval(val)
        if isinstance(old, float) and type(new) is int:
            new = float(new)
        if type(new) is not type(old):
            raise TypeError(f"{key}: {val!r} is {type(new).__name__}, cfg holds {type(old).__name__}")
        setattr(obj, leaf, new)
        print(f"[var10] cfg.{key}: {old!r} -> {getattr(obj, leaf)!r}", flush=True)


def make(id, *a, cfg=None, **kw):
    _apply(cfg)
    env = _make(id, *a, cfg=cfg, **kw)
    u = env.unwrapped
    reset = u._reset_idx

    def probe(env_ids):
        reset(env_ids)
        if len(env_ids) != u.num_envs:
            return
        del u._reset_idx  # one shot: back to the class method
        c, me, dd = u.cfg.controller, u.cfg.model_err, u.cfg.dyn_dr
        f = lambda t: round(float(t), 4)  # noqa: E731
        print("[var10] probe", dict(
            mode=c.mode, motor_model=c.motor_model, dr_scale=me.scale, gust_model=me.wind_gust_model,
            wind_speed_max_cfg=me.wind_speed_max, release_model=me.release_delay_model,
            release_mean_cfg=me.release_delay_mean, dyn_dr=dd.enabled,
            cmd_delay_steps_max=int(u._cmd_delay_steps.max()), obs_delay_p_max=f(u._obs_delay_p.max()),
            detect_delay_max=f(u._detect_delay.max()),
            release_delay_min_mean_max=(f(u._release_delay.min()), f(u._release_delay.mean()), f(u._release_delay.max())),
            motor_a_up_min_max=(f(u._motor_a_up.min()), f(u._motor_a_up.max())),
            wind_speed_sampled_max=f(u._wind_xy.norm(dim=-1).max()), gust_sigma_max=f(u._gust_sigma.max()),
            payload_bc_min_max=(f(u._payload_bc_scale.min()), f(u._payload_bc_scale.max())),
            num_envs=u.num_envs), flush=True)

    u._reset_idx = probe
    return env


gym.make = make
runpy.run_path(script, run_name="__main__")
