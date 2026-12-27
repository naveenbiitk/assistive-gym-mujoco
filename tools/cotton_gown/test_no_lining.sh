#!/bin/bash
# The one test of card 492 (NO_LINING.md); people whose rows are there already are not run again. The parts that decide the marks come first.
R=${1:-tools/cotton_gown/results/card492/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R"
export ASSISTIVE_CHEST=measured
# 30 people of 557160 to 557279 with an arm of 35 cm or more: the first 30 by number, so that nobody chose them
THICK=557165,557166,557168,557170,557172,557175,557179,557180,557181,557185,557187,557188,557190,557191,557192,557195,557196,557200,557202,557203,557204,557205,557207,557211,557212,557213,557216,557217,557221,557225
run() { mkdir -p "$R/ends_$3"; ENDS="$R/ends_$3" $P -m tools.cotton_gown.run --kind $1 --people $2 --out "$R/$3.csv" --ways 'robot=1|rule=1' --workers $W; }
move() { $P -m tools.cotton_gown.moves --ends "$R/ends_$1" --out "$R/moves_$1.csv" --moves $2 --workers $W; }
run real 557080-557159 new
move new all
run real $THICK thick
move thick all
run usual 557080-557119 usual
move usual all
move new lap,reach,lean
move thick lap,reach,lean
$P -m tools.cotton_gown.larger "$R"/{new,thick,usual}.csv
$P -m tools.cotton_gown.moves --table "$R"/moves_{new,thick,usual}.csv
