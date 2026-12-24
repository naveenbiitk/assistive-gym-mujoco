#!/bin/bash
# The one test of card 393: tools/diffusion/test.sh towel|"sleeve on" NETS OUT [workers]. Blocks of ten people; goes on where it stopped, a finished block is never run again.
export ASSISTIVE_FRICTION=true OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
task=$1; nets=$2; out=$3; short=${task%% *}; [ "$task" = towel ] && export ASSISTIVE_BODY=real
M=script
for s in 0 1 2; do for d in 200 all; do for k in copy diffusion; do M="$M;dp=$nets/${short}_${k}_${d}_s$s.npz"; done; done; M="$M;dp=$nets/${short}_diffusion_200_s$s.npz|clean=1"; done
mkdir -p "$out"
for first in $(seq 513000 10 513090); do
  f="$out/${short}_$first.csv"
  [ -f "$f" ] && continue
  rm -f "$f.part"
  ${PY:-python} tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "$task" --methods "$M" --people $first-$((first + 9)) --workers ${4:-4} --out "$f.part" > /dev/null && mv "$f.part" "$f"
done
