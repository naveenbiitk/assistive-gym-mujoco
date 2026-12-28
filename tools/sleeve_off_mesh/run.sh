# All runs of card 528, one part or all; goes on where it stopped: bash tools/sleeve_off_mesh/run.sh OUTPUT_FOLDER [PART ...]
O=$1; shift; P=${PYTHON:-python}; mkdir -p $O; export ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1 ASSISTIVE_CLOTH_SKIN='arm, shared' ASSISTIVE_WRIST=measured
OURS="script, both ends|slow=0.03"; SIMPLE="follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03"
PPO=$(for i in 0 1 2; do printf ";rl=tools/compare/policies/sleeve_off_ppo$i.npz|slow=0.03"; done); ALL="$OURS;$SIMPLE$PPO"
MANY=650000-650039; BENT=650090-650099,650110-650119,650130-650133       # all four postures; card 524's people with the elbow bent further
r() { $P -W ignore -m tools.sleeve_off_mesh.many --workers ${WORKERS:-4} --clear 30 "$@" || exit 1; }
old() { ASSISTIVE_CLOTH_SKIN=arm r "$@"; }                                 # card #513's contact as it was, before the plan's change
fine() { ASSISTIVE_CLOTH_MESH=2 ASSISTIVE_GRAB=bar r --step 0.00125 "$@"; }
started() { $P -m tools.sleeve_off_mesh.table --started $O/dry_today.csv; }      # who has no sleeve on at the start counts for nobody, so the dear parts leave them out
later() { echo "$ALL" | sed "s/;/|later=$1;/g; s/\$/|later=$1/"; }
part() { case $1 in
  dry_today) old --step 0.0025 --people $MANY --methods "$ALL" --out $O/$1.csv ;;
  dry_fine) ASSISTIVE_CLOTH_MESH=2 old --step 0.00125 --people $(started) --methods "$ALL" --out $O/$1.csv ;;
  shared_today) r --step 0.0025 --people $(started) --methods "$ALL" --out $O/$1.csv ;;
  shared_fine) fine --people $(started) --methods "$ALL" --out $O/$1.csv ;;
  shared_half_step) r --step 0.00125 --people $(started) --methods "$ALL" --out $O/$1.csv ;;
  shared_third) ASSISTIVE_CLOTH_MESH=3 ASSISTIVE_GRAB=bar r --step 0.000833333 --people $($P -m tools.sleeve_off_mesh.table --hardest $O/shared_fine.csv) --methods "$ALL" --out $O/$1.csv ;;
  shared_moist_today) r --step 0.0025 --people $(started) --more friction=0.65 --methods "$OURS$PPO" --out $O/$1.csv ;;
  shared_moist_fine) fine --people $(started) --more friction=0.65 --methods "$OURS$PPO" --out $O/$1.csv ;;
  shared_bent_today) r --step 0.0025 --people $BENT --methods "$OURS$PPO" --out $O/$1.csv ;;
  shared_bent_fine) fine --people $BENT --methods "$OURS$PPO" --out $O/$1.csv ;;
  shared_later) r --step 0.0025 --people $(started) --methods "$(later 0.3);$(later 0.6)" --out $O/$1.csv ;;
  *) echo "no part $1"; exit 1 ;;
esac; }
for x in ${@:-dry_today dry_fine shared_today shared_fine shared_half_step shared_third shared_moist_today shared_moist_fine shared_bent_today shared_bent_fine shared_later}; do part $x; done
