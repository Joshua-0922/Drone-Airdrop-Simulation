# exp_084 (E-D1) shared settings, sourced by ed_std.sh / ed_main.sh / ed_eval.sh (never edited while those run).
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; IL=$R/il.sh; LOCK=$R/out/gpu.lock; HERE_ED=$(cd $(dirname ${BASH_SOURCE[0]}) && pwd)
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
TR="--task_env --dr_scale 1.0 --num_envs 2048 --headless --accum_obs --residual_net --residual_scale 2.0 --residual_fixed_std
    --nominal_std 0.01 --entropy_coef 0 --fresh_critic --reward_mode landing --logger tensorboard --start_iter 1"
RLEV="--accum_obs --residual_scale 2.0"
VAL="--paired_eval --headless --episodes 200 --num_envs 200 --marker_dist 18 22 --dr_scale 1.0 --seed 1000"
M="--paired_eval --dr_scale 1.0 --marker_dist 18 22 --headless --episodes 200 --num_envs 200"
