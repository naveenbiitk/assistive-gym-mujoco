# The one test of card 454; goes on where it stopped: bash tools/moist_skin/test_low_arms.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1
r() { $P -m tools.compare.run --workers ${WORKERS:-4} --task "sleeve off" --step 0.005 "$@"; }
r --people 660000-660299 --more friction=0.65 --methods "script, both skins|slow=0.03;script, both ends|slow=0.03" --out $O/test_454_0.65.csv
r --people 660000-660299 --methods "script, both skins|slow=0.03;script, both ends|slow=0.03" --out $O/test_454_dry.csv
r --people 660000-660199 --more friction=0.65 --methods "follows, both skins|slow=0.03" --out $O/test_454_simple_0.65.csv
r --people 660000-660199 --methods "follows, both skins|slow=0.03" --out $O/test_454_simple_dry.csv
r --people 660000-660099 --more friction=0.65 --methods "rl=tools/compare/policies/sleeve_off_ppo0.npz|slow=0.03" --out $O/test_454_ppo_0.65.csv
r --people 660000-660099 --more friction=0.9 --methods "script, both ends|slow=0.03" --out $O/test_454_0.9.csv
touch $O/DONE
