"""copy the exp_091 eval JSONs here without the per-slot first observation (scn_obs0, 26 numbers per flight); everything else unchanged"""
import glob, json, os
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/abl_xy")
for d in ("eval", "dry", "pre"):
    os.makedirs(f"{H}/{d}", exist_ok=True)
    for f in sorted(glob.glob(f"{O}/{d}/*.json")):
        j = json.load(open(f)); j["episodes"].pop("scn_obs0", None); json.dump(j, open(f"{H}/{d}/{os.path.basename(f)}", "w"))
    print(d, len(glob.glob(f"{H}/{d}/*.json")))
open(f"{H}/status", "w").write(open(f"{O}/status").read())
