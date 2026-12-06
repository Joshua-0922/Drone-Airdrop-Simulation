#!/bin/bash
# Wind-regression arm (learn the wind, convert analytically) vs RMR, native local runs.
# usage: _windreg_chain.sh OUT_DIR "SEEDS" "ARMS"
#   ARMS: L0 RMR WIND_g<G> TRUEW_g<G>      (TRUEW = privileged true-wind diagnostic)
#   e.g.  _windreg_chain.sh $R/out/windreg/val "1000" "L0 RMR WIND_g1.0 WIND_g0.5 TRUEW_g1.0"
# Env: R (restore root, default ~/yoonho_ws/isaac_verify_restore), WFIT (wind regressor dir,
# default $R/out/windreg/fit). One simulator process at a time; waits while < 3 GB GPU free.
R=${R:-~/yoonho_ws/isaac_verify_restore}; WFIT=${WFIT:-$R/out/windreg/fit}
O=$1; SEEDS=$2; ARMS=$3; mkdir -p $O
cd "$(dirname "$0")"
ck() { case $1 in
  s1) echo $(ls -d $R/tmp/l0_s2r7/logs/drone_bombard_ppo/*_s1)/model_1000.pt;;
  s2) echo $(ls -d $R/tmp/l0_s2r7/logs/drone_bombard_ppo/*_s2)/model_1000.pt;;
  s4) echo $(ls -d $R/tmp/l0_s2r7b/logs/drone_bombard_ppo/*_s4)/model_final.pt;; esac; }
for S in $SEEDS; do for T in s1 s2 s4; do for A in $ARMS; do
  f=$O/${A}_${T}_s$S.json; [ -s $f ] && continue
  case $A in
    L0) X="--no_residual";;
    RMR) X="--sl_residual $R/tmp/abl9/fit/$T/mlp_gi.pt";;
    WIND_g*) X="--wind_residual $WFIT/$T/wind_gi.pt --wind_gain ${A#WIND_g}";;
    TRUEW_g*) X="--wind_residual_true --wind_gain ${A#TRUEW_g}";;
    *) echo "unknown arm $A"; exit 1;;
  esac
  while [ $(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits) -lt 3000 ]; do sleep 20; done
  echo "=== $(date +%T) $f"
  $R/il.sh -p play.py --policy $(ck $T) --paired_eval --headless --episodes 200 --num_envs 200 \
    --marker_dist 18 22 --dr_scale 1.0 --seed $S $X --arm_name ${A}_$T --out-json $f \
    < /dev/null > ${f%.json}.log 2>&1 || echo "FAIL $f" | tee -a $O/status
done; done; done
echo "=== $(date +%T) done"
