# PPO on the towel, the blanket and the bib (card 416)

**In short: trial and error (PPO) learns the towel in part, the blanket worse, and the bib not at all. It is behind our script in all three tasks, and behind the simple controller too.** One test on 100 new simulated people, every method on the same people:

| Good, 10 N (15 N) | PPO | Our script | Simple controller | Worst force, PPO / script |
|---|---:|---:|---:|---:|
| Towel, all three places | **206 of 300** (211) | 264 of 300 (270) | 244 of 300 (252) | 18 / 23 N |
| &nbsp;&nbsp;on the lower legs | **92 of 100** (92) | 89 of 100 (89) | 84 of 100 (84) |  |
| &nbsp;&nbsp;on the middle | **80 of 100** (84) | 91 of 100 (96) | 89 of 100 (95) |  |
| &nbsp;&nbsp;on the chest | **34 of 100** (35) | 84 of 100 (85) | 71 of 100 (73) |  |
| Blanket | **37 of 100** (48) | 85 of 100 (91) | 65 of 100 (91) | 14 / 27 N |
| Bib | **0 of 100** (0) | 96 of 100 (96) | 100 of 100 (100) | 40 / 9 N |

- **Towel:** on the lower legs PPO does as well as the script (92 and 89 of 100, p = 0.61), on the middle it is a little behind, on the chest far behind.
- **Blanket:** good for 11 of 14 people on their back, for 8 of 43 on their side or curled up.
- **Bib:** the straps come beside the head, sometimes behind the neck, and then the cloth or a hand presses too hard. It never closed them.
- **How hard it presses** is not the main problem: on the towel and the blanket PPO goes over 10 N about as often as the script, and never over 18 N.

Simulation only, MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, `ASSISTIVE_BODY=real`, usual body sizes, dry skin, 25 December 2026. The [plan with the marks](PLAN.md) and the [policies](FILES.txt) were pushed before the test (614c695). Nobody from 500000 to 500299 was run.

## Marks

| Mark, at 10 N | Towel | Blanket | Bib |
|---|---|---|---|
| 1. PPO good for at least half | **met**, 69 % | missed, 37 % | missed, 0 % |
| 2. At most 5 points behind the script | missed, 19 behind | missed, 48 behind | missed, 96 behind |
| 3. Runs over 10 N at most 5 points more than the script's | **met**, 15 against 12 of 300 | missed by one point, 21 against 15 of 100 | missed, 67 against 0 of 100 |

## The rows

**towel**, 100 people

| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Worst force of the cloth | Worst press of a robot | Against the script at 10 N |
|---|---:|---:|---:|---:|---:|---:|---|
| PPO (towel) | **206 of 300** | 211 | 15 | 2 | 18 N | 30 N | better 21, worse 79 (p = 4.3e-09) |
| script | **264 of 300** | 270 | 12 | 6 | 23 N | 0 N |  |
| follows, looks | **244 of 300** | 252 | 17 | 9 | 32 N | 0 N | better 9, worse 29 (p = 0.0017) |

| Place | PPO (towel) | script | follows, looks |
|---|---:|---:|---:|
| chest | 34 of 100 | 84 of 100 | 71 of 100 |
| middle | 80 of 100 | 91 of 100 | 89 of 100 |
| lower legs | 92 of 100 | 89 of 100 | 84 of 100 |

| Posture | PPO (towel) | script | follows, looks |
|---|---:|---:|---:|
| knees bent | 33 of 45 | 40 of 45 | 34 of 45 |
| left side | 23 of 45 | 37 of 45 | 36 of 45 |
| right side | 25 of 42 | 37 of 42 | 38 of 42 |
| one knee bent | 27 of 42 | 40 of 42 | 33 of 42 |
| curled up | 28 of 42 | 37 of 42 | 40 of 42 |
| on the back | 36 of 42 | 38 of 42 | 33 of 42 |
| arms apart | 34 of 42 | 35 of 42 | 30 of 42 |


**blanket**, 100 people

| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Worst force of the cloth | Worst press of a robot | Against the script at 10 N |
|---|---:|---:|---:|---:|---:|---:|---|
| PPO (blanket) | **37 of 100** | 48 | 21 | 0 | 14 N | 0 N | better 3, worse 51 (p = 2.9e-12) |
| follows, looks | **65 of 100** | 91 | 35 | 8 | 26 N | 0 N | better 3, worse 23 (p = 8.8e-05) |
| script | **85 of 100** | 91 | 15 | 8 | 27 N | 0 N |  |

| Posture | PPO (blanket) | follows, looks | script |
|---|---:|---:|---:|
| knees bent | 9 of 15 | 10 of 15 | 15 of 15 |
| left side | 4 of 15 | 8 of 15 | 11 of 15 |
| right side | 2 of 14 | 12 of 14 | 11 of 14 |
| one knee bent | 4 of 14 | 11 of 14 | 12 of 14 |
| curled up | 2 of 14 | 10 of 14 | 10 of 14 |
| on the back | 11 of 14 | 5 of 14 | 13 of 14 |
| arms apart | 5 of 14 | 9 of 14 | 13 of 14 |


**bib**, 100 people

| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Worst force of the cloth | Worst press of a robot | Against the script at 10 N |
|---|---:|---:|---:|---:|---:|---:|---|
| PPO (bib) | **0 of 100** | 0 | 67 | 27 | 40 N | 55 N | better 0, worse 96 (p = 2.5e-29) |
| script | **96 of 100** | 96 | 0 | 0 | 9 N | 0 N |  |
| follows | **100 of 100** | 100 | 0 | 0 | 7 N | 0 N | better 4, worse 0 (p = 0.12) |

