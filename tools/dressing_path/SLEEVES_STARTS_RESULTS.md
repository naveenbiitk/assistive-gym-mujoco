# Eight kinds of sleeve with the chosen starting posture: 84 to 95 %

Hub card #355. Plan and marks: `SLEEVES_STARTS_PLAN.md`, committed in `f7f6223` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test, nothing tuned.

**Problem before.** With unusual sleeves the Panda's own arm often pressed on the person. The starting posture that repaired this (#350) had been tested with the usual sleeve only.

**What changed.** Before it starts, the robot looks along its path from up to 13 starting postures and takes the one with the most room between its arm and the person, estimated at points along the path (more than 15 cm counts as 15). Nothing else.

**Correction (found in card #357).** The robot judges the room along an approximate path that is often incomplete: the look ahead moved the joints by the whole asked step at once, while the servos make about 0.3 of it. The measured results stay as they are.

**How it works now.** 320 new people, Panda and Jaco in turn, 40 people for each kind of sleeve, the same person with and without. Good: the sleeve's middle at least 60 % up the upper arm, by the whole ring, and never above 10 N on the person.

| | People | Before | Now | Better / worse |
|---|---:|---:|---:|---:|
| **All** | 320 | 84 % (269) | **95 % (303)** | 37 / 3, p = 2e-8 |
| Panda | 160 | 72 % (115) | **93 % (149)** | 36 / 2 |
| Jaco | 160 | 96 % (154) | 96 % (154) | 1 / 1 |

| Sleeve, 40 people each | Before | Now | Better / worse |
|---|---:|---:|---:|
| usual | 90 % (36) | 100 % (40) | 4 / 0 |
| slippery | 92 % (37) | 100 % (40) | 3 / 0 |
| rough | 95 % (38) | 100 % (40) | 2 / 0 |
| stiff | 80 % (32) | 100 % (40) | 8 / 0 |
| heavy | 90 % (36) | 98 % (39) | 3 / 0 |
| wide | 85 % (34) | 92 % (37) | 3 / 0 |
| narrow | 75 % (30) | 88 % (35) | 5 / 0 |
| long | 65 % (26) | 80 % (32) | 9 / 3 |

| Mark | Result | |
|---|---|---|
| 1. all together at least 5 points better, p < 0.01 | 10.6 points, p = 2e-8 | pass |
| 2. Panda at least 85 % good | 93 % | pass |
| 3. long sleeve at least 80 % good | 80 % (32 of 40) | pass, exactly on the mark |
| 4. no kind of sleeve more than 2 of its 40 people worse | long sleeve: 3 worse (and 9 better) | **not passed** |

**What still fails** (17 people, 51 before), force counted first: the robot's own arm over 10 N 4 times (38 before), the cloth 3 times (3), the sleeve not far enough up without too much force 8 times (8), no starting place for the arm twice (2).

**The weak spot** is the long sleeve with the Panda: 7 to 13 of 20 (35 to 65 %). With the Jaco it is 19 of 20 both times.

**Limits**
- Usual body and arm only. Unusual arms were tested with the usual sleeve (#351), not both together.
- 40 people for each sleeve: single sleeves show a direction, only the sum is firm.
- The robot knows where the person's arm and trunk are.
- Person 433126 reaches exactly 0.600 in the rounded rows, with both ways, and is counted as good.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/sleeves_starts_test.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
