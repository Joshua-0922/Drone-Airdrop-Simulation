#!/bin/bash
# exp_064: fine-tune RMR on a MISMATCHED plant (Gazebo rotor drag restored). Restores model.sdf on exit.
SDF=/opt/drone-bombard/Drone-Bombard-Simulation/gazebo_models/x500_drop/model.sdf
H=drone-bombard-harmonic; I=isaac-verify; O=/opt/drone-bombard
L0=/tmp/l0_s2r7/logs/drone_bombard_ppo/2026-11-23_12-11-18_l0_s2r7_s1/model_1000.pt
trap "sed -i 's#<rotorDragCoefficient>8.06428e-05</rotorDragCoefficient>#<rotorDragCoefficient>0</rotorDragCoefficient>#g' $SDF; echo SDF_RESTORED" EXIT
sed -i 's#<rotorDragCoefficient>0</rotorDragCoefficient>#<rotorDragCoefficient>8.06428e-05</rotorDragCoefficient>#g' $SDF
grep -c "<rotorDragCoefficient>8.06428e-05<" $SDF
run() { docker exec $H bash -c "source /opt/ros/humble/setup.bash; source /root/ros2_ws/install/setup.bash; cd /workspace/ros2_ws && source install/setup.bash; python3 src/drop_policy/scripts/run_gazebo_eval.py $*"; }
run --out /tmp/gzd_data --random 100 --seed 7 --arms L0 --reps 1
echo DATA_DONE
rm -rf $O/gzd_data; docker cp -q $H:/tmp/gzd_data $O/gzd_data
docker exec $I rm -rf /tmp/gzd_data /tmp/gzd_ft; docker cp -q $O/gzd_data $I:/tmp/gzd_data
docker exec -u root $I chmod -R a+rwX /tmp/gzd_data
docker exec $I bash -c "mkdir -p /tmp/gzd_ft; cd /tmp/rebuild && /workspace/isaaclab/isaaclab.sh -p _gz_finetune.py /tmp/gzd_data /tmp/abl9/fit/s1/mlp_gi.pt /tmp/gzd_ft/rmr 20 50 100 && for N in 20 50 100; do /workspace/isaaclab/isaaclab.sh -p _export_deploy.py --ckpt $L0 --rmr /tmp/gzd_ft/rmr_ft\$N.pt --out /tmp/gzd_ft/models_ft\$N.npz; done" 2>&1 | grep -v "^\[INFO\]"
rm -rf $O/gzd_ft; docker cp -q $I:/tmp/gzd_ft $O/gzd_ft; docker exec $H rm -rf /tmp/gzd_ft; docker cp -q $O/gzd_ft $H:/tmp/gzd_ft
ls $O/gzd_ft; echo FT_DONE
run --out /tmp/gzd_rand_L0 --random 50 --seed 8 --arms L0 --reps 1
run --out /tmp/gzd_rand_RMR --random 50 --seed 8 --arms RMR --reps 1
for N in 100 20 50; do run --out /tmp/gzd_rand_ft$N --random 50 --seed 8 --arms RMR --reps 1 --models /tmp/gzd_ft/models_ft$N.npz; echo RAND_FT${N}_DONE; done
for d in gzd_rand_L0 gzd_rand_RMR gzd_rand_ft100 gzd_rand_ft20 gzd_rand_ft50; do rm -rf $O/$d; docker cp -q $H:/tmp/$d $O/$d; done
echo ALL_DONE
