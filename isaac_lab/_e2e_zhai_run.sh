#!/bin/bash
# External end-to-end comparison arm (Zhai et al. 2026 style, --e2e --reward_mode zhai):
# train every requested reward variant concurrently, then score every 250th checkpoint on
# the VALIDATION seed 1000 x 200 (DR 1.0), mirroring _l0_s2r_run.sh. Native (no container).
# usage: [R=<restore root>] [ROOT=<output root>] bash _e2e_zhai_run.sh <iterations> <seed> <variant>...
#   e.g. setsid nohup bash _e2e_zhai_run.sh 2000 1 1a 1b > /dev/null 2>&1 &
# Never touches the paired-eval seeds 3000/4000/5000 and never uploads (logger = tensorboard).
set -u
IT=$1; S=$2; shift 2
R=${R:-$HOME/yoonho_ws/isaac_verify_restore}
ROOT=${ROOT:-$R/out/e2e}
IL=$R/il.sh
PY=$HOME/yoonho_ws/env_isaaclab/bin/python
NEED_MB=${NEED_MB:-4600}   # one 2048-env training holds ~3.6 GB; start the next only with this much free
cd "$(dirname "$(readlink -f "$0")")"
mkdir -p "$ROOT"
st() { echo "$(date +%F_%T) $*" >> "$ROOT/status"; }

st "CHAIN START it=$IT seed=$S variants=$* code=$(pwd)"
declare -A PID
first=1
for V in "$@"; do
  mkdir -p "$ROOT/$V"
  if [ $first -eq 0 ]; then
    sleep 60   # stagger Kit startup
    for _ in $(seq 1 30); do   # then wait (at most 30 min) for VRAM headroom
      FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
      [ "$FREE" -ge "$NEED_MB" ] && break
      sleep 60
    done
    st "VRAM free ${FREE} MiB before starting $V"
  fi
  first=0
  $IL -p train.py --task_env --e2e --reward_mode zhai --zhai_variant "$V" --dr_scale 1.0 --num_envs 2048 \
    --max_iterations "$IT" --seed "$S" --headless --logger tensorboard \
    --run_name "e2e_zhai${V}_s$S" --log_root "$ROOT/$V/logs" > "$ROOT/$V/train_s$S.log" 2>&1 &
  PID[$V]=$!
  st "TRAIN START $V pid ${PID[$V]}"
done
for V in "$@"; do
  wait "${PID[$V]}"; st "TRAIN END $V exit=$?"
done

for V in "$@"; do
  D=$(ls -d "$ROOT/$V"/logs/drone_airdrop_ppo/*_e2e_zhai${V}_s$S/ 2>/dev/null | tail -1)
  [ -z "$D" ] && { st "NO RUN DIR $V"; continue; }
  mkdir -p "$ROOT/$V/val"
  for C in $(seq 250 250 "$IT"); do
    CK=${D}model_$C.pt; [ "$C" -eq "$IT" ] && CK=${D}model_final.pt
    F=$ROOT/$V/val/E2E_${V}_s${S}_i${C}_dr1.0_s1000.json
    [ -f "$CK" ] || { st "VAL $V i$C: no checkpoint"; continue; }
    $IL -p play.py --policy "$CK" --e2e --paired_eval --headless \
      --episodes 200 --num_envs 200 --arm_name "E2E_${V}_s${S}_i$C" --marker_dist 18 22 --dr_scale 1.0 --seed 1000 \
      --out-json "$F" > "${F%.json}.log" 2>&1
    st "VAL $V i$C: $($PY -c "
import json,sys
s=json.load(open(sys.argv[1]))['summary']
print('deliv=%.3f succ@1.0=%.3f CEP50=%.3f CEP90=%.3f t=%.2fs v_rel=%.2f' % (
    s['delivery_rate'], s['success_rate'], s['cep50_m'], s['cep90_m'],
    s['deliver_time_s'].get('mean', float('nan')), s['release_speed_xy_mps'].get('mean', float('nan'))))" "$F" 2>&1 | tail -1)"
  done
done
st "VAL DONE"
