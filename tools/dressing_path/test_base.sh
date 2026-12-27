#!/usr/bin/env bash
# The one test of card 505 (PLAN_BASE.md): bash tools/dressing_path/test_base.sh OUT [workers]. The same command goes on where it stopped.
set -eu
OUT=$(realpath -m "$1"); W=${2:-4}; PY=${PYTHON:-python}; mkdir -p "$OUT"; cd "$(dirname "$0")/../.."
for s in usual real; do $PY -m tools.dressing_path.base_run scan "$OUT/scan_$s.jsonl" $s "$W" 740000-744999 Jaco,Panda; done
for s in usual real; do
  [ -f "$OUT/jobs_$s.json" ] || $PY -m tools.dressing_path.base_run jobs "$OUT/scan_$s.jsonl" "$OUT/jobs_$s.json"
  $PY -m tools.dressing_path.base_run run "$OUT/rows_$s.csv" $s "$W" "$OUT/jobs_$s.json"
done
echo complete
