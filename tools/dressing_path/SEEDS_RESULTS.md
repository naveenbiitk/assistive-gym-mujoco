# Training on 13 bodies helps in every one of five repeats

Hub card #270, plan and bars: `SEEDS_PLAN.md`. MuJoCo **3.17.0**, simulation. Each training tested on the same 900 scenes: 30 people (186000 to 186029), six conditions, five robots.

**Problem before.** The learned dressing policy trained on 13 bodies was much better on changed bodies and postures than the one trained on the usual body only. That was one training run of each; a second run might have come out differently.

**What changed.** Only the repeats: four more trainings of each kind with other training people and another start of the network. Seeds 1 and 2 on the laptop, 3 and 4 on `onboard` (trained on its processor). Seed 0 is the first result.

**Good:** dressed by the benchmark's rule and never above the robot's own contact limit (9 to 64 N, the limits used then).

| Condition, of 150 | 13 bodies, seeds 0 / 1 / 2 / 3 / 4 | middle (lowest to highest) | One body, seeds 0 / 1 / 2 / 3 / 4 | middle (lowest to highest) | 13 bodies better in |
|---|---|---:|---|---:|---:|
| usual body | 111 / 111 / 115 / 104 / 112 | 74 % (69 to 77) | 108 / 110 / 118 / 107 / 113 | 73 % (71 to 79) | 2 of 5 |
| small | 105 / 100 / 96 / 116 / 103 | 69 % (64 to 77) | 85 / 91 / 85 / 89 / 93 | 59 % (57 to 62) | 5 of 5 |
| large | 109 / 100 / 109 / 108 / 98 | 72 % (65 to 73) | 85 / 70 / 74 / 67 / 67 | 47 % (45 to 57) | 5 of 5 |
| arm raised more | 121 / 111 / 115 / 110 / 112 | 75 % (73 to 81) | 46 / 66 / 66 / 52 / 70 | 44 % (31 to 47) | 5 of 5 |
| arm lower | 86 / 80 / 92 / 71 / 81 | 54 % (47 to 61) | 11 / 8 / 10 / 6 / 3 | 5 % (2 to 7) | 5 of 5 |
| elbow bends mid-pull | 85 / 81 / 94 / 78 / 91 | 57 % (52 to 63) | 28 / 18 / 18 / 17 / 5 | 12 % (3 to 19) | 5 of 5 |
| all six, of 900 | 617 / 583 / 621 / 587 / 597 | **66 % (65 to 69)** | 363 / 363 / 371 / 338 / 351 | **40 % (38 to 41)** | 5 of 5 |

| Bar | Result | |
|---|---|---|
| 1. seeds 1 and 2 each better in posture +, large and posture -, p < 0.01 | counted by single runs six of six; counted by people, the stricter way, five of six (large body, seed 1: 17 people better, 5 worse, p = 0.02) | **not passed** |
| 2. usual body: at most 8 of 150 below | +1 and -3 | pass |
| 3. over five seeds better in at least 4 of 5 in each of the three | 5 of 5 in all three | pass |
| 4. all values shown, none left out | above | done |

**What it says.** The gain on changed bodies and postures does not hang on one lucky training: it is there in all five repeats. As the plan asks after a missed bar 1: for the large body the gain is reported as depending on the training seed, 24 to 41 of 150 people more, and for seed 1 not certain when counted by people. On the usual body the two differ by +3, +1, -3, -3 and -1 of 150; that is within the loss we allowed, not a proof that they are equal.

**To know**
- The plan did not say whether pairs are single runs or people; that is why bar 1 is given in both ways and judged by the stricter one.
- Seed 1 with 13 bodies was interrupted once by a stop of two services on the laptop and went on from its saved state; round 4 was trained again.
- In every test the same 8 of 900 scenes have no start pose for the robot. They count as failed.
- All seeds are tested on the same 30 people, so the spread shown is that of the training, not of the people.
- Older simulator version and the robots' own force limits: do not compare these rates with cards #342 to #347 (4.2.0, 10 N for every robot).

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, numbers, bars and sign tests recomputed; its corrections are in this text.

Rows: `results/student_test.csv` (seed 0), `results/seeds/`. Table: `python -m tools.dressing_path.seeds`.

Signed: Claude (Anthropic), on Naveen's laptop
