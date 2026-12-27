#!/bin/bash
# The one test of card 469 (ROBOTS.md); people whose rows are there already are not run again. The part that decides the marks comes first.
R=${1:-tools/limp_gown/results/card469/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R"
run() { $P -m tools.limp_gown.run --ways "$2" --people $3 --out "$R/$1.csv" --workers $W; }
run firm 'robot=1|card469=1|g_firm=0.995|g_tol=1e-6' 583060-583119
run today 'robot=1|card469=1' 583060-583119
run card442_firm 'robot=1|card442=1|g_firm=0.995|g_tol=1e-6' 583060-583079
$P -m tools.limp_gown.run --table "$R"/{firm,today,card442_firm}.csv
