"""B1/B2 (exp_075): held-out R2 of the DEPLOYED residual weights, recomputed on CPU (no refit, no simulation).

Same data, mask, label, episode split and features as
  isaac_lab/_fit_sl_residual.py <v2_s1a.npz> <v2_s1b.npz> --label miss --gi --export_arm tilt --seed 0
(the data loop below is a copy of that script for --mask attached --label miss), but instead of training it
evaluates the exported TorchScript files (raw features -> metres, normalisation baked in):
  mlp_obs.pt : 26 instantaneous observation channels       (paper: "instantaneous observation", 0.25-0.38)
  mlp_gi.pt  : + 12 causal episode running means (tilt + gi)  (paper: "+ running mean", 0.47-0.59)
R2 = 1 - SSE/SST on the held-out third of episodes (split rng seed 0), SST about the TRAIN mean, as report().
Correlation with the true wind: mlp_gi prediction at the release frame (last carried frame) of every landed
episode vs the wind at that frame, mean of the x and y Pearson coefficients (as isaac_lab/_r2_release.py).

  ~/yoonho_ws/env_isaaclab/bin/python b1_heldout_r2.py <restore tmp dir> <out json>
"""
import json, sys
import numpy as np
import torch

I_VX, I_VY, I_ROLL, I_PITCH, I_SYAW, I_CYAW = 6, 7, 9, 10, 11, 12
I_PA0, I_PA1 = 21, 22


def tilt_features(obs, new):  # copy of _fit_sl_residual.tilt_features(want_gi=True)
    roll, pitch = obs[..., I_ROLL], obs[..., I_PITCH]
    sy, cy = obs[..., I_SYAW], obs[..., I_CYAW]
    v = np.stack([roll, pitch, roll * cy, roll * sy, pitch * cy, pitch * sy,
                  obs[..., I_VX], obs[..., I_VY], obs[..., I_PA0], obs[..., I_PA1]], axis=-1).astype(np.float32)
    T, N, C = v.shape
    out = np.empty_like(v); acc = np.zeros((N, C), np.float32); cnt = np.zeros((N, 1), np.float32)
    gi = np.zeros((T, N, 2), np.float32); v0 = np.zeros((N, 2), np.float32)
    vxy = np.stack([obs[..., I_VX], obs[..., I_VY]], axis=-1).astype(np.float32)
    for t in range(T):
        r = new[t]
        acc[r] = 0.0; cnt[r] = 0.0; v0[r] = vxy[t][r]
        acc += v[t]; cnt += 1.0
        out[t] = acc / cnt
        gi[t] = (vxy[t] - v0) / cnt
    return np.concatenate([out, gi], axis=-1)


def build(files):
    OBS, TILT, Y, W, EPI, LAST = [], [], [], [], [], []
    ep_base = 0
    for f in files:
        d = np.load(f)
        obs, wind = d["obs"], d["wind"]
        ep_len, att = d["ep_len"], d["attached"]
        T, N = ep_len.shape
        new = np.ones((T, N), bool); new[1:] = ep_len[1:] <= ep_len[:-1]
        epi = np.cumsum(new, axis=0) - 1 + ep_base + np.arange(N) * T
        ep_base += N * T
        tilt = tilt_features(obs, new)
        m = att > 0.5
        carried_ = att > 0.5
        last = carried_.copy(); last[:-1] &= new[1:] | ~carried_[1:]
        drift = np.zeros(d["drift"].shape, np.float32); ok = np.zeros((T, N), bool)
        for n in range(N):
            starts = np.flatnonzero(new[:, n]).tolist() + [T]
            for s, e in zip(starts[:-1], starts[1:]):
                if e < T and d["miss_n"][e, n] > d["miss_n"][s, n]:
                    drift[s:e, n] = d["miss"][e, n]; ok[s:e, n] = True
        ok &= np.isfinite(drift).all(-1)
        m = m & ok
        OBS.append(obs[m]); TILT.append(tilt[m]); Y.append(drift[m]); W.append(wind[m]); EPI.append(epi[m]); LAST.append(last[m])
    X = np.concatenate(OBS).astype(np.float32); Tl = np.concatenate(TILT).astype(np.float32)
    Y = np.concatenate(Y).astype(np.float32); W = np.concatenate(W).astype(np.float32)
    _, E = np.unique(np.concatenate(EPI), return_inverse=True)
    return X, Tl, Y, W, E, np.concatenate(LAST)


def main():
    root, out = sys.argv[1], sys.argv[2]
    res = {"meta": {"method": __doc__.split("\n\n")[1].strip(), "split_seed": 0}}
    for t in ("s1", "s2", "s4"):
        X, Tl, Y, W, E, REL = build([f"{root}/grus8/{t}/v2_s1a.npz", f"{root}/grus8/{t}/v2_s1b.npz"])
        n_ep = E.max() + 1
        rng = np.random.default_rng(0)
        te_ep = np.zeros(n_ep, bool); te_ep[rng.permutation(n_ep)[: max(1, n_ep // 3)]] = True
        te, tr = te_ep[E], ~te_ep[E]
        ybar = Y[tr].mean(0)
        r2 = lambda p, y, yb: float(1 - ((p - y) ** 2).sum() / ((y - yb) ** 2).sum())
        row = {"frames": int(len(X)), "episodes": int(n_ep), "train_frames": int(tr.sum()), "train_eps": int((~te_ep).sum()),
               "test_frames": int(te.sum()), "test_eps": int(te_ep.sum())}
        with torch.no_grad():
            mo = torch.jit.load(f"{root}/abl9/fit/{t}/mlp_obs.pt", map_location="cpu").eval()
            mg = torch.jit.load(f"{root}/abl9/fit/{t}/mlp_gi.pt", map_location="cpu").eval()
            po = mo(torch.as_tensor(X[te])).numpy()
            XT = np.c_[X, Tl].astype(np.float32)
            pg = mg(torch.as_tensor(XT[te])).numpy()
            prel = mg(torch.as_tensor(XT[REL])).numpy()
        row["r2_heldout_obs"] = r2(po, Y[te], ybar)
        row["r2_heldout_obs_plus_running_mean"] = r2(pg, Y[te], ybar)
        wr = W[REL][:, :2]
        row["release_eps"] = int(REL.sum())
        row["corr_pred_vs_true_wind_release"] = float(np.mean([np.corrcoef(prel[:, i], wr[:, i])[0, 1] for i in (0, 1)]))
        row["corr_label_vs_true_wind_release"] = float(np.mean([np.corrcoef(Y[REL][:, i], wr[:, i])[0, 1] for i in (0, 1)]))
        res[t] = row
        print(t, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}), flush=True)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
