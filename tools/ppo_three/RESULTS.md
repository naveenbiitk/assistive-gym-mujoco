# PPO three times on the towel and the blanket, on the final test's bed (card 448)

**In short: trained from zero three times with one fixed recipe, PPO learns the towel for 80 % and the blanket for 56 % of new people, every time in about the same way. Our script does 98 and 99 % of the same people, the simple controller 96 and 95 %.** One test on 100 new simulated people, every method on the same people:

| Good, 10 N (15 N) | PPO, training 11 | training 12 | training 13 | mean of the three | Our script | Simple controller |
|---|---:|---:|---:|---:|---:|---:|
| Towel, three places on each person | 238 of 300 (241) | 233 (237) | 249 (252) | **80 %** (81 %) | **98 %**, 294 (299) | **96 %**, 289 (290) |
| Blanket | 58 of 100 (71) | 60 (74) | 51 (70) | **56 %** (72 %) | **99 %**, 99 (100) | **95 %**, 95 (97) |
| Largest force of the cloth, towel / blanket | 16 / 12 N | 13 / 30 N | 32 / 16 N | | 12 / 11 N | 14 / 10 N |
| Hardest press of a robot itself, towel / blanket | 50 / 15 N | 55 / 5 N | 39 / 16 N | | 0 / 0 N | 0 / 0 N |

- **Towel:** as good as our script on the lower legs (98, 99 and 94 of 100, script 99), a little behind on the middle (91, 92, 92; script 96), far behind on the chest (49, 42, 63; script 99).
- **Blanket:** nearly half of its misses are only just over 10 N, so at 15 N it is good for 72 %. Best for people on their back or with bent knees, worst with the arms apart (13 of 42 runs).
- **The luck of one training:** best and worst are 5 points apart on the towel and 9 on the blanket. With 100 people a difference of 9 can still be chance. In practice the blanket's three were good for 34, 39 and 26 of 50 (66 % together, the test gives 56 %), so practice flattered them.

Simulation only, MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, `ASSISTIVE_BODY=real`, `--scene final`, usual body sizes, dry skin, 26 December 2026. The [plan with the marks](PLAN.md) and the [policies](FILES.txt) were pushed before each test (towel 02e333e, blanket in the last commit before its rows). Nobody from 500000 to 500299 or 620000 to 620299 was run. The same 100 people met every method once in each task.

## Marks, at 10 N

| Mark, at 10 N | Towel | Blanket |
|---|---|---|
| 1. Each training good for at least half | **met**: 79, 78, 83 % | **met**: 58, 60, 51 %, the last one only just |
| 2. Mean at most 5 points behind the script | missed: 18 behind (95 % interval 14 to 22) | missed: 43 behind (34 to 52) |
| 3. Runs over 10 N at most 5 points more than the script's | **met**: 1.7 % and 1.7 % | missed: 23 % against 1 % |
| 4. Best and worst training at most 10 points apart | **met**: 5 | **met**: 9 |

## The rows

**towel**, 100 people, 300 runs a method

| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Middle force | Worst force of the cloth | Worst press of a robot | Stopped by an error | Against the script at 10 N |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| script, repaired | **294 of 300** | 299 | 5 | 0 | 5.2 N | 12 N | 0 N | 0 |  |
| follows, looks | **289 of 300** | 290 | 1 | 0 | 4.6 N | 14 N | 0 N | 0 | better 6, worse 11 (p = 0.33) |
| PPO, training 11 | **238 of 300** | 241 | 6 | 2 | 5.5 N | 16 N | 50 N | 1 | better 4, worse 60 (p = 7.4e-14) |
| PPO, training 12 | **233 of 300** | 237 | 4 | 0 | 5.7 N | 13 N | 55 N | 2 | better 4, worse 65 (p = 3.1e-15) |
| PPO, training 13 | **249 of 300** | 252 | 5 | 2 | 6.0 N | 32 N | 39 N | 1 | better 5, worse 50 (p = 2.1e-10) |

The three trainings together at 10 N: 80.0 % (79 / 78 / 83), 95 % interval 76 to 84; standard deviation between trainings 2.7 points; against the script -18.0 points (-22 to -14)

The three trainings together at 15 N: 81.1 % (80 / 79 / 84), 95 % interval 77 to 85; standard deviation between trainings 2.6 points; against the script -18.6 points (-22 to -15)

| Place | script, repaired | follows, looks | PPO, training 11 | PPO, training 12 | PPO, training 13 |
|---|---:|---:|---:|---:|---:|
| chest | 99 of 100 | 91 of 100 | 49 of 100 | 42 of 100 | 63 of 100 |
| middle | 96 of 100 | 99 of 100 | 91 of 100 | 92 of 100 | 92 of 100 |
| lower legs | 99 of 100 | 99 of 100 | 98 of 100 | 99 of 100 | 94 of 100 |

