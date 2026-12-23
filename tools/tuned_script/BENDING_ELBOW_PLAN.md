# Sleeve on when the person bends the elbow during the pull: the plan before the test (card 385)

Written and committed before the test. Simulation only, MuJoCo 4.2.0, tube body, true cloth friction (elliptic cone, `impratio` 100), `onboard`.

**Problem before.** The repaired sleeve script (card 382) turns 15 cm beyond the elbow. If the person bends the elbow by about 15 degrees while the robot pulls, the sleeve
catches in the crease. The robot then waits for the cloth to press less, and waits for ever. In practice it succeeded for 48 % (29 of 60) of these people.

**What did not work.** Turning 8 or 10 cm beyond the elbow for everybody: better for the bending elbow (84 and 86 % of 50), worse for still arms with eight kinds of sleeve (97 and 99
of 120 instead of 111).

**What changed in the script.** It still turns at 15 cm. It turns up to 5 cm sooner by itself in two cases:

| Option | When |
|---|---|
| `see=0.05` | the angle of the elbow has changed by 4 to 10 degrees since the start (the more, the sooner) |
| `ease=0.05` | it has stood still for one second because the cloth presses with more than 8 N; then 5 mm sooner with each step it waits |

It uses only what the script knows already: the measured place of shoulder, elbow and wrist (2 cm wrong), and the force of the cloth.

**Practice** (used people 446000 to 446299, rows in `results/385_practice_*.csv`), same people for both scripts:

| | Script of card 382 | New |
|---|---:|---:|
| Elbow bends during the pull, five robots | 34 % (17 of 50) | 78 % (39) |
| The other five kinds of arm, five robots | 86 % (214 of 250) | 86 % (216) |
| Eight kinds of sleeve, still arm, Panda and Jaco | 92 % (111 of 120) | 94 % (113) |

Of the 300 people in the first two rows 24 were better and 0 worse.

**Test.** 300 new people (451000 to 451299), never used before, five robots in turn, both scripts on the same people. A run is good when the sleeve is at least 60 % up the upper arm,
no force on the person goes above 10 N, and there is no error.

- Part A, 451000 to 451149: the person bends the elbow during the pull.
- Part B, 451150 to 451299: the other five kinds of arm in turn (usual, small, large, 15 degrees straighter, 15 degrees more bent).

| Mark | Needed |
|---|---|
| 1. Part A, good with the new script | at least 65 % (98 of 150) |
| 2. Part A, better than the script of card 382 | at least 15 points, p < 0.01 (sign test, same people) |
| 3. Part A, over 10 N | not more runs than with the script of card 382, plus 3 |
| 4. Part A, each robot | at least 50 % (15 of 30) |
| 5. Part B, compared with the script of card 382 | at most 4 points worse |

There is one test. If a mark fails, that is the result.
