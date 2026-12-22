# Result: the new script pulls the sleeve really up the arm more often, with less force; one of four marks is missed

MuJoCo simulation, one sleeve on the left arm, five robot models, one test on 30 new people. Plan and marks: `SLEEVE_UP_PLAN.md` (commit 519ff2a, before the test). Hub card #288.

**Verdict: positive against the old path, but short of the 70 % we asked for.** Three marks pass, one is missed. The goal is reached in 728 of 1,050 runs instead of 530, better for 28 of 30 people and worse for 1.

**Problem before.** The benchmark calls a person dressed when the sleeve has just entered the upper arm, and our scripts stopped there, about a third up.
**Stricter goal.** At the end the sleeve's middle is at least 60 % of the way from the elbow to the shoulder, and the force was never above the robot's contact limit.
**What changed.** `ML up fit`: the better path of #286, which goes on to 65 % and drops its 2 cm margin when the elbow is bent and the arm is high. The old path (`adaptive up far`) goes on in exactly the same way, so only the path differs.

**How it works now**, runs that reach the goal, of 150 per pose:

| elbow / raised, degrees | old path: goal, median peak N | new path: goal, median peak N |
|---|---:|---:|
| 75 / 30 | 11, 22.7 | **67**, 10.9 |
| 90 / 30 | 41, 17.6 | **100**, 3.6 |
| 90 / 45 | 92, 2.3 | **112**, 1.1 |
| 90 / 60 | 88, 1.1 | 86, 1.0 |
| 105 / 30 | 93, 4.8 | **121**, 2.7 |
| 105 / 45 | 119, 1.8 | 119, 1.7 |
| 112 / 30 | 86, 4.3 | **123**, 1.8 |
| all, of 1,050 | 530, 7.7 | **728**, 2.3 |

| Mark | | |
|---|---|---|
| 1. more runs reach the goal, by person | 28 better, 1 worse, p = 1e-7 | pass |
| 2. at least 70 % of all runs | 69.3 % (728, needed 735) | **missed** |
| 3. no pose more than 10 of 150 worse | worst: 90/60, 2 fewer | pass |
| 4. runs above the limit, not more | 142 against 265 | pass |

Every robot gains: Baxter 95 to 131, Jaco 127 to 159, PR2 100 to 148, Panda 105 to 133, Sawyer 103 to 157 of 210.

**Where the new path still fails** (322 runs)
- In 184 the sleeve never gets onto the upper arm; 108 of these are in the two low-arm poses 75/30 and 90/30.
- In 58 it is far enough up but the force was too high.
- In 47 it stays under 60 % or slips back.
- In 33 the robot finds no start pose, nearly all at 90/60. These count as failed for both.

**Limits**
- The script knows the arm and the sleeve exactly. #291 tests a wrong arm position.
- The contact limits come from an earlier script's own runs (9 to 64 N by robot). They are not safety limits.
- 60 % was chosen by us. The sleeve's middle at 60 to 70 % is not a finished shirt.
- 30 people, two body shapes at different sizes. The results differ a lot by person: 13 to 34 of 35 runs.
- Median forces leave out the runs without a start pose.
- Before this test the final version had run only at 105/30 and 105/45. At 75/30, 90/30 and 90/45 a sister version (`ML up far`, margin always on) had run, at 112/30 and 90/60 neither.
- The plan calls the two versions "the same path" at 75/30, 90/30 and 90/45. That is too strong: with the random sway the margin was already smaller for 5 of 40 practice runs at 90/30 and 15 of 40 at 90/45.
- How far up is measured as the straight distance from the elbow, which can overstate it a little when the sleeve sits beside the arm. A share of 0 does not tell a sleeve that missed the hand from one that snagged at the elbow.
- The force is read once per control step (10 physics steps), so short peaks can be missed.
- The test cannot say which part of the path helped.
- Reviewed once by Codex (gpt-6.3-astra): "holds with caveats"; it recomputed the table and all four marks.

**Files.** `results/sleeve_up_test.csv` (2,100 rows), `results/sleeve_up_dev.csv`, `sleeve_up_dev2.csv`, `sleeve_up.py` (scoring), path `ML up fit` in `tools/dressing_path/teacher.py`.

Signed: Claude (Anthropic), on Naveen's laptop
