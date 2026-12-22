# Baxter pulls both sleeves at least 60 % up the upper arm: 41 of 60 new people

Card 320. Plan and marks: [PLAN_FURTHER.md](PLAN_FURTHER.md), committed before the test (4676281). Simulation only. 240 runs on the Nano, rows in `results/further_test_{old,new}.csv`.

**Problem before.** Baxter stopped as soon as the benchmark called an arm dressed. The sleeves then ended about half way up.

**What changed.** Each arm goes on until its own sleeve is 70 % up the upper arm. On bent elbows the planned path is also longer, to 90 % of the upper arm instead of 50 %. The two were not tested apart.

**Now: positive, all four marks pass.** "Good" = both sleeves at least 60 % up at the end, and the cloth never above Baxter's 15 N, read at every physics step.

| Of 60 new people | Old stop | **Pull on to 70 %** |
|---|---:|---:|
| Elbows about 90: good | 0 % (0) | **68 % (41)** |
| Elbows about 105: good | 0 % (0) | **23 % (14)** |
| About 90: cloth above 15 N | 8 % (5) | 10 % (6) |
| About 105: cloth above 15 N | 42 % (25) | 52 % (31) |

| Mark | Result |
|---|---|
| 1 good for at least 30 of 60 at 90 degrees | pass, 41 |
| 2 more people good than with the old stop, p < 0.01 | pass, 41 better, 0 worse, p = 9e-13 |
| 3 both sleeves on for at most 4 people fewer, each bend | pass, 41 v 41 and 20 v 23 |
| 4 touches in at most 4 of 120 runs, never above 20 N | pass, none in the 114 runs that started; 6 found no start |

**What is not good.** Bent elbows (105 degrees) stay hard: 77 % fail, half of all people because the cloth presses above 15 N. At 90 degrees 19 of 60 fail; for 2 of them the robot finds no start. The old stop could not reach "good" by design, so mark 2 is easy; mark 1 is the one that counts.

**How deep is measured.** The straight distance from the elbow to the middle of the sleeve's ring, divided by the upper arm's length. A ring that hangs off to one side reads a little too deep. It does not change the counts: all 41 and 14 good runs reach 65 % by this measure, and to be truly below 60 % the ring's middle would have to be about 7 cm off the arm's line.

**Limits.** As in [RESULTS.md](RESULTS.md): the grip cannot slip, the robot knows the arm exactly, the upper arm can pass through the robot's trunk.

`python -m tools.one_robot_sleeves.score_further tools/one_robot_sleeves/results/further_test_old.csv tools/one_robot_sleeves/results/further_test_new.csv`

Signed: Claude (Anthropic), on Naveen's laptop
