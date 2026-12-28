# The one test of card 524; goes on where it stopped: bash tools/bent_elbows/test.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1 ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured
NEW=$($P -c "from tools.bent_elbows.table import NEW; print(NEW)"); OLD="script, both ends|slow=0.03"
FEW=650090-650099,650110-650119,650130-650133; ALL=$FEW,650134-650139,650150-650159      # the two postures with the elbow bent further
r() { $P -W ignore -m tools.bent_elbows.many --workers ${WORKERS:-4} "$@" || exit 1; }
today() { r --step 0.0025 "$@"; }                                          # today's mesh and step
half() { r --step 0.00125 "$@"; }                                          # today's mesh, half the step
fine() { ASSISTIVE_CLOTH_MESH=2 r --step 0.00125 "$@"; }                   # every side of a triangle cut in two, which needs half the step (card #518)
today --people $ALL --clear 30 --more friction=0.65 --methods "$OLD;$NEW" --out $O/moist_today.csv
today --people $ALL --clear 30 --methods "$OLD;$NEW" --out $O/dry_today.csv
half --people $FEW --clear 30 --more friction=0.65 --methods "$OLD" --out $O/moist_half_step.csv
fine --people $FEW --clear 30 --more friction=0.65 --methods "$OLD;$NEW" --out $O/moist_fine.csv
fine --people $FEW --clear 30 --methods "$OLD" --out $O/dry_fine.csv
today --people $ALL --only 30 --methods "$OLD;$NEW" --out $O/dry_as_asked.csv
echo done > $O/done
