import json, numpy as np
P="/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data"
def med(files):
    e=np.concatenate([np.asarray(json.load(open(f))["episodes"]["release_impact_err"],float)[np.asarray(json.load(open(f))["episodes"]["landed"],bool)] for f in files]); return np.median(e)
for pre,sub in (("L0","grus8/pool"),("HAND","hand9/eval")):
    fl=[f"{P}/m4_fresh/eval/{pre}_{p}_dr1.0_s{s}.json" for p in ("s1","s2","s4") for s in (3000,4000,5000)]
    fs=[f"{P}/{sub}/{pre}_{p}_dr1.0_s{s}.json" for p in ("s1","s2","s4") for s in (3000,4000,5000)]
    a,b=med(fl),med(fs); print(pre, round(a,4), round(b,4), round(a-b,4))
