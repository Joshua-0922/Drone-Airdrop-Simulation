"""Drone Airdrop Isaac Lab task registration."""

import gymnasium as gym

from . import agents
from .drone_airdrop_env import DroneAirdropEnv, DroneAirdropEnvCfg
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
    # Isaac-v11 relaxed test: single integrated phase, fixed marker ahead in the
    # cruise direction, policy drop_signal + release envelope, nominal physics.
    # See drone_airdrop/v11_env.py and final_integrated_document_set/53.
    id="Isaac-DroneAirdrop-V11-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV11Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV11Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v12: v11 + random marker inside a 5 m disk around the 20 m point.
    # Same env class (DroneAirdropV11Env); only the cfg toggles marker_random.
    id="Isaac-DroneAirdrop-V12-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV11Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV12Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v13: v12 + partial observability. Blind +X cruise until within reveal_radius
    # (horizontal) of the random marker; marker obs masked + penalized until then.
    # Uses DroneAirdropV13Env (25-D obs, reward gated on detection).
    id="Isaac-DroneAirdrop-V13-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV13Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV13Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v14: v12 + domain randomization (wind/drag) + learned CCIP residual
    # (action[5:7]). obs 27-D (wind/drag observable — Stage A of the wind trap).
    id="Isaac-DroneAirdrop-V14-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV14Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV14Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v15: v14 + the wind physically pushes the drone (airframe drag from the
    # relative airflow), not just the payload's ballistic impact.
    id="Isaac-DroneAirdrop-V15-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV14Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV15Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v16: v12 + a real physics payload that is dropped and lands (land-terminal).
    id="Isaac-DroneAirdrop-V16-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV16Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV16Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v17: v13 + pixel-quantized vision (position snapped to a distance-scaled cell).
    id="Isaac-DroneAirdrop-V17-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV17Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV17Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v18: staged integration #1 — perception (v17) + physics (v14/v15).
    id="Isaac-DroneAirdrop-V18-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV18Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV18Cfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:DroneAirdropPPORunnerCfg",
    },
)

gym.register(
    # v19: staged integration #3 — v18 (perception+physics) + real physical drop (v16).
    id="Isaac-DroneAirdrop-V19-Direct-v0",
    entry_point="drone_airdrop.v11_env:DroneAirdropV19Env",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": DroneAirdropV19Cfg,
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
    "DroneAirdropV11Env", "DroneAirdropV11Cfg", "DroneAirdropV12Cfg",
    "DroneAirdropV13Env", "DroneAirdropV13Cfg",
    "DroneAirdropV14Env", "DroneAirdropV14Cfg", "DroneAirdropV15Cfg",
    "DroneAirdropV16Env", "DroneAirdropV16Cfg",
    "DroneAirdropV17Env", "DroneAirdropV17Cfg",
    "DroneAirdropV18Env", "DroneAirdropV18Cfg",
    "DroneAirdropV19Env", "DroneAirdropV19Cfg",
    "DroneAirdropV20Env", "DroneAirdropV20Cfg",
]
