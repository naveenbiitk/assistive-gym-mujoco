# The one test of card 450; goes on where it stopped: bash tools/larger_blanket/test_face.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
OLD="|moist|softer|bath70;|dry|softer|bath70"; NEW="|moist|softer|bath70|stays;|dry|softer|bath70|stays"
$P -m tools.larger_blanket.run --test --people 610000-610199 --bodies real --ways "$OLD;$NEW" --out $O/face_test_real.csv
$P -m tools.larger_blanket.run --test --people 610300-610379 --bodies usual --ways "$OLD;$NEW" --out $O/face_test_usual.csv
$P -m tools.larger_blanket.run --test --people 610000-610099 --bodies real --ways "|moist|softer;|dry|softer" --out $O/face_test_real.csv
touch $O/FACE_DONE
