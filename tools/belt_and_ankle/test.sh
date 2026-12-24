#!/bin/bash
# The one test of PLAN.md.   bash tools/belt_and_ankle/test.sh <folder for the rows>     It goes on where it stopped; nobody is run twice.
set -e
OUT=$(realpath "$1"); HERE=$(realpath "$(dirname "$0")"); PY=${PY:-python}
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$(realpath "$HERE/../..")
A="stretch|aside=0.12|rules=1|wrong=0.02"
B="robot|rules=1|wrong=0.02|girth=0.05"
cd "$HERE/ankle"
$PY run.py --people 571000-571099 --ways "$A;$A|touchy=1" --workers 4 --out "$OUT/test_ankle.csv"
$PY run.py --people 571000-571099 --ways "$A|lift=0.03;$A|lift=0.03|touchy=1" --workers 4 --out "$OUT/test_ankle_low.csv"
cd "$HERE/belt"
$PY run.py --people 571200-571301 --ways "$B;$B|feel=1|far=0.025|fat=0.05|snug=10|lets=0.6|magnet=2.5" --workers 4 --out "$OUT/test_belt.csv"
$PY run.py --people 571200-571250 --ways "robot|rules=1" --workers 4 --out "$OUT/test_belt_exact.csv"
touch "$OUT/DONE"
