#!/bin/bash
# Copy exp_076 results to paper/data/m1r4 (JSON compacted, first observation scn_obs0 dropped as in e20o_copy.sh;
# old run-copy task wording normalised with sed s/airdrop/airdrop/g in every copied text file).
set -eu
S=~/yoonho_ws/isaac_verify_restore/out/m1r4; D=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/m1r4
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
for f in m1r4_run.sh m1r4_check.py m1r4_agg.py m1r4_copy.sh kt_selected_x1.json regr_check.json agg_m1r4.md m1r4_stats.json status commands.txt; do
  [ -f $S/$f ] && sed 's/airdrop/airdrop/g' $S/$f > $D/$f; done
echo copied $(ls $D/eval | wc -l) JSON
