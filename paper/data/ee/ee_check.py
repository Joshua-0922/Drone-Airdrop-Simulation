"""exp_082 (E-E) factor check on evaluation records. CPU:
  ~/yoonho_ws/env_isaaclab/bin/python ee_check.py DIR PATTERN   (PATTERN with {C} for the condition, e.g. DRY_{C}_L0_s1_s1000.json)
Per condition: spread (distinct values, std) of scenario mean wind |scn_wind|, payload_bc_scale, release_delay,
and whether each equals condition F slot by slot; non-error scenario fields equal to F."""
import json
import sys

import numpy as np

D, PAT = sys.argv[1], sys.argv[2]
NONERR = ("scn_spawn_x", "scn_spawn_y", "scn_spawn_z", "scn_target_x", "scn_target_y", "scn_vel0_x", "scn_vel0_y",
          "scn_cruise_yaw", "scn_d0")


def ld(c):
    r = json.load(open(f"{D}/{PAT.format(C=c)}"))["episodes"]
    o = np.argsort(r["slot"])
    g = lambda k: np.array([np.nan if v is None else v for v in r[k]], float)[o]  # noqa: E731
    return {k: g(k) for k in ("scn_wind_x", "scn_wind_y", "payload_bc_scale", "release_delay", "wind_speed") + NONERR}


F = ld("F")
out = {}
for c in ("F", "W", "B", "D", "N"):
    x = ld(c)
    w = np.hypot(x["scn_wind_x"], x["scn_wind_y"])
    row = {"wind_std": float(w.std()), "wind_max": float(w.max()), "wind_speed_rec_max": float(np.nanmax(x["wind_speed"])),
           "bc_n_distinct": int(len(np.unique(x["payload_bc_scale"]))), "bc_std": float(x["payload_bc_scale"].std()),
           "delay_n_distinct": int(len(np.unique(x["release_delay"]))), "delay_std": float(x["release_delay"].std()),
           "wind_eq_F": bool(np.array_equal(x["scn_wind_x"], F["scn_wind_x"]) and np.array_equal(x["scn_wind_y"], F["scn_wind_y"])),
           "bc_eq_F": bool(np.array_equal(x["payload_bc_scale"], F["payload_bc_scale"])),
           "delay_eq_F": bool(np.array_equal(x["release_delay"], F["release_delay"])),
           "nonerr_eq_F": all(np.array_equal(x[k], F[k]) for k in NONERR)}
    out[c] = row
    print(c, json.dumps(row))
