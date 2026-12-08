#!/bin/bash
# Copy the second-simulator rerun (exp_074) into paper/data/sitl: episode result JSONs (gzip, with the 10 Hz
# trace that the fine-tune reads), fine-tune logs, aggregate tables, lockstep check, and the scripts.
# Not copied: per-flight launch logs, PX4 ULogs (except the two pitch flights' summary in agg), model weights
# (*.pt, *.npz: policy weights are provided on request, see 09_reproducibility).
#   bash scripts/sitl/copy_to_paper.sh
set -eu
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
SITL_OUT=${SITL_OUT:-$HOME/yoonho_ws/isaac_verify_restore/out/sitl}
O=$SITL_OUT/runs; D=$REPO/paper/data/sitl
OLD=$(printf '\x62\x6f\x6d\x62\x61\x72\x64'); OLDC=$(printf '\x42\x6f\x6d\x62\x61\x72\x64')   # old project name (hex, not spelled out here)
clean() { sed "s/$OLD/airdrop/g; s/$OLDC/Airdrop/g"; }
mkdir -p "$D/runs" "$D/scripts"
for d in gz_ft_data gz_rand_L0 gz_rand_RMR gz_rand_ft20 gz_rand_ft100 gzd_data gzd_rand_L0 gzd_rand_RMR gzd_rand_ft20 \
         gzd_rand_ft50 gzd_rand_ft100 gz_eval_exp063b pitch_match pitch_drag lockstep/idle lockstep/load \
         lockstep_oneshot_wind/idle lockstep_oneshot_wind/load; do
  [ -d "$O/$d" ] || continue
  mkdir -p "$D/runs/$d"
  for f in "$O/$d"/*.json; do [ -e "$f" ] && clean < "$f" | gzip -9n > "$D/runs/$d/$(basename "$f").gz"; done
done
for o in gz_ft gzd_ft; do
  [ -d "$O/$o" ] || continue; mkdir -p "$D/runs/$o"
  for f in finetune.log; do [ -f "$O/$o/$f" ] && clean < "$O/$o/$f" > "$D/runs/$o/$f"; done
done
for l in lockstep lockstep_oneshot_wind; do [ -f "$O/$l/summary.txt" ] && clean < "$O/$l/summary.txt" > "$D/runs/$l/summary.txt"; done
[ -f "$O/progress.txt" ] && clean < "$O/progress.txt" | sed "s#$HOME#~#g" > "$D/runs/progress.txt"
python3 "$HERE/agg_sitl.py" "$O" --server_data "$HOME/yoonho_ws/isaac_verify_restore/tmp" --md "$D/agg_sitl.md" --json "$D/sitl_stats.json" > /dev/null
# check that the copy alone reproduces the table (gz files, no ULogs -> no pitch line)
python3 "$HERE/agg_sitl.py" "$D/runs" --json "$D/.check.json" > /dev/null
python3 - "$D" <<'EOF'
import json, sys
a, b = (json.load(open(f"{sys.argv[1]}/{n}")) for n in ("sitl_stats.json", ".check.json"))
assert a["tab_sitl"] == b["tab_sitl"] and a["vs_rmr"] == b["vs_rmr"], "copy does not reproduce the table"
print("paper/data/sitl reproduces tab:sitl from the copied episode files")
EOF
rm -f "$D/.check.json"
for f in build_sitl.sh env.sh run_sitl_batch.sh lockstep_check.sh agg_sitl.py copy_to_paper.sh; do clean < "$HERE/$f" > "$D/scripts/$f"; done
du -sh "$D"
