#!/bin/bash
# Copy exp_073 results to paper/data/e20o (JSON compacted, first observation scn_obs0 dropped as in pair_copy.py;
# old run-copy wording normalised with sed s/airdrop/airdrop/g in every copied text file).
set -eu
S=~/yoonho_ws/isaac_verify_restore/out/e20o; D=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/e20o
mkdir -p $D/eval
~/yoonho_ws/env_isaaclab/bin/python - "$S" "$D" <<'PY'
import glob, json, os, sys
s, d = sys.argv[1:3]
for f in sorted(glob.glob(f"{s}/eval/*.json")):
    r = json.load(open(f))
    if isinstance(r.get("episodes"), dict):
        r["episodes"].pop("scn_obs0", None)
    open(f"{d}/eval/{os.path.basename(f)}", "w").write(json.dumps(r).replace("airdrop", "airdrop"))
PY
for f in e20o_run.sh e20o_check.py e20o_agg.py e20o_copy.sh kt_selected.json regr_check.json agg_e20o.md e20o_stats.json status; do
  [ -f $S/$f ] && sed 's/airdrop/airdrop/g' $S/$f > $D/$f; done
echo copied $(ls $D/eval | wc -l) JSON
