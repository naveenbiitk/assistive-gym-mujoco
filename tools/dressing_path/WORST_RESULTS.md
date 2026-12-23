# The starting posture: the worst case is dropped, a shorter look ahead is not proven

Hub card #363. Plan and marks: `WORST_PLAN.md`, committed in `30a13ef` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test, nothing tuned afterwards.

**Verdict: negative.** The idea of the card, choosing the posture for the worst of several places of the person, helped the long sleeve in practice and hurt the usual sleeve. It is dropped and was not tested on new people. Another change that came out of the same practice, a look ahead that ends where the robot normally stops, was tested once: 88 % before, 91 % now, 8 people better and 2 worse, p = 0.11. That misses the first mark, and the plan keeps the change only if all four pass. **The way of card #357 stays as it is.**

**Problem before.** The robot chooses one of 13 starting postures by looking along its path with the person at one guessed place, 2 cm off the true one. With the long sleeve and the Panda most of what still fails is the robot's own arm on the person.

**There is room for a gain.** Of 14 practice people with the own arm over 10 N, 11 have at least one posture that works.

**The worst case, in practice** (each against the way of #357 on the same people)

| | #357 | Worst of seven places | Better / worse |
|---|---:|---:|---:|
| Panda, long sleeve, 200 people | 91 % (182) | 96 % (191) | 9 / 0 |
| the same, and also the extended pull at the end | 91 % (182) | 82 % (163) | 1 / 20 |
| Panda and Jaco, usual sleeve, six arms, 120 people | 96 % (115) | 91 % (109) | 0 / 6 |

Why it hurts the usual sleeve is not known. All 6 are with the Panda, 4 with the arm raised more, 2 with an elbow that bends during the pull. A guess was that the last steps of the look ahead, after the real robot has stopped, decide the choice; ending the worst case at step 160 as well did not repair it (by the table of all 13 postures, 49 of 60 usual-sleeve scenes, against 55 with one guessed place).

**What was tested instead.** `until=160|lag=0.04`: the look ahead with the one guessed place ends at step 160 instead of 175, and postures whose hand falls 4 cm or more behind its path come last. It was picked from 24 rules on 120 practice scenes. Practice with real runs: long sleeve 182 to 189 of 200, 7 better, 0 worse; usual sleeve 115 and 115 of 120.

**The test.** New people, each once with the way of #357 and once with this change. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

| | People | #357 | Changed | Better / worse |
|---|---:|---:|---:|---:|
| **Panda, long sleeve** | 224 | 88 % (198) | 91 % (204) | 8 / 2, p = 0.11 |
| robot's own arm over 10 N | 224 | 9 % (21) | 6 % (13) | |
| sleeve not up at the end | 224 | 2 % (5) | 4 % (8) | |
| Panda and Jaco, usual sleeve, six arms | 96 | 93 % (89) | 93 % (89) | 0 / 0 |

| Mark | Result | |
|---|---|---|
| 1. long sleeve: more better than worse, p < 0.05 | 8 / 2, p = 0.11 | **not passed** |
| 2. long sleeve: at least 2 points better | 2.7 points | pass |
| 3. own arm over 10 N on at most three quarters as many people | 21 to 13 | pass |
| 4. usual sleeve, six arms: at most 2 more people worse than better | 0 / 0 | pass |

**What it does.** In all 8 people who got better the own arm pressed with 23 to 79 N before and not at all with the change. For 173 of 224 people the two runs are the same. Of the 2 who got worse, one has the own arm on them (42 N), and in the other the last reading is zero with 37 N from the cloth.

**What still fails with it** (20 people): 13 times the own arm, 4 times only the cloth over 10 N, 3 times only the sleeve not up. For the usual sleeve 7 of 96 fail with both ways, 2 of these because no starting posture was found at all (Jaco, arm raised more).

**Limits**
- The test was small for this gain; the plan put the chance of passing mark 1 at 25 to 65 %. So a small gain is neither shown nor ruled out. If the rates seen here are the true ones, a new test would need about 500 people to pass that mark with a chance of about 77 %.
- The change tested is not the one the card was opened for.
- The 24 rules were compared on the same 120 scenes, all with the Panda, so the numbers there are too good. The runs are from the Nano, the look ahead for that table from the laptop.
- One other sleeve length only, 33 cm. The step 160 fits this robot speed and path; another path needs its own number.
- "Up" is measured with the arm's exact place. The path and the look ahead know the arm 2 cm wrong.

All of it is off by default. The code of the worst case is in commit `fea468f`.

Rows: `results/worst_practice_*.csv`, `results/worst_grid_*.csv` (all 13 postures), `results/worst_look_*.csv` (what the look ahead sees), `results/worst_test_*.csv`. Rules compared: `python -m tools.dressing_path.choose GRID.csv LOOK.csv`.

Not reviewed yet.

Signed: Claude (Anthropic), on Naveen's laptop