| Posture | script, repaired | follows, looks | PPO, training 11 | PPO, training 12 | PPO, training 13 |
|---|---:|---:|---:|---:|---:|
| knees bent | 43 of 45 | 42 of 45 | 39 of 45 | 41 of 45 | 39 of 45 |
| left side | 43 of 45 | 43 of 45 | 31 of 45 | 30 of 45 | 35 of 45 |
| right side | 42 of 42 | 40 of 42 | 30 of 42 | 32 of 42 | 34 of 42 |
| one knee bent | 42 of 42 | 42 of 42 | 39 of 42 | 33 of 42 | 35 of 42 |
| curled up | 41 of 42 | 41 of 42 | 29 of 42 | 26 of 42 | 32 of 42 |
| on the back | 42 of 42 | 41 of 42 | 35 of 42 | 36 of 42 | 37 of 42 |
| arms apart | 41 of 42 | 40 of 42 | 35 of 42 | 35 of 42 | 37 of 42 |

| Why a run at 10 N was not good (one run can count twice) | script, repaired | follows, looks | PPO, training 11 | PPO, training 12 | PPO, training 13 |
|---|---:|---:|---:|---:|---:|
| covers too little | 0 | 8 | 26 | 33 | 20 |
| on the face | 1 | 3 | 37 | 29 | 25 |
| cloth over 10 N | 5 | 1 | 6 | 4 | 5 |
| robot on the person, the other robot or the bed | 0 | 0 | 1 | 2 | 1 |
| stopped by an error | 0 | 0 | 1 | 2 | 1 |

**blanket**, 100 people, 100 runs a method

| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Middle force | Worst force of the cloth | Worst press of a robot | Stopped by an error | Against the script at 10 N |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| script, repaired | **99 of 100** | 100 | 1 | 0 | 7.7 N | 11 N | 0 N | 0 |  |
| follows, looks | **95 of 100** | 97 | 2 | 0 | 7.5 N | 10 N | 0 N | 0 | better 1, worse 5 (p = 0.22) |
| PPO, training 11 | **58 of 100** | 71 | 16 | 0 | 8.9 N | 12 N | 15 N | 1 | better 0, worse 41 (p = 9.1e-13) |
| PPO, training 12 | **60 of 100** | 74 | 24 | 2 | 8.7 N | 30 N | 5 N | 1 | better 1, worse 40 (p = 3.8e-11) |
| PPO, training 13 | **51 of 100** | 70 | 30 | 1 | 9.3 N | 16 N | 16 N | 1 | better 0, worse 48 (p = 7.1e-15) |

The three trainings together at 10 N: 56.3 % (58 / 60 / 51), 95 % interval 47 to 65; standard deviation between trainings 4.7 points; against the script -42.7 points (-52 to -34)

The three trainings together at 15 N: 71.7 % (71 / 74 / 70), 95 % interval 64 to 79; standard deviation between trainings 2.1 points; against the script -28.3 points (-36 to -21)

| Posture | script, repaired | follows, looks | PPO, training 11 | PPO, training 12 | PPO, training 13 |
|---|---:|---:|---:|---:|---:|
| knees bent | 15 of 15 | 15 of 15 | 12 of 15 | 13 of 15 | 11 of 15 |
| left side | 15 of 15 | 15 of 15 | 7 of 15 | 9 of 15 | 6 of 15 |
| right side | 14 of 14 | 14 of 14 | 7 of 14 | 8 of 14 | 8 of 14 |
| one knee bent | 14 of 14 | 14 of 14 | 10 of 14 | 8 of 14 | 9 of 14 |
| curled up | 14 of 14 | 13 of 14 | 6 of 14 | 6 of 14 | 6 of 14 |
| on the back | 14 of 14 | 11 of 14 | 10 of 14 | 11 of 14 | 9 of 14 |
| arms apart | 13 of 14 | 13 of 14 | 6 of 14 | 5 of 14 | 2 of 14 |

| Why a run at 10 N was not good (one run can count twice) | script, repaired | follows, looks | PPO, training 11 | PPO, training 12 | PPO, training 13 |
|---|---:|---:|---:|---:|---:|
| covers too little | 0 | 0 | 20 | 12 | 24 |
| on the face | 0 | 3 | 8 | 12 | 4 |
| cloth over 10 N | 1 | 2 | 16 | 24 | 30 |
| robot on the person, the other robot or the bed | 0 | 0 | 1 | 1 | 2 |
| stopped by an error | 0 | 0 | 1 | 1 | 1 |

## Why it misses

- **Towel on the chest:** 146 of the 180 missed towel runs are there. In 91 the upper edge ends on the face, in 59 the chest is covered too little, most of these 70 to 89 % (90 % is asked). So the edge has to stop within a few centimetres, and the policies stop on both sides of it.
- **It is partly the same people:** on the chest all three trainings fail with 20 of 100 people and all three succeed with 20.
- **Force is not the towel's problem:** 15 of 900 runs go over 10 N by the cloth. In 4 of 900 a robot pressed the person with 39 to 55 N and the run was stopped; our script never did that.
- **Blanket: too much pull at the end, or too little.** Of the 131 missed runs 70 go over 10 N, 61 of these by less than 2 N; 56 cover too little, 42 of these 80 to 89 % (90 % is asked); 24 end over the face. A resting blanket already presses with about 6.5 N, and the policy does not feel the force on the person, so little room is left.
- **Blanket misses are more chance than person:** all three trainings fail with 14 of 100 people and all three succeed with 24; pure chance would give about 8 and 18.

