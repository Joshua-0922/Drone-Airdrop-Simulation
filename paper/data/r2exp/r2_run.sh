#!/bin/bash
# r2 re-review conditions (30_review_r1.md 8.2: S3, S4; M5, M7-2; question 2) on the FRESH eval seeds {6000,7000,8000}.
# Same machine, run copy and conditions as out/m4 (exp_065) and out/r1exp (exp_066): marker_dist 18-22, 200 episodes, --paired_eval.
# Template: out/r1exp/r1_run.sh (wait_gpu >= 4.5 GiB free, progress line per eval, ONE Isaac process at a time).
# Added: hang watchdog -- if the output JSON parses but the Isaac process is still alive 90 s later, kill -9 that eval's
#        process tree only (known shutdown hang). Hard limit 900 s without a JSON -> kill and mark FAIL.
# usage: r2_run.sh regr | dry | alt | fit | fitseed | fig | figbase | all
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/r2exp/eval; F=$R/out/r2exp/fit; IL=$R/il.sh; ST=$R/out/r2exp/status
mkdir -p $O $F; cd $T/rebuild
NOTE=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation/notes/experiments/exp_068_r2exp_fig6_fitseed_altitude.md
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
NEW="6000 7000 8000"; L0S="s1 s2 s4"
# wind-structure conditions = exp_054 / isaac_lab/_w9_chain.sh (all at s = 1)
OU="wind_std=2.449 wind_max=8.165"
declare -A W=(
  [steady]="--model_err_set wind_gust_model=none"
  [realA]="--wind_tau 10 --wind_gust 0.2 --model_err_set $OU"
  [realB]="--wind_tau 3 --wind_gust 0.3 --model_err_set $OU"
  [tau10]="--wind_tau 10 --model_err_set wind_speed_dist=gaussian $OU"
  [tau3]="--wind_tau 3 --model_err_set wind_speed_dist=gaussian $OU"
  [tau1]="--wind_tau 1 --model_err_set wind_speed_dist=gaussian $OU"
  [tau0.3]="--wind_tau 0.3 --model_err_set wind_speed_dist=gaussian $OU" )
WCONDS="steady realA realB tau10 tau3 tau1 tau0.3"
DRS="0.5 1.5 2.0 2.5"   # s = 0: reused from out/r1exp/eval (exp_066 const0), s = 1: reused from out/m4/eval (exp_065)
st() { echo "$*" >> $ST; }
wait_gpu() { while :; do
    read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
    [ $((t-u)) -ge 4608 ] && return; st "wait GPU free=$((t-u)) MiB $(date +%T)"; sleep 60; done; }
