#!/bin/bash
# The one test of card 511 (PLAN.md); people whose rows are there already are not run again
R=${1:-tools/one_way/results/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R/ends"
export ASSISTIVE_CHEST=measured
A='robot=1|rule=1|mesh=2|skin=shared|tol=1e-6'; B='robot=1|large=1|lining=0|mesh=2|skin=shared|tol=1e-6'
who() { $P -c "from tools.one_way.marks import thin; print(','.join(map(str, thin()[$1:$2])))"; }
run() { ENDS="$R/ends" $P -m tools.finer_mesh.run --kind real --people $1 --out "$R/test.csv" --ways "$A;$B" --workers $W; }
run $(who 0 40)
$P -m tools.one_way.marks "$R"
if $P -m tools.one_way.marks "$R" | grep -q 'after 40 people: go on'; then run $(who 40 80); fi
mkdir -p "$R/ends_gentler"; for f in "$R"/ends/*large*.npz; do ln -sf "$(realpath "$f")" "$R/ends_gentler/"; done
$P -m tools.one_way.moves --ends "$R/ends_gentler" --out "$R/moves.csv" --moves all --workers $W
$P -m tools.one_way.marks "$R"
