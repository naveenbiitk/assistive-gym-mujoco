# The one test of card 424; goes on where it stopped: bash tools/base_clear/test.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
$P -m tools.thick_bodies.run --test --task towel --people 555000-555099 --bodies real --ways "|after2;|cut2" --out $O/test_towel_real.csv
$P -m tools.thick_bodies.run --test --task towel --targets chest --people 555000-555099 --bodies real --ways "|bed2;|low2" --out $O/test_chest_parts.csv
$P -m tools.thick_bodies.run --test --task towel --people 555100-555139 --bodies "usual;1.6 shaped" --ways "|after2;|cut2" --out $O/test_towel_times.csv
$P -m tools.thick_bodies.run --test --task blanket --people 555200-555269 --bodies real --ways "|light;|down2" --out $O/test_blanket.csv
touch $O/DONE
