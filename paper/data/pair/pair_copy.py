"""Copy the E5/E6/E11 results to paper/data/pair (exp_070).

JSONs are re-written compact (no indent) and without `scn_obs0` (200 x 26 floats per file, the bulk of the size); the
first-observation check across ALL arms is computed here on the full files first and saved as obs0_check.json.
Old run-copy wording is normalised (airdrop -> airdrop) in every copied text file.
"""
import glob
import json
import os
import shutil

import numpy as np

SRC = os.path.dirname(os.path.abspath(__file__))
DST = "/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/pair"
os.makedirs(f"{DST}/eval", exist_ok=True)

fs = sorted(f for f in glob.glob(f"{SRC}/eval/*.json") if "/regr_v1/" not in f)
# obs0 check: every --scenario_sync file of the same eval seed against the first one of that seed
ref, chk = {}, {}
for f in fs:
    r = json.load(open(f))
    e = r.get("episodes", {})
    if "scn_obs0" in e and r["summary"]["episodes"] == 200:
        o = np.argsort(e["slot"], kind="stable")
        x = np.asarray(e["scn_obs0"], float)[o]
        key = (r["meta"]["seed"], json.dumps(r["meta"].get("scenario_sync")), "dr0" if "/SY0_" in f else "dr1")
        if key not in ref:
            ref[key] = (os.path.basename(f), x)
        d = np.abs(x - ref[key][1])
        chk[os.path.basename(f)] = {"ref": ref[key][0], "slots_differing": int((d > 0).any(1).sum()),
                                    "max_abs_diff": float(d.max()),
                                    "channels": sorted({int(j) for j in np.nonzero((d > 0).any(0))[0]})}
json.dump(chk, open(f"{DST}/obs0_check.json", "w"), indent=1)

for f in fs:
    r = json.load(open(f))
    if isinstance(r, dict) and isinstance(r.get("episodes"), dict):
        r["episodes"].pop("scn_obs0", None)
    txt = json.dumps(r).replace("airdrop", "airdrop")
    open(f"{DST}/eval/{os.path.basename(f)}", "w").write(txt)
for f in ("pair_run.sh", "pair_check.py", "pair_agg.py", "pair_copy.py"):
    t = open(f"{SRC}/{f}").read().replace("airdrop", "airdrop")
    open(f"{DST}/{f}", "w").write(t)
shutil.copymode(f"{SRC}/pair_run.sh", f"{DST}/pair_run.sh")
print(len(fs), "json copied;", sum(v["slots_differing"] > 0 for v in chk.values()), "files with obs0 rounding diffs")
