# Result: the new dressing script also works better on very small and very large bodies; all three marks pass

MuJoCo simulation, one sleeve of fixed size, five robot models, one test on 30 new people. Plan and marks: `BODY_SIZE_PLAN.md` (commit 7967103, before the test). Hub card #296.

**Verdict: positive.** The stricter goal is reached in 1,049 of 1,800 runs instead of 769; better for 29 of 30 people, worse for none. In absolute terms extreme bodies stay hard: 58 % of the runs.

**Problem before.** The old script failed on small bodies even in the standard pose, and nobody had tested the new one outside sizes 0.92 to 1.08.

**What is compared.** `ML up fit` (PR 42, unchanged) and `adaptive up far`, the old path that goes on in the same way. Every person at four body sizes.

**Goal.** At the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**How it works now** (runs that reach the goal, of 450 per size, median peak force; then old / new by arm pose, of 150):

| Body size | old path | new path | 75 / 30 | 90 / 45 | 105 / 45 |
|---:|---:|---:|---:|---:|---:|
| 0.80 | 142, 2.5 N | **240**, 1.5 N | 5 / 46 | 73 / 123 | 64 / 71 |
| 0.88 | 215, 2.2 N | **290**, 1.3 N | 6 / 60 | 102 / 123 | 107 / 107 |
| 1.12 | 222, 19.5 N | **272**, 6.7 N | 22 / 74 | 117 / 115 | 83 / 83 |
| 1.20 | 190, 27.3 N | **247**, 8.7 N | 17 / 62 | 100 / 111 | 73 / 74 |
| all, of 1,800 | 769 | **1,049** | | | |

Runs above the limit: 338 instead of 514. Every robot gains, of 360: Baxter 158 to 227, Jaco 169 to 218, PR2 155 to 223, Panda 120 to 153, Sawyer 167 to 228.

| Mark | Runs | People better / worse | |
|---|---|---|---|
| 1. all four sizes | 1,049 against 769 of 1,800 | 29 / 0, p = 4e-9 | pass |
| 2. small, 0.80 and 0.88 | 530 against 357 of 900 | 22 / 4, p = 5e-4 | pass |
| 3. large, 1.12 and 1.20 | 519 against 412 of 900 | 25 / 4, p = 1e-4 | pass |

**Where the gain comes from.** Mostly from the low arm (75/30), at every size, and from small bodies in the standard pose. With the elbow at 105 and the arm at 45 degrees the two scripts are alike. **Large bodies gain only with the low arm:** without the pose 75/30 it is 383 against 373 of 600, no difference (9 people better, 10 worse).

**Tried before the test and dropped** (practice people, `results/body_size_dev2.csv`, of 360 runs): distances that grow with the forearm 197, margin of 1 cm 166, margin of 3 cm 194, as it is 188.

## Limits
- The sleeve has one size. On a small body it is loose, on a large one tight; a real shirt would be chosen by size.
- Body size scales arms, hands and body together; the head's mesh stays as it is. Two body shapes.
- The poses are what was asked for. People with limited joints cannot always take them: in 350 of 3,534 runs the elbow was more than 8 degrees off, at most 39. The two scripts always got the same person in the same pose.
- The measure of where the sleeve is uses the usual hand radius at every size, which moves the ends of the measured arm by less than 2 cm. The 60 % are counted from the elbow to the shoulder joint and do not use it.
- The script knows the arm and the sleeve exactly.
- Three of the seven poses. 30 people, each used at four sizes, so the four rows are not independent.
- The contact limits (9 to 64 N by robot) come from an earlier script's runs and are not safety limits. The force is read once per control step.
- In 66 of 3,600 runs the robot found no start pose, all with large bodies; they count as failed.

**Review.** Codex (gpt-6.3-astra), once: "holds with caveats"; it recomputed the table and all marks.

**Files.** `results/body_size_test.csv` (3,600 rows), `body_size_dev.csv`, `body_size_dev2.csv`, `body_size.py` (every number of the test).

Signed: Claude (Anthropic), on Naveen's laptop
