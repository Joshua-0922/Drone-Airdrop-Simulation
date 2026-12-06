"""Drone Airdrop Isaac Lab task registration."""

import gymnasium as gym

from . import agents
from .drone_airdrop_env import DroneAirdropEnv, DroneAirdropEnvCfg
<<<<<<< HEAD
from .v11_env import (
    DroneAirdropV11Env, DroneAirdropV11Cfg, DroneAirdropV12Cfg,
    DroneAirdropV13Env, DroneAirdropV13Cfg,
    DroneAirdropV14Env, DroneAirdropV14Cfg, DroneAirdropV15Cfg,
    DroneAirdropV16Env, DroneAirdropV16Cfg,
    DroneAirdropV17Env, DroneAirdropV17Cfg,
    DroneAirdropV18Env, DroneAirdropV18Cfg,
    DroneAirdropV19Env, DroneAirdropV19Cfg,
    DroneAirdropV20Env, DroneAirdropV20Cfg,
)
=======
from .task_env import DroneAirdropTaskEnv, DroneAirdropTaskCfg
>>>>>>> origin/main

gym.register(
    id="Isaac-DroneAirdrop-Direct-v0",
    # NOTE: matches how train.py/play.py/yolo_eval.py import this package
    # (`import drone_airdrop`, i.e. isaac_lab/ itself is on sys.path/cwd,
    # not the repo root) — using "isaac_lab.drone_airdrop..." here would
    # make gym.make() fail to resolve the entry point.
    entry_point="drone_airdrop.drone_airdrop_env:DroneAirdropEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # THE task. Cruise handoff -> acquire the marker -> aim with CCIP + learned
    # impact residual -> release inside the envelope -> scored on the payload's
    # REAL landing point. Replaces the retired Isaac-DroneAirdrop-V11..V20 chain
    # (see task_env.py's module docstring for why that chain was retired).
    #
    # Domain randomization is configured on the BASE cfg, in two groups that are
    # deliberately independent: `model_err` (A group -- wind, payload ballistic
    # coefficient, release latency; the ONLY group `model_err.scale` scales) and
    # `dyn_dr` (C group -- controller mass belief, gains, sensor/actuator noise;
    # held FIXED across the sweep). Scenario spread is `handoff` (B group).
    id="Isaac-DroneAirdrop-Task-v0",
    entry_point="drone_airdrop.task_env:DroneAirdropTaskEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropTaskCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

def register_retired_lineage() -> None:
    """Re-register the v11..v20 tasks, for REPRODUCING archived experiments only.

    `v11_env.py` was kept when its task registrations were removed on
    2026-08-27, because exp_022 and exp_024 are cited in the paper as negative
    results (fixed initial conditions teach a representation, not a skill) and
    the code behind a cited result has to remain runnable. Keeping the file
    without a way to instantiate it would have made that claim hollow.

    It is opt-in rather than automatic so that no new work can reach the old
    lineage by accident, and so importing this package does not pay for ten
    registrations nobody uses. Call it explicitly:

        import drone_airdrop
        drone_airdrop.register_retired_lineage()
        env = gym.make("Isaac-DroneAirdrop-V20-Direct-v0", ...)

    ⚠️ These environments predate the 2026-08-27 physics fixes (payload drag
    frame, CCIP self-velocity drag term, real release latency). Numbers produced
    now will NOT match the archived ones, and should not be compared against
    results from the current task.
    """
    from . import v11_env as _v

    lineage = [
        ("V11", _v.DroneAirdropV11Env, _v.DroneAirdropV11Cfg),
        ("V12", _v.DroneAirdropV11Env, _v.DroneAirdropV12Cfg),
        ("V13", _v.DroneAirdropV13Env, _v.DroneAirdropV13Cfg),
        ("V14", _v.DroneAirdropV14Env, _v.DroneAirdropV14Cfg),
        ("V15", _v.DroneAirdropV14Env, _v.DroneAirdropV15Cfg),
        ("V16", _v.DroneAirdropV16Env, _v.DroneAirdropV16Cfg),
        ("V17", _v.DroneAirdropV17Env, _v.DroneAirdropV17Cfg),
        ("V18", _v.DroneAirdropV18Env, _v.DroneAirdropV18Cfg),
        ("V19", _v.DroneAirdropV19Env, _v.DroneAirdropV19Cfg),
        ("V20", _v.DroneAirdropV19Env, _v.DroneAirdropV20Cfg),
    ]
    for tag, env_cls, cfg_cls in lineage:
        task_id = f"Isaac-DroneAirdrop-{tag}-Direct-v0"
        if task_id in gym.registry:
            continue
        gym.register(
            id=task_id,
            entry_point=f"drone_airdrop.v11_env:{env_cls.__name__}",
            disable_env_checker=True,
            kwargs={
                "env_cfg_entry_point": cfg_cls,
                "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
            },
        )

gym.register(
    # v20: pipeline re-establishment — BIT-IDENTICAL to v19 (v19_precise spec),
    # retrained from scratch in one monolithic run. Same env class behavior.
    id="Isaac-DroneAirdrop-V20-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV20Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV20Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

__all__ = [
    "DroneAirdropEnv", "DroneAirdropEnvCfg",
<<<<<<< HEAD
    "DroneAirdropV11Env", "DroneAirdropV11Cfg", "DroneAirdropV12Cfg",
    "DroneAirdropV13Env", "DroneAirdropV13Cfg",
    "DroneAirdropV14Env", "DroneAirdropV14Cfg", "DroneAirdropV15Cfg",
    "DroneAirdropV16Env", "DroneAirdropV16Cfg",
    "DroneAirdropV17Env", "DroneAirdropV17Cfg",
    "DroneAirdropV18Env", "DroneAirdropV18Cfg",
    "DroneAirdropV19Env", "DroneAirdropV19Cfg",
    "DroneAirdropV20Env", "DroneAirdropV20Cfg",
=======
    "DroneAirdropTaskEnv", "DroneAirdropTaskCfg",
    "register_retired_lineage",
>>>>>>> origin/main
]
