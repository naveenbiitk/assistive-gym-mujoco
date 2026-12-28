#!/bin/bash
# The one test of card 527 (PLAN.md); people whose rows are there already are not run again
R=${1:-tools/gown_final/results/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R"
export ASSISTIVE_CHEST=measured
# 16 more people with an arm of 35 cm or more: the first of 566040 and on by number, so that nobody chose them
THICK=566040,566041,566042,566046,566049,566050,566052,566055,566058,566059,566067,566077,566080,566081,566082,566085
run() { mkdir -p "$R/ends_$1"; ENDS="$R/ends_$1" $P -m tools.finer_mesh.run --kind real --people $2 --out "$R/$1.csv" --ways 'robot=1|rule=1|mesh=2|skin=arm|tol=1e-6' --workers $W; }
run adults 566000-566039
run thick $THICK
$P -m tools.gown_final.marks "$R" --ends "$R/ends_adults" "$R/ends_thick"
