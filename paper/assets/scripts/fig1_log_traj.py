"""Run play.py unchanged and log drone/payload poses at every physics substep (100 Hz) for figure 1.
usage (cwd = tmp/rebuild): il.sh -p <this> OUT.npz play.py <play.py args>"""
import os, runpy, sys
sys.path.insert(0, os.getcwd())
out = sys.argv[1]; sys.argv = sys.argv[2:]
import gymnasium as gym, numpy as np
_make = gym.make; LOG = []
def make(*a, **k):
    env = _make(*a, **k); u = env.unwrapped; f = u._apply_action; st = u.step
    def apply():
        f()
        o = u.scene.env_origins
        LOG.append(np.concatenate([(u._robot.data.root_pos_w - o).cpu().numpy(), u._robot.data.root_quat_w.cpu().numpy(),
            (u._payload.data.root_pos_w - o).cpu().numpy(), u._payload_free.float().cpu().numpy()[:, None], u._payload_landed.float().cpu().numpy()[:, None],
            u._target_xy.cpu().numpy(), u._wind_xy.cpu().numpy(), u.episode_length_buf.float().cpu().numpy()[:, None]], 1).astype(np.float32))
    u._apply_action = apply
    return env
gym.make = make
import atexit
def save():
    if LOG: np.savez_compressed(out, log=np.stack(LOG)); print("[log] saved", len(LOG), flush=True)
import json; _dump = json.dump
def dump(*a, **k): save(); return _dump(*a, **k)
json.dump = dump
runpy.run_path(sys.argv[0], run_name="__main__")
