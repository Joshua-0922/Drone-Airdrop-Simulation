#!/bin/bash
# Copy exp_078 (E21) results to paper/data/e21 (JSON compacted, first observation scn_obs0 dropped as in pair_copy.py).
# Logs are not copied (long Isaac start-up logs); the status file keeps the per-run timing.
set -eu
S=~/yoonho_ws/isaac_verify_restore/out/e21; D=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/e21
mkdir -p $D/eval
~/yoonho_ws/env_isaaclab/bin/python - "$S" "$D" <<'PY'
import glob, json, os, sys
s, d = sys.argv[1:3]
for f in sorted(glob.glob(f"{s}/eval/*.json")):
    r = json.load(open(f))
    if isinstance(r.get("episodes"), dict):
        r["episodes"].pop("scn_obs0", None)
    open(f"{d}/eval/{os.path.basename(f)}", "w").write(json.dumps(r))
PY
for f in e21_run.sh e21_check.py e21_agg.py e21_copy.sh sel.json sel_before_ext.json regr_check.json unit_head_regr.txt agg_e21.md e21_stats.json status; do
  [ -f $S/$f ] && cp $S/$f $D/$f; done
echo copied $(ls $D/eval | wc -l) JSON
