# The one test of card 432; goes on where it stopped: bash tools/moist_skin/test_sleeves_towel.sh OUTPUT_FOLDER [FOLDER OF CARD 421'S BRANCH, for the cotton sleeve]
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1
N=${WORKERS:-4}; POL=tools/compare/policies
r() { $P -m tools.compare.run --workers $N "$@"; }
for f in 0.65 dry; do
  M=; [ $f = dry ] || M=friction=$f
  R=; [ $f = dry ] || R=1
  r --task "sleeve on" --step 0.005 --people 598300-598399 --more "$M" --methods "way;way, both skins;follows|slow=0.03;follows, both skins|slow=0.03${R:+;rl=$POL/sleeve_on_ppo0.npz|slow=0.03}" --out $O/test_on_$f.csv
  r --task "sleeve off" --people 598400-598499 --more "$M" --methods "script|slow=0.03;script, both skins|slow=0.03;follows|slow=0.03;follows, both skins|slow=0.03${R:+;rl=$POL/sleeve_off_ppo0.npz|slow=0.03}" --out $O/test_off_$f.csv
  export ASSISTIVE_BODY=real                                             # the towel; the new way is the old one on the chest and the lower legs, so it runs over the hips only
  r --task towel --scene final --people 598500-598599 --more "$M" --conds middle --methods "script, both skins" --out $O/test_towel_new_$f.csv
  r --task towel --scene final --people 598500-598599 --more "$M" --methods "script, repaired;follows, looks;follows, looks, both skins" --out $O/test_towel_$f.csv
  r --task towel --scene final --sizes real --people 598600-598649 --more "$M" --conds middle --methods "script, both skins" --out $O/test_real_towel_new_$f.csv
  r --task towel --scene final --sizes real --people 598600-598649 --more "$M" --methods "script, repaired" --out $O/test_real_towel_$f.csv
  unset ASSISTIVE_BODY
  r --task "sleeve on" --step 0.005 --sizes real --people 598600-598649 --more "$M" --methods "way;way, both skins" --out $O/test_real_on_$f.csv
  r --task "sleeve off" --sizes real --start today --people 598600-598649 --more "$M" --methods "script, both skins|slow=0.03" --out $O/test_real_off_$f.csv
done
r --task "sleeve on" --step 0.005 --people 598300-598399 --more friction=0.9 --methods "way, both skins" --out $O/test_on_0.9.csv
r --task "sleeve off" --people 598400-598499 --more friction=0.9 --methods "script, both skins|slow=0.03" --out $O/test_off_0.9.csv
ASSISTIVE_BODY=real r --task towel --scene final --people 598500-598599 --more friction=0.9 --methods "script, both skins" --out $O/test_towel_0.9.csv
$P -m tools.moist_skin.own_arm --people 598600-598649 --sizes real --workers $N --out $O/own_arm_real.csv      # no robot moves: how many arms the real-size body jams against the chest
if [ -n "$2" ]; then                                                     # the cotton sleeve on its half hoop, unchanged (card 421's branch at 1915554)
  O=$(realpath $O); cd $2
  for k in usual real; do $P -m tools.hoop_off.run --kind $k --people 598650-598699 --workers $N --ways "wrist,front=75,clip,wide=auto|keep=1;wrist,front=75,clip,wide=auto,friction=0.65|keep=1" --out $O/test_cotton_$k.csv; done
fi
touch $O/DONE
