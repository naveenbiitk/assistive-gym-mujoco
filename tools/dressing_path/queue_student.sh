#!/bin/bash
# After queue.sh: trains and tests by STUDENT_PLAN.md if PLAN.md's bar 1 passed. Log: $D/student.log
D=$HOME/research/data/dressing-path; PY=$HOME/research/envs/card215-cuda/bin/python; cd "$(dirname "$0")/../.." || exit 1
exec >> "$D/student.log" 2>&1
[ -n "$(git status --porcelain tools/dressing_path)" ] && { echo "not committed"; touch $D/student_failed; exit 1; }
echo "$(date '+%H:%M:%S') queued at $(git rev-parse --short HEAD)"
until [ -e $D/done ] || [ -e $D/failed ]; do sleep 20; done
[ -e $D/done ] && $PY -m tools.dressing_path.run --gate $D/test.csv || { echo "bar 1 not passed, not training"; touch $D/student_failed; exit 1; }
P=$(grep -m1 '^chosen: ' $D/queue.log | cut -d' ' -f2-); echo "$(date '+%H:%M:%S') start, teacher path: $P"; ok=1
for b in varied one; do
  nice -n 5 $PY -m tools.dressing_path.student train --bodies $b --path "$P" --out $D/student_$b || ok=0
  nice -n 5 $PY -m tools.dressing_path.student test --ckpt $D/student_$b/best.pt --name $b --out $D/student_test.csv || ok=0
  [ $b = varied ] && { nice -n 5 $PY -m tools.dressing_path.student test --ckpt $HOME/research/data/card215/gen14_s1/student_r6.pt --name old --out $D/student_test.csv || ok=0; $PY -m tools.dressing_path.run --summarize $D/student_test.csv; touch $D/student_half; }
done
$PY -m tools.dressing_path.run --summarize $D/student_test.csv
echo "$(date '+%H:%M:%S') end ok=$ok"; [ $ok = 1 ] && touch $D/student_done || touch $D/student_failed
