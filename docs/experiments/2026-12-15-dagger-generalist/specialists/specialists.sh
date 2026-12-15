#!/bin/bash
# Card 215: one network per pair, same per-pair budget as gen14_s0. 6 workers (the laptop ran out of memory on
# 2026-12-15 03:13-03:53 with 10+10 workers, a test run, another agent's 4 trainers and desktop apps).
cd "$(dirname "$0")/../.."
for P in FeedingSawyer DressingPR2 ScratchItchPanda ArmManipulationBaxter; do
  [ -f runs/distill/spec_$P/test_episodes.csv ] && continue
  nice -n 5 ~/research/envs/card215-cuda/bin/python tools/distill_dagger.py --pairs $P --out runs/distill/spec_$P \
    --rounds 8 --teacher-eps 150 --eps 80 --width 1024 --depth 6 --batch 2048 --workers 6 --train-threads 4 \
    > runs/distill/spec_$P.stdout 2>&1
done
echo ALL_DONE >> runs/distill/specialists.done
