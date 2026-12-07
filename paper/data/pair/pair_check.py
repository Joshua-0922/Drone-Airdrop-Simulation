"""E5 checks (CPU, stdlib only).

  regr A.json REF.json           -> every original per-episode field identical, in order (bit-identical default)
  pair X.json Y.json [...]       -> scenario identity across arms (--scenario_sync runs), slot by slot
"""
import json
import math
import sys


def load(f):
    return json.load(open(f))


def same(a, b):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return a == b


def regr(a, ref):
    A, B = load(a)["episodes"], load(ref)["episodes"]
    bad = [k for k in B if not same(A.get(k), B[k])]
    extra = sorted(set(A) - set(B))
    sa, sb = load(a)["summary"], load(ref)["summary"]
    print(f"{a.split('/')[-1]} vs {ref.split('/')[-1]}: fields {len(B)}, differing {bad or 'none'}, "
          f"extra fields {extra or 'none'}, summary identical {sa == sb}")
    return not bad


SCN = ("scn_target_x", "scn_target_y", "scn_spawn_x", "scn_spawn_y", "scn_spawn_z", "scn_vel0_x", "scn_vel0_y",
       "scn_cruise_yaw", "scn_wind_x", "scn_wind_y", "scn_d0", "scn_bc", "scn_delay", "scn_obs0")


def by_slot(f):
    e = load(f)["episodes"]
    o = sorted(range(len(e["slot"])), key=lambda i: e["slot"][i])
    return {k: [e[k][i] for i in o] for k in e}, e


def pair(*fs):
    ref, _ = by_slot(fs[0])
    for f in fs[1:]:
        d, _ = by_slot(f)
        res = {k: sum(not same(x, y) for x, y in zip(ref[k], d[k])) for k in SCN}
        ok = sum(1 for x, y in zip(ref["chk_wind_x"], d["chk_wind_x"]) if not (math.isnan(x) or math.isnan(y)))
        eq = sum(1 for x, y, x2, y2 in zip(ref["chk_wind_x"], d["chk_wind_x"], ref["chk_wind_y"], d["chk_wind_y"])
                 if not (math.isnan(x) or math.isnan(y)) and x == y and x2 == y2)
        ids = lambda z: {(round(a, 7), round(b, 7)) for a, b in zip(z["payload_bc_scale"], z["release_delay"])}  # noqa: E731
        print(f"{fs[0].split('/')[-1]} vs {f.split('/')[-1]}: n={len(d['slot'])}, slots equal {ref['slot'] == d['slot']}, "
              f"scenario fields differing (episodes) {res}, step-30 wind identical {eq}/{ok}, "
              f"shared scenario ids {len(ids(ref) & ids(d))}")


if __name__ == "__main__":
    {"regr": regr, "pair": pair}[sys.argv[1]](*sys.argv[2:])
