"""exp_059: few-shot adaptation of an RMR fitted on L0 seed R to another L0 seed P.

For every (P, R) pair and N in {10, 20, 40, 100}: take the first N landed episodes of P's own
dump v2_s1a.npz (order: episode ordinal within the env slot, then env index -- so N <= 256 means
"the first episode of envs 0..N-1", no bias towards short episodes, no eval seed involved) and
  g : y = g * pred + b      scalar gain + 2-D bias, least squares at the release frame
  m : y = A @ pred + b      full 2x2 + bias, least squares at the release frame
  ft: continue training R's network on the carried frames of those N episodes (Adam 1e-4, 100 full-batch steps)
Every variant is saved as TorchScript that play.py --sl_residual loads unchanged (attribute `mu`, numel 38).
Offline score = R2 / RMSE at the release frame on P's OTHER dump (v2_s1b.npz), which no variant was fitted on.

  isaaclab.sh -p _gru10_calib.py OUT_DIR
"""
import sys, numpy as np, torch, importlib.util

spec = importlib.util.spec_from_file_location("mu", "/tmp/rebuild/drone_airdrop/math_utils.py")
mu = importlib.util.module_from_spec(spec); spec.loader.exec_module(mu)
OUT = sys.argv[1]
SEEDS, NS = ("s1", "s2", "s4"), (10, 20, 40, 100)
FT_LR, FT_STEPS = 1e-4, 100


class _Calibrated(torch.nn.Module):
    """A @ inner(x) + b in metres; `mu` is re-exposed because play.py sizes its input from it."""

    def __init__(self, m, A, b):
        super().__init__()
        self.m = m
        self.register_buffer("mu", m.mu.clone())
        self.register_buffer("A", torch.as_tensor(A, dtype=torch.float32))
        self.register_buffer("b", torch.as_tensor(b, dtype=torch.float32))

    def forward(self, x):
        return self.m(x) @ self.A.t() + self.b


def replay(path):
    """-> features (T, N, 38) exactly as play.py builds them, landed episodes [(ordinal, env, start, end, release)], carried mask, miss."""
    d = np.load(path)
    obs = torch.as_tensor(d["obs"]).float(); T, N, _ = obs.shape
    el, att, miss, mn = d["ep_len"], d["attached"] > 0.5, d["miss"], d["miss_n"]
    new = np.ones((T, N), bool); new[1:] = el[1:] <= el[:-1]
    acc = torch.zeros(N, mu.TILT_ACCUM_N); cnt = torch.zeros(N, 1); v0 = torch.zeros(N, 2)
    X = torch.zeros(T, N, 26 + mu.TILT_ACCUM_N + 2)
    for k in range(T):
        o = obs[k]; r = torch.as_tensor(new[k])
        acc[r] = 0; cnt[r] = 0; v0[r] = o[r][:, 6:8]
        acc += mu.tilt_channels(o); cnt += 1
        X[k] = torch.cat([o, acc / cnt, (o[:, 6:8] - v0) / cnt], -1)
    eps = []
    for n in range(N):
        st = np.flatnonzero(new[:, n]).tolist() + [T]
        for j, (s, e) in enumerate(zip(st[:-1], st[1:])):
            if e < T and mn[e, n] > mn[s, n] and att[s:e, n].any():
                eps.append((j, n, s, e, s + int(np.flatnonzero(att[s:e, n])[-1])))   # last carried frame = release
    eps.sort()
    return X, eps, att, miss


def at_release(X, eps, miss):
    return (torch.stack([X[k, n] for _, n, _, _, k in eps]),
            torch.as_tensor(np.array([miss[e, n] for _, n, _, e, _ in eps])).float())


def fit_gain(p, y):
    pc, yc = p - p.mean(0), y - y.mean(0)
    g = float((pc * yc).sum() / (pc * pc).sum())
    return g * np.eye(2), y.mean(0) - g * p.mean(0)


def fit_matrix(p, y):
    W = np.linalg.lstsq(np.c_[p, np.ones(len(p))], y, rcond=None)[0]     # (3, 2)
    return W[:2].T, W[2]


def score(m, xb, yb):
    with torch.no_grad():
        p = m(xb)
    return (float(1 - ((p - yb) ** 2).sum() / ((yb - yb.mean(0)) ** 2).sum()),
            float(((p - yb) ** 2).sum(1).mean().sqrt()))


# self-check: the least-squares fits recover a known affine map, and an identity wrapper is a no-op
_p = np.random.default_rng(0).normal(size=(50, 2)); _A = np.array([[1.5, 0.2], [-0.3, 0.7]]); _b = np.array([0.1, -0.2])
A_, b_ = fit_matrix(_p, _p @ _A.T + _b); assert np.allclose(A_, _A) and np.allclose(b_, _b)
A_, b_ = fit_gain(_p, 0.6 * _p + _b); assert np.allclose(A_, 0.6 * np.eye(2)) and np.allclose(b_, _b)

data = {t: (replay(f"/tmp/grus8/{t}/v2_s1a.npz"), replay(f"/tmp/grus8/{t}/v2_s1b.npz")) for t in SEEDS}
print("| P | R | N | kind | gain/A | bias | R2@release (v2_s1b of P) | RMSE m |\n|---|---|---|---|---|---|---|---|")
for P in SEEDS:
    (Xa, ea, atta, missa), (Xb, eb, _, missb) = data[P]
    xa, ya = at_release(Xa, ea, missa); xb, yb = at_release(Xb, eb, missb)
    for R in SEEDS:
        src = f"/tmp/abl9/fit/{R}/mlp_gi.pt"
        m0 = torch.jit.load(src).eval()
        ident = torch.jit.script(_Calibrated(m0, np.eye(2), np.zeros(2)))
        assert torch.allclose(ident(xb[:8]), m0(xb[:8])) and int(ident.mu.numel()) == 38
        print(f"| {P} | {R} | 0 | none | — | — | {score(m0, xb, yb)[0]:.3f} | {score(m0, xb, yb)[1]:.3f} |")
        with torch.no_grad():
            pa = m0(xa).numpy()
        for N in NS:
            for kind, fit in (("g", fit_gain), ("m", fit_matrix)):
                A, b = fit(pa[:N].astype(np.float64), ya[:N].numpy().astype(np.float64))
                c = torch.jit.script(_Calibrated(m0, A, b)).eval(); c.save(f"{OUT}/P{P}_R{R}_{kind}{N}.pt")
                r2, rm = score(c, xb, yb)
                print(f"| {P} | {R} | {N} | {kind} | {np.round(A, 2).tolist() if kind == 'm' else round(A[0, 0], 3)} | {np.round(b, 3).tolist()} | {r2:.3f} | {rm:.3f} |")
            # fine-tune on every carried frame of the same N episodes (same frame set the original fit uses)
            fx = torch.cat([Xa[s:e, n][atta[s:e, n]] for _, n, s, e, _ in ea[:N]])
            fy = torch.cat([torch.as_tensor(missa[e, n]).float().expand(int(atta[s:e, n].sum()), 2) for _, n, s, e, _ in ea[:N]])
            mf = torch.jit.load(src); opt = torch.optim.Adam(mf.parameters(), lr=FT_LR)
            for _ in range(FT_STEPS):
                opt.zero_grad(); torch.nn.functional.mse_loss(mf(fx), fy).backward(); opt.step()
            mf.eval(); mf.save(f"{OUT}/P{P}_R{R}_ft{N}.pt")
            r2, rm = score(mf, xb, yb)
            print(f"| {P} | {R} | {N} | ft | — | — | {r2:.3f} | {rm:.3f} |")
