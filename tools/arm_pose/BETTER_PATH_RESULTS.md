# Result: the script that also reacts to a low arm and keeps further away succeeds in more runs, with less force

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

**What got worse.** Elbow 105 / raised 45 fell from 134 to 117. In 18 of the 23 lost runs the force stayed low and the sleeve did not get far enough. The total of mark 3 hides this. Over the three poses that worked before, 11 people improved and 12 got worse. A possible reason, not shown: with the already wide path the 2 cm put the sleeve too far away.

**Which of the two changes does it?** Run afterwards on the same 30 people, without marks, all four scripts on the Nano (its forces differ a little from the other machines, so 613 and 785 here stand for 614 and 791 above):

| | adaptive | only 2 cm of distance (`M`) | only the wide path for low arms (`L`) | both (`ML`) |
|---|---:|---:|---:|---:|
| Dressed within the limit, of 1,050 | 613 | 688 | 675 | **785** |
| Runs above the limit | 243 | 177 | 227 | **88** |
| People better / worse than adaptive | | 17 / 5 | 25 / 1 | 25 / 2 |

Both are needed: together they bring 172 runs, alone 75 and 62. Both together are better than only `M` (23 people better, 2 worse, p = 2e-5) and than only `L` (22 / 7, p = 0.008). The loss at elbow 105 / raised 45 comes from the distance: 116 and 115 with it, 134 and 135 without.

**Limits**
- **"Dressed" is the benchmark's rule:** a progress of 0.4 m. For the male body the forearm part alone counts 0.419 m, so the sleeve only has to enter the upper arm; the script then stops at about a third of the upper arm. Card #288 measures and pulls further.
- Success counts the best moment. Within the limit and still on at the end: 567 against 758.
- The contact limits come from an earlier script's own runs (9 to 64 N by robot). They are not safety limits.
- The script knows the arm and the sleeve exactly. Nobody moves the arm on purpose; it can give way, and some people have a tremor.
- Some people cannot bend as far as asked: in 91 runs the real elbow angle was more than 5 degrees from the pose's name.
- More successful *runs*, not more people: with either script every one of the 30 people was dressed within the limit at least once.
- Median forces leave out the runs without a start pose.
- 30 people, two body shapes at different sizes. In 32 of 1,050 runs the robot found no start pose; both methods fail there.
- Reviewed once by Codex (gpt-6.3-astra): "holds with caveats"; it recomputed all four marks, and its caveats are in this text.

**Files.** `results/better_path_test.csv` (2,100 rows), `results/better_path_dev.csv`, `results/better_path_ablation.csv` (4,200 rows), `better_path.py` (scoring), `robots.py` (runs), path `ML` in `tools/dressing_path/teacher.py`.

Signed: Claude (Anthropic), on Naveen's laptop
