"""Export the trained flight policy (L0 actor) and the impact-point residual (RMR = running-mean
residual MLP; optionally the GRU ablation) to a numpy .npz for the ROS 2 deployment node
(ros2_ws/src/drop_policy), plus golden input/output pairs so the numpy port can be checked against
torch. Runs in the Isaac container (torch, CPU, no simulator); the output needs only numpy.

  isaaclab.sh -p _export_deploy.py --ckpt L0.pt --rmr mlp_gi.pt [--gru res_gru_S.pt] \
      [--dump v2_s1a.npz] --out drop_policy_models.npz

Golden data written:
  golden_obs/act            random observations through the torch actor
  golden_rmr_obs/x/out      an observation SEQUENCE through the torch RMR path exactly as
                            play.py _SLResidual does it (accumulators via math_utils.tilt_channels)
  golden_gru                the same sequence through the GRU (only with --gru)
  golden_pos/.../nom/tf     nominal impact (DroneBombardEnv._nominal_impact) at the CURRENT cfg values
  cfg_*                     the cfg defaults the predictor/gate/action path uses, parsed from the
                            cfg source files, so the numpy constants can be asserted against them
  replay_*                  (--dump) real Isaac episodes: dumped observations/states of a few env
                            slots and the torch actor / RMR outputs on them
"""
import argparse, importlib.util, os, re
import numpy as np
import torch

p = argparse.ArgumentParser()
p.add_argument("--ckpt", required=True)
p.add_argument("--rmr", default=None, help="TorchScript _Exported from _fit_sl_residual.py (38 -> 2, metres)")
p.add_argument("--gru", default=None, help="TorchScript from _fit_sl_seq.py (ablation arm)")
p.add_argument("--dump", default=None, help="play.py --dump_sl npz: replay real episodes as golden data")
p.add_argument("--replay_envs", type=int, default=8)
p.add_argument("--out", required=True)
a = p.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("mu", os.path.join(HERE, "drone_bombard", "math_utils.py"))
mu = importlib.util.module_from_spec(spec); spec.loader.exec_module(mu)
T = lambda x: torch.tensor(x, dtype=torch.float32)  # noqa: E731


def cfgval(fname, cls, name):
    """Default of ``name`` inside ``class cls`` of drone_bombard/<fname>, read from the source (the cfg
    modules import isaaclab and cannot be imported without the simulator)."""
    src = open(os.path.join(HERE, "drone_bombard", fname)).read()
    body = re.split(rf"^class {cls}\b", src, flags=re.M)[1].split("\n@configclass")[0]
    m = re.search(rf"^    {name}: [^=\n]+= ([^#\n]+)", body, re.M)
    return np.atleast_1d(np.array(eval(m.group(1)), dtype=np.float64))


E, K = "drone_bombard_env.py", "task_env.py"
cfg = {f"cfg_{n}": cfgval(f, c, n) for f, c, n in [
    (E, "DroneBombardActionCfg", "vx_scale"), (E, "DroneBombardActionCfg", "vy_scale"),
    (E, "DroneBombardActionCfg", "vz_scale"), (E, "DroneBombardActionCfg", "vz_down_max"),
    (E, "DroneBombardActionCfg", "yaw_scale"), (E, "DroneBombardActionCfg", "rate_limit"),
    (E, "DroneBombardActionCfg", "lpf_alpha"),
    (E, "DroneBombardModelErrorCfg", "release_delay_mean"),
    (E, "DroneBombardDropCfg", "gravity"), (E, "DroneBombardDropCfg", "payload_drag_coef_nominal"),
    (E, "DroneBombardDynDRCfg", "detect_delay_range_s"),
    (E, "DroneBombardEnvCfg", "payload_mount_z"), (E, "DroneBombardEnvCfg", "payload_ground_z"),
    (E, "DroneBombardEnvCfg", "payload_land_eps"),
    (K, "HandoffCfg", "speed_range"), (K, "HandoffCfg", "alt_range"), (K, "HandoffCfg", "marker_dist_range"),
    (K, "ReleaseEnvelopeCfg", "radius"), (K, "ReleaseEnvelopeCfg", "alt_min"), (K, "ReleaseEnvelopeCfg", "alt_max"),
    (K, "ReleaseEnvelopeCfg", "max_speed"), (K, "ReleaseEnvelopeCfg", "max_vz"),
    (K, "ReleaseEnvelopeCfg", "max_tilt"), (K, "ReleaseEnvelopeCfg", "max_ang_vel"),
    (K, "ResidualCfg", "oracle_scale"), (K, "PerceptionCfg", "reveal_radius"),
    (K, "DroneBombardTaskCfg", "episode_length_s"),
]}
c = {k[4:]: float(v[0]) for k, v in cfg.items()}

# --- L0 actor: layer sizes come from the checkpoint, not from an assumption ---
sd = torch.load(a.ckpt, map_location="cpu", weights_only=False)["model_state_dict"]
actor_sd = {k[len("actor."):]: v for k, v in sd.items() if k.startswith("actor.")}
idx = sorted({int(k.split(".")[0]) for k in actor_sd})
layers = []
for n, i in enumerate(idx):
    w = actor_sd[f"{i}.weight"]
    layers.append(torch.nn.Linear(w.shape[1], w.shape[0]))
    if n < len(idx) - 1:
        layers.append(torch.nn.ELU())
net = torch.nn.Sequential(*layers)
net.load_state_dict(actor_sd)   # fails loudly if the layout is not Linear/ELU at even indices
n_obs = layers[0].in_features
out = {f"actor_{k.replace('.', '_')}": v.numpy() for k, v in actor_sd.items()}
out["actor_std"] = sd["std"].numpy()
print("actor layers", [(l.in_features, l.out_features) for l in layers if isinstance(l, torch.nn.Linear)])


