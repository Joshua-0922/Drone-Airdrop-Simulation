#!/bin/bash
# exp_085 (G-1) evaluation (0.2): exogenous constant corrections (--const_residual, track frame) on the base policies,
# --scenario_sync, seeds 6000-8000 x 200 x policies 1, 2, 4. Regression first (L0 s1 s6000, F vs e0/eval, NW vs ee/eval).
# MB constants = NW base-policy mean predictor error (approach / left) from paper/data/ee/posthoc_ee.json.
set -u
HERE=$(cd $(dirname $0) && pwd)
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/g1; IL=$R/il.sh; LOCK=$R/out/gpu.lock
mkdir -p $O/eval $O/regr
st() { echo "$(date +%F_%T) $*" >> $O/status; }
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
M="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --scenario_sync --headless --episodes 200 --num_envs 200"
NW="--model_err_set wind_err_scale=0"
MB() { python3 -c "import json; d=json.load(open('$HERE/../ee/posthoc_ee.json'))['mean']['NW']['$1']; print(repr(d['par']['m_L0'][0]), repr(d['perp']['m_L0'][0]))"; }
ev() {  # OUT POLICY SEED ARGS...
  local f=$1 p=$2 s=$3; shift 3; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy $p $M --seed $s --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) \
    || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
st start
for P in s1 s2 s4; do st "MB $P = $(MB $P)"; done
ev $O/regr/F_L0_s1_s6000.json ${CK[s1]} 6000 --no_residual --arm_name L0_s1
ev $O/regr/NW_L0_s1_s6000.json ${CK[s1]} 6000 $NW --no_residual --arm_name NW_L0_s1
st "REGR DONE"
for S in 6000 7000 8000; do for P in s1 s2 s4; do
  ev $O/eval/Cpa_${P}_s$S.json ${CK[$P]} $S --const_residual 0.3 0 --arm_name Cpa_$P
  ev $O/eval/Cma_${P}_s$S.json ${CK[$P]} $S --const_residual -0.3 0 --arm_name Cma_$P
  ev $O/eval/Cpl_${P}_s$S.json ${CK[$P]} $S --const_residual 0 0.3 --arm_name Cpl_$P
  ev $O/eval/Opa_${P}_s$S.json ${CK[$P]} $S --const_residual 0.3 0 --residual_path obs --arm_name Opa_$P
  ev $O/eval/Opl_${P}_s$S.json ${CK[$P]} $S --const_residual 0 0.3 --residual_path obs --arm_name Opl_$P
  ev $O/eval/MB_${P}_s$S.json ${CK[$P]} $S $NW --const_residual $(MB $P) --arm_name MB_$P
done; done
st "ALL DONE"
