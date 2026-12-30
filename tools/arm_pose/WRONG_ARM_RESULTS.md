# Result: the new dressing script holds when the robot has the arm's position 2 cm wrong; all three marks pass

MuJoCo simulation, one sleeve, five robot models, one test on 30 new people. Plan and marks: `WRONG_ARM_PLAN.md` (commit 0be8871, before the runs). Hub card #291.

**Verdict: positive.** Told an arm that is 2 cm off, the new script still reaches the stricter goal in 304 of 450 runs. The old one reaches it in 225 with the exact arm.

**Problem before.** The new script `ML up fit` (PR 42) had only been tested with the exact arm. A camera is off by centimetres, and errors of 2 to 4 cm cost the older script many runs.

**What is compared.** `ML up fit` and `adaptive up far`, the old path that goes on in the same way. Both are told the shoulder, elbow and wrist shifted by the same 0, 2 or 4 cm in one random direction per run.

**Goal.** At the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**How it works now** (runs that reach the goal, median peak force):

| Arm told, cm off | old path | new path |
|---:|---:|---:|
| 0 | 225 of 450, 10.7 N | **326**, 2.8 N |
| 2 | 211 of 450, 11.7 N | **304**, 3.2 N |
| 4 | 162 of 450, 14.3 N | **230**, 9.4 N |

By arm pose (elbow / raised, degrees), old / new, of 150:

| Arm told, cm off | 75 / 30 | 90 / 45 | 105 / 30 |
|---:|---:|---:|---:|
| 0 | 18 / 86 | 100 / 123 | 107 / 117 |
| 2 | 26 / 78 | 89 / 115 | 96 / 111 |
| 4 | 29 / 58 | 62 / 94 | 71 / 78 |

| Mark | People better / worse | |
|---|---|---|
| 1. 2 cm: more runs than the old path | 27 / 2, p = 2e-6 | pass |
| 2. 4 cm: more runs than the old path | 25 / 2, p = 6e-6 | pass |
| 3. 2 cm: at least 90 % of the runs with the exact arm | 304 of 326, 93 % | pass |

Mark 3 compares totals, not the same runs: of the 326 good runs with the exact arm 272 stay good, 54 are lost, and 32 others become good.

**What it says about a camera.** In total, an error of 2 cm costs little (7 %). At 4 cm it costs 29 % and the median peak force triples. This is simulation with one kind of error, not a requirement for a real camera.

## Limits
- One constant shift per run. A real camera also shakes, loses the arm behind the sleeve and is wrong in a different way for each joint.
- The script still sees exactly where the sleeve is, and it stops by the sleeve's true place on the true arm.
- The force is read once per control step, so short peaks can be missed.
- The true arm decides where the robot's base and gripper start.
- The test cannot say which part of the new path makes it hold; the older script gained from the 2 cm margin alone (#280).
- 30 people, sizes 0.92 to 1.08, two body shapes, three of the seven poses. The contact limits (9 to 64 N by robot) come from an earlier script's runs and are not safety limits.
- All runs are from the Nano (ARM). Numbers differ a little from those of other computers, so they are not compared with PR 42's.

**Review.** Codex (gpt-6.3-astra), once: "holds with caveats"; it recomputed all tables and marks.

**Files.** `results/wrong_arm.csv` (2,700 rows, 6 without a start pose), `wrong_arm.py` (every number here).

Signed: Claude (Anthropic), on Naveen's laptop
