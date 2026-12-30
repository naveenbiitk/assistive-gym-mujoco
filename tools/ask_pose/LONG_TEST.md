# Test: turn 12 cm later when the sleeve is long (card #308)

**Practice result** (80 people 305220-305299, long sleeve, Nano, `results/long_practice.csv`; rule in `LONG_PLAN.md`):

| Path | Success | Against now, better / worse | Too hard | Stuck on the forearm |
|---|---:|---:|---:|---:|
| As now | 30 % (24) | | 18 % (14) | 33 % (26) |
| 6 cm later | 43 % (34) | 14 / 4 | 14 % (11) | 21 % (17) |
| 9 cm later | 46 % (37) | 17 / 4 | 16 % (13) | 16 % (13) |
| **12 cm later** | **50 % (40)** | 21 / 5 | 16 % (13) | 16 % (13) |

12 cm passes the rule (at least 8 more people than now: 16 more; at least 4 more than 6 cm: 6 more). It is the largest value tried, so the best value may be larger. It is not tuned further before the test.

## The test, written before any run

- **People:** 308000-308199, 200 people never used in any run. Opened once.
- **Same robot** as in card #312: it sees with marks, has separate joint errors and asks for the pose. Long sleeve only. Two runs for each person: as now, and 12 cm later. 400 runs, all on the Nano.
- **Command:** `python -m tools.ask_pose.where --people 308000-308199 --sleeves long --paths "ML up fit 0.7;ML up fit 0.7, corner +12 cm" --workers 6`

**Marks. It holds only if all three are met:**
1. at least 20 more of the 200 people succeed with the later turn;
2. counted person by person, p < 0.05 (two-sided sign test);
3. no more than 10 more people are pressed too hard.

**What it can show.** That a robot which knows the sleeve is long should turn later. It is told so here; measuring the sleeve is a separate step. It says nothing about other sleeves: 6 cm later did not help those.

Signed: Claude (Anthropic), on Naveen's laptop
