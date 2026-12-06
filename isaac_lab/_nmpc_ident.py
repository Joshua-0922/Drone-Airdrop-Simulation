"""Identification of the reduced velocity-response model used by ``--arm nmpc``.

Three modes:

  collect   fly random piecewise-constant velocity commands through the task
            env (same command path as every arm) and log command / position /
            velocity at the 10 Hz policy rate. Needs the simulator.
  fit       least-squares fit of (kp_xy, tau_f_xy, kp_z, tau_f_z) on multi-step
            open-loop velocity prediction over the MPC horizon. Offline.
  validate  horizon prediction error of the fitted model on another log, with
            and without the disturbance observer, against the constant-velocity
            extrapolation ``--arm argmin`` uses. Offline.

Protocol: identification seeds are 900-999, disjoint from the validation seed
(1000) and the evaluation seeds (3000/4000/5000).

    il.sh -p _nmpc_ident.py --mode collect --seed 900 --dr_scale 0 --headless --out a.pt
    il.sh -p _nmpc_ident.py --mode fit --log a.pt --out fit.json
    il.sh -p _nmpc_ident.py --mode validate --log b.pt --params fit.json --out val.json
"""

import argparse
import json
import math

ap = argparse.ArgumentParser()
ap.add_argument("--mode", required=True, choices=["collect", "fit", "validate"])
ap.add_argument("--seed", type=int, default=900)
ap.add_argument("--dr_scale", type=float, default=1.0)
ap.add_argument("--num_envs", type=int, default=256)
ap.add_argument("--steps", type=int, default=150)
ap.add_argument("--hold", type=int, nargs=2, default=(8, 25), help="command hold time range, policy steps")
ap.add_argument("--out", type=str, default=None)
ap.add_argument("--log", type=str, nargs="+", default=None)
ap.add_argument("--params", type=str, default=None)
ap.add_argument("--dob_c", type=float, nargs="+", default=[0.0, 0.5, 1.0, 2.0, 4.0, 10.0])
ap.add_argument("--horizon", type=int, default=12)

if __name__ == "__main__":
    _pre, _ = ap.parse_known_args()
    if _pre.mode == "collect":
        from isaaclab.app import AppLauncher
        AppLauncher.add_app_launcher_args(ap)
        args = ap.parse_args()
        app = AppLauncher(args).app
    else:
        args = ap.parse_args()
        app = None

import torch  # noqa: E402

import baseline_nmpc as bn  # noqa: E402


# ---------------------------------------------------------------------
def collect():
    import gymnasium as gym
    from isaaclab_tasks.utils import parse_env_cfg

    import drone_bombard  # noqa: F401

    task = "Isaac-DroneBombard-Task-v0"
    cfg = parse_env_cfg(task, num_envs=args.num_envs)
    cfg.seed = args.seed
    cfg.model_err.scale = args.dr_scale
    cfg.__post_init__()
    env = gym.make(task, cfg=cfg)
    u = env.unwrapped
    a = u.cfg.action
    dev, n = u.device, u.num_envs
    gen = torch.Generator(device="cpu").manual_seed(args.seed)
    scale = torch.tensor([a.vx_scale, a.vy_scale, a.vz_scale], device=dev)
    u_lo, u_hi = -scale.clone(), scale.clone()
    u_lo[2] = -float(a.vz_down_max)
    du = float(a.rate_limit) * scale

    env.reset()
    pos = u._robot.data.root_pos_w - u.scene.env_origins
    vel = u._robot.data.root_lin_vel_w
    u_prev = torch.cat([vel[:, :2], torch.zeros(n, 1, device=dev)], dim=-1)
    u_prev = torch.minimum(torch.maximum(u_prev, u_lo), u_hi)
    v_tgt = u_prev.clone()
    alt_tgt = pos[:, 2].clone()
    timer = torch.zeros(n, dtype=torch.long, device=dev)
    alive = torch.ones(n, dtype=torch.bool, device=dev)
    log = {k: [] for k in ("pos", "vel", "u", "alive")}
    for _ in range(args.steps):
        pos = u._robot.data.root_pos_w - u.scene.env_origins
        vel = u._robot.data.root_lin_vel_w
        new = timer <= 0
        if bool(new.any()):
            # horizontal: speed 0-4 m/s, any direction within +-75 deg of +x (the
            # cruise side), so the vehicle keeps moving away from the origin
            # rather than back through its own track; vertical: a new altitude
            # target in [5, 8] m tracked by the arms' P law.
            sp = torch.rand(n, generator=gen).to(dev) * 4.0
            th = (torch.rand(n, generator=gen).to(dev) * 2.0 - 1.0) * math.radians(75.0)
            cand = torch.stack([sp * torch.cos(th), sp * torch.sin(th), torch.zeros_like(sp)], dim=-1)
            v_tgt = torch.where(new.unsqueeze(-1), cand, v_tgt)
            alt_new = 5.0 + 3.0 * torch.rand(n, generator=gen).to(dev)
            alt_tgt = torch.where(new, alt_new, alt_tgt)
            hold = torch.randint(args.hold[0], args.hold[1] + 1, (n,), generator=gen).to(dev)
            timer = torch.where(new, hold, timer)
        timer = timer - 1
        u_des = v_tgt.clone()
        u_des[:, 2] = torch.clamp(0.8 * (alt_tgt - pos[:, 2]), -2.0, 2.0)
        u_cmd = bn.make_feasible(u_des.unsqueeze(1), u_prev, u_lo, u_hi, du)[:, 0]
        for k, v in (("pos", pos), ("vel", vel), ("u", u_cmd), ("alive", alive)):
            log[k].append(v.clone().cpu())
        act = torch.zeros(n, int(u.cfg.action_space), device=dev)
        act[:, :3] = u_cmd / scale
        act[:, 4] = -1.0
        with torch.inference_mode():
            _, _, term, trunc, _ = env.step(act)
        alive = alive & ~(term | trunc)
        u_prev = u_cmd
    out = {k: torch.stack(v, dim=1) for k, v in log.items()}     # [n, T, .]
    out["meta"] = {"seed": args.seed, "dr_scale": args.dr_scale, "dt": float(u.cfg.sim.dt * u.cfg.decimation),
                   "tilt_clamp_deg": float(u.cfg.asset.tilt_clamp_deg), "steps": args.steps}
    torch.save(out, args.out)
    print(f"[ident] wrote {args.out}  envs={n} steps={args.steps} "
          f"alive_at_end={float(out['alive'][:, -1].float().mean()):.3f}")
    env.close()


