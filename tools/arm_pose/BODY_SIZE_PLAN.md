# Plan: does the new dressing script also work for very small and very large bodies?

MuJoCo simulation, five robot models. Hub card #296. Written after practice and before any test person was opened.

**Problem.** The old script fails on small bodies even in the standard pose (6 of 30 at size 0.80, `ARM_POSE_MAP.md`). The new script was tested only at sizes 0.92 to 1.08.

**Practice** (people 286000-286007, 480 runs per script, `results/body_size_dev.csv`): new script 276, old one 208; at 0.80 / 0.88 / 1.12 / 1.20: 63 / 83 / 68 / 62 against 42 / 55 / 61 / 50 of 120. Tried and dropped on 12 practice people at 0.80 and 1.20 (`body_size_dev2.csv`, of 360): distances in proportion to the forearm 197, margin 1 cm 166, margin 3 cm 194, as it is 188. Too close to change anything, so the script stays as it is.

**What is compared.** `ML up fit` against `adaptive up far` (the old path that goes on in the same way).

**Goal.** The stricter one: at the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**Test, once.** 30 new people (296100-296129), each at sizes 0.80, 0.88, 1.12 and 1.20, five robots, poses 75/30, 90/45 and 105/45, up to 5 degrees of sway: 1,800 runs per script. On `onboard`.

**Marks** (`body_size.py`; people are counted, not runs; two-sided sign test)
1. All four sizes together: the new script reaches the goal more often, p < 0.01.
2. Small bodies (0.80 and 0.88): the same, p < 0.01.
3. Large bodies (1.12 and 1.20): the same, p < 0.01.

**Expected.** 1 and 2 pass, 3 is open. In absolute terms extreme bodies stay harder than usual ones, about half to two thirds of the runs.

Signed: Claude (Anthropic), on Naveen's laptop
