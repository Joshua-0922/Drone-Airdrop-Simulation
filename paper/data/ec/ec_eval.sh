#!/bin/bash
# exp_083 (E-C) evaluation stage (0.3 / 0.8), after ckpt_selected.json:
#  FT (selected checkpoint, --accum_obs --no_residual): non-synced evaln/ (E-A sample) + synced eval/, 9 each;
#  regression runs L0 s1 s6000 (non-synced vs ea/eval, synced vs e0/eval);
#  FT dumps (E-A dump settings) -> accumulator-column check -> fits A0FT (miss) / A1FT (prederr), --obs_cols 26;
#  A0FT / A1FT on FT: evaln/ + eval/, 9 each.  One Isaac process at a time (gpu.lock). Existing outputs skipped.
set -u
HERE=$(cd $(dirname $0) && pwd)
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/ec; IL=$R/il.sh; LOCK=$R/out/gpu.lock; PY=~/yoonho_ws/env_isaaclab/bin/python
mkdir -p $O/eval $O/evaln $O/dump $O/fit $O/regr
st() { echo "$(date +%F_%T) $*" >> $O/status; }
ck() { python3 -c "import json; print(json.load(open('$HERE/ckpt_selected.json'))['$1']['ckpt'])"; }
CK1=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt
M="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --headless --episodes 200 --num_envs 200"
ev() {  # OUT POLICY SEED ARGS...
  local f=$1 p=$2 s=$3; shift 3; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy $p $M --seed $s --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) \
    || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
cd $T/rebuild
ev $O/regr/L0n_s1_s6000.json $CK1 6000 --no_residual --arm_name L0_s1
ev $O/regr/L0y_s1_s6000.json $CK1 6000 --no_residual --scenario_sync --arm_name L0_s1
for S in 6000 7000 8000; do for P in s1 s2 s4; do C=$(ck $P)
  ev $O/evaln/FT_${P}_s$S.json $C $S --accum_obs --no_residual --arm_name FT_$P
  ev $O/eval/FT_${P}_s$S.json $C $S --accum_obs --no_residual --scenario_sync --arm_name FT_$P
done; done
st "FT EVAL DONE"
for P in s1 s2 s4; do C=$(ck $P); mkdir -p $O/dump/$P
  for S in 1000 2000; do h=$([ $S = 1000 ] && echo a || echo b); f=$O/dump/$P/v3_s1$h.npz
    [ -s "$f" ] && continue
    flock $LOCK $IL -p play.py --policy $C --accum_obs --no_residual --paired_eval --unpaired --headless --num_envs 256 \
      --episodes 1500 --dr_scale 1.0 --marker_dist 18 22 --seed $S --dump_sl $f --arm_name dump_FT_$P \
      --out-json ${f%.npz}.json < /dev/null > ${f%.npz}.log 2>&1 || st "FAIL $f"
    st "dump $f"
  done
done
$PY $HERE/ec_accum_check.py $O/dump/*/v3_s1?.npz > $O/dump/accum_check.txt 2>&1
st "DUMP DONE"
for P in s1 s2 s4; do mkdir -p $O/fit/$P
  for L in miss:A0FT prederr:A1FT; do f=$O/fit/$P/${L#*:}.pt; [ -s "$f" ] && continue
    flock $LOCK $IL -p _fit_sl_residual.py $O/dump/$P/v3_s1a.npz $O/dump/$P/v3_s1b.npz --obs_cols 26 \
      --label ${L%:*} --gi --export_arm tilt --export $f < /dev/null > ${f%.pt}.log 2>&1 || st "FAIL $f"
    st "fit $f"
  done
done
for S in 6000 7000 8000; do for P in s1 s2 s4; do C=$(ck $P)
  for A in A0FT A1FT; do
    ev $O/evaln/${A}_${P}_s$S.json $C $S --accum_obs --sl_residual $O/fit/$P/$A.pt --arm_name ${A}_$P
    ev $O/eval/${A}_${P}_s$S.json $C $S --accum_obs --sl_residual $O/fit/$P/$A.pt --scenario_sync --arm_name ${A}_$P
  done
done; done
st "ALL DONE"
