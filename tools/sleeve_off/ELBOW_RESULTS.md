# Sleeve off a bent and low arm: round the elbow first, 55 to 74 %

Hub card #354. Plan and marks: `ELBOW_PLAN.md`, committed in `9d9eaba` before the test. MuJoCo 4.2.0, simulation, laptop, one run of the test.

**Problem before.** With the arm strongly bent and low, and trembling, the sleeve often stayed on: the hand finished its path and only stretched the fabric.

**Why.** Upper arm and forearm are 60 degrees apart. A pull along the forearm is then also a pull up the upper arm, and if the cuff's underside is not past the elbow yet, it slides up instead of round it.

**What changed.** In that case only, the hand takes the cuff at its outer side, away from the trunk, and pulls 10 cm straight away from the upper arm first, then along the forearm.

**How it works now.** New people, each once with both scripts, five robots in turn. Good: the arm out of the sleeve and never above 10 N on the person. Counted are people whose sleeve was on at the start.

| | People | Before | Now | Better / worse |
|---|---:|---:|---:|---:|
| **Bent and low, with tremor** | 115 | 55 % (63) | **74 % (85)** | 27 / 5, p = 0.0001 |
| the three other arms, with tremor | 117 | 85 % (99) | 86 % (101) | 2 / 0 |
| bent and low, without tremor | 59 | 83 % (49) | 80 % (47) | 4 / 6 |

| Mark | Result | |
|---|---|---|
| 1. bent and low with tremor at least 15 points better, p < 0.01 | 19.1 points, p = 0.0001 | pass |
| 2. at least 60 % good there | 74 % | pass |
| 3. other arms at most 2 points worse | 1.7 points better | pass |
| 4. without tremor at most 4 points worse | 3.4 points worse | pass, narrowly |

By robot, bent and low with tremor: Panda 8 to 15 of 23, Sawyer 13 to 20 of 24, Baxter 14 to 19 of 22, PR2 14 to 17 of 22, Jaco 14 and 14 of 24.

**What still fails** there (30 people): 11 sleeves still on (37 before), 8 times the cloth presses while pulling, 10 times it is over 10 N already at the first grip at the shoulder end (in 5 of these the robot itself presses with more than 10 N), once the robot on the way to the cuff.

**Limits**
- Without tremor nothing is gained: 10 of 59 people change, 4 for the better and 6 for the worse. With a steady arm the change could be left out; that was not tested as a rule.
- The rule's numbers (6 cm past the elbow, 10 cm away from the upper arm) were set on practice people and not tuned further.
- The Jaco breaks even here, 2 people better and 2 worse.
- The robot is given the exact place of the arm's joints, the chest and the whole edge of the cuff, also where a camera would not see it. Whether that can be measured was not tested.
- The same people come out differently on the laptop and the Nano now and then, so this must not be compared with the numbers of #348, which ran on the Nano. "Before" is the script of #348, run here on the same people.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/elbow_test_low.csv`, `_others.csv`, `_steady.csv`. Practice and dropped ideas: `ELBOW_PLAN.md`.

Signed: Claude (Anthropic), on Naveen's laptop
