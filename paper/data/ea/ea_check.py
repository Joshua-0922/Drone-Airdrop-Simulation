"""exp_079 (E-A) data checks. CPU only: ~/yoonho_ws/env_isaaclab/bin/python ea_check.py <mode> ...

  regr OLD.npz NEW.npz [OLD.json NEW.json]
      every pre-exp_079 dump key bit-identical between the old and new play.py; eval JSON episodes identical.
  ident DUMP.npz [...]
      per landed slot-episode (the label rule of _fit_sl_residual.py): released on the last frame, and
      prederr + pred_nom_rel(last frame) == miss; label magnitudes |e|, |a|, |m|; resid_rel all zero
      (residual off). Prints one JSON line per file.
  sync DUMP.npz JSON
      --scenario_sync run (paired, first episode per slot): the dump's pred_nom_rel / miss of each slot's
      FIRST episode against the harness's own latched pred_nom_along/left and miss_along/left (track frame).
      Rotation-invariant comparison: |a|, a.e and a x e.
"""
import json
import sys

import numpy as np

OLD_KEYS = ("obs", "drift", "wind", "ep_len", "attached", "detected", "state", "miss", "miss_n", "consts", "dr_scale", "seed")


def episodes(d):
    """[(slot, s, e)] of landed slot-episodes, exactly as _fit_sl_residual.episode_labels."""
    el = d["ep_len"]
    T, N = el.shape
    new = np.ones((T, N), bool)
    new[1:] = el[1:] <= el[:-1]
    out = []
    for n in range(N):
        starts = np.flatnonzero(new[:, n]).tolist() + [T]
        for s, e in zip(starts[:-1], starts[1:]):
            if e < T and d["miss_n"][e, n] > d["miss_n"][s, n]:
                out.append((n, s, e))
    return out, new


def regr(a, b, ja=None, jb=None):
    A, B = np.load(a), np.load(b)
    res = {k: bool(A[k].shape == B[k].shape and A[k].tobytes() == B[k].tobytes()) for k in OLD_KEYS}
    res["new_keys_only_in_new"] = sorted(set(B.files) - set(A.files))
    res["old_keys_missing_in_new"] = sorted(set(A.files) - set(B.files))
    if ja:
        ea, eb = json.load(open(ja))["episodes"], json.load(open(jb))["episodes"]
        res["json_episodes_identical"] = ea == eb
    res["ALL_OLD_KEYS_IDENTICAL"] = all(res[k] for k in OLD_KEYS)
    print(json.dumps(res))
    return res


def ident(path):
    d = np.load(path)
    eps, _ = episodes(d)
    e = np.array([d["miss"][E, n] for n, s, E in eps])
    a = np.array([d["pred_nom_rel"][E - 1, n] for n, s, E in eps])
    rel = np.array([d["released"][E - 1, n] for n, s, E in eps])
    m = e - a
    res = dict(file=path, landed_episodes=len(eps), released_on_last_frame=int((rel > 0.5).sum()),
               max_abs_identity_err=float(np.abs((m + a) - e).max()),
               resid_rel_max_abs=float(np.abs(d["resid_rel"]).max()),
               med_e=float(np.median(np.linalg.norm(e, axis=1))), med_a=float(np.median(np.linalg.norm(a, axis=1))),
               med_m=float(np.median(np.linalg.norm(m, axis=1))),
               p90_e=float(np.percentile(np.linalg.norm(e, axis=1), 90)),
               p90_m=float(np.percentile(np.linalg.norm(m, axis=1), 90)),
               mean_e=e.mean(0).round(4).tolist(), mean_a=a.mean(0).round(4).tolist(), mean_m=m.mean(0).round(4).tolist(),
               corr_a_m_x=float(np.corrcoef(a[:, 0], m[:, 0])[0, 1]), corr_a_m_y=float(np.corrcoef(a[:, 1], m[:, 1])[0, 1]),
               frames=int(d["ep_len"].size))
    print(json.dumps(res))
    return res


def sync(path, jpath):
    d = np.load(path)
    eps, _ = episodes(d)
    first = {}
    for n, s, E in eps:
        if s == 0:
            first[n] = (d["miss"][E, n], d["pred_nom_rel"][E - 1, n])
    r = json.load(open(jpath))["episodes"]
    slots = r.get("slot")
    if slots is None:
        raise SystemExit("JSON has no slot field (needs --scenario_sync)")
    errs, n_cmp = [], 0
    for i, n in enumerate(slots):
        if n not in first or not r["landed"][i]:
            continue
        e, a = first[n]
        ja = np.array([r["pred_nom_along"][i], r["pred_nom_left"][i]])
        je = np.array([r["miss_along"][i], r["miss_left"][i]])
        errs.append([abs(np.linalg.norm(a) - np.linalg.norm(ja)), abs(a @ e - ja @ je),
                     abs((a[0] * e[1] - a[1] * e[0]) - (ja[0] * je[1] - ja[1] * je[0])),
                     abs(np.linalg.norm(e) - r["release_impact_err"][i])])
        n_cmp += 1
    errs = np.array(errs)
    res = dict(compared=n_cmp, max_abs_norm_a=float(errs[:, 0].max()), max_abs_dot=float(errs[:, 1].max()),
               max_abs_cross=float(errs[:, 2].max()), max_abs_norm_e_vs_impact_err=float(errs[:, 3].max()))
    print(json.dumps(res))
    return res


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "regr":
        regr(*args)
    elif mode == "ident":
        for p in args:
            ident(p)
    elif mode == "sync":
        sync(*args)
    else:
        raise SystemExit(__doc__)
