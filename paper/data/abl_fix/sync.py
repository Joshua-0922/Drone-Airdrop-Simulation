"""copy the exp_089 eval JSONs here without the per-slot observation (scn_obs0)"""
import glob, json, os
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.expanduser("~/yoonho_ws/isaac_verify_restore/out/abl_fix")
for d in ("eval", "dry"):
    os.makedirs(f"{H}/{d}", exist_ok=True)
    for f in glob.glob(f"{O}/{d}/*.json"):
        j = json.load(open(f)); j["episodes"].pop("scn_obs0", None); json.dump(j, open(f"{H}/{d}/{os.path.basename(f)}", "w"))