# ---------------------------------------------------------------------
def _load(paths):
    logs = [torch.load(p) for p in paths]
    cat = {k: torch.cat([lg[k] for lg in logs], dim=0).double() if k != "alive"
           else torch.cat([lg[k] for lg in logs], dim=0) for k in ("pos", "vel", "u", "alive")}
    return cat, logs[0]["meta"]


def _model(kp_xy, tau_xy, kp_z, tau_z, meta):
    a_max = 9.80665 * math.tan(math.radians(meta["tilt_clamp_deg"]))
    return bn.VelocityResponseModel(kp=torch.stack([kp_xy, kp_xy, kp_z]), tau_f=torch.stack([tau_xy, tau_xy, tau_z]),
                                    a_max_xy=a_max, dt=meta["dt"], n_sub=10, dtype=torch.float64)


def _vf_track(model, log):
    """The lagged command along each episode: seeded at the first measured
    velocity (vertical 0), then driven by the logged commands. [n, T, 3]."""
    vf = log["vel"][:, 0].clone()
    vf[:, 2] = 0.0
    out = [vf]
    h = model.h
    for t in range(log["u"].shape[1] - 1):
        for _ in range(model.n_sub):
            vf = vf + (h / model.tau_f) * (log["u"][:, t] - vf)
        out.append(vf)
    return torch.stack(out, dim=1)


def _horizon_errors(model, log, N, d_hat=None, stride=3):
    """Open-loop N-step prediction from every ``stride``-th step with the logged
    commands. Returns position/velocity errors [M, N, 3] (prediction - measured)."""
    T = log["u"].shape[1]
    vf = _vf_track(model, log)
    ep, ev = [], []
    for t0 in range(1, T - N, stride):
        ok = log["alive"][:, t0 + N]
        x0 = torch.cat([log["pos"][:, t0], log["vel"][:, t0], vf[:, t0]], dim=-1)[ok]
        d = torch.zeros_like(x0[:, :3]) if d_hat is None else d_hat[:, t0][ok]
        X, _ = model.rollout(x0, log["u"][:, t0:t0 + N][ok], d)
        ep.append(X[:, 1:, 0:3] - log["pos"][:, t0 + 1:t0 + N + 1][ok])
        ev.append(X[:, 1:, 3:6] - log["vel"][:, t0 + 1:t0 + N + 1][ok])
    return torch.cat(ep), torch.cat(ev)


def _rmse_table(ep, ev):
    ks = (1, 3, 6, 12)
    r = lambda e, k, ax: float(torch.sqrt((e[:, k - 1, ax] ** 2).mean()))  # noqa: E731
    return {f"k{k}": {"pos_xy_m": math.sqrt((r(ep, k, 0) ** 2 + r(ep, k, 1) ** 2)),
                      "pos_z_m": r(ep, k, 2),
                      "vel_xy_mps": math.sqrt((r(ev, k, 0) ** 2 + r(ev, k, 1) ** 2)),
                      "vel_z_mps": r(ev, k, 2)} for k in ks if k <= ep.shape[1]}


