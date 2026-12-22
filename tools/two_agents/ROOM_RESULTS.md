# Step 1: is there room when the person's arm moves too? (card #314)

64 practice people (305000-305063), eight sleeves, 4,480 runs, laptop, no errors. Rows: `results/room.csv`; table: `python -m tools.two_agents.room --summarize tools/two_agents/results/room.csv`. Rule and reading order: `PLAN.md`.

**Verdict: the mark is missed. A movement chosen beforehand and made the same way by everybody does not help beyond today's robot, which already asks for a raised arm when it is low.** The mark asked for 4 more of the 64 people; the arm brought 3.

| Who moves otherwise | Success with the plan that was best for the other 63 people | better / worse than today | Too hard | The person moves | All 23 plans together |
|---|---:|---:|---:|---:|---:|
| Nobody (today's robot) | 59 % (38) | | 14 % (9) | 8 degrees | |
| Robot | 69 % (44) | 11 / 5, p = 0.21 | 17 % (11) | 8 degrees | 56 % |
| Arm | 64 % (41) | 10 / 7, p = 0.63 | 17 % (11) | 42 degrees | 60 % |
| Both | 39 % (25) | 4 / 17, p = 0.007 | 22 % (14) | 78 degrees | 53 % |

- **Moving both without watching each other is worse**, not better.
- **Different people need different movements.** Of the 26 people whom today's robot fails, 20 succeed with at least one of the 23 arm plans, and 12 with at least 8 of them. The first number flatters: with 23 tries some succeed by luck.
- The arm was held back by more than 10 degrees in 126 of 2,944 runs (4 %).

**What follows.** The plan allows one change of the motions, then stop. The change: the movement is no longer fixed beforehand but answers what happens (the force rises, the sleeve stops on the forearm). Dot's 40 people (dot-tasks PR 83) point the same way: raising a low arm once is as good as a whole arm movement (88 and 85 %).

## Why the reacting movement was not run

Before spending 2,000 runs on it: can anybody see early enough that a run goes wrong? Today's robot, the same 64 people, everything seen exactly (`signs.py`, `results/signs.txt`).

- **Too hard (9 people):** the force jumps. From a quarter of the limit to the limit takes 0.2 s or less for 5 of the 9 and 1 s or more for 4. A person needs 0.4 to 1.2 s. The alarm would also ring for 11 of the 38 people who are dressed well.
- **Missed (17 people):** in 16 the sleeve never gets onto the upper arm. Force and the place of the cuff look almost the same as in good runs (0.40 to 0.68, where 0.5 is no information).

So moving the arm in answer to these signs has little to work with, and the movement part of this card **stops here**. This is a judgement from 26 failed runs, not a test.

**What is left of the idea:** the person knows what the robot cannot see, that the sleeve missed the elbow. They can say so, hold the arm differently, and the robot tries again: card #316.

**Limits.** Practice people, arm and sleeve known exactly, one draw of random plans.

Signed: Claude (Anthropic), on Naveen's laptop
