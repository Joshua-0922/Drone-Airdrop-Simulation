#!/bin/bash
# exp_084 (E-D1) evaluation (0.3), after ckpt_selected.json: regression L0 s1 seed 6000 (non-synced vs ea/eval,
# synced vs e0/eval); RL non-synced evaln/ (E-A sample, confirmatory) and synced eval/ (6000-8000); supplementary
# sample sup/ (seeds 3000-5000, non-synced) for L0, R, RL. One Isaac process at a time (gpu.lock); existing outputs skipped.
set -u
source $(cd $(dirname $0) && pwd)/ed_common.sh
O=$R/out/ed; mkdir -p $O/eval $O/evaln $O/sup $O/regr
st() { echo "$(date +%F_%T) $*" >> $O/status; }
ck() { python3 -c "import json; print(json.load(open('$HERE_ED/ckpt_selected.json'))['$1']['ckpt'])"; }
ev() {  # OUT POLICY SEED ARGS...
  local f=$1 p=$2 s=$3; shift 3; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy $p $M --seed $s --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) \
    || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
ev $O/regr/L0n_s1_s6000.json ${CK[s1]} 6000 --no_residual --arm_name L0_s1
ev $O/regr/L0y_s1_s6000.json ${CK[s1]} 6000 --no_residual --scenario_sync --arm_name L0_s1
for S in 6000 7000 8000; do for P in s1 s2 s4; do C=$(ck $P)
  ev $O/evaln/RL_${P}_s$S.json $C $S $RLEV --arm_name RL_$P
done; done
st "EA EVAL DONE"
for S in 6000 7000 8000; do for P in s1 s2 s4; do C=$(ck $P)
  ev $O/eval/RL_${P}_s$S.json $C $S $RLEV --scenario_sync --arm_name RL_$P
done; done
st "SYNC EVAL DONE"
for S in 3000 4000 5000; do for P in s1 s2 s4; do C=$(ck $P)
  ev $O/sup/L0_${P}_s$S.json ${CK[$P]} $S --no_residual --arm_name L0_$P
  ev $O/sup/R_${P}_s$S.json ${CK[$P]} $S --sl_residual $T/abl9/fit/$P/mlp_gi.pt --arm_name R_$P
  ev $O/sup/RL_${P}_s$S.json $C $S $RLEV --arm_name RL_$P
done; done
st "ALL DONE"
