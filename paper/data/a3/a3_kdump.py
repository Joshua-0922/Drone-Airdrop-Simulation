"""exp_081 (A3) addendum 0.9-2: per-policy cancellation slope k from the exp_079 dumps (collection seeds 1000/2000),
NOT from the evaluation seeds. CPU: ~/yoonho_ws/env_isaaclab/bin/python a3_kdump.py [DUMP_DIR]
Two-stage regression as exp_080 0.3a (b): stage 1 m_c ~ 1 + wind(2) + drift(2) at the release frame (last attached
frame), stage 2 a_c ~ 1 + beta m_hat_c, k_c = -beta, per policy seed. Components: approach axis proxied by the
horizontal velocity direction at the episode's first frame (the dumps carry no scn_cruise_yaw); world x/y for reference.
Gains for arm A3C: g_c = clip(1 - k_c, 0, 1) on (along, left) of the approach axis. Writes k_dump.json.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, f"{HERE}/../ea")
import ea_check  # noqa: E402

DUMP = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/ea/dump")
POL = ("s1", "s2", "s4")


def rows(p):
    R = []
    for h in ("a", "b"):
        d = dict(np.load(f"{DUMP}/{p}/v3_s1{h}.npz"))
        eps, _ = ea_check.episodes(d)
        att = d["attached"] > 0.5
        for n, s, E in eps:
            if d["ep_len"][s, n] != 0:   # episode began before the dump: no first frame
                continue
            rf = s + np.flatnonzero(att[s:E, n])[-1]
            v0 = d["state"][s, n, 2:4]
            R.append(np.r_[d["miss"][E, n], d["pred_nom_rel"][E - 1, n], d["wind"][rf, n], d["drift"][rf, n], v0])
    return np.array(R, float)


def k_of(a, m, Z):
    X = np.hstack([np.ones((len(m), 1)), Z])
    mh = X @ np.linalg.lstsq(X, m, rcond=None)[0]
    r2 = 1 - ((m - mh) ** 2).sum() / ((m - m.mean()) ** 2).sum()
    b = np.linalg.lstsq(np.c_[np.ones(len(m)), mh], a, rcond=None)[0][-1]
    return float(-b), float(r2)


def main():
    out = {"dump_dir": DUMP, "rule": "g = clip(1 - k, 0, 1); approach axis proxy = first-frame velocity heading"}
    for p in POL:
        R = rows(p)
        e, a, w, dr, v0 = R[:, 0:2], R[:, 2:4], R[:, 4:6], R[:, 6:8], R[:, 8:10]
        m = e - a
        u = v0 / np.linalg.norm(v0, axis=1, keepdims=True)
        rot = lambda x: np.c_[(x * u).sum(1), u[:, 0] * x[:, 1] - u[:, 1] * x[:, 0]]  # noqa: E731
        Za = np.hstack([rot(w), rot(dr)])
        ar, mr = rot(a), rot(m)
        kp, r2p = k_of(ar[:, 0], mr[:, 0], Za)
        kq, r2q = k_of(ar[:, 1], mr[:, 1], Za)
        Zw = np.hstack([w, dr])
        kx, r2x = k_of(a[:, 0], m[:, 0], Zw)
        ky, r2y = k_of(a[:, 1], m[:, 1], Zw)
        out[p] = dict(n=len(R), k_par=kp, r2_par=r2p, k_perp=kq, r2_perp=r2q, k_x=kx, r2_x=r2x, k_y=ky, r2_y=r2y,
                      g_par=float(np.clip(1 - kp, 0, 1)), g_perp=float(np.clip(1 - kq, 0, 1)),
                      v0_speed_min=float(np.linalg.norm(v0, axis=1).min()))
    json.dump(out, open(f"{HERE}/k_dump.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
