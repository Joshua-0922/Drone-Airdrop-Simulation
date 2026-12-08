#!/bin/bash
# 실행본(2026-12-08, exp_075). 계획: notes/research/paper_revision/34_local_reproduction_plan.md
# 초안에서 바꾼 것(판정 규칙·인자·seed는 그대로): 실행 사본 = 커밋된 코드(git archive HEAD isaac_lab → tmp/rebuild_local,
#   해시는 tmp/rebuild_local/COMMIT_HASH.txt), 모든 Isaac 실행을 flock $R/out/gpu.lock 으로 감쌈(다른 에이전트와 GPU 교대),
#   GPU 대기·시작 시각 기록은 잠금 안의 gpu_exec.sh가 함(시간 초과는 시작 시각부터), 진행 기록은 $O/progress.md,
#   regr에 잔차 팔(VERIFY_both = ablation_ci.py가 요구하는 칸)을 추가, 숫자 비교는 numpy가 있는 venv python.
#
# 목적: 원고에서 서버(NVIDIA L4 컨테이너)에서 나온 Isaac 평가 수치를 이 컴퓨터(RTX 5070 Ti, Isaac Sim 5.1.0,
#       Isaac Lab 2.3.2)에서 같은 체크포인트·같은 가중치·같은 인자로 다시 평가한다. 재학습·재적합은 하지 않는다.
# 출력 배치: 서버 paper/data의 폴더 구조와 파일 이름을 그대로 따른다($L/grus8/pool, $L/hand9/eval, $L/wind9/eval,
#       $L/base9/eval, $L/a9x/eval, $L/gru10/eval, $L/abl10/eval, $L/xfer/eval, $L/var10/<V>_<s>/eval, $L/train_curves/val).
#       그래서 기존 집계 스크립트(_stat10_boot.py: PAPER_DATA, abl_ci/ablation_ci.py: ABL_ROOT)를 경로만 바꿔 쓸 수 있다.
# 틀: paper/data/r2exp/r2_run.sh(exp_068)와 m4_fresh/m4_run.sh(exp_065)의 run()/wait_gpu()/progress()와 종료 멈춤 감시.
#     Isaac 프로세스는 한 번에 하나, GPU 여유 메모리 4.5 GiB 이상일 때만 시작(다른 실험이 GPU를 쓰는 중).
# 인자 출처: isaac_lab/_abl10_chain.sh(제거 실험), _a9_cross.sh(교차 주입), _gru10_chain.sh(공동·제외·미세조정),
#     _var10_chain.sh(학습 환경 변형), _b9_chain.sh(규칙 기준선), _w9_chain.sh = r2_run.sh W(바람 조건),
#     paper/data/train_curves/val meta(체크포인트 검증; i2000과 s4 i1000은 model_final.pt).
#
# 사용: localrepro_run.sh <단계>
#   필수(Tier 1): regr dry ckpt selabl cross var selcond selrule      (평가 360회, 약 3.4 h)
#   조건부:       m4sel   (regr에서 기존 로컬 m4 구 seed JSON과 비트 일치가 깨질 때만; 27회)
#   선택:         ema     (선택 재확인: GRU-S 출력 평활 α 0.1/0.2/0.3; 27회)
#                 full    (Tier 2: stat10·abl_ci 입력 배치를 모두 채워 기존 집계 스크립트를 그대로 돌림; 354회, 약 3.3 h)
#                 conf    (교차 주입·학습 환경 변형을 확인용 seed 6000–8000에서도; 96회)
#   tier1 = regr dry link ckpt selabl cross var selcond selrule
set -u
R=~/yoonho_ws/isaac_verify_restore; T=$R/tmp; IL=$R/il.sh
O=$R/out/localrepro; L=$O/sel; ST=$O/status
REPO=/home/hoyaaa04/yoonho_ws/Drone-Airdrop-Simulation
NOTE=$O/progress.md                                                           # 평가 한 줄 기록(실험 노트 exp_075가 요약)
M4=$R/out/m4/eval                                                            # exp_065의 로컬 구 seed JSON(L0, HAND, GRU)
LOCK=$R/out/gpu.lock; PY=~/yoonho_ws/env_isaaclab/bin/python
mkdir -p $O; cd $T/rebuild_local
# 실행 사본: git archive HEAD isaac_lab | tar -x → $T/rebuild_local (작업 트리 rsync 금지; regr 단계가 결과 동일성을 확인)
cat > $O/gpu_exec.sh <<'EOS'
#!/bin/bash
# flock 안에서: GPU 여유 >= 4.5 GiB까지 기다린 뒤 시작 시각을 남기고 il.sh로 exec
M=$1; shift
while :; do read u t < <(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | head -1 | tr -d ',')
  [ $((t-u)) -ge 4608 ] && break; sleep 30; done
