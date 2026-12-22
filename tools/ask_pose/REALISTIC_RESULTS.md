# The dressing robot when nothing it is told is exact: all three marks pass

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub card #310. Plan and marks: `REALISTIC_PLAN.md`, committed before the test (b31c8b2). 300 new people (306000-306299), each dressed once in every way, 1,800 runs, no errors.

**Problem before.** The best robot of card #304 saw the sleeve exactly. The robot that never looks was not better than its parts. Nobody had tried an arm position that wanders, a raised arm that sinks, or a camera that is off, let alone all of them together.

**What changed.** Every way is told an arm position that is 2 cm off and wanders by 1 cm. A person who raised the arm lets it sink all the way back while being dressed. The realistic robot sees the sleeve with a camera that is 2 cm off, wanders by 1 cm and looks twice a second. It averages the arm over 6 s and the sleeve over 3 s, and uses the known grip to find out how far off the camera is.

**Goal:** at the end the sleeve is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

| Of 300 people | Goal | Dressed by the benchmark's rule | Over the limit | Median peak force |
|---|---:|---:|---:|---:|
| old robot | 115 | 130 | 139 | 23.9 N |
| old robot, averages the arm | 112 | 131 | 120 | 18.3 N |
| **realistic robot** | **215** | **235** | **42** | **2.5 N** |
| the same robot, never asks | 181 | 194 | 70 | 7.4 N |
| asks, never looks at the sleeve | 200 | 237 | 37 | 2.7 N |
| asks, sees the sleeve exactly | 220 | 236 | 40 | 2.6 N |

"Dressed by the benchmark's rule" and "goal" both count only runs within the contact limit.

| Mark | Result | People better / worse | p | |
|---|---|---:|---:|---|
| 1. goal, against the old robot that averages | 215 v 112 | 120 / 17 | 3e-20 | pass |
| 2. fewer people over the limit than with it | 42 v 120 | 87 / 9 | 4e-17 | pass |
| 3. goal, against the same robot that never asks | 215 v 181 | 40 / 6 | 3e-07 | pass |

**By robot** (goal, old robot that averages against the realistic robot, of 60): Baxter 21 / 43, Jaco 29 / 45, PR2 20 / 45, Panda 23 / 39, Sawyer 19 / 43.

**What this does not show**
- **The camera's worth.** 215 with it, 200 without looking at all (34 better, 19 worse, p = 0.053). By the benchmark's rule there is no difference (235 v 237). No mark was set for it.
- **That the camera is as good as exact sight.** 215 v 220 is no clear difference (p = 0.5), which is not proof that they are equal. In practice it was 216 v 231.
- **A comparison between equals.** The old robot sees the sleeve exactly and never asks. So the realistic robot has the worse sight, but it has a new path and may ask.

**Limits**
- Simulation. One sleeve model, one garment size, one error direction per person, and errors made up by us, not measured on a real camera.
- The camera's own constant error is taken out at the start, because the robot is assumed to know exactly how the sleeve hangs from its grip. A slipping sleeve or an error that changes during dressing would not be taken out.
- Everyone who is asked can raise the arm and does so as far as their joints allow. A person who does not want to or cannot understand was not tried. The arm sinks evenly; a sudden movement was not tried.
- 85 of 300 people still do not reach the goal, 42 of them with a force over the limit. The highest tenth of the peak forces is above 38 N.
- One person (306297) counts as asked for the robots that never ask: the arm was read as -1.5 degrees, below their threshold of 0. All six ways fail with this person, so no mark changes.

Rows: `results/realistic_test.csv`; practice `results/sight_dev.csv`, `sight_dev2.csv`, `sight_dev3.csv`. Score: `python -m tools.ask_pose.whole --summarize tools/ask_pose/results/realistic_test.csv --marks realistic`.

Signed: Claude (Anthropic), on Naveen's laptop
