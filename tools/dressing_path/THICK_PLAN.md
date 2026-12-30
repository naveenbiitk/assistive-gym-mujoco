# Thick arms: one measured number sets three distances

Hub card #358. Written before any of the test's people was opened. MuJoCo 4.2.0, simulation, Nano.

**Problem.** People whose arms and body are 1.6 times thicker than usual were dressed well in 47 % (28 of 60) with the script of card 343.

**Where the present way stands** (`hand|thread=0.08|by_length=1|look=12|fit=0.08`, 60 practice people, `results/thick_practice.csv`): 50 % (30 of 60), Panda 40 % (12 of 30), Jaco 60 % (18 of 30). First cause of each miss:

| | Panda, 18 misses | Jaco, 12 misses |
|---|---:|---:|
| the robot's own arm presses | 15 | 0 |
| cloth over 10 N in the first half second: the hand already pushes into the sleeve that hangs there | 2 | 5 |
| cloth over 10 N later | 0 | 4 |
| no starting posture | 1 | 3 |

The robot's place was chosen for a usual body. With the thick one the thigh touches the Panda's base, and the hand reaches 8 cm further out and 7 cm further forward, into the place where the sleeve hangs at the start.

**The sleeve is not too narrow.** Wider sleeves alone did not help the present way: 15 % wider 48 % (31 of 64), 30 % wider 41 % (26 of 63), usual 45 % (29 of 64) (`results/thick_sizes_practice.csv`).

**The change.** Someone measures the thickest place of the arm before. The radius over 4.3 cm (a usual man's) times 4 is how much further out the robot's mount stands, times 3 how much further in front of the hand the sleeve hangs at the start, times 1.5 how much later along the forearm the robot turns at the elbow. For a man 1.6 times thicker: 10, 8 and 4 cm. Arms under 5 cm radius (31 cm round) are treated as before. In the way's text: `thick=1`.

**Practice**, the same 60 people: 90 % (54 of 60), 24 better, 0 worse. Mount alone 65 % (39), mount and start 75 % (45). A robot whose arm touches nothing, the ceiling: 93 % (56). The numbers 4, 3 and 1.5 were read from single runs of about ten of these people, so 90 % is too kind: 40 other practice people, on the laptop, gave 80 % (32), nothing over 10 N between our readings.

**In between**, other practice people, both ways:

| Times thicker | Before | With the rule | Better / worse |
|---|---:|---:|---:|
| 1.1 ("large"), without the 5 cm limit | 91 % (31 of 34) | 94 % (32) | 1 / 0 |
| 1.2, without the 5 cm limit | 91 % (31 of 34) | 94 % (32) | 1 / 0 |
| 1.4, without the 5 cm limit | 76 % (26 of 34) | 71 % (24) | 3 / 5 |
| 1.4 | 90 % (45 of 50) | 86 % (43) | 1 / 3 |
| 1.5 | 76 % (38 of 50) | 90 % (45) | 9 / 2 |

(`results/thick_between.csv`, `results/thick_between2.csv`.) The rule seems to help from 1.5 on and may cost a little at 1.4. The limit of 5 cm was set after three of eleven large men with the Panda got worse in single runs on the laptop. The rule 1.5 times as strong was no better and is dropped.

**The fault in the look ahead** (card 357: it sees only about the first third of the pull up the upper arm) does not explain the problem. Repaired (`share=0.3`), tried once with the Panda's 30 people: the present way 40 % (12) to 33 % (10), the rule 93 % (28) to 97 % (29) (`results/thick_look.csv`). It stays as it is in the test, in both ways.

**The test, once**, nothing changed after this. Panda and Jaco in turn, each person with the present way and with `|thick=1`:
- 200 new people (437000 to 437199), 1.6 times thicker;
- 100 new people (437200 to 437299), 1.4 times thicker, where the practice hints at a loss.

**Marks**
1. 1.6 times: at least 20 points better, two-sided sign test p < 0.001.
2. 1.6 times: at least 80 % good with the rule.
3. 1.6 times: the robot's own arm over 10 N in at most half as many people as before.
4. 1.4 times: at most 3 points below the present way.

Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person. An error or no starting posture is a miss.

Signed: Claude (Anthropic), on Naveen's laptop
