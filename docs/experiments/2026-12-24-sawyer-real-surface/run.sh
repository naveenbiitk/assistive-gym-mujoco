#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
repo="${1:?repo}"; first="${2:-164000}"; count="${3:-32}"; py="${PYTHON:-python3}"
export ASSISTIVE_BODY=real OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="$PWD/adapted:$repo"
sha256sum -c design.sha256
timeout 420 "$py" evaluate.py --first "$first" --count "$count" --out "baseline-$first.csv" > "baseline-$first.log" 2>&1 &
a=$!
timeout 420 "$py" evaluate.py --candidate --first "$first" --count "$count" --out "surface-$first.csv" > "surface-$first.log" 2>&1 &
b=$!
trap 'kill "$a" "$b" 2>/dev/null || true' INT TERM EXIT
wait "$a"; wait "$b"
