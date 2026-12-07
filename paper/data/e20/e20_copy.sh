#!/bin/bash
# Copy exp_071 results to paper/data/e20 (JSON compacted, first observation scn_obs0 dropped as in pair_copy.py;
# old run-copy wording normalised with sed s/airdrop/airdrop/g in every copied text file).
set -eu
S=~/yoonho_ws/isaac_verify_restore/out/e20; D=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/e20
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
for f in e20_run.sh e20_check.py e20_agg.py e20_copy.sh k_selected.json regr_check.json agg_e20.md e20_stats.json status; do
  [ -f $S/$f ] && sed 's/airdrop/airdrop/g' $S/$f > $D/$f; done
echo copied $(ls $D/eval | wc -l) JSON
