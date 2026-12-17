"""Run play.py unchanged and log the landing vector of every landing; after the run each counted episode of the JSON is matched to
its landing by the stored landing error. Adds episodes.miss_x / miss_y to the JSON. usage (cwd = tmp/rebuild): il.sh -p <this> play.py <args>"""
import json, os, runpy, sys
sys.path.insert(0, os.getcwd()); sys.argv = sys.argv[1:]
import gymnasium as gym, numpy as np
_make, _dump, LOG, ST = gym.make, json.dump, [], {}
def make(*a, **k):
    env = _make(*a, **k); u = env.unwrapped; f = u._apply_action; ST["u"] = u; ST["c"] = u._miss_count.clone()
    def poll():
        new = u._miss_count != ST["c"]
        if bool(new.any()): LOG.append(u._last_miss_xy[new].cpu().numpy().copy()); ST["c"] = u._miss_count.clone()
    def apply(): poll(); f()
    u._apply_action = apply; ST["poll"] = poll
    return env
gym.make = make
def dump(obj, *a, **k):
    if isinstance(obj, dict) and "episodes" in obj and "miss_x" not in obj["episodes"]:
        ST["poll"](); e = obj["episodes"]; P = np.concatenate(LOG); r = np.hypot(*P.T); X, Y = [], []; used = set()
        for l, v in zip(e["landed"], e["release_impact_err"]):
            if not l: X.append(None); Y.append(None); continue
            j = int(np.abs(r - v).argmin()); assert abs(r[j] - v) < 1e-5 and j not in used, (v, r[j]); used.add(j); X.append(float(P[j, 0])); Y.append(float(P[j, 1]))
        e["miss_x"], e["miss_y"] = X, Y; print("[miss] matched", len(used), "of", len(P), flush=True)
    return _dump(obj, *a, **k)
json.dump = dump
runpy.run_path(sys.argv[0], run_name="__main__")
