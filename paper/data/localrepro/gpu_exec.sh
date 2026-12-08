#!/bin/bash
# flock 안에서: GPU 여유 >= 4.5 GiB까지 기다린 뒤 시작 시각을 남기고 il.sh로 exec
M=$1; shift
while :; do read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
  [ $((t-u)) -ge 4608 ] && break; sleep 30; done
date +%s > "$M"
exec ~/yoonho_ws/isaac_verify_restore/il.sh "$@"