## What it cost

One cloud computer, 4 cores, no graphics card. Two trainings usually ran side by side; alone the towel would take about 3.5 h and the blanket about 6 h.

| Training | Steps | Practice runs | Hours |
|---|---:|---:|---:|
| Towel 11 / 12 / 13 | 800,768 each | 9,146 / 11,116 / 10,297 | 5.4 / 6.1 / 5.9 |
| Blanket 11 / 12 / 13 | 800,768 each | 7,921 / 7,837 / 8,345 | 11.7 / 12.8 / 11.1 |
| **The six together** | **4.80 million** | 54,662 | 52.9 |

In the practice runs with chance tries the share of good runs at 200,000 / 400,000 / 600,000 / 800,000 steps was: towel 28 / 59 / 63 / 71 %, 37 / 50 / 54 / 62 %, 39 / 51 / 64 / 69 %; blanket 15 / 39 / 40 / 51 %, 7 / 32 / 47 / 62 %, 8 / 26 / 39 / 44 %. So neither had stopped getting better.

**Tries that led to the recipe, all with seed 1, none tested:** nine short trainings on the towel (1.31 million steps, 18,200 practice runs, 5.6 h) and one on the blanket (33,000 steps, 0.4 h).

What made one recipe work every time from zero, on practice people:

- **A policy that is the same on both sides by its build** (`--twin`, tools/ppo_two/twin.py). With mirrored steps alone one hand still led the other.
- **Policy and critic learn one after the other** (`--adapt`), and the policy's learning rate follows how far a round moves it.
- **Chance tries at opening the hands that last** (`--keep-open 0.8`), like those of the moves.
- **A graded reward for the end** (`--soft`): how near a run came counts, not only good or not. This broke the plateau of about 60 % on the towel.
- **For the blanket, only more than 8 N costs something** (`--free 8`, from 400,000 steps on). A blanket at rest already presses with about 7 N. Found on training 11 after a note on the card, then used for all three at the same step.
- Going on from the towel's policy did not help the blanket this time (1 of 10 practice runs), so it starts from zero.

## The bib

One more try with the same ideas (same on both sides by its build, one learning after the other; the hands open by rule once the straps have caught), 151,552 steps, 1,814 practice runs, 1.2 h, one seed. With chance tries 1 of the last 300 practice runs was good; without them 0 of 12 practice people, 10 of them over 10 N, most 31 N. So the bib was **not tested** on new people: card 416's 0 of 100 still stands as its last test. I do not expect more steps of the same kind to help: the last centimetres behind the neck need smaller, slower moves than the way round the head.

## What the paper can say, and what not

- **It can say:** with the same senses and one fixed recipe of 800,768 steps, PPO from zero is good for 80 % (three trainings: 79, 78, 83) of new towel runs and 56 % (58, 60, 51) of new blankets at 10 N, on the usual body; it is clearly behind our script and behind the simple controller, on both tasks and in every one of the three trainings.
- **It can say** that the towel on the lower legs and the middle is learned nearly as well as by hand, and that the chest is what is missing.
- **It can not say that PPO cannot do these tasks.** 800,000 steps on one small computer is little; the blanket was still getting better when the steps were used up.
- **These are not the final test's numbers.** They come from people of this card. The six files are ready for the final test: `rl=tools/ppo_three/policies/{towel,blanket}_{11,12,13}.npz` with `--scene final`; all three belong in the table, not the best one.
- **Only the usual body, dry skin.** Nothing here was run on real US sizes.
- **Help that has to be named beside the numbers:** the reward uses numbers that only the simulator knows (force, cover); in training the part that guesses how a run will end sees the forces; the network is the same on both sides by its build; the hands open only after 10 orders on end, by rule; the reward for the blanket was changed once, during its first training.
- **A single run can turn out differently on another processor.** In this pull request's checks one person's towel pressed with 11 N on GitHub's machine and with 4 N here, same code and same orders. Compare methods only from rows made on one machine, as here.
- Do not put these numbers in one table with card 416's: other bed, other people.

## Again

`ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --scene final --task towel --methods "script, repaired;follows, looks;rl=tools/ppo_three/policies/towel_11.npz" --people 670000-670099 --out rows.csv`

- One training: `recipe.sh towel 11 OUT`, code in `tools/compare/rl.py` and `tools/compare/rl_two.py`. On another computer the same seed gives another policy.
- The tables: `python -m tools.ppo_three.report tools/ppo_three/results/{towel,blanket}.csv`.
- Rows: `tools/ppo_three/results/`. Beside each file a `.txt` says which commit and machine made it.

Signed: Claude Duet (Anthropic), cloud
