"""E15: s = 0-specific constant-bias vector per policy. Same definition as out/r1exp/const_bias_vec.py
(mean L0-alone landing miss over landed episodes, world frame and track frame = horizontal velocity direction
at the release frame: x along, y left), computed on the s = 0 validation-seed-1000 dumps (e15_run.sh dump).
Also prints the s = 1 vector (out/r1exp/const_bias_vec.json) and the difference in units of its standard error.
  ~/yoonho_ws/env_isaaclab/bin/python const_bias_vec_s0.py      (CPU)
"""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
S1 = json.load(open(os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/r1exp/const_bias_vec.json")))
out = {}
for s in ("s1", "s2", "s4"):
    d = np.load(f"{HERE}/dump/v0_{s}_seed1000.npz")
    assert float(d["dr_scale"]) == 0.0 and int(d["seed"]) == 1000
    ep_len, att, st, miss, mn = d["ep_len"], d["attached"], d["state"], d["miss"], d["miss_n"]
    T, N = ep_len.shape
    new = np.ones((T, N), bool); new[1:] = ep_len[1:] <= ep_len[:-1]
    W, K, SP = [], [], []
    for n in range(N):
        starts = np.flatnonzero(new[:, n]).tolist() + [T]
        for a, e in zip(starts[:-1], starts[1:]):
            if e < T and mn[e, n] > mn[a, n]:
                r = np.flatnonzero(att[a:e, n] > 0.5)
                if not len(r):
                    continue
                v = st[a + r[-1], n, 2:4]            # horizontal velocity at the release frame
                sp = float(np.linalg.norm(v)); m = miss[e, n]
                c, si = v / max(sp, 1e-6)
                W.append(m); K.append([c * m[0] + si * m[1], -si * m[0] + c * m[1]]); SP.append(sp)
    W, K, SP = map(np.asarray, (W, K, SP))
    res = {"n": len(W), "world_mean": W.mean(0).tolist(), "track_mean": K.mean(0).tolist(),
           "track_median": np.median(K, 0).tolist(), "world_se": (W.std(0) / np.sqrt(len(W))).tolist(),
           "track_se": (K.std(0) / np.sqrt(len(K))).tolist(), "release_speed_med": float(np.median(SP)),
           "release_speed_p05": float(np.percentile(SP, 5)),
           "miss_norm_med": float(np.median(np.linalg.norm(W, axis=1))),
           "miss_norm_med_minus_track_mean": float(np.median(np.linalg.norm(K - K.mean(0), axis=1))),
           "miss_norm_med_minus_world_mean": float(np.median(np.linalg.norm(W - W.mean(0), axis=1)))}
    s1 = S1[f"{s}_seed1000"]
    dm = np.array(res["track_mean"]) - np.array(s1["track_mean"])
    se = np.hypot(res["track_se"], s1["track_se"])
    res["s1_track_mean"], res["diff_s0_minus_s1"], res["diff_z"] = s1["track_mean"], dm.tolist(), (dm / se).tolist()
    out[f"{s}_s0_seed1000"] = res
    print(f"{s} s=0 seed1000: n={res['n']} track {np.round(res['track_mean'],4)} (se {np.round(res['track_se'],4)}) "
          f"median {np.round(res['track_median'],4)} |mean| {np.linalg.norm(res['track_mean']):.4f}  "
          f"world {np.round(res['world_mean'],4)}  v_rel med {res['release_speed_med']:.2f}  "
          f"|miss| med {res['miss_norm_med']:.3f} -> minus track mean {res['miss_norm_med_minus_track_mean']:.3f}  "
          f"| s=1 track {np.round(s1['track_mean'],4)} diff {np.round(dm,4)} z {np.round(dm/se,2)}")
json.dump(out, open(f"{HERE}/const_bias_vec_s0.json", "w"), indent=1)
