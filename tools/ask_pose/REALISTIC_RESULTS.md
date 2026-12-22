# The dressing robot with an imperfect view of arm and sleeve: all three marks pass

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub card #310. Plan and marks: `REALISTIC_PLAN.md`, committed before the test (b31c8b2). 300 new people (306000-306299), each dressed once in every way, 1,800 runs, no errors.

## Scored again (22 December, card #317): all three marks still pass

The benchmark's check sometimes misses a sleeve that is on, and the force was read only every 0.1 s. The same 1,800 runs again, with the whole ring of the sleeve and the force at every physics step (the paths are identical):

| Of 300 people | Goal, published | **Goal, corrected** | Over the limit, published | **Over the limit, corrected** |
|---|---:|---:|---:|---:|
| old robot | 38 % (115) | 40 % (121) | 46 % (139) | 50 % (151) |
| old robot, averages the arm | 37 % (112) | **44 % (132)** | 40 % (120) | **42 % (126)** |
| **realistic robot** | 72 % (215) | **75 % (225)** | 14 % (42) | **16 % (48)** |
| the same robot, never asks | 60 % (181) | 62 % (185) | 23 % (70) | 25 % (76) |
| asks, never looks at the sleeve | 67 % (200) | **73 % (220)** | 12 % (37) | 17 % (50) |
| asks, sees the sleeve exactly | 73 % (220) | 76 % (229) | 13 % (40) | 16 % (47) |

- Marks: 1 better for 104, worse for 11 people, p = 4e-20; 2 fewer over the limit, 86 against 8, p = 1e-17; 3 against never asking 43 and 3, p = 5e-10.
- **The camera is not shown to help:** 17 better, 12 worse than without looking, p = 0.46. Asking for a better arm pose is what adds people (mark 3).

`python tools/ask_pose/score_again.py tools/ask_pose/results/realistic_test_ring.csv tools/ask_pose/results/realistic_test_force.csv` prints this. **The numbers below are the published ones.**

## As published

**Problem before.** The best robot of card #304 saw the sleeve exactly. The robot that never looks was not better than its parts. The arm position that wanders, the raised arm that sinks and the camera that is off had been tried on practice people only, and not together.

**What changed.** Every way is told an arm position that is 2 cm off and wanders by 1 cm. The error is the same for shoulder, elbow and wrist at any moment, so the arm's position is wrong but its angles and lengths are exact (before averaging). A person who raised the arm takes the asked movement back evenly until it is gone at the end of the script. The realistic robot sees the sleeve with a camera that is 2 cm off, wanders by 1 cm and looks twice a second. It averages the arm over 6 s and the sleeve over 3 s, and uses the known grip to find out how far off the camera is.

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
- **The camera's worth.** 215 with it, 200 without looking at all (34 better, 19 worse, p = 0.053). By the benchmark's rule there is no clear difference (235 v 237, p = 0.83). No mark was set for it.
- **That the camera is as good as exact sight.** 215 v 220 is no clear difference (p = 0.5), which is not proof that they are equal. In practice it was 216 v 231.
- **Which part does how much.** The comparison is between whole robots. The old robot follows another path, sees the sleeve exactly, stops at exactly 65 % and never asks. The realistic robot has the new path, sees the sleeve badly, stops at an estimated 70 %, asks, and has up to 6 s more before it starts because it waits for the arm. Only the asking was tested on its own (mark 3).

**Limits**
- Simulation. One sleeve model, one garment size, one error direction per person, and errors made up by us, not measured on a real camera.
- **The arm's angles are exact.** The new path chooses its height from the angles of the arm, so this may help it more than the old one. Errors that differ between shoulder, elbow and wrist were not tried.
- **The start is exact.** Every way, also the one that never looks, knows exactly how the sleeve hangs from the grip at the start. For the camera this takes out its whole constant error, and what is left is its wandering since the first look. A sleeve that slips in the grip, or an error that changes slowly, would not be taken out.
- Everyone who is asked can raise the arm and does so as far as their joints allow. A person who does not want to or cannot understand was not tried. The movement is taken back evenly, but the arm itself does not always end where it started: 19 of the 104 asked end more than 1 degree away. A sudden movement was not tried.
- 85 of 300 people still do not reach the goal, 42 of them with a force over the limit. 29 of 300 people get a peak force above 38 N.
- One person (306297) counts as asked for the robots that never ask: the arm was read as -1.5 degrees, below their threshold of 0. All six ways fail with this person, so no mark changes.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, numbers and marks recomputed; its corrections are in this text.

Rows: `results/realistic_test.csv`; practice `results/sight_dev.csv`, `sight_dev2.csv`, `sight_dev3.csv`. Score: `python -m tools.ask_pose.whole --summarize tools/ask_pose/results/realistic_test.csv --marks realistic`.

Signed: Claude (Anthropic), on Naveen's laptop
