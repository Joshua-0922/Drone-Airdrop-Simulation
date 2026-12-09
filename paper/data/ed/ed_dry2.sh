#!/bin/bash
# exp_084 (E-D1) dry-run addendum: base-rollout reference for the 0.6-4 criterion (same command, residual std 1e-4 so the
# rollout is the base policy flying with nominal std 0.01) and a --start_iter 1 check; 2048 env x 10 iterations each.
set -u
source $(cd $(dirname $0) && pwd)/ed_common.sh
O=$R/out/ed/dry; st() { echo "$(date +%F_%T) $*" >> $O/status; }
cd $T/rebuild
$IL -p train.py $TR --seed 1 --resume ${CK[s1]} --residual_init_std 0.0001 --max_iterations 10 --run_name ed_dry10ref \
  --log_root $O/logs < /dev/null > $O/train10ref.log 2>&1 || st "FAIL train10ref"
st "train10ref done"
$IL -p train.py $TR --seed 1 --resume ${CK[s1]} --residual_init_std 0.05 --max_iterations 25 --run_name ed_dry25 \
  --log_root $O/logs < /dev/null > $O/train25.log 2>&1 || st "FAIL train25"
st "DRY2 DONE"