def fit():
    log, meta = _load(args.log)
    N = args.horizon
    theta = torch.tensor([math.log(1.8), math.log(0.10), math.log(4.0), math.log(0.10)],
                         dtype=torch.float64, requires_grad=True)
    opt = torch.optim.Adam([theta], lr=0.05)
    hist = []
    for it in range(200):
        opt.zero_grad()
        p = theta.exp()
        model = _model(p[0], p[1], p[2], p[3], meta)
        ep, ev = _horizon_errors(model, log, N, stride=6)
        loss = (ev[..., :2] ** 2).mean() + (ev[..., 2] ** 2).mean()
        loss.backward()
        opt.step()
        hist.append(float(loss))
        if it % 20 == 0:
            print(f"  it {it:3d} loss {float(loss):.5f} kp_xy {float(p[0]):.3f} tau_xy {float(p[1]):.3f} "
                  f"kp_z {float(p[2]):.3f} tau_z {float(p[3]):.3f}", flush=True)
    with torch.no_grad():
        p = theta.exp()
        fitted = {"kp_xy": float(p[0]), "tau_f_xy": float(p[1]), "kp_z": float(p[2]), "tau_f_z": float(p[3])}
        ep, ev = _horizon_errors(_model(p[0], p[1], p[2], p[3], meta), log, N)
        t = lambda x: torch.tensor(x, dtype=torch.float64)  # noqa: E731
        ep0, ev0 = _horizon_errors(_model(t(1.8), t(0.0976), t(4.0), t(0.0976), meta), log, N)
    out = {"fitted": fitted, "loss_first_last": [hist[0], hist[-1]], "logs": args.log, "meta": meta,
           "n_windows": int(ep.shape[0]),
           "rmse_fitted": _rmse_table(ep, ev),
           "rmse_config_literal(kp=1.8/4.0,tau=0.0976)": _rmse_table(ep0, ev0)}
    print(json.dumps(out, indent=1))
    if args.out:
        json.dump(out, open(args.out, "w"), indent=1)


def validate():
    log, meta = _load(args.log)
    N = args.horizon
    prm = json.load(open(args.params))["fitted"]
    t = lambda x: torch.tensor(x, dtype=torch.float64)  # noqa: E731
    model = _model(t(prm["kp_xy"]), t(prm["tau_f_xy"]), t(prm["kp_z"]), t(prm["tau_f_z"]), meta)
    out = {"params": prm, "logs": args.log, "meta": meta}
    with torch.no_grad():
        # constant-velocity extrapolation (what --arm argmin predicts with)
        T = log["u"].shape[1]
        ep, ev = [], []
        for t0 in range(1, T - N, 3):
            ok = log["alive"][:, t0 + N]
            k = torch.arange(1, N + 1, dtype=torch.float64).view(1, -1, 1) * meta["dt"]
            ep.append(log["pos"][:, t0:t0 + 1][ok] + log["vel"][:, t0:t0 + 1][ok] * k
                      - log["pos"][:, t0 + 1:t0 + N + 1][ok])
            ev.append(log["vel"][:, t0:t0 + 1][ok] - log["vel"][:, t0 + 1:t0 + N + 1][ok])
        out["constant_velocity"] = _rmse_table(torch.cat(ep), torch.cat(ev))
        vf = _vf_track(model, log)
        gamma = bn.DisturbanceObserver.one_step_gain(model)
        for c in args.dob_c:
            d_hat = torch.zeros_like(log["vel"])
            if c > 0.0:
                dob = bn.DisturbanceObserver(c, meta["dt"], gamma)
                d = torch.zeros_like(log["vel"][:, 0])
                for tt in range(1, T):
                    x_prev = torch.cat([log["pos"][:, tt - 1], log["vel"][:, tt - 1], vf[:, tt - 1]], dim=-1)
                    x_nod, _ = model.step(x_prev, log["u"][:, tt - 1], torch.zeros_like(d))
                    d = dob.update(d, log["vel"][:, tt], x_nod[:, 3:6])
                    d_hat[:, tt] = d
            ep, ev = _horizon_errors(model, log, N, d_hat=d_hat)
            out[f"model_dob_c={c:g}"] = _rmse_table(ep, ev)
    print(json.dumps(out, indent=1))
    if args.out:
        json.dump(out, open(args.out, "w"), indent=1)


if __name__ == "__main__":
    {"collect": collect, "fit": fit, "validate": validate}[args.mode]()
    if app is not None:
        app.close()
