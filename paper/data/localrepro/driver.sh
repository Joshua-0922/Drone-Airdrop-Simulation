#!/bin/bash
# exp_075 재개용 배치: 단계를 순서대로. 이미 있는 JSON은 run()이 건너뛰므로 끊긴 뒤 다시 실행하면 이어서 돈다.
S=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/paper/data/localrepro/localrepro_run.sh
O=~/yoonho_ws/isaac_verify_restore/out/localrepro
echo "DRIVER START $(date '+%F %T') pid $$" >> $O/status
for g in link ckpt selabl ema cross var selcond selrule conf full; do bash $S $g; done
echo "DRIVER ALL DONE $(date '+%F %T')" >> $O/status
