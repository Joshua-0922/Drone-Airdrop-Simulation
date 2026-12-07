#!/bin/bash
# M1 (30_review_r1.md sec. 8, re-review condition 1): external comparison methods of the other session on the FRESH eval
# seeds {6000,7000,8000}. Code unchanged, evaluation only. Copy of out/r2exp/r2_run.sh (GPU wait >= 4.5 GiB, ONE Isaac
# process at a time, progress line per eval appended to the exp note, shutdown-hang watchdog: JSON parses but the process
# is alive > 90 s -> kill -9 that eval's process tree only; no JSON after TMAX s -> kill and mark FAIL).
# Run copy: tmp/rebuild_airdrop (same as repo isaac_lab/ except play.py lacks --const_residual).
# Arm flags: as given by the other session (old terms replaced), 27_r1_results_and_next_experiments.md sec. 3 E1/E2/E4/E9.
# usage: m1_run.sh regr | dry | e1 | e1old | e2 | e4 | sweep_dr | sweep_dr2 | sweep_ws | sweep_tau | all
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; O=$R/out/m1fresh/eval; IL=$R/il.sh; ST=$R/out/m1fresh/status
REPO=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation; PD=$REPO/paper/data
mkdir -p $O; cd $T/rebuild_airdrop
NOTE=$REPO/notes/experiments/exp_069_m1fresh_external_baselines_fresh_seeds.md
declare -A CK=( [s1]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s1)/model_1000.pt [s2]=$(ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_s2)/model_1000.pt [s4]=$(ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_s4)/model_final.pt )
WR=$R/out/windreg/fit   # wind regression (other session), wind_gi.pt per policy
# policy-specific gains chosen on validation seed 1000 (paper/data/r1_ext/windreg/val_tables.md, min CEP50 per policy)
declare -A WG=( [s1]=0.5 [s2]=0.75 [s4]=0.5 )      # WIND  (estimated wind)
declare -A TG=( [s1]=0.5 [s2]=0.5  [s4]=0.75 )     # TRUEW (true wind, reference only)
NEW="6000 7000 8000"; OLD="3000 4000 5000"; L0S="s1 s2 s4"
OU="wind_std=2.449 wind_max=8.165"
declare -A W=(
  [steady]="--model_err_set wind_gust_model=none"
  [realA]="--wind_tau 10 --wind_gust 0.2 --model_err_set $OU"
  [realB]="--wind_tau 3 --wind_gust 0.3 --model_err_set $OU"
  [tau10]="--wind_tau 10 --model_err_set wind_speed_dist=gaussian $OU"
  [tau3]="--wind_tau 3 --model_err_set wind_speed_dist=gaussian $OU"
  [tau1]="--wind_tau 1 --model_err_set wind_speed_dist=gaussian $OU"
  [tau0.3]="--wind_tau 0.3 --model_err_set wind_speed_dist=gaussian $OU" )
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
TMAX=900
LOCK=$R/out/gpu.lock   # shared with other agents: one Isaac process at a time (flock)
run() {  # NAME EPISODES SCRIPT ARGS...
  local n=$1 ep=$2; shift 2; local f=$O/$n.json; [ -s "$f" ] && return
  wait_gpu; st "=== $(date +%T) $n"; local t0=$(date +%s) tj="" extra=""
  flock $LOCK $IL -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$! started=""
  while kill -0 $pid 2>/dev/null; do
    sleep 3
    if [ -z "$started" ]; then   # time limits count from lock acquisition (Isaac writes its first log line)
      if [ -s "${f%.json}.log" ]; then started=1; t0=$(date +%s); else t0=$(date +%s); continue; fi; fi
    if [ -z "$tj" ] && [ -s "$f" ] && okjson "$f"; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "HANG-KILL $n (JSON ok, alive >90 s)"; extra=" (종료 멈춤 → kill)"; break; fi
    if [ -z "$tj" ] && [ $(( $(date +%s) - t0 )) -gt $TMAX ]; then
      kill -9 $(desc $pid) $pid 2>/dev/null; st "TIMEOUT-KILL $n"; break; fi
  done
  wait $pid 2>/dev/null; local rc=$?
  okjson "$f" || { st "FAIL $f rc=$rc"; mv -f "$f" "$f.bad" 2>/dev/null; }
  [ -n "$tj" ] && local dt=$(( tj - t0 )) || local dt=$(( $(date +%s) - t0 ))
  progress "$f" $dt "$extra"
}
pl() {  # NAME EP L0SEED EVALSEED DR ARMFLAGS...   frozen policy (play.py)
  local n=$1 ep=$2 l=$3 s=$4 dr=$5; shift 5
  run $n $ep play.py --policy ${CK[$l]} --paired_eval --dr_scale $dr --marker_dist 18 22 --seed $s "$@"
}
bd() {  # NAME EP SEED DR ALT ARMFLAGS...   rule arms / NMPC (baseline_drop.py)
  local n=$1 ep=$2 s=$3 dr=$4 alt=$5; shift 5
  run $n $ep baseline_drop.py "$@" --release_alt $alt --dr_scale $dr --marker_dist 18 22 --seed $s
}
wind() {  # COND_TAG DR L0 SEED GAIN [cond flags...]  WIND arm (estimated wind x gain)
  local c=$1 dr=$2 l=$3 s=$4 g=$5; shift 5
  pl WIND_g${g}_${l}_${c}_s$s 200 $l $s $dr --wind_residual $WR/$l/wind_gi.pt --wind_gain $g --arm_name WIND_g${g}_$l "$@"
}
truew() {  # COND_TAG DR L0 SEED GAIN [cond flags...]  TRUEW reference (true wind x gain, not deployable)
  local c=$1 dr=$2 l=$3 s=$4 g=$5; shift 5
  pl TRUEW_g${g}_${l}_${c}_s$s 200 $l $s $dr --wind_residual_true --wind_gain $g --arm_name TRUEW_g${g}_$l "$@"
}
cmp() {  # A B : episode-level identity of two eval JSONs
  python3 - "$1" "$2" <<'PY' | tee -a $ST
import json, sys
a, b = (json.load(open(p))["episodes"] for p in sys.argv[1:3])
ks = [k for k in ("release_impact_err", "landed", "payload_bc_scale", "release_delay", "deliver_time_s", "release_alt") if k in a and k in b]
print("REGR", sys.argv[1].rsplit("/", 1)[1], "vs", "/".join(sys.argv[2].rsplit("/", 3)[1:]), "identical:", all(a[k] == b[k] for k in ks), ks)
PY
}
stage() { st "STAGE $1 START $(date +%T)"; "stage_$1"; st "STAGE $1 DONE $(date +%T)"; }
stage_regr() {  # determinism of this copy vs exp_065 (paper/data/m4_fresh/eval)
  pl REGR_L0_s1_dr1.0_s6000 200 s1 6000 1.0 --no_residual --arm_name L0_s1
  pl REGR_HAND_s1_dr1.0_s6000 200 s1 6000 1.0 --sl_residual $T/abl9/fit/s1/mlp_gi.pt --arm_name HAND_s1
  cmp $O/REGR_L0_s1_dr1.0_s6000.json $PD/m4_fresh/eval/L0_s1_dr1.0_s6000.json
  cmp $O/REGR_HAND_s1_dr1.0_s6000.json $PD/m4_fresh/eval/HAND_s1_dr1.0_s6000.json
}
stage_dry() {  # run time of NMPC and of the wind regression arm (few episodes)
  TMAX=2400 bd DRY_NMPCv1.0_dr1.0_s6000 20 6000 1.0 5.3 --arm nmpc --pass_speed 1.0
  pl DRY_WIND_s1_dr1.0_s6000 20 s1 6000 1.0 --wind_residual $WR/s1/wind_gi.pt --wind_gain 0.5 --arm_name WIND_g0.5_s1
}
stage_e1() {  # WIND / TRUEW on the frozen policy, policy-specific gain + common 0.5, s = 1
  for S in $NEW; do for L in $L0S; do
    wind dr1.0 1.0 $L $S ${WG[$L]}; [ ${WG[$L]} = 0.5 ] || wind dr1.0 1.0 $L $S 0.5
    truew dr1.0 1.0 $L $S ${TG[$L]}; [ ${TG[$L]} = 0.5 ] || truew dr1.0 1.0 $L $S 0.5
  done; done
  for L in $L0S; do for S in $NEW; do   # TRUEW_sel was evaluated in exp_066 (r1exp/eval) -> regression of the injection path
    cmp $O/TRUEW_g${TG[$L]}_${L}_dr1.0_s$S.json $PD/r1_ext/r1exp/eval/TRUEW_${L}_dr1.0_s$S.json; done; done
}
stage_e1old() {  # old eval seeds: complete the pre-registered per-policy rule (WIND s2 0.75, TRUEW s4 0.75) for side-by-side
  for S in $OLD; do wind dr1.0 1.0 s2 $S 0.75; truew dr1.0 1.0 s4 $S 0.75; done
}
stage_e2() {  # rule arms + NMPC + true-wind references, s = 1, release alt 5.3
  for S in $NEW; do
    for V in 1.0 1.5 2.5; do bd WCv${V}_dr1.0_s$S 200 $S 1.0 5.3 --arm windccip --pass_speed $V; done
    for V in 1.0 1.5 2.5; do bd BDv${V}_dr1.0_s$S 200 $S 1.0 5.3 --arm bottledrop --pass_speed $V; done
    bd HW_dr1.0_s$S 200 $S 1.0 5.3 --arm hoverwind
    for V in 1.0 2.5; do TMAX=2400 bd NMPCv${V}_dr1.0_s$S 200 $S 1.0 5.3 --arm nmpc --pass_speed $V; done
    for V in 1.0 2.5; do bd WCTRUEv${V}_dr1.0_s$S 200 $S 1.0 5.3 --arm windccip --wind_source true --pass_speed $V; done
    bd HWTRUE_dr1.0_s$S 200 $S 1.0 5.3 --arm hoverwind --wind_source true
  done
  for S in $NEW; do cmp $O/HW_dr1.0_s$S.json $PD/r1_ext/r1exp/eval/HW_dr1.0_s$S.json; done   # exp_066 ran HW too
}
stage_e4() {  # release altitude matched to the learned arms (6.04 m) -> 6.1 m
  for S in $NEW; do
    for V in 1.0 1.5 2.5; do bd WCv${V}_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm windccip --pass_speed $V; done
    for V in 1.0 1.5 2.5; do bd BDv${V}_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm bottledrop --pass_speed $V; done
    bd HW_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm hoverwind
    bd HWfix_r0.5_v0.1_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm hoverwind --hover_radius 0.5 --hover_speed 0.1
    for V in 1.0 2.5; do TMAX=2400 bd NMPCv${V}_alt6.1_dr1.0_s$S 200 $S 1.0 6.1 --arm nmpc --pass_speed $V; done
  done
}
sweep_dr() {  # DR...   rule arms (as the old-seed chain) + WIND / TRUEW (policy-specific gain)
  for D in "$@"; do for S in $NEW; do
    for V in 1.0 2.5; do bd WCv${V}_dr${D}_s$S 200 $S $D 5.3 --arm windccip --pass_speed $V; done
    bd BDv1.0_dr${D}_s$S 200 $S $D 5.3 --arm bottledrop --pass_speed 1.0
    bd HW_dr${D}_s$S 200 $S $D 5.3 --arm hoverwind
    bd T2v2.5_dr${D}_s$S 200 $S $D 5.3 --arm argmin --pass_speed 2.5
    for L in $L0S; do wind dr$D $D $L $S ${WG[$L]}; truew dr$D $D $L $S ${TG[$L]}; done
  done; done
}
stage_sweep_dr() { sweep_dr 0 0.5 1.5 2.5; }
stage_sweep_dr2() { sweep_dr 2.0; }
stage_sweep_ws() {  # wind structure (s = 1)
  for C in steady realA realB; do for S in $NEW; do
    bd T0_${C}_s$S 200 $S 1.0 5.3 --arm hover ${W[$C]}
    for V in 1.0 2.5; do bd T2v${V}_${C}_s$S 200 $S 1.0 5.3 --arm argmin --pass_speed $V ${W[$C]}; done
    for V in 1.0 2.5; do bd WCv${V}_${C}_s$S 200 $S 1.0 5.3 --arm windccip --pass_speed $V ${W[$C]}; done
    bd BDv1.0_${C}_s$S 200 $S 1.0 5.3 --arm bottledrop --pass_speed 1.0 ${W[$C]}
    bd HW_${C}_s$S 200 $S 1.0 5.3 --arm hoverwind ${W[$C]}
    for L in $L0S; do wind $C 1.0 $L $S ${WG[$L]} ${W[$C]}; truew $C 1.0 $L $S ${TG[$L]} ${W[$C]}; done
  done; done
}
stage_sweep_tau() {  # zero-mean gust only (s = 1)
  for C in tau10 tau3 tau1 tau0.3; do for S in $NEW; do
    bd T2v1.0_${C}_s$S 200 $S 1.0 5.3 --arm argmin --pass_speed 1.0 ${W[$C]}
    bd WCv1.0_${C}_s$S 200 $S 1.0 5.3 --arm windccip --pass_speed 1.0 ${W[$C]}
    for L in $L0S; do wind $C 1.0 $L $S ${WG[$L]} ${W[$C]}; truew $C 1.0 $L $S ${TG[$L]} ${W[$C]}; done
  done; done
}
case ${1:-} in
  all) for g in e1 e2 e1old e4 sweep_dr sweep_ws sweep_dr2 sweep_tau; do stage $g; done ;;
  *) stage $1 ;;
esac
st "$1 DONE $(date +%T)"
