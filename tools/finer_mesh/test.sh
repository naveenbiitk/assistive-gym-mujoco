#!/bin/bash
# The one test of card 508 (PLAN.md); people whose rows are there already are not run again
R=${1:-tools/finer_mesh/results/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R"
export ASSISTIVE_CHEST=measured
run() { $P -m tools.finer_mesh.run --kind real --people $1 --out "$R/$2.csv" --ways "$3" --workers $W; }
run 558000-558039 coarse 'robot=1|rule=1'
run 558000-558011 four 'robot=1|rule=1|mesh=2'
run 558000-558011 nine 'robot=1|rule=1|mesh=3|tol=1e-6'
run 558012-558039 four 'robot=1|rule=1|mesh=2'
$P -m tools.finer_mesh.marks "$R"
