"""exp_085 (G-1) deviation 1: mean predictor error mbar of the base policy in the RELEASE-VELOCITY frame (the frame
--const_residual track injects in), wind-off condition NW, synced sample seeds 6000-8000 (ee/eval/NW_L0_*), delivered and
released episodes. m = miss - pred_nom (world, rel. target), rotated per episode by L0's own release velocity heading.
Also the same in the scenario approach axis (scn_cruise_yaw) to compare with posthoc_ee.json. Writes mbv.json."""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out")
res = {}
for p in ("s1", "s2", "s4"):
    M = {"vel": [], "app": []}
    ang = []
    for s in (6000, 7000, 8000):
        e = json.load(open(f"{O}/ee/eval/NW_L0_{p}_s{s}.json"))["episodes"]
        g = lambda k: np.array([np.nan if v is None else v for v in e[k]], float)  # noqa: E731
        ok = (g("landed") > 0.5) & (g("released") > 0.5)
        mx, my = g("miss_x") - g("pred_nom_x"), g("miss_y") - g("pred_nom_y")
        for fr, psi in (("vel", np.arctan2(g("release_vy"), g("release_vx"))), ("app", g("scn_cruise_yaw"))):
            c, s_ = np.cos(psi), np.sin(psi)
            M[fr].append(np.stack([mx * c + my * s_, -mx * s_ + my * c], -1)[ok])
        d = np.arctan2(g("release_vy"), g("release_vx")) - g("scn_cruise_yaw")
        ang.append(np.degrees(np.abs(np.angle(np.exp(1j * d))))[ok])
    res[p] = {fr: np.concatenate(v).mean(0).tolist() for fr, v in M.items()}
    res[p]["n"] = int(len(np.concatenate(M["vel"])))
    res[p]["angle_vel_vs_app_deg_p10_50_90"] = np.percentile(np.concatenate(ang), [10, 50, 90]).tolist()
json.dump(res, open(f"{HERE}/mbv.json", "w"), indent=1)
print(json.dumps(res, indent=1))
