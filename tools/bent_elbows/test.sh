# The one test of card 524; goes on where it stopped: bash tools/bent_elbows/test.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1 ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured
NEW=$($P -c "from tools.bent_elbows.table import NEW; print(NEW)"); OLD="script, both ends|slow=0.03"; SIMPLE=$($P -c "from tools.bent_elbows.table import SIMPLE; print(SIMPLE)")
HALF=650090-650099,650110-650119,650130-650139; BENT=$HALF,650150-650159,650170-650179,650190-650199      # the two postures with the elbow bent further
r() { $P -W ignore -m tools.bent_elbows.many --workers ${WORKERS:-4} --step 0.0025 "$@" || exit 1; }
r --people $BENT --clear 30 --more friction=0.65 --methods "$NEW;$OLD" --out $O/moist.csv
r --people $BENT --clear 30 --methods "$NEW;$OLD" --out $O/dry.csv
r --people $HALF --clear 30 --more friction=0.65 --methods "$SIMPLE" --out $O/moist_simple.csv
r --people $HALF --clear 30 --methods "$SIMPLE" --out $O/dry_simple.csv
r --people $BENT --only 30 --methods "$NEW;$OLD" --out $O/dry_as_asked.csv
r --people $BENT --only 30 --more friction=0.65 --methods "$NEW;$OLD" --out $O/moist_as_asked.csv
echo done > $O/done