date +%s > "$M"
exec ~/yoonho_ws/isaac_verify_restore/il.sh "$@"
EOS
chmod +x $O/gpu_exec.sh

POL() { ls -d $T/l0_s2r7/logs/drone_airdrop_ppo/*_$1 2>/dev/null || ls -d $T/l0_s2r7b/logs/drone_airdrop_ppo/*_$1; }
declare -A CK=( [s1]=$(POL s1)/model_1000.pt [s2]=$(POL s2)/model_1000.pt [s4]=$(POL s4)/model_final.pt )
ckpt() {  # L0SEED ITER -> checkpoint path (train_curves/val meta와 같은 대응)
  local d=$(POL $1)
  if [ "$2" = 2000 ] || { [ "$1" = s4 ] && [ "$2" = 1000 ]; }; then echo $d/model_final.pt; else echo $d/model_$2.pt; fi; }
varck() { ls -d $T/var10/logs/*/*_var10_$1 | head -1; }   # 변형 정책 폴더(실험 이름 폴더는 glob로)
SEL="3000 4000 5000"; CONF="6000 7000 8000"; L0S="s1 s2 s4"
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
progress() {  # 평가 하나가 끝날 때마다 실험 노트에 한 줄(중단돼도 남음)
  python3 - "$1" "$2" "$NOTE" "$3" <<'PY'
import json, sys, os, time
f, dt, note, extra = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
try:
    ep = json.load(open(f))["episodes"]; land = [bool(x) for x in ep["landed"]]
    e = sorted(x for x, l in zip(ep["release_impact_err"], land) if l)
    q = lambda p: e[int(p * (len(e) - 1))] + (e[min(int(p * (len(e) - 1)) + 1, len(e) - 1)] - e[int(p * (len(e) - 1))]) * (p * (len(e) - 1) % 1)
    s = f"landed {sum(land)}/{len(land)}, median {q(0.5):.3f}, p90 {q(0.9):.3f}"
except Exception as x:
    s = f"FAILED ({x})"
line = f"- {time.strftime('%H:%M:%S')} `{os.path.relpath(f)}`: {s}, {dt} s{extra}\n"
open(note, "a").write(line); print(line, end="")
PY
}
desc() { local p; for p in $(ps -o pid= --ppid $1 2>/dev/null); do desc $p; echo $p; done; }
okjson() { python3 -c 'import json,sys; json.load(open(sys.argv[1]))["episodes"]' "$1" 2>/dev/null; }
run() {  # OUTFILE EPISODES SCRIPT ARGS...   (r2_run.sh와 같은 감시: JSON 뒤 90 s 넘게 살아 있으면 kill, JSON 없이 900 s면 kill)
  local f=$1 ep=$2; shift 2; mkdir -p $(dirname $f); [ -s "$f" ] && return
  st "=== $(date +%T) $f"; local mk="${f%.json}.started" t0="" tj="" extra=""; rm -f "$mk"
  flock $LOCK $O/gpu_exec.sh "$mk" -p "$@" --headless --episodes $ep --num_envs $ep --out-json "$f" < /dev/null > "${f%.json}.log" 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 3
    [ -z "$t0" ] && [ -s "$mk" ] && t0=$(cat "$mk")
    if [ -z "$tj" ] && [ -s "$f" ] && okjson "$f"; then tj=$(date +%s); fi
    if [ -n "$tj" ] && [ $(( $(date +%s) - tj )) -gt 90 ]; then
      kill -9 $(desc $pid) 2>/dev/null; st "HANG-KILL $f"; extra=" (종료 멈춤 → kill)"; break; fi
    if [ -n "$t0" ] && [ -z "$tj" ] && [ $(( $(date +%s) - t0 )) -gt 900 ]; then
      kill -9 $(desc $pid) 2>/dev/null; st "TIMEOUT-KILL $f"; break; fi
  done
  [ -z "$t0" ] && [ -s "$mk" ] && t0=$(cat "$mk"); [ -z "$t0" ] && t0=$(date +%s); rm -f "$mk"
  wait $pid 2>/dev/null; local rc=$?
  okjson "$f" || { st "FAIL $f rc=$rc"; mv -f "$f" "$f.bad" 2>/dev/null; }
  [ -n "$tj" ] && local dt=$(( tj - t0 )) || local dt=$(( $(date +%s) - t0 ))
  progress "$f" $dt "$extra"
}
pl() {  # OUTFILE POLICY_PT EVALSEED DR ARMFLAGS...  (학습 팔: 목표 지점 거리 18–22 m 기본)
  local f=$1 ck=$2 s=$3 dr=$4; shift 4
  run $f 200 play.py --policy $ck --paired_eval --dr_scale $dr --seed $s "$@"
}
bd() {  # OUTFILE EVALSEED DR ARMFLAGS...   (규칙 기준선, 낙하 고도 5.3 m = _b9_chain.sh)
  local f=$1 s=$2 dr=$3; shift 3
  run $f 200 baseline_drop.py "$@" --release_alt 5.3 --dr_scale $dr --seed $s
}
MD="--marker_dist 18 22"; MF="--marker_dist 26 30"
H() { echo $T/abl9/fit/$1/mlp_gi.pt; }            # 본 모델(잔차)
A10() { echo $T/abl10/fit/$1/$2.pt; }               # 제거 실험 변형 가중치
G() { echo $T/grus8/$1/res_gru_S.pt; }              # GRU 잔차(제거 실험 행)

