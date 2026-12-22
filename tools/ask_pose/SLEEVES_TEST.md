# Eight sleeves and a separate error for each joint: all three marks pass

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub cards #312 and #308. Plan and marks: `SLEEVES_PLAN.md`, committed before the test (63ece4f). 480 new people (307000-307479), 60 for each of eight sleeves, each person dressed once in every way, 1,440 runs on `onboard`.

## Scored again (22 December, card #317): all three marks still pass

Two faults in the scoring, found by Dot and by me: the benchmark's check sometimes misses a sleeve that is on, because it looks at two triangles of the sleeve's ring; and the force was read only every 0.1 s. The same 1,440 runs were made again (1,425 rows identical, the rest differ a little by machine) with the whole ring and the force at every physics step.

| Of 480 people | Success, published | **Success, corrected** | Too hard, published | **Too hard, corrected** |
|---|---:|---:|---:|---:|
| old robot, averages the arm | 36 % (175) | **41 % (199)** | 40 % (193) | **43 % (207)** |
| **realistic robot, asks** | 60 % (287) | **65 % (312)** | 16 % (79) | **20 % (98)** |
| asks, never looks at the sleeve | 54 % (260) | **62 % (298)** | 15 % (73) | **18 % (86)** |

- Marks: 1 better for 135, worse for 22 people, p = 5e-21; 2 fewer too hard, 121 against 12, p = 8e-24; 3 more people with every sleeve (closest: heavy 55 v 42 %, long 45 v 32 %).
- **The camera is not shown to help:** against the robot that asks but never looks, 34 better and 20 worse, p = 0.08. Published was p = 0.008. The gain comes from asking for a better arm pose and from the new path.
- Not good: 1 in 5 people is still pressed too hard for a moment, 1 in 3 does not reach the goal.

`python tools/ask_pose/score_again.py tools/ask_pose/results/sleeves_test_ring.csv tools/ask_pose/results/sleeves_test_force.csv` prints this and every sleeve. **The numbers below are the published ones, with the old scoring.**

## As published

**Problem before.** In the test of card #310 the realistic robot was told the arm's exact angles, and there was only one sleeve.

**What changed.** Shoulder, elbow and wrist each have an error of their own (2 cm off, wandering by 1 cm). Each person gets one of eight sleeves, and the robot does not know which.

**Goal:** at the end the sleeve is at least 60 % up the upper arm, and the force was never above the robot's contact limit (measured after every control step, ten a second).

| Of 480 people | Success (goal) | Pressed too hard | Median peak force |
|---|---:|---:|---:|
| old robot, averages the arm, sees the sleeve exactly | 36 % (175) | 40 % (193) | 16.4 N |
| **realistic robot, imperfect view, asks** | **60 % (287)** | **16 % (79)** | **3.6 N** |
| asks, never looks at the sleeve | 54 % (260) | 15 % (73) | 3.8 N |

| Mark | Result | People better / worse | p | |
|---|---|---:|---:|---|
| 1. goal, against the old robot | 60 % v 36 % | 142 / 30 | 1e-18 | pass |
| 2. fewer people over the limit than with it | 16 % v 40 % | 126 / 12 | 4e-25 | pass |
| 3. more people than with the old robot with each of the eight sleeves | yes, all eight | | | pass |

**By sleeve** (success, of 60 people each)

| Sleeve | Old robot | Realistic robot | Never looks |
|---|---:|---:|---:|
| usual (22 cm) | 37 % (22) | **70 % (42)** | 57 % (34) |
| stiff (3 times) | 47 % (28) | **78 % (47)** | 65 % (39) |
| slippery (half the friction) | 37 % (22) | **73 % (44)** | 67 % (40) |
| wide (+15 %) | 45 % (27) | **70 % (42)** | 72 % (43) |
| rough (1.5 times the friction) | 45 % (27) | **63 % (38)** | 60 % (36) |
| narrow (-15 %) | 23 % (14) | **48 % (29)** | 48 % (29) |
| heavy (2 times) | 38 % (23) | **48 % (29)** | 48 % (29) |
| long (33 cm) | 20 % (12) | **27 % (16)** | 17 % (10) |

**What is not good**
- **Long sleeves** succeed for about one person in four. With 16 against 12 people the gain is too small to count on for this sleeve alone; mark 3 asked only for "more".
- **40 % of all people do not reach the goal.** For 76 the sleeve never gets onto the upper arm, for 79 the force goes over the limit, for 30 it slips off again, for 7 it stops too low, and for one the robot finds no starting pose.
- The heavy sleeve has the most runs over the limit, 19 of 60.

**No marks, for the next question:** the robot with the camera beats the one that never looks, 60 % v 54 % (62 better, 35 worse, p = 0.008). The two differ in more than sight: the one with the camera pulls further and stops at an estimated 70 %, the other pulls to 75 % without checking. So what the camera itself adds is not known. With the usual sleeve only there was no clear benefit in practice (`JOINTS_RESULTS.md`) nor in the test of #310 (p = 0.05). Nobody planned this comparison, so it needs a test of its own.

**Limits**
- Simulation. The sleeves are changes of one simple tube, one property at a time, not real garments. The errors are made up, not measured on a camera.
- Still exact for every robot: its own gripper's position and movement, the usual hand size for the person's sex, and how the sleeve hangs from the grip at the start, also for the robot that never looks. Everyone who is asked can raise the arm.
- Whole robots are compared. The old one has another path, sees the sleeve exactly, stops at exactly 65 % and does not ask for a raised arm, except for one person (307325) whose arm was read as below 0 degrees. The realistic one asked 149 people. That one person fails with both.
- One person (307371, Jaco) has no starting pose in any of the three ways; it counts as not reached for all three.
- The job was filed as failed: after all runs were written its closing summary crashed, because it expected every sleeve on every person. The summary is repaired; no run was repeated.

**By robot** (success, of 96 each, old / realistic): Baxter 41 / 61 %, Jaco 49 / 66 %, PR2 29 / 60 %, Panda 33 / 47 %, Sawyer 30 / 65 %.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, numbers and marks recomputed; its corrections are in this text.

Rows: `results/sleeves_test.csv`. Score: `python -m tools.ask_pose.whole --summarize tools/ask_pose/results/sleeves_test.csv --marks sleeves`.

Signed: Claude (Anthropic), on Naveen's laptop
