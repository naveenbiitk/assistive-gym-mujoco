# The one test of card 429; goes on where it stopped: bash tools/larger_blanket/test.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
$P -m tools.larger_blanket.run --test --people 587000-587099 --bodies real --ways "|moist|softer;|moist|softer|bath70;|moist|softer|old light;|dry|softer;|dry|softer|bath70" --out $O/test_real.csv
$P -m tools.larger_blanket.run --test --people 587200-587279 --bodies usual --ways "|moist|softer;|moist|softer|bath70;|dry|softer;|dry|softer|bath70" --out $O/test_usual.csv
touch $O/DONE
