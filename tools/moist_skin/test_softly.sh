# The one test of card 472; goes on where it stopped: bash tools/moist_skin/test_softly.sh OUTPUT_FOLDER [moist|dry]
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1
W="script, softly|slow=0.03;script, lifts|slow=0.03"; S="gives way, both skins|slow=0.03"
r() { $P -m tools.compare.run --workers ${WORKERS:-4} --task "sleeve off" --step 0.005 "$@"; }
[[ ${2:-moist} = moist ]] && r --people 691000-691399 --more friction=0.65 --methods "$W" --out $O/test_472_0.65.csv && r --people 691000-691199 --more friction=0.65 --methods "$S" --out $O/test_472_simple_0.65.csv
[[ ${2:-dry} = dry ]] && r --people 691000-691399 --methods "$W" --out $O/test_472_dry.csv && r --people 691000-691199 --methods "$S" --out $O/test_472_simple_dry.csv
true
