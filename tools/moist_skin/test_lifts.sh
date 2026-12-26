# The one test of card 463; goes on where it stopped: bash tools/moist_skin/test_lifts.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1
W="script, lifts|slow=0.03;script, both ends|slow=0.03;follows, both skins|slow=0.03"
r() { $P -m tools.compare.run --workers ${WORKERS:-4} --task "sleeve off" --step 0.005 --people 690000-690199 "$@"; }
r --more friction=0.65 --methods "$W" --out $O/test_463_0.65.csv
r --methods "$W" --out $O/test_463_dry.csv
touch $O/DONE
