#!/bin/sh
# The one test of card #477 (PLAN.md): 3 gowns, 24 new arms, over the arm and beside it. From the repository's root; goes on where it stopped.
export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1
G='long=1.32|weight=0.141'
F='long=1.32|weight=0.141|friction=0.405|seam=0.13|hole=0.12|askew=159.8|along=3271'
python -m tools.real_pull.run "$1" 100-123 where=on where=beside "where=on|$G" "where=beside|$G" "where=on|$F" "where=beside|$F"
