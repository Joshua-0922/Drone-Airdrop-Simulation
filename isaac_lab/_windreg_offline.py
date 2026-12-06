"""Offline (open-loop) decomposition for the wind-regression arm, on the HELD-OUT episodes
of the fit split and at the release frame only.

usage: _windreg_offline.py DUMP_A DUMP_B --wind WIND_PT --rmr RMR_PT

For each held-out landed episode of the frozen L0 (flown WITHOUT any residual):
  miss        real landing - target                  (RMR's label; the ideal correction)
  drift(w)    ODE(w, nominal k/m, nominal latency) - nominal CCIP at the release state
              (the analytic conversion; w = true wind -> oracle, w = estimate -> the arm)
A correction c leaves approximately miss - c, so RMS(miss - c) is the open-loop residual
error of each candidate correction. Open loop only: in closed loop the correction also
changes how L0 steers, so the flown numbers are the evidence and this is the explanation.
"""
import argparse
import ast
import importlib.util
import os

import numpy as np
import torch

p = argparse.ArgumentParser()
p.add_argument("npz", nargs=2)
p.add_argument("--wind", required=True)
p.add_argument("--rmr", required=True)
p.add_argument("--seed", type=int, default=0)
a = p.parse_args()

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("math_utils", os.path.join(_HERE, "drone_bombard", "math_utils.py"))
mu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mu)
# tilt_features is the fit script's own definition (its module scope parses argv, so
# the function is extracted rather than imported)
_src = open(os.path.join(_HERE, "_fit_sl_residual.py")).read()
_ns = {"np": np}
for node in ast.parse(_src).body:
    if isinstance(node, ast.Assign) and ast.get_source_segment(_src, node).startswith("I_"):
        exec(ast.get_source_segment(_src, node), _ns)        # the observation index constants
    if isinstance(node, ast.FunctionDef) and node.name == "tilt_features":
        exec(ast.get_source_segment(_src, node), _ns)
tilt_features = _ns["tilt_features"]

F, Y, W, D, ST, EPI, LAST, CONST = [], [], [], [], [], [], [], None
ep_base = 0
for f in a.npz:                                   # same bookkeeping as _fit_sl_residual.py
    d = np.load(f)
    obs, wind, ep_len, att = d["obs"], d["wind"], d["ep_len"], d["attached"] > 0.5
    CONST = d["consts"]
    T, N = ep_len.shape
    new = np.ones((T, N), bool)
    new[1:] = ep_len[1:] <= ep_len[:-1]
    epi = np.cumsum(new, axis=0) - 1 + ep_base + np.arange(N) * T
    ep_base += N * T
    feat = np.concatenate([obs, tilt_features(obs, new, True)], axis=-1)
    last = att.copy()
    last[:-1] &= new[1:] | ~att[1:]
    miss = np.zeros_like(d["miss"])
    ok = np.zeros((T, N), bool)
    for n in range(N):
        starts = np.flatnonzero(new[:, n]).tolist() + [T]
        for s, e in zip(starts[:-1], starts[1:]):
            if e < T and d["miss_n"][e, n] > d["miss_n"][s, n]:
                miss[s:e, n] = d["miss"][e, n]
                ok[s:e, n] = True
    m = att & ok
    F.append(feat[m]); Y.append(miss[m]); W.append(wind[m]); D.append(d["drift"][m])
    ST.append(d["state"][m]); EPI.append(epi[m]); LAST.append(last[m])
F, Y, W, D, ST, LAST = (np.concatenate(x) for x in (F, Y, W, D, ST, LAST))
_, E = np.unique(np.concatenate(EPI), return_inverse=True)
n_ep = E.max() + 1
te_ep = np.zeros(n_ep, bool)
te_ep[np.random.default_rng(a.seed).permutation(n_ep)[: max(1, n_ep // 3)]] = True
k = te_ep[E] & LAST                               # held-out episodes, release frame
F, Y, W, D, ST = F[k], Y[k], W[k], D[k], ST[k]
print(f"held-out release frames: {k.sum()}   (episodes {n_ep}, test {int(te_ep.sum())})")

with torch.no_grad():
    x = torch.as_tensor(F.astype(np.float32))
    w_hat = torch.jit.load(a.wind, map_location="cpu").eval()(x)
    rmr = torch.jit.load(a.rmr, map_location="cpu").eval()(x).numpy()

delay, mount_z, ground, bc, g, dt = (float(c) for c in CONST)
st = torch.as_tensor(ST.astype(np.float32))
vel, alt, vz = st[:, 2:4], st[:, 4], st[:, 5]


def drift(w):
    """oracle_impact_residual(wind_only=True) in metres, from the dump's constants."""
    zero = torch.zeros_like(vel)
    alt_r = alt + vz * delay
    nominal = mu.ballistic_impact(vel * delay, vel, vz, alt_r + mount_z - ground, 0.0, g,
                                  torch.full_like(alt, 0.07), zero)
    real = mu.integrate_payload_impact(vel * delay, vel, vz, alt_r + mount_z, w,
                                       torch.full_like(alt, bc), g, ground_z=ground, dt=dt)
    return (real - nominal).numpy()


d_true = drift(torch.as_tensor(W))
d_hat = drift(w_hat)
d_zero = drift(torch.zeros_like(vel))
w_hat = w_hat.numpy()
rms = lambda v: float(np.sqrt((v ** 2).sum(1).mean()))  # noqa: E731
r2 = lambda pred, y: 1 - ((pred - y) ** 2).sum() / ((y - y.mean(0)) ** 2).sum()  # noqa: E731

print(f"sanity: re-integrated drift(true wind) vs the dump's drift label: RMS diff {rms(d_true - D):.4f} m")
print(f"wind estimate at release: RMSE {rms(w_hat - W):.3f} m/s   R2 {r2(w_hat, W):.3f}   |w| RMS {rms(W):.2f} m/s")
print(f"conversion: |drift(true wind)| RMS {rms(d_true):.3f} m   |drift(0)| RMS {rms(d_zero):.3f} m")
print(f"estimation error after conversion: RMS(drift(w_hat) - drift(w)) = {rms(d_hat - d_true):.3f} m")
kk = lambda c: float((c * Y).sum() / (c * c).sum())  # noqa: E731
print(f"L0 self-compensation: least-squares scalar k in miss ~ k * drift:  true wind k = {kk(d_true):.3f}"
      f"   estimated wind k = {kk(d_hat):.3f}")
print("\nopen-loop residual error RMS(miss - c) [m], median |miss - c| [m], R2 of c as a predictor of miss")
rows = [("none (L0 alone)", np.zeros_like(Y)), ("RMR", rmr)]
for gname, dd in (("wind-reg", d_hat), ("true wind", d_true)):
    for gain in (0.25, 0.5, 0.75, 1.0):
        rows.append((f"{gname} x {gain}", gain * dd))
    rows.append((f"{gname} x k_ls={kk(dd):.2f}", kk(dd) * dd))
for name, c in rows:
    print(f"  {name:26s} {rms(Y - c):.3f}   {float(np.median(np.linalg.norm(Y - c, axis=1))):.3f}   {r2(c, Y):+.3f}")
