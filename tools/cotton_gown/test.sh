#!/bin/bash
# The one test of card 425; people whose rows are there already are not run again. Each person in both bodies, one after the other, so that an early stop leaves equal parts.
R=${1:-tools/cotton_gown/results/test}; P=${PYTHON:-python}; W=${WORKERS:-4}; mkdir -p "$R"
$P -m tools.cotton_gown.run --kind usual,real --people 557000-557039 --out "$R/arms.csv" --ways 'robot=1' --workers $W
$P -m tools.cotton_gown.run --kind usual --people 557000-557011 --out "$R/no_lock.csv" --ways 'robot=1|lock=0' --workers $W
$P -m tools.cotton_gown.results "$R/arms.csv" "$R/no_lock.csv"
