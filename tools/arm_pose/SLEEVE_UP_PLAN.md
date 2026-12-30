# Plan: pull the sleeve really up the arm, within the contact limit

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub card #288. Written before any test person was opened.

**Problem.** The benchmark counts a person as dressed at a progress of 0.4 m. For the male body the forearm part alone counts 0.419 m, so the sleeve only has to enter the upper arm. Our scripts stop there, with the sleeve's middle about a third up the upper arm.

**Stricter goal, for every method.** At the end of the run the sleeve's middle is at least 60 % of the way from the elbow to the shoulder, and the force on the person was never above the robot's contact limit.

**Change.** `ML up fit` is the better path of #286 (`ML`) with two additions:
- it goes on until the sleeve is 65 % up, and aims at 90 % of the way to the shoulder;
- the 2 cm margin fades out when the elbow is bent more than 92 to 102 degrees *and* the arm is raised more than 32 to 42 degrees. There the wide path alone keeps away, and the margin on top made the sleeve miss the arm.

**Fair comparison.** `adaptive up far`: the old path of PR 34, which goes on in exactly the same way. Without that, the old path could never reach the goal.

**Practice people** (286000-286007, `results/sleeve_up_dev.csv` and `sleeve_up_dev2.csv`), runs that reach the goal, of 40:

| elbow / raised | old path, goes on | `ML up far` (margin always) | `ML up fit` |
|---|---:|---:|---:|
| 75 / 30 | 12 | 25 | not run, same path |
| 90 / 30 | 7 | 34 | not run, same path |
| 90 / 45 | 28 | 36 | not run, same path |
| 105 / 30 | 31 | 37 | 39 |
| 105 / 45 | 37 | 29 | 35 |

"Same path": below 92 degrees of bend the two differ in nothing. With the random sway of 5 degrees a few of the 90-degree people come above that.
Also tried and not taken: aiming at 50 % (132 of 200 against 161), at 110 % (159), and a margin of 1 cm (71 of 80 against 74).

**Test, once.** 30 new people (288100-288129), five robots, seven poses (75/30, 90/30, 105/30, 112/30, 90/45, 105/45, 90/60, up to 5 degrees of random sway), both methods from the same start: 2,100 runs. A run without a start pose counts as failed for both. No change afterwards.

**Marks** (`sleeve_up.py`)
1. `ML up fit` reaches the goal in more runs: two-sided sign test over the 30 people, p < 0.01.
2. It reaches the goal in at least 70 % of all runs.
3. In no pose is it more than 10 of 150 runs worse.
4. It goes above the limit in no more runs than the old path.

**Expected.** All four pass. Mark 2 is the least sure, because of the poses without practice runs (112/30, 90/60) and the missing start poses at 90/60.

**Limits known now.** The script knows the arm and the sleeve exactly. The contact limits come from an earlier script's own runs, they are not safety limits.

Signed: Claude (Anthropic), on Naveen's laptop
