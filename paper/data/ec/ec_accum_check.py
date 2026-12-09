"""exp_083 0.8 (1): do the env's appended observation columns 26:38 (--accum_obs) equal the offline accumulator
features _fit_sl_residual.tilt_features(obs[..., :26], new, want_gi=True) that the proposed residual is fitted on?
  ~/yoonho_ws/env_isaaclab/bin/python ec_accum_check.py DUMP.npz [...]"""
import os
import re
import sys

import numpy as np

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../isaac_lab/_fit_sl_residual.py")).read()
ns = {"np": np}
exec(re.search(r"^I_VX.*$", SRC, re.M).group(0), ns)
exec(re.search(r"^I_PA0.*$", SRC, re.M).group(0), ns)
m = re.search(r"^def tilt_features\(.*?(?=^\S)", SRC, re.M | re.S)
exec(m.group(0), ns)
for f in sys.argv[1:]:
    d = np.load(f)
    obs, el = d["obs"], d["ep_len"]
    new = np.ones(el.shape, bool)
    new[1:] = el[1:] <= el[:-1]
    off = ns["tilt_features"](obs[..., :26], new, True)
    env = obs[..., 26:38]
    diff = np.abs(off - env)
    ratio = np.median(np.abs(env) / np.maximum(np.abs(off), 1e-6), axis=(0, 1))
    print(os.path.basename(f), "obs width", obs.shape[-1], "max|diff|", float(diff.max()), "per-col max", np.round(diff.max((0, 1)), 6),
          "median |env|/|off| per col", np.round(ratio, 3))
