#!/bin/bash
# The trainings of card 444: tools/compare/copying_train.sh usual|real OUT "seeds" workers. SIM is the Python with MuJoCo 4.2.0, TORCH the one with torch (they may be the same).
# Every training has its own 4,500 people of 470000 to 483499. Plain copying: 3,000 runs of the script. With correction: 1,500 of them, then three times 500 runs in which the network drives.
# Started again it goes on where it stopped.
set -e
SIZES=$1 OUT=$2 SEEDS=$3 N=$4
export PYTHONPATH=. OMP_NUM_THREADS=1 ASSISTIVE_FRICTION=true
[ "$SIZES" = real ] && export ASSISTIVE_BODY=real
drive() { $SIM -W ignore -m tools.compare.copying drive --sizes $SIZES --workers $N "$@"; }
fit() { [ -e "${@: -1}" ] || CUDA_VISIBLE_DEVICES="" $TORCH -W ignore -m tools.compare.copying fit --seed $s --runs "${@:1:$#-1}" --out "${@: -1}"; }
for s in $SEEDS; do
  D=$OUT/s$s; P=$((470000 + 4500 * s)); mkdir -p $D; echo "$(date +%H:%M) training $s"
  drive --out $D/a --people $P-$((P + 1499))
  fit $D/a $D/half.npz
  drive --out $D/1_driven --people $((P + 3000))-$((P + 3499)) --net $D/half.npz --share 0.5
  fit $D/a $D/1_driven $D/corrected_1.npz
  drive --out $D/2_driven --people $((P + 3500))-$((P + 3999)) --net $D/corrected_1.npz --share 0.25
  fit $D/a $D/1_driven $D/2_driven $D/corrected_2.npz
  drive --out $D/3_driven --people $((P + 4000))-$((P + 4499)) --net $D/corrected_2.npz --share 0
  fit $D/a $D/1_driven $D/2_driven $D/3_driven $D/corrected.npz
  drive --out $D/b --people $((P + 1500))-$((P + 2999))
  fit $D/a $D/b $D/copied.npz
done
