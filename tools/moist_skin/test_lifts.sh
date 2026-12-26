# The one test of card 463; goes on where it stopped: bash tools/moist_skin/test_lifts.sh OUTPUT_FOLDER [moist|dry|rest]
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1
W="script, lifts|slow=0.03;script, both ends|slow=0.03;gives way, both skins|slow=0.03"; S="follows, both skins|slow=0.03"
r() { $P -m tools.compare.run --workers ${WORKERS:-4} --task "sleeve off" "$@"; }
[[ ${2:-moist} = moist ]] && r --step 0.005 --people 690000-690199 --more friction=0.65 --methods "$W" --out $O/test_463_0.65.csv
[[ ${2:-dry} = dry ]] && r --step 0.005 --people 690000-690199 --methods "$W" --out $O/test_463_dry.csv
[[ ${2:-rest} = rest ]] && r --step 0.005 --people 690000-690099 --more friction=0.65 --methods "$S" --out $O/test_463_simple_0.65.csv && r --step 0.005 --people 690000-690099 --methods "$S" --out $O/test_463_simple_dry.csv &&
  r --step 0.0025 --people 690000-690039 --more friction=0.65 --methods "$W" --out $O/test_463_step_0.0025.csv
true
