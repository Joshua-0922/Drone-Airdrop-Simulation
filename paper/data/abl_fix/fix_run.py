"""exp_089: run play.py with a FIXED mean wind vector (and cfg overrides) without editing the repository.
usage (cwd = tmp/rebuild): il.sh -p <this> play.py [wind=WX,WY] KEY=VAL ... -- <play.py args>
The mean-wind sampler still draws its random numbers, then its result is replaced by (WX, WY), so every other draw of
the reset (gust intensity, delay, noise) is the one the same seed gives without the override."""
import ast, os, runpy, sys
sys.path.insert(0, os.getcwd())
import gymnasium as gym
script, rest = sys.argv[1], sys.argv[2:]; cut = rest.index("--")
sets, sys.argv = rest[:cut], [script] + rest[cut + 1:]
wind = [tuple(map(float, s[5:].split(","))) for s in sets if s.startswith("wind=")]
sets = [s for s in sets if not s.startswith("wind=")]
_make = gym.make
def make(id, *a, cfg=None, **kw):
    for kv in sets:
        key, val = kv.split("=", 1); *path, leaf = key.split("."); obj = cfg
        for p in path: obj = getattr(obj, p)
        old = getattr(obj, leaf); new = ast.literal_eval(val)
        if isinstance(old, float): new = float(new)
        assert type(new) is type(old), (key, type(old), type(new))
        setattr(obj, leaf, new); print(f"[fix] cfg.{key}: {old!r} -> {new!r}", flush=True)
    if wind:
        import drone_airdrop.drone_airdrop_env as m
        f = m.sample_wind_uniform
        def fixed(*a, **k):
            w = f(*a, **k); w[:, 0], w[:, 1] = wind[0]; return w
        m.sample_wind_uniform = fixed; print("[fix] mean wind ->", wind[0], flush=True)
    return _make(id, *a, cfg=cfg, **kw)
gym.make = make
runpy.run_path(script, run_name="__main__")
