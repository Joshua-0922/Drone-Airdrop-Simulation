#!/bin/bash
# exp_059 tables via _agg_table1.py (asserts the eval seed set). Columns kept: arm | n | delivery % | time | CEP50 | CEP90 | succ@0.5 | dCEP50 vs first arm.
# usage: bash _gru10_agg.sh [grid|cross|pool|cal]...   (default: all)
cd /tmp/rebuild; G=/tmp/gru10/eval
agg() { /workspace/isaaclab/_isaac_sim/python.sh _agg_table1.py "$@" | awk -F'|' 'NR>2{print "|"$2"|"$3"|"$4"|"$5"|"$7"|"$8"|"$10"|"$13"|"}'; }
l0() {  # L0-alone glob of seed $1 for condition $2 (three source directories, wind files share the L0_sN_ naming)
  case $2 in dr2.0|dr2.5) echo "/tmp/base9/eval/L0_$1_$2_s*.json";; dr*|R26*) echo "/tmp/grus8/pool/L0_$1_$2_s*.json";; *) echo "/tmp/wind9/eval/L0_$1_$2_s*.json";; esac; }
j() { local IFS=,; echo "$*"; }
run() { [ ${#SEL[@]} = 0 ] || [[ " ${SEL[*]} " == *" $1 "* ]]; }
SEL=("$@")

if run grid; then
for C in dr0 dr0.5 dr1.0 dr1.5 dr2.0 dr2.5 R26-30_dr1.0 steady realA realB tau10 tau3 tau1 tau0.3; do
  echo "## $C"
  agg "L0=$(j $(l0 s1 $C) $(l0 s2 $C) $(l0 s4 $C))" "GRU=$G/GRU_s?_${C}_s*.json" "RMR=/tmp/hand9/eval/HAND_s?_${C}_s*.json"
  for T in s1 s2 s4; do agg "L0 $T=$(l0 $T $C)" "GRU $T=$G/GRU_${T}_${C}_s*.json" "RMR $T=/tmp/hand9/eval/HAND_${T}_${C}_s*.json"; done
done; fi
if run cross; then
for P in s1 s2 s4; do echo "## cross P=$P"
  agg "L0 $P=$(l0 $P dr1.0)" "GRU R1=$G/GRUX_P${P}_Rs1_s*.json" "GRU R2=$G/GRUX_P${P}_Rs2_s*.json" "GRU R4=$G/GRUX_P${P}_Rs4_s*.json" \
      "RMR R1=/tmp/a9x/eval/RMR_P${P}_Rs1_s*.json" "RMR R2=/tmp/a9x/eval/RMR_P${P}_Rs2_s*.json" "RMR R4=/tmp/a9x/eval/RMR_P${P}_Rs4_s*.json"
done; fi
if run pool; then
echo "## pooled / leave-one-out RMR"
agg "L0=$(j $(l0 s1 dr1.0) $(l0 s2 dr1.0) $(l0 s4 dr1.0))" "RMR own=/tmp/hand9/eval/HAND_s?_dr1.0_s*.json" "RMR pooled=$G/POOL_s?_s*.json" "RMR leave-one-out=$G/LOO_s?_s*.json"
for T in s1 s2 s4; do agg "L0 $T=$(l0 $T dr1.0)" "own $T=/tmp/hand9/eval/HAND_${T}_dr1.0_s*.json" "pooled $T=$G/POOL_${T}_s*.json" "LOO $T=$G/LOO_${T}_s*.json"; done
fi
if run cal; then
for PR in "s1 s2" "s1 s4" "s2 s1" "s4 s1" "s1 s1" "s2 s2" "s4 s4" "s2 s4" "s4 s2"; do set -- $PR; echo "## calibration P=$1 R=$2"
  A=("L0 $1=$(l0 $1 dr1.0)" "own RMR=/tmp/hand9/eval/HAND_$1_dr1.0_s*.json" "uncalibrated=/tmp/a9x/eval/RMR_P$1_R$2_s*.json")
  for K in g m ft; do for N in 10 20 40 100; do ls $G/CAL_P$1_R$2_$K${N}_s5000.json >/dev/null 2>&1 && A+=("$K N$N=$G/CAL_P$1_R$2_$K${N}_s*.json"); done; done
  agg "${A[@]}"
done; fi
