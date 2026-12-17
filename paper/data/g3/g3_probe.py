"""exp_086 dry-run probe: run _var10_run.py unchanged and print what the simulator really holds.

Reads only (no random draws): PhysX masses of drone and payload, max thrust, k/m of the falling payload, predictor constants,
start-to-target distance, and the std of (perturbed - clean) observation over the run.
"""
import os
import runpy
import sys

import gymnasium as gym
import torch

sys.path.insert(0, os.getcwd())
_make = gym.make


def make(id, *a, **kw):
    env = _make(id, *a, **kw)
    u = env.unwrapped
    c = u.cfg
    print("[g3] physx drone_total_kg", round(float(u._robot.root_physx_view.get_masses()[0].sum()), 5),
          "payload_kg", round(float(u._payload.root_physx_view.get_masses()[0].sum()), 5),
          "max_thrust_N", round(u._max_thrust, 4), "T/W", round(u._max_thrust / (u._ctrl_mass_nominal * 9.81), 4), flush=True)
    print("[g3] predictor drag_nominal", c.drop.payload_drag_coef_nominal, "delay_mean", c.model_err.release_delay_mean,
          "| plant drag_k", c.payload_phys_drag_k, "marker_dist_range", c.handoff.marker_dist_range, flush=True)
    reset, pert, dev, first = u._reset_idx, u._perturb_obs, [], []

    def r(ids):
        reset(ids)
        if not first and len(ids) == u.num_envs:
            first.append(1)
            p = (u._robot.data.root_pos_w - u.scene.env_origins)[:, :2]
            d = torch.linalg.norm(u._target_xy - p, dim=-1)
            print("[g3] start-target distance", [round(float(x), 2) for x in (d.min(), d.mean(), d.max())],
                  "k/m mean", round(float(u.payload_bc_over_m.mean()), 5), flush=True)

    def q(obs):
        out = pert(obs)
        dev.append((out - obs).detach().cpu())
        return out

    def report():
        x = torch.stack(dev)  # (T, N, C)
        bias, white = x.mean(0), x.std(0)
        v = list(c.dyn_dr.vel_obs_channels)
        o = [i for i in range(x.shape[-1]) if i not in v]
        print("[g3] obs perturbation: white std other", round(float(white[:, o].mean()), 5), "vel m/s",
              round(float(white[:, v].mean()) * c.dyn_dr.vel_obs_norm, 5), "| episode-mean offset rms other",
              round(float(bias[:, o].pow(2).mean().sqrt()), 5), "vel m/s",
              round(float(bias[:, v].pow(2).mean().sqrt()) * c.dyn_dr.vel_obs_norm, 5), flush=True)

    u._reset_idx, u._perturb_obs = r, q
    close = env.close

    def cl():
        report()
        close()

    env.close = cl
    u._g3_report = report
    return env


gym.make = make
sys.argv = ["_var10_run.py"] + sys.argv[1:]
runpy.run_path("_var10_run.py", run_name="__main__")
