#!/bin/bash
# The one test of card 457 (LARGER.md); people whose rows are there already are not run again. The parts that decide the marks come first.
R=${1:-tools/cotton_gown/results/card457/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R"
export ASSISTIVE_CHEST=measured
# 40 people of 557280 to 557399 with an arm of 35 cm or more: the first 40 by number, so that nobody chose them
THICK=557281-557284,557289,557290,557294,557298,557300,557301,557303-557305,557307,557309,557310,557315-557317,557319,557323,557324,557328,557330,557333,557334,557337-557339,557341,557348,557349,557351,557352,557361-557364,557368,557370
run() { $P -m tools.cotton_gown.run --kind $1 --people $2 --out "$R/$3.csv" --ways "$4" --workers $W; }
run real 557040-557079 new 'robot=1|large=1'
run real $THICK thick 'robot=1|large=1'
run real 557040-557079 before 'robot=1'
run usual 557040-557079 usual 'robot=1|large=1'
run real 557040-557079 new_all 'robot=1|large=1|by=0|by_lock=0'
run usual 557040-557079 usual_before 'robot=1'
$P -m tools.cotton_gown.larger "$R"/{new,thick,before,usual,new_all,usual_before}.csv
