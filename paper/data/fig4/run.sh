#!/bin/bash
# Figure 4: re-fly the basic sample (table main: base policy and proposed residual) to obtain landing coordinates. Eval only.
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$(cd $(dirname $0); pwd)/eval; cd $T/rebuild
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
for s in 6000 7000 8000; do for p in s1 s2 s4; do for a in L0 HAND; do
x=--no_residual; [ $a = HAND ] && x="--sl_residual $T/abl9/fit/$p/mlp_gi.pt"; f=$O/${a}_${p}_s$s
[ -s $f.json ] || timeout 200 flock $R/out/gpu.lock $R/il.sh -p $O/../log_miss.py play.py --policy ${CK[$p]} --paired_eval --dr_scale 1.0 --marker_dist 18 22 --seed $s $x --arm_name ${a}_$p --headless --episodes 200 --num_envs 200 --out-json $f.json </dev/null > $R/out/fig1/f4_${a}_${p}_$s.log 2>&1
echo "$a $p $s rc $?"; done; done; done