| Posture | PPO (bib) | script | follows |
|---|---:|---:|---:|
| leaning right | 0 of 17 | 17 of 17 | 17 of 17 |
| head down | 0 of 17 | 17 of 17 | 17 of 17 |
| upright | 0 of 17 | 17 of 17 | 17 of 17 |
| leaning forward | 0 of 17 | 17 of 17 | 17 of 17 |
| leaning back | 0 of 16 | 15 of 16 | 16 of 16 |
| leaning left | 0 of 16 | 13 of 16 | 16 of 16 |

## Why it misses

- **Towel and blanket: it mostly lets go too early.** Of the 94 missed towel runs 67 cover too little and press nowhere too hard, 15 go over 10 N, 10 end with the towel over the face, 2 with a robot on the person or the bed. Of the 63 missed blankets 42 cover too little (most 70 to 89 % of the body, 90 % is asked), 21 go over 10 N.
- **Letting go later by a fixed amount does not repair it.** With 13 orders on end in place of 10, 32 of 45 practice runs were good against 30; with 17, only 19, because it then pulled too hard.
- **Bib: the last centimetres.** The two magnets have to meet within 8 mm behind the neck. That needs slow, equal moves of a few centimetres, and the chance tries that find the way round the head are about twice as large. With smaller ones, and also when our script brought the hands almost there, at most one practice run in ten was good.

## What it cost

One cloud computer, 4 cores, no graphics card.

| | Trainings started | Practice steps in all | Practice runs | Hours of training | Steps of the tested policy |
|---|---:|---:|---:|---:|---:|
| Towel | 15 | 2.24 million | 29,900 | 11.6 | 1,164,288 (7.5 h) |
| Blanket | 9 | 0.84 million | 11,600 | 11.5 | 253,952 (2.0 h), after 1.08 million on the towel |
| Bib | 12 | 0.81 million | 10,300 | 10.4 | 198,656 (2.6 h) |

Most trainings were stopped early: they did not learn, or I found a fault of my own. Often two ran side by side. The whole computer gives about 80 steps a second on the towel and 35 to 45 on the blanket and the bib.
Saved states were compared on 36 to 45 practice runs (towel), 10 to 28 people (blanket, the last choice among three states) and 12 people (bib). The blanket's 14 of 28 there was partly luck of that choice: the test gives 37 of 100.

What made the difference, on practice people:

- **Chance tries that last** (each keeps 0.8 of the one before) brought the towel to its place three times as fast. Without them the hands stopped before the feet.
- **Letting go only after 10 orders on end.** With one order a single chance try ended the run.
- **Stricter in steps:** first only 10 N ends a practice run, later everything the task's rule forbids. When every touch ended a run from the start, the hands kept away from the person.
- **Left and right exchanged:** every step counts twice, once in the mirror, with a policy that is the same on both sides. With it and another 560,000 steps the towel went from 25 to 33 of 45.
- **The blanket starts from the towel's policy.** The better the towel's policy was on the chest, the better the blanket went, also for people on their side.

## What the paper can say, and what not

- **It can say:** with the same senses, one training of about 1.2 million steps gives a towel policy that is good for 206 of 300 (69 %), as good as our script on the lower legs and far behind it on the chest; it transfers in part to a blanket.
- **It can not say that PPO cannot do these tasks.** One training led to each number, on one small computer, and the blanket was still getting better slowly when time was up. The rule for the final test is three trainings for every learned method, all reported.
- **It is not the number for the final table yet.** The final test uses a newer bed (`--scene final`, card 433: the mattress gives way, the robots stand 6 cm clear, the bed goes down for high bodies, the chest's towel is cut out at the neck). These policies learned on the older bed. I looked at what that does on 35 practice people, with a trial merge of this branch and `card-389-final` that is not on GitHub (these are not test numbers, and some of these people were used to choose the policies). The towel is good for 54 of 105 runs (chest 12, middle 18, lower legs 24 of 35 each), the script for 99, the simple controller for 86. The blanket is good for 17 of 35 people, the script for 35, the simple controller for 33. So the distance to the script stays or grows, and the training has to go on in the new bed.
- **Help that has to be named beside the number:** the reward uses numbers that only the simulator knows (force, cover); in training the part that guesses how a run will end sees the forces; left and right are exchanged. For the bib, eight of the twelve trainings also began most practice runs part of the way along our script's path. That did not help, and those policies are not tested.

**A correction to the plan:** it says that the policy never senses a force. It does feel the pull at its own two hands, like the taught network of card 401 and the simple controller `gives way`. It does not feel the force on the person.

## Again

`ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task towel --methods "script;follows, looks;rl=tools/ppo_two/policies/towel.npz" --people 544000-544099 --out rows.csv`

- The trainings: [recipe.sh](recipe.sh), code in `tools/compare/rl.py` and `tools/compare/rl_two.py`. A second training gives another policy.
- The tables: `python -m tools.ppo_two.report tools/ppo_two/results/{towel,blanket,bib}.csv`. Practice looks: `tools.ppo_two.look`.
- Rows: `tools/ppo_two/results/` (`practice_new_bed_*` are the practice runs on the newer bed). Beside each file a `.txt` says which commit and machine made it.