progress() {  # one line per finished eval, appended to the exp note (survives interruption)
  python3 - "$1" "$2" "$NOTE" "$3" <<'PY'
import json, sys, os, time
f, dt, note, extra = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
try:
    ep = json.load(open(f))["episodes"]; land = [bool(x) for x in ep["landed"]]
    e = sorted(x for x, l in zip(ep["release_impact_err"], land) if l)
    q = lambda p: e[int(p * (len(e) - 1))] + (e[min(int(p * (len(e) - 1)) + 1, len(e) - 1)] - e[int(p * (len(e) - 1))]) * (p * (len(e) - 1) % 1)
    a = sorted(x for x, l in zip(ep["release_alt"], land) if l)
    s = f"landed {sum(land)}/{len(land)}, CEP50 {q(0.5):.3f}, CEP90 {q(0.9):.3f}, release alt med {a[len(a)//2]:.2f}"
except Exception as x:
    s = f"FAILED ({x})"
line = f"- {time.strftime('%H:%M:%S')} `{os.path.basename(f)}`: {s}, {dt} s{extra}\n"
open(note, "a").write(line); print(line, end="")
PY
}
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
okjson() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))["episodes"]' "$1" 2>/dev/null; }
run() {  # NAME EPISODES SCRIPT ARGS...
  local n=$1 ep=$2; shift 2; local f=$O/$n.json; [ -s "$f" ] && return
  wait_gpu; st "=== $(date +%T) $n"; local t0=$(date +%s) tj="" extra=""
  $IL -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 3
    if [ -z "$tj" ] && [ -s "$f" ] && okjson "$f"; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "HANG-KILL $n (JSON ok, alive >90 s)"; extra=" (종료 멈춤 → kill)"; break; fi
    if [ -z "$tj" ] && [ $(( $(date +%s) - t0 )) -gt 900 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "TIMEOUT-KILL $n"; break; fi
  done
  wait $pid 2>/dev/null; local rc=$?
  okjson "$f" || { st "FAIL $f rc=$rc"; mv -f "$f" "$f.bad" 2>/dev/null; }
  [ -n "$tj" ] && local dt=$(( tj - t0 )) || local dt=$(( $(date +%s) - t0 ))
  progress "$f" $dt "$extra"
}
pl() {  # NAME EP L0SEED EVALSEED DR ARMFLAGS...
  local n=$1 ep=$2 l=$3 s=$4 dr=$5; shift 5
  run $n $ep play.py --policy ${CK[$l]} --paired_eval --dr_scale $dr --marker_dist 18 22 --seed $s "$@"
}
bd() {  # NAME EP SEED DR ALT ARMFLAGS...   rule baselines (flags as out/r1exp/r1_run.sh bd, altitude and s as arguments)
  local n=$1 ep=$2 s=$3 dr=$4 alt=$5; shift 5
  run $n $ep baseline_drop.py "$@" --release_alt $alt --dr_scale $dr --marker_dist 18 22 --seed $s
}
fit() {  # L0SEED FITSEED -> $F/<L>/seed<k>.pt  (same recipe as tmp/abl10 seed1/seed2: l1_sl_pipeline)
  local l=$1 k=$2; local out=$F/$l/seed$k.pt; mkdir -p $F/$l; [ -s $out ] && return
  wait_gpu; st "=== $(date +%T) fit $out"; local t0=$(date +%s)
  $IL -p _fit_sl_residual.py $T/grus8/$l/v2_s1a.npz $T/grus8/$l/v2_s1b.npz --label miss --gi --export_arm tilt --seed $k --export $out \
     < /dev/null > ${out%.pt}.log 2>&1 || st "FAIL fit $out"
  echo "- $(date +%T) fit \`$l/seed$k.pt\` ($(( $(date +%s) - t0 )) s): $(grep -m1 -oP '^train .*' ${out%.pt}.log)" >> $NOTE
}
# fitted residual per (policy, fit seed): 0 = abl9 mlp_gi.pt (main model, server), 1-2 = abl10 seed1/seed2 (server), 3-4 = this run (local)
fitpt() { case $2 in 0) echo $T/abl9/fit/$1/mlp_gi.pt;; 1|2) echo $T/abl10/fit/$1/seed$2.pt;; *) echo $F/$1/seed$2.pt;; esac; }
stage() { st "STAGE $1 START $(date +%T)"; "stage_$1"; st "STAGE $1 DONE $(date +%T)"; }
stage_regr() {  # determinism vs out/m4 (exp_065) on this copy: must match bit for bit
  pl REGR_L0_s1_dr1.0_s6000 200 s1 6000 1.0 --no_residual --arm_name L0_s1
  python3 - $O/REGR_L0_s1_dr1.0_s6000.json $R/out/m4/eval/L0_s1_dr1.0_s6000.json >> $ST <<'PY'
import json, sys
a, b = (json.load(open(p))["episodes"] for p in sys.argv[1:3])
print("REGR identical:", all(a[k] == b[k] for k in ("release_impact_err", "landed", "payload_bc_scale", "release_delay", "deliver_time_s")))
PY
}
stage_dry() {
  pl DRY_HAND_s1_tau10_s6000 50 s1 6000 1.0 --sl_residual $(fitpt s1 0) --arm_name HAND_s1 ${W[tau10]}
  bd DRY_T0fix_alt6.1_s6000 50 6000 1.0 6.1 --arm hover --hover_radius 0.3 --hover_speed 0.3
}
stage_alt() {  # E4 (our baselines only): release altitude matched to the learned arms (6.04 m) -> 6.1 m
  for S in $NEW; do
    bd T0fix_r0.3_v0.3_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm hover --hover_radius 0.3 --hover_speed 0.3
    for V in 1.0 1.5 2.5; do bd T2v${V}_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm argmin --pass_speed $V; done
    bd T0_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm hover   # reference: original threshold (0.8 m, 0.6 m/s), as in Fig. 6(c)
  done
}
stage_fit() { for L in $L0S; do for K in 3 4; do fit $L $K; done; done; }
stage_fitseed() {  # fit seed 0 = out/m4/eval HAND_* (reused); 1-4 evaluated here
  for S in $NEW; do for L in $L0S; do for K in 1 2 3 4; do
    pl FS${K}_${L}_dr1.0_s$S 200 $L $S 1.0 --sl_residual $(fitpt $L $K) --arm_name FS${K}_$L
  done; done; done
}
stage_fig() {  # Fig. 6 (b) wind structure and (c) disturbance level, L0 and RMR (the figure has no GRU)
  for S in $NEW; do for L in $L0S; do
    for D in $DRS; do
      pl L0_${L}_dr${D}_s$S 200 $L $S $D --no_residual --arm_name L0_$L
      pl HAND_${L}_dr${D}_s$S 200 $L $S $D --sl_residual $(fitpt $L 0) --arm_name HAND_$L
    done
    for C in $WCONDS; do
      pl L0_${L}_${C}_s$S 200 $L $S 1.0 --no_residual --arm_name L0_$L ${W[$C]}
      pl HAND_${L}_${C}_s$S 200 $L $S 1.0 --sl_residual $(fitpt $L 0) --arm_name HAND_$L ${W[$C]}
    done
  done; done
}
stage_figbase() {  # Fig. 6 (c) rule baselines at the old figure's settings (release alt 5.3, T0 = 0.8 m / 0.6 m/s); s = 1 is in out/r1exp
  for S in $NEW; do for D in 0 0.5 1.5 2.0 2.5; do
    bd T0_dr${D}_s$S 200 $S $D 5.3 --arm hover
    bd T2v1.0_dr${D}_s$S 200 $S $D 5.3 --arm argmin --pass_speed 1.0
  done; done
}
case ${1:-} in
  all) for g in regr alt fit fitseed fig figbase; do stage $g; done ;;
  *) stage $1 ;;
esac
st "$1 DONE $(date +%T)"
