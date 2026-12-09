#!/bin/bash
# exp_081 (A3): predictor-error label residual x gain. Evaluation only (models from exp_079). Local, native Isaac.
#   dry  : seed 1000 x 50, policy s1: A1 default vs A1 --sl_gain 1 (bit check), A1 --sl_gain 0.5
#   val  : validation seed 1000 x 200: L0, R, A0 x {0.25,0.5,0.75,1}, A1 x {0.25,0.5,0.75,1} x policies s1 s2 s4 (30)
#   main : (addendum 0.9) --scenario_sync, eval seeds 6000/7000/8000 x 200: L0, A0, A1, R, A2, A3 (A1 x g*),
#          A3C (A1 x (1-k_par, 1-k_perp) on the approach axis, k from k_dump.json), A0S (A0 x g0*), A0G (A0 gate only)
#          (81) + non-synced A3 / A3C for table X' (18). g* / g0* from g_selected.json (a3_select.py)
#   dryc : --sl_gain_app wiring check
# Same play.py settings as exp_079's eval (no --scenario_sync). One Isaac process at a time (flock out/gpu.lock).
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/a3; IL=$R/il.sh; LOCK=$R/out/gpu.lock; F=$R/out/ea/fit
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p $O/eval $O/evaln $O/val $O/dry
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
M="--dr_scale 1.0 --marker_dist 18 22"
st() { echo "$(date +%F_%T) $*" >> $O/status; }
ev() {  # OUT.json POLICY SEED EPISODES ARGS...
  local f=$1 p=$2 s=$3 ep=$4; shift 4; [ -s "$f" ] && { st "SKIP $f"; return; }; local t0=$(date +%s)
  ( cd $T/rebuild && flock $LOCK $IL -p play.py --policy ${CK[$p]} --paired_eval $M --seed $s --headless \
      --episodes $ep --num_envs $ep --out-json "$f" "$@" < /dev/null > "${f%.json}.log" 2>&1 ) || { st "FAIL $f"; return; }
  st "eval $(basename $f) $(( $(date +%s) - t0 )) s"
}
gapp() { python3 -c "import json; d=json.load(open('$HERE/k_dump.json'))['$1']; print(repr(d['g_par']), repr(d['g_perp']))"; }
gsel() { python3 -c "import json,sys; print(json.load(open('$HERE/g_selected.json'))['$1']['$2'])"; }
MODE=${1:-}
case $MODE in
  dry)
    ev $O/dry/A1_def_s1_s1000.json s1 1000 50 --sl_residual $F/s1/A1.pt --arm_name A1_s1
    ev $O/dry/A1_g1_s1_s1000.json s1 1000 50 --sl_residual $F/s1/A1.pt --sl_gain 1 --arm_name A1_s1
    ev $O/dry/A1_g0.5_s1_s1000.json s1 1000 50 --sl_residual $F/s1/A1.pt --sl_gain 0.5 --arm_name A1g0.5_s1 ;;
  val)
    for P in s1 s2 s4; do
      ev $O/val/L0_${P}_s1000.json $P 1000 200 --no_residual --arm_name L0_$P
      ev $O/val/R_${P}_s1000.json $P 1000 200 --sl_residual $T/abl9/fit/$P/mlp_gi.pt --arm_name R_$P
      for L in A0 A1; do for G in 0.25 0.5 0.75 1; do
        ev $O/val/${L}g${G}_${P}_s1000.json $P 1000 200 --sl_residual $F/$P/$L.pt --sl_gain $G --arm_name ${L}g${G}_$P
      done; done
    done ;;
  dryc)  # addendum 0.9: --sl_gain_app wiring (seed 1000 x 50, scenario-synced)
    ev $O/dry/A1_sync_s1_s1000.json s1 1000 50 --scenario_sync --sl_residual $F/s1/A1.pt --arm_name A1_s1
    ev $O/dry/A1_app11_s1_s1000.json s1 1000 50 --scenario_sync --sl_residual $F/s1/A1.pt --sl_gain_app 1 1 --arm_name A1_s1
    ev $O/dry/A3C_s1_s1000.json s1 1000 50 --scenario_sync --sl_residual $F/s1/A1.pt --sl_gain_app $(gapp s1) --arm_name A3C_s1 ;;
  main)  # addendum 0.9: scenario-synced main evaluation (81) + non-synced A3 / A3C for table X' (18)
    [ -s $HERE/g_selected.json ] && [ -s $HERE/k_dump.json ] || { echo "no g_selected.json / k_dump.json"; exit 2; }
    for S in 6000 7000 8000; do for P in s1 s2 s4; do
      G=$(gsel A3 $P); G0=$(gsel A0S $P); GA=$(gapp $P); SY="--scenario_sync"
      ev $O/eval/L0_${P}_s$S.json $P $S 200 $SY --no_residual --arm_name L0_$P
      ev $O/eval/A0_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A0.pt --arm_name A0_$P
      ev $O/eval/A1_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A1.pt --arm_name A1_$P
      ev $O/eval/R_${P}_s$S.json $P $S 200 $SY --sl_residual $T/abl9/fit/$P/mlp_gi.pt --arm_name HAND_$P
      ev $O/eval/A2_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A1.pt --residual_path gate --arm_name A2_$P
      ev $O/eval/A3_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A1.pt --sl_gain $G --arm_name A3_g${G}_$P
      ev $O/eval/A3C_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A1.pt --sl_gain_app $GA --arm_name A3C_$P
      ev $O/eval/A0S_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A0.pt --sl_gain $G0 --arm_name A0S_g${G0}_$P
      ev $O/eval/A0G_${P}_s$S.json $P $S 200 $SY --sl_residual $F/$P/A0.pt --residual_path gate --arm_name A0G_$P
      ev $O/evaln/A3_${P}_s$S.json $P $S 200 --sl_residual $F/$P/A1.pt --sl_gain $G --arm_name A3_g${G}_$P
      ev $O/evaln/A3C_${P}_s$S.json $P $S 200 --sl_residual $F/$P/A1.pt --sl_gain_app $GA --arm_name A3C_$P
    done; done ;;
  upper)  # POST-HOC (advisor 49, A3 section, instruction 3): the other gains of the A3 grid on the E-A sample (non-synced),
          # so the per-policy minimum over {0.25, 0.5, 0.75} can be picked ON THE EVALUATION SAMPLE (upper bound row)
    for S in 6000 7000 8000; do for P in s1 s2 s4; do G=$(gsel A3 $P)
      for GG in 0.25 0.5 0.75; do [ "$GG" = "$G" ] && continue
        ev $O/evaln/A1g${GG}_${P}_s$S.json $P $S 200 --sl_residual $F/$P/A1.pt --sl_gain $GG --arm_name A1g${GG}_$P
      done; done; done ;;
  *) echo "usage: $0 dry|val|dryc|main|upper"; exit 2 ;;
esac
st "$MODE DONE"
