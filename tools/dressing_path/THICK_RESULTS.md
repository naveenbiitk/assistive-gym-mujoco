# Thick arms: 45 to 73 % by fitting the set-up to one measured number; 80 % was the goal and is missed

Hub card #358. Plan and marks: `THICK_PLAN.md`, committed in `74aba93` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test.

**Problem before.** People whose arms and body are 1.6 times thicker than usual were dressed well in fewer than half of the runs. The robot's mount and the place where the sleeve hangs at the start were chosen for a usual body. With a thick one the thigh touches the Panda's base, the Panda's lower links then press on hand, forearm and thigh, and the hand already pushes into the hanging sleeve before the robot moves.

**What changed.** Someone measures the thickest place of the arm beforehand. What its radius has over 4.3 cm (a usual man's) sets three distances:

| | times the extra radius | man, 1.6 times thicker |
|---|---:|---:|
| the robot's mount stands further out | 4 | 10 cm |
| the sleeve hangs further in front of the hand at the start | 3 | 8 cm |
| the robot turns at the elbow later along the forearm | 1.5 | 4 cm |

Arms under 5 cm radius (31 cm round) are treated exactly as before.

**How it works now.** 300 new people, Panda and Jaco in turn, each person with the present way (`hand|thread=0.08|by_length=1|look=12|fit=0.08`) and with the rule (`|thick=1`). Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and at most 10 N on the person in every reading; the force is read ten times a second, once per step of the robot. An error or no starting posture is a miss.

| | People | Before | With the rule | Better / worse |
|---|---:|---:|---:|---:|
| **1.6 times thicker** | 200 | 45 % (90) | **73 % (146)** | 60 / 4 |
| Panda | 100 | 28 % (28) | 74 % (74) | 47 / 1 |
| Jaco | 100 | 62 % (62) | 72 % (72) | 13 / 3 |
| **1.4 times thicker** | 100 | 79 % (79) | **86 % (86)** | 8 / 1 |
| Panda | 50 | 78 % (39) | 86 % (43) | 5 / 1 |
| Jaco | 50 | 80 % (40) | 86 % (43) | 3 / 0 |

Two other ways to count the 200 people, both chosen after the test: without the four people on whom the simulation broke down in the present way, 46 % (90) to 73 % (144) of 196; only where both ways ran, 53 % (89) to 86 % (143) of 167.

The gain belongs to the three distances together. The later turn alone was not tested.

| Mark | Result | |
|---|---|---|
| 1. 1.6 times: at least 20 points better, p < 0.001 | 28 points, p = 7e-14 | pass |
| 2. 1.6 times: at least 80 % good | 73 % | **missed** |
| 3. 1.6 times: own arm over 10 N in at most half as many people | 60 to 13 | pass |
| 4. 1.4 times: at most 3 points below | 7 points above, p = 0.04 | pass |

**Why people were missed**, 1.6 times thicker, the first of these that holds. Early and late cloth misses are split by the time of the greatest total force, not by the first moment over 10 N:

| | Panda before | Panda rule | Jaco before | Jaco rule |
|---|---:|---:|---:|---:|
| the robot's own arm over 10 N | 55 | 12 | 3 | 1 |
| cloth over 10 N in the first half second | 4 | 1 | 9 | 1 |
| cloth over 10 N later | 1 | 5 | 14 | 6 |
| the sleeve is not up | 1 | 1 | 0 | 0 |
| the scene finds no starting posture | 7 | 7 | 12 | **20** |
| the simulation broke down | 4 | 0 | 0 | 0 |

**What still fails.** Half of the 54 misses are people for whom the scene finds no starting posture (27). For the Jaco there are more of them with the rule (20 against 12). We do not know why: among 100 practice people the new places alone did not raise that number (13 against 14). Where both ways ran, the rule gives 86 %. By gender: the scene's women, whose arms are thinner, 82 to 95 % (75 to 86 of 91), men 16 to 65 % (15 to 60 of 92); for 17 people nobody was placed.

**A wider sleeve showed no consistent gain** up to 1.6 times (practice, `results/thick_sizes_practice.csv`, 1.6 times thicker): the present way with the usual sleeve 45 % (29 of 64), 15 % wider 48 % (31 of 64), 30 % wider 41 % (26 of 63). With the rule 15 % wider was worse, 78 % (47 of 60) against 90 % (54). This says nothing about when a bigger size is needed. Thicker arms were only tried on three people. (That practice job was cut off after 380 of 480 runs because my job filled the Nano's memory; repaired in `6a2ae33`.)

**Which part does what** (the 60 practice people, `results/thick_practice.csv`): present way 50 % (30), mount 65 % (39), mount and start 75 % (45), all three 90 % (54). The turn was only tried on top of the other two. All three with a robot arm that touches nothing, the ceiling, 93 % (56).

**Limits**
- Simulation. Much of the gain repairs a set-up that nobody would build: the usual mount stands in the thick person's thigh. The wheelchair stays the usual one; a real one would be wider. The point is that the set-up has to follow the person.
- The practice looked better than the test (90 % of 60, partly the people the numbers were read from; 80 % of 40 others).
- The three factors come from single runs of about ten people. Practice at 1.5 times: 76 to 90 % (38 to 45 of 50). At 1.4 times practice hinted at a small loss (45 to 43 of 50), the test shows a gain; the 5 cm limit was not tested against others.
- Arm and body get thicker together, and the thickness is known exactly. A wrong tape measure was not tried.
- The look ahead that chooses the starting posture sees only about the first third of the pull up the upper arm (found in card 357 while this ran). Both ways have this fault. Repaired, tried once in practice with the Panda: the present way 40 to 33 % (12 to 10 of 30), the rule 93 to 97 % (28 to 29).
- Four Panda runs of the present way broke down with impossible forces and count as misses, as planned. Without these four people the own arm is over 10 N in 58 against 12.
- The force is read ten times a second. Read at every physics step on 40 practice people with the rule, no run went over 10 N without our reading seeing it.
- Two robots only, usual pose of the arm, usual sleeve.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/thick_test16.csv`, `results/thick_test14.csv`; practice `results/thick_sizes_practice.csv`, `thick_practice.csv`, `thick_between.csv`, `thick_between2.csv`, `thick_look.csv`. Tables and marks: `python -m tools.dressing_path.thick tools/dressing_path/results/thick_test16.csv tools/dressing_path/results/thick_test14.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
