# Towel on the body with real legs: works as well as on the tubes (card 378)

Plan and marks: `REAL_BODY_PLAN.md`, committed before the test. 70 new people (8000 to 8069), three body parts each, MuJoCo 4.2.0, simulation, Nano, true cloth friction (elliptic cone, `impratio` 100), cloth on the mattress 1.0. Rows: `results/real_body_test.csv` (real legs), `results/real_body_test_tubes.csv` (tubes).

**Problem before.** With the old frictions the towel script was worse on the body with real legs: 87 % (91) against 96 % (101) of 105 runs.

**What changed.** Nothing in the script. Only the two corrected frictions.

**How it works now: positive, all four marks met.** Good means: at least 90 % of the body part covered after letting go, head free, at most 10 N on the person.

| | Real legs | Tubes |
|---|---:|---:|
| **All** | **86 % (181 of 210)** | 89 % (187) |
| Chest | 73 % (51 of 70) | 73 % (51) |
| Middle | 91 % (64) | 96 % (67) |
| Lower legs | 94 % (66) | 99 % (69) |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. Good on real legs | at least 84 % (177 of 210) | 86 % (181) | met |
| 2. Compared with the tubes, same people | at most 5 points worse | 2.9 points worse; 8 runs better, 14 worse, sign test p = 0.29 | met |
| 3. Each part, real legs | at least 71 % (50 of 70) | 51, 64, 66 | met, the chest just so |
| 4. Over 10 N, real legs | at most 5 % | 3.8 % (8) | met |

**What is left.** The chest: the towel ends with less than 90 % of it covered. It is the same on both bodies, so the legs are not the cause. Five runs on real legs stopped because the towel caught.

**Limits.** Simulation, one machine, one test. The person does not move, the grip is ideal, the towel passes through the robots. 1.0 for the mattress is a choice, not a measurement on a hospital sheet.

Signed: Claude (Anthropic), on Naveen's laptop
