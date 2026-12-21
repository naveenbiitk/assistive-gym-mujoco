#!/bin/bash
# Runs PLAN.md as amended: second development look, choice, test, 8 workers. Log: $D/queue.log
D=$HOME/research/data/dressing-path; PY=$HOME/miniconda3/envs/assistive-mj/bin/python; cd "$(dirname "$0")/../.." || exit 1
exec >> "$D/queue.log" 2>&1
[ -n "$(git status --porcelain tools/dressing_path)" ] && { echo "not committed"; touch $D/failed; exit 1; }
echo "$(date '+%H:%M:%S') queued at $(git rev-parse --short HEAD)"
echo "$(date '+%H:%M:%S') second development look"; ok=1
nice -n 5 $PY -m tools.dressing_path.run --first 185010 --count 6 --conds "posture-,elbow bends mid-pull" --paths "old,wide slow,adaptive" --workers 8 --out $D/dev2.csv || ok=0
P=$($PY -m tools.dressing_path.run --choose $D/dev2.csv); echo "chosen: $P"; $PY -m tools.dressing_path.run --summarize $D/dev2.csv
[ -n "$P" ] && nice -n 5 $PY -m tools.dressing_path.run --first 186000 --count 50 --conds "posture-,elbow bends mid-pull,bent half as much,bent 1.5 times as much" --paths "old,$P" --workers 8 --out $D/test.csv || ok=0
nice -n 5 $PY -m tools.dressing_path.run --first 186000 --count 10 --conds "nominal,small,large,posture+" --paths "old,$P" --workers 8 --out $D/test_unbent.csv || ok=0
$PY -m tools.dressing_path.run --summarize $D/test.csv; $PY -m tools.dressing_path.run --summarize $D/test_unbent.csv
echo "$(date '+%H:%M:%S') end ok=$ok"; [ $ok = 1 ] && touch $D/done || touch $D/failed
