#!/usr/bin/env bash
# The one test of card 487 (PLAN_LIMITS.md): bash tools/dressing_path/test_limits.sh OUT [workers]. The same command goes on where it stopped.
set -eu
OUT=$(realpath -m "$1"); W=${2:-4}; PY=${PYTHON:-python}; mkdir -p "$OUT"; cd "$(dirname "$0")/../.."
part() {  # task size first last: first the rule as it was, then the repair for those whom it can change
  local f="$OUT/${1// /_}_$2.csv" j="$OUT/jobs_${1// /_}_$2_$3"
  [ -f "$j.base.json" ] || $PY -m tools.dressing_path.limits_run jobs "$1" "$2" "$3-$4" none "$j.base.json"
  $PY -m tools.dressing_path.limits_run run "$f" "$2" "$W" "$j.base.json"
  [ -f "$j.new.json" ] || $PY -m tools.dressing_path.limits_run jobs "$1" "$2" "$3-$4" "$f" "$j.new.json"
  $PY -m tools.dressing_path.limits_run run "$f" "$2" "$W" "$j.new.json"
}
for a in 692000 692050 692100 692150; do for s in usual real; do part "sleeve on" $s $a $((a + 49)); done; done
for a in 692000 692030; do for s in usual real; do part "sleeve off" $s $a $((a + 29)); done; done
echo complete