stage_regr() {  # (1) 학습 팔: 기존 로컬 m4 JSON과 비트 일치 (2) 규칙 팔: 서버 base9 JSON과 에피소드 단위 일치(≤ 1 mm)
  pl $O/regr/L0_s1_dr1.0_s3000.json ${CK[s1]} 3000 1.0 $MD --no_residual --arm_name L0_s1
  pl $L/abl10/eval/VERIFY_both_s1_s3000.json ${CK[s1]} 3000 1.0 $MD --sl_residual $(H s1) --arm_name HAND_s1   # = abl10 VERIFY_both
  bd $O/regr/T0_dr1.0_s3000.json 3000 1.0 $MD --arm hover
  $PY - $O/regr/L0_s1_dr1.0_s3000.json $M4/L0_s1_dr1.0_s3000.json $O/regr/T0_dr1.0_s3000.json \
      $REPO/paper/data/base9/eval/T0_dr1.0_s3000.json $L/abl10/eval/VERIFY_both_s1_s3000.json $M4/HAND_s1_dr1.0_s3000.json <<'PY' | tee -a $ST
import json, sys
import numpy as np
E = lambda p: json.load(open(p))["episodes"]
a, b, c, d, h, m = (E(p) for p in sys.argv[1:7])
K = ("release_impact_err", "landed", "payload_bc_scale", "release_delay", "deliver_time_s")
same = all(a[k] == b[k] for k in K)
print("REGR residual (VERIFY_both) identical to out/m4 HAND:", all(h[k] == m[k] for k in K))
dmax = float(np.nanmax(np.abs(np.asarray(c["release_impact_err"], float) - np.asarray(d["release_impact_err"], float))))
print("REGR learned identical to out/m4:", same, "-> run stage m4sel" if not same else "")
print("REGR rule max |diff| vs server base9 [m]:", round(dmax, 6), "(expect <= 0.001)")
PY
}
stage_dry() {
  run $O/dry/OBSPATH_s1_s3000.json 50 play.py --policy ${CK[s1]} --paired_eval --dr_scale 1.0 --seed 3000 $MD \
      --sl_residual $(H s1) --residual_path obs --arm_name OBSPATH_s1
  run $O/dry/L0_C0_s1_dr1.0_s3000.json 50 play.py --policy $(varck C0_s1)/model_final.pt --paired_eval --dr_scale 1.0 --seed 3000 $MD \
      --no_residual --arm_name L0_C0_s1
}
stage_link() {  # exp_065의 로컬 구 seed JSON을 서버 배치 이름으로 복사(새 평가 아님). a9x 대각선 = 같은 가중치·seed
  for S in $SEL; do for l in $L0S; do
    mkdir -p $L/grus8/pool $L/hand9/eval $L/gru10/eval $L/a9x/eval
    cp -n $M4/L0_${l}_dr1.0_s$S.json   $L/grus8/pool/L0_${l}_dr1.0_s$S.json
    cp -n $M4/HAND_${l}_dr1.0_s$S.json $L/hand9/eval/HAND_${l}_dr1.0_s$S.json
    cp -n $M4/GRU_${l}_dr1.0_s$S.json  $L/gru10/eval/GRU_${l}_dr1.0_s$S.json
    cp -n $M4/HAND_${l}_dr1.0_s$S.json $L/a9x/eval/RMR_P${l}_R${l}_s$S.json
  done; done
}
stage_m4sel() {  # regr가 실패했을 때만: 구 seed s=1 학습 팔 세 개를 이 실행 사본으로 다시(27회), 그 뒤 link를 덮어쓰기로
  for S in $SEL; do for l in $L0S; do
    pl $L/grus8/pool/L0_${l}_dr1.0_s$S.json   ${CK[$l]} $S 1.0 $MD --no_residual --arm_name L0_$l
    pl $L/hand9/eval/HAND_${l}_dr1.0_s$S.json ${CK[$l]} $S 1.0 $MD --sl_residual $(H $l) --arm_name HAND_$l
    pl $L/gru10/eval/GRU_${l}_dr1.0_s$S.json  ${CK[$l]} $S 1.0 $MD --sl_residual $(G $l) --arm_name GRU_$l
  done; done
}
stage_ckpt() {  # 체크포인트 규칙 근거(03절): 모델 선택용 seed 1000, 250회 간격(28회; s3 = 제외한 학습 seed)
  for l in s1 s2 s3; do for i in 250 500 750 1000 1250 1500 1750 2000; do
    pl $L/train_curves/val/L0_${l}_i${i}_dr1.0_s1000.json $(ckpt $l $i) 1000 1.0 $MD --no_residual --arm_name L0_${l}_i$i; done; done
  for i in 250 500 750 1000; do
    pl $L/train_curves/val/L0_s4_i${i}_dr1.0_s1000.json $(ckpt s4 $i) 1000 1.0 $MD --no_residual --arm_name L0_s4_i$i; done
  # 주의: 서버 val JSON의 --marker_dist 인자는 기록에 없다. 첫 파일의 시나리오 식별값(payload_bc_scale, release_delay)이
  #       paper/data/train_curves/val의 같은 파일과 다르면 $MD 없이 다시 돌린다.
}
stage_selabl() {  # 제거 실험의 구 seed 값(05절 V-C 끝 두 문장, 학습 에피소드 100개): 10팔 × 9 = 90회
  for l in $L0S; do for S in $SEL; do
    local E=$L/abl10/eval c=${CK[$l]}
    pl $E/GATE_${l}_s$S.json       $c $S 1.0 $MD --sl_residual $(H $l) --residual_path gate --arm_name GATE_$l
    pl $E/OBSPATH_${l}_s$S.json    $c $S 1.0 $MD --sl_residual $(H $l) --residual_path obs  --arm_name OBSPATH_$l
    pl $E/DRIFT_g1_${l}_s$S.json   $c $S 1.0 $MD --sl_residual $(A10 $l drift) --arm_name DRIFT_g1_$l
    pl $E/DRIFT_g0.5_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l drift) --sl_gain 0.5 --arm_name DRIFT_g0.5_$l
    pl $E/OBS_${l}_s$S.json        $c $S 1.0 $MD --sl_residual $T/abl9/fit/$l/mlp_obs.pt --arm_name OBS_$l
    for k in 0 1 2; do pl $E/N100_k${k}_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l N100_k$k) --arm_name N100_k${k}_$l; done
    pl $E/N300_${l}_s$S.json       $c $S 1.0 $MD --sl_residual $(A10 $l N300)  --arm_name N300_$l
    pl $E/N1000_${l}_s$S.json      $c $S 1.0 $MD --sl_residual $(A10 $l N1000) --arm_name N1000_$l
  done; done
}
stage_cross() {  # 표 tab:cross(구 seed): 대각선 밖 6칸 18 + 공동 9 + 제외 9 + 미세조정 100회 12 = 48회
  for S in $SEL; do
    for P in $L0S; do for Rr in $L0S; do [ $P = $Rr ] && continue
      pl $L/a9x/eval/RMR_P${P}_R${Rr}_s$S.json ${CK[$P]} $S 1.0 $MD --sl_residual $(H $Rr) --arm_name RMR_P${P}_R$Rr; done; done
    for l in $L0S; do
      pl $L/xfer/eval/POOL_${l}_s$S.json ${CK[$l]} $S 1.0 $MD --sl_residual $T/gru10/fit/pool.pt --arm_name POOL_$l
      pl $L/xfer/eval/LOO_${l}_s$S.json  ${CK[$l]} $S 1.0 $MD --sl_residual $T/gru10/fit/loo_$l.pt --arm_name LOO_$l
    done
    for pr in "s1 s2" "s1 s4" "s2 s1" "s4 s1"; do set -- $pr
      pl $L/xfer/eval/CAL_P$1_R$2_ft100_s$S.json ${CK[$1]} $S 1.0 $MD --sl_residual $T/gru10/cal/P$1_R$2_ft100.pt --arm_name CAL_P$1_R$2_ft100; done
  done
}
VARS="C0_s1 C05_s2 C15_s1 B1_s1 B2_s1 B3_s1 B4a_s1 B4b_s1"
stage_var() {  # 부록 표 tab:variants(구 seed, s=1): 8변형 × (L0, RMR) × 3 = 48회. 평가는 전체 모형(_var10_chain.sh의 B 인자)
  for V in $VARS; do local c=$(varck $V)/model_final.pt D=$L/var10/$V/eval; for S in $SEL; do
    pl $D/L0_${V}_dr1.0_s$S.json  $c $S 1.0 $MD --no_residual --arm_name L0_$V
    pl $D/RMR_${V}_dr1.0_s$S.json $c $S 1.0 $MD --sl_residual $T/var10/$V/rmr.pt --arm_name RMR_$V
  done; done
}
stage_selcond() {  # 05절의 구 seed 인용(26–30 m, s=0, s=1.5·2.5, 돌풍만 τ 1·0.3 s): 6조건 × (L0, 잔차) × 9 = 108회
  for l in $L0S; do local c=${CK[$l]}; for S in $SEL; do
    pl $L/grus8/pool/L0_${l}_R26-30_dr1.0_s$S.json $c $S 1.0 $MF --no_residual --arm_name L0_$l
    pl $L/hand9/eval/HAND_${l}_R26-30_dr1.0_s$S.json $c $S 1.0 $MF --sl_residual $(H $l) --arm_name HAND_$l
    for D in 0 1.5; do
      pl $L/grus8/pool/L0_${l}_dr${D}_s$S.json $c $S $D $MD --no_residual --arm_name L0_$l
      pl $L/hand9/eval/HAND_${l}_dr${D}_s$S.json $c $S $D $MD --sl_residual $(H $l) --arm_name HAND_$l; done
    pl $L/base9/eval/L0_${l}_dr2.5_s$S.json $c $S 2.5 $MD --no_residual --arm_name L0_$l
    pl $L/hand9/eval/HAND_${l}_dr2.5_s$S.json $c $S 2.5 $MD --sl_residual $(H $l) --arm_name HAND_$l
    for C in tau1 tau0.3; do
      pl $L/wind9/eval/L0_${l}_${C}_s$S.json $c $S 1.0 $MD --no_residual --arm_name L0_$l ${W[$C]}
      pl $L/hand9/eval/HAND_${l}_${C}_s$S.json $c $S 1.0 $MD --sl_residual $(H $l) --arm_name HAND_$l ${W[$C]}; done
  done; done
}
stage_selrule() {  # 05절 "규칙 기준선의 중앙값은 \Econf에서도 \Esel과 비슷": T0, T2v1.0 × s 6개 × 3 = 36회(정책 없음)
  for S in $SEL; do for D in 0 0.5 1.0 1.5 2.0 2.5; do
    bd $L/base9/eval/T0_dr${D}_s$S.json $S $D $MD --arm hover
    bd $L/base9/eval/T2v1.0_dr${D}_s$S.json $S $D $MD --arm argmin --pass_speed 1.0
  done; done
}
stage_ema() {  # 선택 재확인(출력 평활을 하지 않는다는 결정; exp_053의 GRU-S α): 3 × 9 = 27회. α = 1.0은 link의 GRU
  for a in 0.1 0.2 0.3; do for l in $L0S; do for S in $SEL; do
    pl $L/abl9/pool/EMA${a}_${l}_dr1.0_s$S.json ${CK[$l]} $S 1.0 $MD --sl_residual $(G $l) --sl_ema $a --arm_name EMA${a}_$l
  done; done; done
}
stage_full() {  # Tier 2: 원고가 인용하지 않는 나머지 칸까지 채워 _stat10_boot.py·ablation_ci.py를 그대로 돌린다(354회)
  for l in $L0S; do local c=${CK[$l]}; for S in $SEL; do
    for D in 0.5 2.0; do pl $L/hand9/eval/HAND_${l}_dr${D}_s$S.json $c $S $D $MD --sl_residual $(H $l) --arm_name HAND_$l; done
    pl $L/grus8/pool/L0_${l}_dr0.5_s$S.json $c $S 0.5 $MD --no_residual --arm_name L0_$l
    pl $L/base9/eval/L0_${l}_dr2.0_s$S.json $c $S 2.0 $MD --no_residual --arm_name L0_$l
    for C in steady realA realB tau10 tau3; do
      pl $L/wind9/eval/L0_${l}_${C}_s$S.json $c $S 1.0 $MD --no_residual --arm_name L0_$l ${W[$C]}
      pl $L/hand9/eval/HAND_${l}_${C}_s$S.json $c $S 1.0 $MD --sl_residual $(H $l) --arm_name HAND_$l ${W[$C]}; done
    for D in 0 0.5 1.5 2.0 2.5; do pl $L/gru10/eval/GRU_${l}_dr${D}_s$S.json $c $S $D $MD --sl_residual $(G $l) --arm_name GRU_$l; done
    pl $L/gru10/eval/GRU_${l}_R26-30_dr1.0_s$S.json $c $S 1.0 $MF --sl_residual $(G $l) --arm_name GRU_$l
    for C in steady realA realB tau10 tau3 tau1 tau0.3; do
      pl $L/gru10/eval/GRU_${l}_${C}_s$S.json $c $S 1.0 $MD --sl_residual $(G $l) --arm_name GRU_$l ${W[$C]}; done
    local E=$L/abl10/eval
    pl $E/NOGI_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l nogi) --arm_name NOGI_$l
    pl $E/H64_${l}_s$S.json  $c $S 1.0 $MD --sl_residual $(A10 $l h64)  --arm_name H64_$l
    pl $E/H256_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l h256) --arm_name H256_$l
    pl $E/SEED1_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l seed1) --arm_name SEED1_$l
    pl $E/SEED2_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l seed2) --arm_name SEED2_$l
    for k in 0 1 2; do pl $E/N30_k${k}_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l N30_k$k) --arm_name N30_k${k}_$l; done
    pl $E/N100u_${l}_s$S.json $c $S 1.0 $MD --sl_residual $(A10 $l N100u) --arm_name N100u_$l
  done; done
  for S in $SEL; do
    bd $L/base9/eval/T0_R26-30_dr1.0_s$S.json $S 1.0 $MF --arm hover
    bd $L/base9/eval/T2v1.0_R26-30_dr1.0_s$S.json $S 1.0 $MF --arm argmin --pass_speed 1.0
    bd $L/base9/eval/T2v1.5_R26-30_dr1.0_s$S.json $S 1.0 $MF --arm argmin --pass_speed 1.5
    for D in 0 0.5 1.0 1.5 2.0 2.5; do bd $L/base9/eval/T2v1.5_dr${D}_s$S.json $S $D $MD --arm argmin --pass_speed 1.5; done
    bd $L/base9/eval/T2v2.5_dr1.0_s$S.json $S 1.0 $MD --arm argmin --pass_speed 2.5
  done
}
stage_conf() {  # 선택: 교차 주입 48 + 학습 환경 변형 48을 확인용 seed에서(L0·잔차 대각선은 m4_fresh/eval 재사용)
  local C=$O/conf; local SAVE=$SEL; SEL=$CONF; local LL=$L; L=$C
  stage_cross; stage_var; SEL=$SAVE; L=$LL
}
stage() { st "STAGE $1 START $(date +%T)"; "stage_$1"; st "STAGE $1 DONE $(date +%T)"; }
case ${1:-} in
  tier1) for g in regr dry link ckpt selabl cross var selcond selrule; do stage $g; done ;;
  "") echo "usage: $0 tier1 | regr | dry | link | m4sel | ckpt | selabl | cross | var | selcond | selrule | ema | full | conf"; exit 1 ;;
  *) stage $1 ;;
esac
st "$1 DONE $(date +%T)"
# 집계(CPU, 실행 뒤):
#   PAPER_DATA=$L ~/yoonho_ws/env_isaaclab/bin/python $REPO/isaac_lab/_stat10_boot.py   (Tier 2까지 필요. 이 스크립트의 서버 값
#       대조 assert(want = 0.345/0.249/0.212/0.489/0.401)는 로컬 값에서 실패하므로 끄는 수정이 먼저 필요 — 사용자 승인 후)
#   ABL_ROOT=$L python $REPO/paper/data/abl_ci/ablation_ci.py                          (L0 경로가 저장소 grus8/pool로 고정 — 같은 수정 필요)
#   xfer/xfer_ci.py, train_curves/extract_train_curves.py(val만)도 입력 경로를 $L로
#   결과는 paper/data/localrepro/sel/ 로 복사(JSON은 pair처럼 압축 가능)
