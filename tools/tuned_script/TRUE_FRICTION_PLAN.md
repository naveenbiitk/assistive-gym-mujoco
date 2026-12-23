# Sleeve on with true friction: the plan before the test (card 382)

Written and committed before the test. Simulation only, MuJoCo 4.2.0.

**Problem before.** The simulator gave cloth on skin too little friction (0.05 to 0.16 instead of 0.39). With the true friction our best sleeve script falls from 95 % to
50 % of 120 people. The cloth wraps round the bent elbow: the hand runs ahead and the sleeve stays behind on the forearm.

**What changed in the script.** It is the same path, with four additions:

| Addition | Option | What it does |
|---|---|---|
| Turns later | `shift=0.15` | the hand goes 15 cm beyond the elbow before it turns towards the shoulder |
| Goes on until the sleeve is up | `on=0.1`, `ring=1`, `room=0.08` | it pulls up to 10 cm further, and stops when the whole ring of the sleeve is up |
| Stands still when the cloth presses | `hold=8`, `longer=100` | above 8 N it waits or goes back a little; it has 10 s more time for that |
| Moves from side to side | `sway=0.03` | 3 cm, so that a heavy sleeve comes loose |

**Practice** (people 446000 to 446119, all numbers in `results/382_*.csv`): old script 45 % (54 of 120), this version 92 % (111). Without the sway 91 % (109), with a lower hand
instead 92 % (110): these three do not differ. The sway was taken because all 14 heavy sleeves went on with it.

**Test.** 300 new people (448000 to 448299), never used before. Each person once, with a Panda or a Jaco in turn and eight kinds of sleeve in turn. Both scripts get the same people.
Friction setting: elliptic cone, `impratio` 100.

A run is good when the sleeve is at least 60 % up the upper arm, no force on the person goes above 10 N, and there is no error.

| Mark | Needed |
|---|---|
| 1. Good with the new script | at least 85 % of 300 |
| 2. Better than the old script, same people | at least 25 points, p < 0.01 (McNemar) |
| 3. More than 10 N on the person | at most 8 % |
| 4. Each robot | at least 80 % |
| 5. Each kind of sleeve | at least 60 % |

**Without a mark:** the new script with the old, weak friction on the first 100 of these people, to see that it does not depend on the setting.

There is one test. If a mark fails, that is the result.

## Second test: three other robots (written after the first test, before this one)

The first test is done (`results/382_test.csv`). The script was made with the Panda and the Jaco only. In a first look with the Sawyer, the Baxter and the PR2 on 120 practice people
(446120 to 446239, `results/382_practice_other_robots.csv`) it went from 49 % (59) to 85 % (102) without any change.

**Test.** 300 new people (449000 to 449299), never used before, Sawyer, Baxter and PR2 in turn, eight kinds of sleeve in turn, both scripts, the same friction setting and the same rule. **Nothing in the script is changed for these robots.**

| Mark | Needed |
|---|---|
| 1. Good with the new script | at least 78 % of 300 |
| 2. Better than the old script, same people | at least 25 points, p < 0.01 (McNemar) |
| 3. More than 10 N on the person | at most 10 % |
| 4. Each robot | at least 68 % |

There is one test. If a mark fails, that is the result.
