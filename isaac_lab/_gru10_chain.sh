#!/bin/bash
# exp_059: (1) GRU residual WITHOUT EMA on the 14-condition grid of _h9_chain.sh, (2) GRU cross-injection 3x3,
# (3) pooled / leave-one-out RMR, (4) few-shot calibration and fine-tune of a mismatched RMR (_gru10_calib.py).
# No --sl_ema anywhere (default 1.0 = off). At most 2 Isaac processes at once. Existing outputs are skipped.
# DRY=1 runs a single eval and stops.
set -u
IL=/workspace/isaaclab/isaaclab.sh; O=/tmp/gru10; mkdir -p $O/eval $O/fit $O/cal; cd /tmp/rebuild
OU="wind_std=2.449 wind_max=8.165"
declare -A W=(
  [dr0]="--dr_scale 0" [dr0.5]="--dr_scale 0.5" [dr1.0]="--dr_scale 1.0" [dr1.5]="--dr_scale 1.5" [dr2.0]="--dr_scale 2.0" [dr2.5]="--dr_scale 2.5"
  [R26-30_dr1.0]="--dr_scale 1.0 --marker_dist 26 30"
  [steady]="--dr_scale 1.0 --model_err_set wind_gust_model=none"
  [realA]="--dr_scale 1.0 --wind_tau 10 --wind_gust 0.2 --model_err_set $OU"
  [realB]="--dr_scale 1.0 --wind_tau 3 --wind_gust 0.3 --model_err_set $OU"
  [tau10]="--dr_scale 1.0 --wind_tau 10 --model_err_set wind_speed_dist=gaussian $OU"
  [tau3]="--dr_scale 1.0 --wind_tau 3 --model_err_set wind_speed_dist=gaussian $OU"
  [tau1]="--dr_scale 1.0 --wind_tau 1 --model_err_set wind_speed_dist=gaussian $OU"
  [tau0.3]="--dr_scale 1.0 --wind_tau 0.3 --model_err_set wind_speed_dist=gaussian $OU"
)
declare -A CK=( [s1]=$(ls -d /tmp/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d /tmp/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d /tmp/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )

one() {  # NAME POLICY_SEED MODEL CONDITION SEED ; one retry after 2 min (play.py belongs to another agent and may be mid-edit)
  local f=$O/eval/$1_s$5.json M="--marker_dist 18 22"; [[ "${W[$4]}" == *marker_dist* ]] && M=""
  for try in 1 2; do
    $IL -p play.py --policy ${CK[$2]} --paired_eval --headless --episodes 200 --num_envs 200 $M ${W[$4]} --seed $5 \
      --sl_residual $3 --arm_name $1 --out-json $f > ${f%.json}.log 2>&1
    [ -s $f ] && return 0
    [ $try = 1 ] && { echo "RETRY $f $(date +%T)" >> $O/status; sleep 120; }
  done
  echo "FAIL $f" >> $O/status
}
ev() {  # NAME POLICY_SEED MODEL [CONDITION] -> 3 eval seeds, 2 jobs in parallel
  for S in 3000 4000 5000; do
    [ -s $O/eval/$1_s$S.json ] && continue
    while [ $(jobs -rp | wc -l) -ge 2 ]; do wait -n; done
    echo "=== $(date +%T) $1 s$S"; one $1 $2 $3 ${4:-dr1.0} $S &
    [ "${DRY:-0}" = 1 ] && { wait; echo "DRY DONE" >> $O/status; exit 0; }
  done
}
mark() { wait; echo "$1 DONE $(date +%T)" >> $O/status; }

# 1. GRU without EMA, 14 conditions
for C in dr1.0 dr0 dr0.5 dr1.5 dr2.0 dr2.5 R26-30_dr1.0 steady realA realB tau10 tau3 tau1 tau0.3; do
  for T in s1 s2 s4; do ev GRU_${T}_$C $T /tmp/grus8/$T/res_gru_S.pt $C; done
done; mark grid
# 2. GRU cross-injection (diagonal = item 1)
for P in s1 s2 s4; do for R in s1 s2 s4; do
  [ $P = $R ] && { for S in 3000 4000 5000; do ln -sf $O/eval/GRU_${P}_dr1.0_s$S.json $O/eval/GRUX_P${P}_R${R}_s$S.json; done; continue; }
  ev GRUX_P${P}_R$R $P /tmp/grus8/$R/res_gru_S.pt
done; done; mark cross
# 3. pooled and leave-one-out RMR (same fit command as the per-L0 RMR, more dumps)
D() { for t in "$@"; do echo -n "/tmp/grus8/$t/v2_s1a.npz /tmp/grus8/$t/v2_s1b.npz "; done; }
fit() { [ -s $O/fit/$1.pt ] || $IL -p _fit_sl_residual.py $2 --label miss --gi --export_arm tilt --export $O/fit/$1.pt > $O/fit/$1.log 2>&1 || echo "FAIL fit $1" >> $O/status; }
fit pool "$(D s1 s2 s4)"; fit loo_s1 "$(D s2 s4)"; fit loo_s2 "$(D s1 s4)"; fit loo_s4 "$(D s1 s2)"
for T in s1 s2 s4; do ev POOL_$T $T $O/fit/pool.pt; ev LOO_$T $T $O/fit/loo_$T.pt; done; mark pool
# 4. few-shot calibration / fine-tune of the RMR of R for policy P
[ -s $O/cal/Ps4_Rs4_ft100.pt ] || $IL -p _gru10_calib.py $O/cal > $O/cal/calib.log 2>&1 || echo "FAIL calib" >> $O/status
cal() { for K in $3; do for N in $4; do ev CAL_P$1_R$2_$K$N $1 $O/cal/P$1_R$2_$K$N.pt; done; done; }
for PR in "s1 s2" "s1 s4" "s2 s1" "s4 s1"; do cal $PR "g m" "10 20 40 100"; done; mark cal_fail
for T in s1 s2 s4; do cal $T $T "g m" "10 100"; done; mark cal_own
cal s2 s4 "g m" 100; cal s4 s2 "g m" 100; mark cal_mild
for PR in "s1 s2" "s1 s4" "s2 s1" "s4 s1"; do cal $PR ft "10 20 40 100"; done; mark cal_ft
echo "ALL DONE $(date +%T)" >> $O/status
