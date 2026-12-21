#!/bin/bash
# Runs PLAN.md: development sweep beside other work (4 workers), choice, then the test once the laptop is free (8 workers). Log: $D/queue.log
D=$HOME/research/data/dressing-path; PY=$HOME/miniconda3/envs/assistive-mj/bin/python; cd "$(dirname "$0")/../.." || exit 1
exec >> "$D/queue.log" 2>&1
[ -n "$(git status --porcelain tools/dressing_path)" ] && { echo "not committed"; touch $D/failed; exit 1; }
echo "$(date '+%H:%M:%S') queued at $(git rev-parse --short HEAD)"
wait_free() {
  free=0      # free: others run at most three busy processes, two looks in a row, 10 s apart. The end of a big batch counts, so that the next one does not slip in first
  while [ $free -lt 2 ]; do
    busy=$(top -bn2 -d 2 -w 200 | awk '/^top/{n++} n==2 && $9+0>50 && $1+0>0' | wc -l)
    [ "$busy" -le 3 ] && free=$((free+1)) || free=0
    sleep 10
  done
  echo "$(date '+%H:%M:%S') laptop free"
}
echo "$(date '+%H:%M:%S') development sweep beside the running batch, 4 workers"
C="nominal,small,large,posture+,posture-,elbow bends mid-pull"; ok=1
nice -n 5 $PY -m tools.dressing_path.run --first 185000 --count 6 --conds "$C" --paths "old,wide,wide slow" --workers 4 --out $D/dev.csv || ok=0
P=$($PY -m tools.dressing_path.run --choose $D/dev.csv); echo "chosen: $P"; $PY -m tools.dressing_path.run --summarize $D/dev.csv
wait_free
[ -n "$P" ] && nice -n 5 $PY -m tools.dressing_path.run --first 186000 --count 50 --conds "$C" --paths "old,$P" --workers 8 --out $D/test.csv || ok=0
$PY -m tools.dressing_path.run --summarize $D/test.csv
echo "$(date '+%H:%M:%S') end ok=$ok"; [ $ok = 1 ] && touch $D/done || touch $D/failed
