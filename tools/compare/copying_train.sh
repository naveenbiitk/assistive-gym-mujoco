#!/bin/bash
# The trainings of card 444: tools/compare/copying_train.sh usual|real OUT "seeds" workers. SIM is the Python with MuJoCo 4.2.0, TORCH the one with torch (they may be the same).
# Every training has its own 4,500 people of 470000 to 483499. Plain copying: 3,000 runs of the script. With correction: 1,500 of them, then three times 500 runs in which the network drives.
# Real sizes: every person is a scene of their own that takes long to build, so each of a third as many people is met three times, with another measuring error each time.
# Started again it goes on where it stopped.
set -e
SIZES=$1 OUT=$2 SEEDS=$3 N=$4
export PYTHONPATH=. OMP_NUM_THREADS=1 ASSISTIVE_FRICTION=true
K=1; if [ "$SIZES" = real ]; then export ASSISTIVE_BODY=real; K=3; fi
A=$((1500 / K)) B=$((500 / K))                                         # people for 1,500 and for 500 runs
drive() { $SIM -W ignore -m tools.compare.copying drive --sizes $SIZES --again $K --workers $N "$@"; }
fit() { [ -e "${@: -1}" ] || CUDA_VISIBLE_DEVICES="" $TORCH -W ignore -m tools.compare.copying fit --seed $s --runs "${@:1:$#-1}" --out "${@: -1}"; }
for s in $SEEDS; do
  D=$OUT/s$s; P=$((470000 + 4500 * s)); mkdir -p $D; echo "$(date +%H:%M) training $s"
  drive --out $D/a --people $P-$((P + A - 1))
  fit $D/a $D/half.npz
  drive --out $D/1_driven --people $((P + 3000))-$((P + 3000 + B - 1)) --net $D/half.npz --share 0.5
  fit $D/a $D/1_driven $D/corrected_1.npz
  drive --out $D/2_driven --people $((P + 3500))-$((P + 3500 + B - 1)) --net $D/corrected_1.npz --share 0.25
  fit $D/a $D/1_driven $D/2_driven $D/corrected_2.npz
  drive --out $D/3_driven --people $((P + 4000))-$((P + 4000 + B - 1)) --net $D/corrected_2.npz --share 0
  fit $D/a $D/1_driven $D/2_driven $D/3_driven $D/corrected.npz
  drive --out $D/b --people $((P + 1500))-$((P + 1500 + A - 1))
  fit $D/a $D/b $D/copied.npz
done
