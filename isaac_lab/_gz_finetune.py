"""exp_063: fine-tune the Isaac-fitted RMR on a few L0 flights flown in Gazebo + PX4 SITL.

Input = result JSONs of run_gazebo_eval.py --random N --arms L0 (trace of the 26 observations at
10 Hz, impact_w, target_w). Features are rebuilt exactly as play.py / the ROS node do (running means
via math_utils.tilt_channels), label = impact - target (world xy, constant per episode), frames =
payload still attached. Same preset as exp_059 (_gru10_calib.py): Adam 1e-4, 100 full-batch steps.

  isaaclab.sh -p _gz_finetune.py DATA_DIR SRC_RMR.pt OUT_PREFIX N [N ...] [--check RMR_ARM.json]
writes OUT_PREFIX_ft{N}.pt (first N landed flights in file-name order).
"""
import sys, json, glob, importlib.util, os
import numpy as np, torch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("mu", os.path.join(HERE, "drone_bombard", "math_utils.py"))
mu = importlib.util.module_from_spec(spec); spec.loader.exec_module(mu)


def features(r):
    """-> (X (T, 38), attached mask (T,)) for one episode trace."""
    o = torch.tensor([x["obs"] for x in r["trace"]], dtype=torch.float32)
    acc = torch.cumsum(mu.tilt_channels(o), 0); cnt = torch.arange(1, len(o) + 1).float()[:, None]
    return torch.cat([o, acc / cnt, (o[:, 6:8] - o[0, 6:8]) / cnt], -1), o[:, 19] > 0.5


args = sys.argv[1:]
check = None
if "--check" in args:
    i = args.index("--check"); check = args[i + 1]; del args[i:i + 2]
data, src, out = args[0], args[1], args[2]
m0 = torch.jit.load(src).eval()
if check:   # the rebuilt features must reproduce the residual the ROS node logged on an RMR-arm flight
    r = json.load(open(check)); X, att = features(r)
    with torch.no_grad():
        d = (m0(X) - torch.tensor([x["residual"] for x in r["trace"]])).abs()[att].max()
    print(f"check: max |rebuilt - logged residual| over attached frames = {float(d):.4f} m")
    assert d < 0.03, d

eps = []
for f in sorted(glob.glob(f"{data}/R*_L0_r0.json")):
    r = json.load(open(f))
    if r.get("impact_w") is None:
        continue
    X, att = features(r)
    y = torch.tensor([r["impact_w"][0] - r["target_w"][0], r["impact_w"][1] - r["target_w"][1]])
    eps.append((X[att], y))
print("landed flights:", len(eps))
with torch.no_grad():
    p = torch.stack([m0(x[-1:])[0] for x, _ in eps]); y = torch.stack([y for _, y in eps])
r2 = lambda p, y: float(1 - ((p - y) ** 2).sum() / ((y - y.mean(0)) ** 2).sum())  # noqa: E731
print(f"L0 miss in Gazebo: mean {y.mean(0).numpy().round(3)} m, rms {float((y ** 2).sum(1).mean().sqrt()):.3f} m; "
      f"Isaac RMR at release: R2 {r2(p, y):.3f}, residual rms after correction {float(((y - p) ** 2).sum(1).mean().sqrt()):.3f} m")
for N in map(int, args[3:]):
    fx = torch.cat([x for x, _ in eps[:N]]); fy = torch.cat([y.expand(len(x), 2) for x, y in eps[:N]])
    mf = torch.jit.load(src); opt = torch.optim.Adam(mf.parameters(), lr=1e-4)
    for _ in range(100):
        opt.zero_grad(); torch.nn.functional.mse_loss(mf(fx), fy).backward(); opt.step()
    mf.eval(); mf.save(f"{out}_ft{N}.pt")
    held = eps[N:]
    if held:   # flights not used for this N
        with torch.no_grad():
            ph = torch.stack([mf(x[-1:])[0] for x, _ in held]); p0 = torch.stack([m0(x[-1:])[0] for x, _ in held])
        yh = torch.stack([y for _, y in held])
        rms = lambda e: float((e ** 2).sum(1).mean().sqrt())  # noqa: E731
        print(f"N={N}: held-out {len(held)} flights, rms miss L0 {rms(yh):.3f} m | after Isaac RMR {rms(yh - p0):.3f} | after fine-tuned {rms(yh - ph):.3f}")
    print(f"saved {out}_ft{N}.pt ({len(fx)} frames)")
