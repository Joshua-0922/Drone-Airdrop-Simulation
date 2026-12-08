import json, glob, os, re, sys
import numpy as np
P = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
srv, loc = f"{P}/base9/eval", f"{P}/localrepro/sel/base9/eval"
def ep(f): return json.load(open(f))["episodes"]
def key(e): return list(zip(np.round(e["payload_bc_scale"], 7), np.round(e["release_delay"], 7)))
res = {}
for f in sorted(glob.glob(f"{loc}/*.json")):
    b = os.path.basename(f)
    if b.startswith(("L0_", "GRU_", "HAND_")): continue
    m = re.match(r"(.+)_dr([\d.]+)_s(\d+)\.json$", b)
    if not m or float(m.group(2)) == 0: continue
    g = f"{srv}/{b}"
    if not os.path.exists(g): print("no server", b); continue
    el, es = ep(f), ep(g); kl, ks = key(el), key(es); il = {k: i for i, k in enumerate(kl)}
    grp = "le1" if float(m.group(2)) <= 1.0 else "ge15"
    r = res.setdefault(grp, {"cond": set(), "n": 0, "matched": 0, "flip": 0, "gt1mm": 0, "max": 0.0})
    r["cond"].add(m.group(1) + "_dr" + m.group(2))
    for j, k in enumerate(ks):
        r["n"] += 1
        if k not in il: continue
        i = il[k]; r["matched"] += 1
        a, c = bool(el["landed"][i]), bool(es["landed"][j])
        if a != c: r["flip"] += 1; continue
        if a:
            r["both"] = r.get("both", 0) + 1
            d = abs(el["release_impact_err"][i] - es["release_impact_err"][j])
            r["gt1mm"] += d > 1e-3; r["max"] = max(r["max"], d)
for g, r in res.items():
    print(g, sorted(r["cond"]), len(r["cond"]), "n", r["n"], "matched", r["matched"], "flip", r["flip"], "gt1mm", r["gt1mm"],
          f"{100*r['gt1mm']/r['n']:.2f}% of n", f"{100*(r['gt1mm'])/r['matched']:.2f}% of matched", "max", round(r["max"], 3), "both_landed", r.get("both"), f"{100*r['gt1mm']/r['both']:.2f}% of both-landed")
