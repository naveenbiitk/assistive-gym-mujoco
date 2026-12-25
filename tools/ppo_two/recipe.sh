# The trainings that led to the three policies, in order (card 416). Each line went on until the number of steps given; the numbers of the kept state are in PLAN.md. ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real OMP_NUM_THREADS=1
R() { python tools/friction/friction.py cone=1,impratio=100 tools.compare.rl --threads 1 --epochs 10 --keep 0.8 --gamma 0.995 --tame 0.05 "$@"; }
S() { PYTHONPATH=. python tools/ppo_two/states.py "$@"; }
O=${1:-out}
# towel, from zero: first only 10 N ends a run, then what the task's rule forbids too; the opening of the hands was moved by hand three times. The code changed a little on the way (git log), so a second training
# gives another policy, not this one
R --task towel --out $O/towel8a --steps 151552  --rollout 2048 --batch 256  --gain 5  --loss 3 --open -0.35
S reopen $O/towel8a $O/towel8b --shift 0.5
R --task towel --out $O/towel8b --steps 251904  --rollout 2048 --batch 256  --gain 10 --loss 8
S reopen $O/towel8b $O/towel9 --shift 0.7
R --task towel --out $O/towel9  --steps 301056  --rollout 2048 --batch 256  --gain 10 --loss 8 --strict --on-end 5
S reopen $O/towel9 $O/towel10 --shift -0.3
R --task towel --out $O/towel10 --steps 451000  --rollout 2048 --batch 256  --gain 10 --loss 8 --strict --on-end 5 --brake 0.02 --least 0.15
S reopen $O/towel10 $O/towel11
R --task towel --out $O/towel11 --steps 603136  --rollout 4096 --batch 1024 --gain 10 --loss 8 --strict --on-end 5 --brake 0.1 --least 0.12 --rate 1e-4
# the same on both sides, each step also mirrored, the guess of what is still to come knows the forces
S widen $O/towel11 $O/towel11w; S sides $O/towel11w $O/towel12 --task towel --spread 0.15
R --task towel --out $O/towel12 --steps 1000000 --rollout 4096 --batch 1024 --gain 10 --loss 2 --firm --on-end 10 --brake 0.1 --least 0.1 --rate 1e-4 --knows --press 0.04 --mirror
S reopen $O/towel12 $O/towel13 --spread 0.1
R --task towel --out $O/towel13 --steps 1164000 --rollout 4096 --batch 1024 --gain 10 --loss 3 --strict --on-end 10 --brake 0.1 --least 0.07 --rate 7e-5 --knows --press 0.04 --mirror
# blanket, from the towel's policy at 1.08 M steps
S carry $O/towel13 $O/blanket9 --senses tools/ppo_two/blanket_senses.npy --spread 0.1
R --task blanket --out $O/blanket9 --steps 253952 --rollout 4096 --batch 1024 --gain 10 --loss 3 --strict --on-end 10 --brake 0.1 --least 0.08 --rate 6e-5 --knows --press 0.1 --mirror
# bib, from zero, on its own; never good
R --task bib --out $O/bib4 --steps 200000 --rollout 2048 --batch 256 --gain 5 --loss 3 --firm --on-end 5 --open -0.35 --least 0.15
