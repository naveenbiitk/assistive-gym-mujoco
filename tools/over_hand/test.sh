# The one test of card 516; goes on where it stopped: bash tools/over_hand/test.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1 ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured
NEW="script, both ends|slow=0.03"; OLD="script|slow=0.03"
SIMPLE="follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03"; BEFORE="follows|slow=0.03"
r() { $P -W ignore -m tools.over_hand.many --workers ${WORKERS:-4} --step 0.0025 "$@" || exit 1; }
r --people 650000-650079 --clear 30 --methods "$NEW;$OLD;$SIMPLE;$BEFORE" --out $O/dry_off_the_chair.csv
r --people 650000-650079 --only 30 --methods "$NEW;$OLD;$SIMPLE;$BEFORE" --out $O/dry_as_asked.csv
r --people 650000-650079 --clear 30 --more friction=0.65 --methods "$NEW;$OLD;$SIMPLE" --out $O/moist_off_the_chair.csv
ASSISTIVE_CLOTH_SKIN="soft end" r --people 650000-650023 --clear 30 --methods "$NEW" --out $O/dry_soft_end.csv
ASSISTIVE_CLOTH_SKIN=bone r --people 650000-650023 --clear 30 --methods "$NEW" --out $O/dry_bone.csv
echo done > $O/done