def rmr_replay(m, obs, new):
    """play.py _SLResidual, non-recurrent branch with use_gi. obs [T, N, 26], new [T, N] bool.
    Returns the 38-wide inputs and the outputs in metres."""
    Tn, N, _ = obs.shape
    acc = torch.zeros(N, mu.TILT_ACCUM_N); cnt = torch.zeros(N, 1); v0 = torch.zeros(N, 2)
    xs, ds = [], []
    with torch.no_grad():
        for k in range(Tn):
            o, r = obs[k], new[k]
            acc[r] = 0.0; cnt[r] = 0.0; v0[r] = o[r][:, 6:8]
            acc += mu.tilt_channels(o); cnt += 1.0
            x = torch.cat([o, acc / cnt, (o[:, 6:8] - v0) / cnt], dim=-1)
            xs.append(x.numpy().copy()); ds.append(m(x).numpy())
    return np.stack(xs), np.stack(ds)


def gru_replay(g, obs, new):
    Tn, N, _ = obs.shape
    h = torch.zeros(N, int(g.hidden_size)); ds = []
    with torch.no_grad():
        for k in range(Tn):
            h[new[k]] = 0.0
            d, h = g(obs[k], h); ds.append(d.numpy())
    return np.stack(ds)


# --- golden: actor on random observations; residuals on one 40-step sequence ---
rng = np.random.default_rng(0)
obs = rng.uniform(-0.6, 0.6, size=(32, n_obs)).astype(np.float32)
with torch.no_grad():
    out.update(golden_obs=obs, golden_act=net(torch.from_numpy(obs)).numpy())
seq = np.cumsum(rng.normal(0, 0.05, size=(40, 1, n_obs)), axis=0).astype(np.float32)  # smooth, like a flight
first = torch.zeros(40, 1, dtype=torch.bool); first[0] = True
out["golden_rmr_obs"] = seq[:, 0]

rmr = gru = None
if a.rmr:
    rmr = torch.jit.load(a.rmr, map_location="cpu").eval()
    w = dict(rmr.net.named_parameters())
    out.update({f"rmr_{k.replace('.', '_')}": v.detach().numpy() for k, v in w.items()},
               rmr_mu=rmr.mu.numpy().reshape(-1), rmr_sd=rmr.sd.numpy().reshape(-1))
    assert out["rmr_mu"].size == n_obs + mu.TILT_ACCUM_N + 2, "RMR input is not obs + tilt accum + gi"
    x, d = rmr_replay(rmr, torch.from_numpy(seq), first)
    out.update(golden_rmr_x=x[:, 0], golden_rmr_out=d[:, 0])
if a.gru:
    gru = torch.jit.load(a.gru, map_location="cpu").eval()
    out.update(gru_w_ih=gru.cell.weight_ih.detach().numpy(), gru_w_hh=gru.cell.weight_hh.detach().numpy(),
               gru_b_ih=gru.cell.bias_ih.detach().numpy(), gru_b_hh=gru.cell.bias_hh.detach().numpy(),
               gru_head_w=gru.head.weight.detach().numpy(), gru_head_b=gru.head.bias.detach().numpy(),
               gru_mu=gru.mu.detach().numpy().reshape(-1), gru_sd=gru.sd.detach().numpy().reshape(-1),
               golden_gru=gru_replay(gru, torch.from_numpy(seq), first)[:, 0])

# --- golden: nominal CCIP exactly as DroneBombardEnv._nominal_impact, at the current cfg values ---
n = 64
pos = rng.uniform(-20, 20, (n, 2)); vel = rng.uniform(-6, 6, (n, 2)); vz = rng.uniform(-1.5, 1, n); alt = rng.uniform(3, 9, n)
tau = c["release_delay_mean"]
fall = T(alt) + T(vz) * tau + c["payload_mount_z"] - (c["payload_ground_z"] + c["payload_land_eps"])
nom = mu.ballistic_impact(T(pos) + T(vel) * tau, T(vel), T(vz), fall, 0.0, c["gravity"],
                          torch.full((n,), c["payload_drag_coef_nominal"]), torch.zeros(n, 2)).numpy()
out.update(golden_pos=pos, golden_vel=vel, golden_vz=vz, golden_alt=alt, golden_nom=nom,
           golden_tf=mu.time_to_fall(T(alt), T(vz), c["gravity"]).numpy())

# --- replay: real Isaac episodes from a play.py dump ---
if a.dump:
    d = np.load(a.dump)
    N = a.replay_envs
    o = torch.as_tensor(d["obs"][:, :N]).float(); el = d["ep_len"][:, :N]
    new = np.ones(el.shape, bool); new[1:] = el[1:] <= el[:-1]     # same episode test as _r2_release.py
    with torch.no_grad():
        out.update(replay_obs=o.numpy(), replay_new=new, replay_ep_len=el, replay_act=net(o).numpy(),
                   replay_state=d["state"][:, :N], replay_attached=d["attached"][:, :N],
                   replay_detected=d["detected"][:, :N],
                   replay_consts=d["consts"])   # runtime cfg: delay mean, mount z, land plane, k/m, g, dt
    if rmr is not None:
        out["replay_rmr"] = rmr_replay(rmr, o, torch.as_tensor(new))[1]
    if gru is not None:
        out["replay_gru"] = gru_replay(gru, o, torch.as_tensor(new))
    print(f"replay: {o.shape[0]} steps x {N} envs, {int(new.sum())} episodes, dump consts {d['consts']}")

np.savez_compressed(a.out, **out, **cfg)
print("wrote", a.out, "residuals:", [k for k, v in (("rmr", rmr), ("gru", gru)) if v is not None])
print("cfg", {k: v.tolist() for k, v in cfg.items()})
