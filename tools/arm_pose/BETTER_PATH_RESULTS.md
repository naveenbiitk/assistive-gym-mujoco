# Result: the script that also reacts to a low arm and keeps further away dresses more people, with less force

MuJoCo simulation, one sleeve on the left arm, five robot models, one test on 30 new people. Plan and marks: `BETTER_PATH_PLAN.md` (commit 32dba1a, before the test). Hub card #286.

**Verdict: positive. All four marks pass.** Within the contact limit in 791 of 1,050 runs instead of 614. Better for 27 of 30 people, worse for 2. One of the seven poses got worse.

**Problem before.** The script `adaptive` looked only at how far the elbow is bent. With a low upper arm it pulled the sleeve against the elbow.
**What changed.** `ML`: it aims 2 cm further out from the body and 2 cm further back (M), and takes the wide path round the elbow also when the upper arm is raised less than 42 degrees (L).
**How it works now.** Dressed and never above the robot's contact limit ("within"), of 150 runs per pose:

| elbow / raised, degrees | adaptive: dressed, within, median peak N | ML: dressed, within, median peak N |
|---|---:|---:|
| 75 / 30 | 54, 28, 24.1 | 102, **92**, 9.1 |
| 90 / 30 | 67, 41, 15.0 | 108, **104**, 3.5 |
| 105 / 30 | 118, 97, 6.7 | 119, **114**, 2.2 |
| 112 / 30 | 117, 102, 5.8 | 122, **119**, 1.7 |
| 90 / 45 | 130, 125, 1.3 | 144, **142**, 0.8 |
| 105 / 45 | 139, **134**, 1.5 | 120, 117, 1.8 |
| 90 / 60 | 95, 87, 1.4 | 111, **103**, 0.9 |
| all, of 1,050 | 720, 614, 7.5 | 826, **791**, 1.9 |

| Mark | adaptive | ML | |
|---|---:|---:|---|
| 1. all poses, by person | 614 | 791 | 27 people better, 2 worse, p = 2e-6: pass |
| 2. four low-arm poses, by person | 268 | 429 | 27 better, 1 worse, p = 2e-7: pass |
| 3. poses that worked before, at most 10 fewer | 346 | 362 | pass |
| 4. runs above the limit, not more | 243 | 86 | pass |

Every robot gains: Baxter 107 to 155, Jaco 132 to 150, PR2 120 to 162, Panda 135 to 158, Sawyer 120 to 166 of 210.

**What got worse.** Elbow 105 / raised 45 fell from 134 to 117. In 18 of the 23 lost runs the force stayed low and the sleeve did not get far enough. The total of mark 3 hides this.

**Limits**
- **"Dressed" is the benchmark's rule:** a progress of 0.4 m. For the male body the forearm part alone counts 0.419 m, so the sleeve only has to enter the upper arm; the script then stops at about a third of the upper arm. Card #288 measures and pulls further.
- Success counts the best moment. Within the limit and still on at the end: 567 against 758.
- The contact limits come from an earlier script's own runs (9 to 64 N by robot). They are not safety limits.
- The script knows the arm and the sleeve exactly, and the people hold still.
- 30 people, two body shapes at different sizes. In 32 of 1,050 runs the robot found no start pose; both methods fail there.
- Each addition alone on these people runs later (`M`, `L`); on four practice people both were needed.
- Not reviewed by a second agent yet.

**Files.** `results/better_path_test.csv` (2,100 rows), `results/better_path_dev.csv`, `better_path.py` (scoring), `robots.py` (runs), path `ML` in `tools/dressing_path/teacher.py`.

Signed: Claude (Anthropic), on Naveen's laptop
