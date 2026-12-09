#!/bin/bash
# exp_085 (G-1) deviation 1 (decided before any MB result was read): arm MBa = the same mbar constants as MB, injected
# in the APPROACH frame (play.py --const_residual_frame approach, the held heading _yaw_ref = scn_cruise_yaw) instead
# of the track frame. Waits for g1_run.sh to finish, syncs the code (play.py gained the frame), re-runs one track-frame
# file to check the new code is episode-identical there, then 9 evals.
set -u
HERE=$(cd $(dirname $0) && pwd); REPO=$(cd $HERE/../../.. && pwd)
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/g1; IL=$R/il.sh; LOCK=$R/out/gpu.lock
st() { echo "$(date +%F_%T) $*" >> $O/status; }
until grep -q "ALL DONE" $O/status; do sleep 30; done
rsync -a --exclude __pycache__ $REPO/isaac_lab/ $T/rebuild/
st "run2 start (code synced)"
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
M="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --scenario_sync --headless --episodes 200 --num_envs 200"
NW="--model_err_set wind_err_scale=0"
MB() { python3 -c "import json; d=json.load(open('$HERE/../ee/posthoc_ee.json'))['mean']['NW']['$1']; print(repr(d['par']['m_L0'][0]), repr(d['perp']['m_L0'][0]))"; }
ev() {
  local f=$1 p=$2 s=$3; shift 3; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy $p $M --seed $s --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) \
    || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
ev $O/regr/Cpa_s1_s6000.json ${CK[s1]} 6000 --const_residual 0.3 0 --arm_name Cpa_s1
st "REGR2 DONE"
for S in 6000 7000 8000; do for P in s1 s2 s4; do
  ev $O/eval/MBa_${P}_s$S.json ${CK[$P]} $S $NW --const_residual $(MB $P) --const_residual_frame approach --arm_name MBa_$P
done; done
st "RUN2 DONE"
