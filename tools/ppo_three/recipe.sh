# One training of card 448, from zero: recipe.sh TASK SEED OUT   (TASK towel or blanket; the card's three have the seeds 11, 12, 13). 4 processes, 4 cores: towel about 3.5 h, blanket about 6 h when nothing else runs.
# The parts only change what is written in them; a part goes on from the state in OUT. In the card each part ran in pieces of 50,000 steps, because the simulation keeps about 4 MB of memory a run.
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real OMP_NUM_THREADS=1
R() { python tools/friction/friction.py cone=1,impratio=100 tools.compare.rl --task $TASK --scene final --seed $SEED --out $OUT --workers 4 --threads 2 --epochs 10 --batch 256 --keep 0.8 --keep-open 0.8 --gamma 0.995 --tame 0.05 \
      --gain 10 --loss 2 --soft --on-end 10 --open -0.3 --knows --twin --adapt --rate 3e-4 --save 20000 "$@"; }
TASK=$1 SEED=$2 OUT=$3
[ $TASK = blanket ] && FREE="--free 8"                                  # a blanket at rest already presses with about 7 N. Found while the first blanket training ran: so for all three from 400,000 steps on
R --steps 60000  --rollout 2048 --press 0.02        --least 0.1  --brake 0.1              &&
R --steps 300000 --rollout 2048 --press 0.04 --firm --least 0.1  --brake 0.1              &&
R --steps 400000 --rollout 4096 --press 0.04 --firm --least 0.05 --brake 0.08 --most 0.2  &&
R --steps 600000 --rollout 4096 --press 0.04 --firm --least 0.05 --brake 0.08 --most 0.2 $FREE  &&
R --steps 800000 --rollout 4096 --press 0.04 --firm --least 0.05 --brake 0.08 --most 0.12 $FREE
