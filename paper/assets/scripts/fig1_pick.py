"""Pick the figure-1 flight by rule: policy A, seed 6000 x 200 matched scenarios (the evaluation flights of SY_L0/SY_HAND);
both arms landed; smallest distance, in log error, to the medians of the two arms. Writes fig1_flight.npz."""
import json, os, sys
import numpy as np
W = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/fig1"); H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "../../data/pair/eval")
def arm(a):
    d = json.load(open(f"{W}/{a}.json"))["episodes"]; r = json.load(open(f"{P}/SY_{a}_s1_s6000.json"))["episodes"]
    assert d["miss_x"] == r["miss_x"], a          # same flights as the published evaluation
    o = np.argsort(d["slot"]); g = lambda k: np.array([np.nan if v is None else v for v in d[k]], float)[o]
    return {k: g(k) for k in ("miss_x", "miss_y", "landed", "scn_wind_x", "scn_wind_y", "scn_target_x", "scn_target_y", "deliver_time_s")}
A = {a: arm(a) for a in ("L0", "HAND")}; e = {a: np.hypot(v["miss_x"], v["miss_y"]) for a, v in A.items()}
ok = (A["L0"]["landed"] > 0) & (A["HAND"]["landed"] > 0); med = {a: np.median(e[a][ok]) for a in e}
s = sum(np.abs(np.log(e[a] / med[a])) for a in e); s[~ok] = np.inf; top = np.argsort(s)[:6]
for i in top: print(i, {a: round(e[a][i], 3) for a in e}, "wind", round(np.hypot(A["L0"]["scn_wind_x"][i], A["L0"]["scn_wind_y"][i]), 2), "score", round(s[i], 3))
i = int(top[0]); out = dict(slot=i, wind=[A["L0"]["scn_wind_x"][i], A["L0"]["scn_wind_y"][i]], med=[med["L0"], med["HAND"]])
for a in e:
    L = np.load(f"{W}/{a}.npz")["log"][:, i]; end = np.where(L[:, 11] > 0)[0]
    dec = np.where(np.diff(L[:, 16]) < 0)[0]; n = (end[0] if len(end) else dec[0]) + 1; L = L[:n]
    rel = np.where(L[:, 10] > 0)[0][0]; out[a] = L; out[a + "_rel"] = rel; out[a + "_miss"] = [A[a]["miss_x"][i], A[a]["miss_y"][i]]
    print(a, "steps", n, "release", rel, "drone@rel", L[rel, :3].round(2), "payload end", L[-1, 7:10].round(2), "target", L[-1, 12:14].round(2), "miss", np.round(out[a + "_miss"], 3), "start", L[0, :3].round(2), "wind", L[rel, 14:16].round(2))
np.savez(f"{H}/fig1_flight.npz", **out)
