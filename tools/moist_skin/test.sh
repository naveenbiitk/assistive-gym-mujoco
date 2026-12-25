# The one test of card 415; goes on where it stopped: bash tools/moist_skin/test.sh OUTPUT_FOLDER
O=$1; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
$P -m tools.thick_bodies.run --test --task bib --people 563000-563099 --bodies usual --ways "|moist;|moist|higher;|dry;|dry|higher;|wet|higher;simple|moist" --out $O/test_bib.csv
$P -m tools.thick_bodies.run --test --task blanket --people 563200-563299 --bodies usual --ways "|moist;|moist|softer;|dry;|dry|softer;|moist|lies;|wet|softer;simple|moist" --out $O/test_blanket.csv
$P -m tools.thick_bodies.run --test --task bib --people 563100-563149 --bodies real --ways "|moist;|moist|higher;|dry;|dry|higher" --out $O/test_bib_real.csv
touch $O/DONE
