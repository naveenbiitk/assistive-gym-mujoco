#!/bin/bash
# The one test of card 421; people whose rows are there already are not run again.
R=${1:-tools/hoop_off/results/test}; P=${PYTHON:-python}; mkdir -p "$R"
$P -m tools.hoop_off.run --kind real --people 551000-551099 --out "$R/real.csv" --ways 'wrist,front=75,clip,wide=auto;wrist,front=75|keep=1|thick=0|notice=0|stuck=0'
$P -m tools.hoop_off.run --kind usual --people 551100-551159 --out "$R/told_5cm_wrong.csv" --ways 'wrist,front=75,clip|keep=1|wrong=0.05|notice=0|stuck=0;wrist,front=75,clip|keep=1|wrong=0.05'
$P -m tools.hoop_off.run --kind usual --people 551200-551249 --out "$R/usual.csv" --ways 'wrist,front=75,clip'
