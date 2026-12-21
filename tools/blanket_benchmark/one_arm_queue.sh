#!/bin/bash
# ONE_ARM_PLAN.md: baseline look, search, test, with 4 workers. Log: $D/queue.log
D=$HOME/research/data/blanket-path; PY="nice -n 8 $HOME/miniconda3/envs/assistive-mj/bin/python -W ignore"; cd "$(dirname "$0")/../.." || exit 1
exec >> "$D/queue.log" 2>&1
[ -n "$(git status --porcelain)" ] && { echo "not committed"; touch $D/failed; exit 1; }
echo "$(date '+%H:%M:%S') start at $(git rev-parse --short HEAD)"; ok=1; T=tools/blanket_benchmark/one_arm_path.py
$PY $T run --seeds 4000-4011 --paths noop,old --workers 4 --out $D/look.csv || ok=0
$PY $T search --seeds 7000-7005 --generations 5 --population 14 --workers 4 --out $D/found.csv || ok=0
$PY $T run --seeds 8000-8029 --paths noop,old,$D/found.json --workers 4 --out $D/test.csv || ok=0
echo "$(date '+%H:%M:%S') end ok=$ok"; [ $ok = 1 ] && touch $D/done || touch $D/failed
