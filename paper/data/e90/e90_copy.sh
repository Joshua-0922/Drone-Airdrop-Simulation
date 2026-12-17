#!/bin/bash
# Copy exp_090 results to paper/data/e90/eval (JSON compacted, first observation scn_obs0 dropped, as e21_copy.sh). Logs are not copied.
set -eu
S=~/yoonho_ws/isaac_verify_restore/out/e90; D=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/e90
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
cp $S/eval/*.diag.jsonl $D/eval/; cp $S/status $D/status
echo copied $(ls $D/eval | wc -l) files
