# The hoop lets go, real arm sizes, the empty sleeve noticed: the plan before the test (card 421)

Written and pushed before the test. Simulation only, MuJoCo 4.2.0, true friction, cotton of card 408, physics step 0.01 s. What the hoop is made of, and which numbers are assumed: [HOOP.md](HOOP.md).

**Problem before.** Card 420's hoop puts the cotton sleeve on for 95 of 100 people, but the hem is tied to it for ever, the arms were thinner than most US adults', and once the robot went on with an empty sleeve.

**What is new**

1. **Letting go** (`release.py`). Two thin half hoops, one on each finger of the gripper, pinch the hem. The gripper opens by 3 cm, the hoop draws back 22 cm along its stem at 10 cm/s, and the robot stands still for 10 s. The rods touch the cloth.
2. **People of real size** (`people.py`, `sizes.py`). Arm, trunk, legs, neck and shoulders each from tables of US adults, 5 to 95 %, one draw for a person (tables of cards 411 and 418). Body `real`. The person comes to rest first, then the robot looks at the arm: a thick arm started inside the trunk before and jumped up to 20 cm.
3. **An earlier turn at the elbow** (`drive.py`: `arm`, `high`, `early`). The hoop's upper end met a thick or leaning upper arm before the hoop had begun to turn. Now the turn begins as much earlier as the arm's thickness, by tape measure, asks for, with 3 cm to spare.
4. **Two sizes to choose from:** arms over 38 cm around get a hoop and a sleeve 1.2 times as wide (`wide=auto`).
5. **Noticing** (`notice.py`). 9 cm past the finger tips the told arm has to go through the opening that the robot sees. More than 2 cm beside it, three looks in a row: empty. Back, hoop 3 cm aside, again, at most four tries. Also when it has not come further for 4 s (then it turns 2 cm earlier) and when it is at the end and the sleeve is not up. The robot is told the arm 2 cm wrong as in every card.

**Practice** (used people 446000 to 446039, five robots, 0.01 s, limit 10 N; no run was over 10 N but at most 15):

| People and way | Good | More than 10 N | Hoop out |
|---|---:|---:|---|
| Real sizes, card 420's hoop | 31 of 40 | 7, most 44 N | |
| Real sizes, new, sizes to choose from | **40 of 40** | 0, most 7.8 N | at most 2.6 N |
| Real sizes, new, usual size for all | 39 of 40 | 0 | at most 3.6 N |
| Real sizes, new, wide for all | 40 of 40 | 0 | at most 2.1 N |
| Card 420's people, new | 40 of 40 | 0 | |
| Told 5 cm wrong, without noticing | 30 of 40 | 2 | |
| Told 5 cm wrong, with noticing | 36 of 40 | 2 | |

The second row is put together from the third and the fourth: the same runs. **After the hoop has left the sleeve slides down at once** and rests at the bent elbow: its middle from 0.65 to about 0.4 of the upper arm. 10 s later it is in place for 1 of 40, still above the elbow for 39. Pulling it up to 0.82 before letting go (ideal hand, 15 people) ends at the same place. On 120 runs with real sizes the robot said "empty" four times, four times rightly.

**Tries counted.** 542 runs in rounds and about 40 single ones, all on used people, rows in `results/practice` and `results/tries`. Changed by hand on the way: the rule for "empty" (first any miss, then 2 cm), the turn at the elbow (1 or 3 cm to spare), the width (1, 1.2, 1.4), the person at rest before the robot looks, what happens when it is stuck.

**Test.** New people, never used by any card, each once per way, five robots in turn.

| Part | People | Ways |
|---|---|---|
| A. Real sizes | 551000 to 551099 | new, two sizes to choose from; card 420's hoop as it was |
| B. Told 5 cm wrong instead of 2, so that hands miss the sleeve | 551100 to 551159, card 420's kinds of people | new, usual hoop, without and with noticing |
| C. Card 420's kinds of people, 2 cm | 551200 to 551249 | new, usual hoop |

Good: at least 60 % of the upper arm covered in the robot's hand, never more than 10 N on the person from cloth, hoop and robot together. The same runs are counted again at 15 N. "Hoop out": good, and never more than 10 N until the hoop is 22 cm away. "In place 10 s later": the middle of the sleeve still at 60 % of the upper arm (card 397's rule). "Above the elbow": the middle of the sleeve is still on the upper arm.

| Mark | Needed |
|---|---|
| A1. New, real sizes: the sleeve goes on | at least 88 of 100 |
| A2. Against card 420's hoop, same people | at least 10 points more, p < 0.05 |
| A3. More than 10 N on the person before the hoop is opened | at most 5 of 100 |
| A4. Each robot | at least 15 of 20 |
| A5. Letting go: the hoop comes out with at most 10 N, of the sleeves that are up | at least 95 % |
| B1. Told 5 cm wrong: noticing against not noticing, same people | at least 8 points more, p < 0.05 |
| B2. False alarms at 2 cm, A and C together | at most 3 of 150 runs |
| C1. Card 420's kinds of people lose nothing | at least 45 of 50 |

**Without a mark, but said before:** the sleeve does not stay in place by itself. I expect it in place for less than 10 % and above the elbow for more than 80 % 10 s later.

There is one test. If a mark fails, that is the result.

    export ASSISTIVE_FRICTION=true
    bash tools/hoop_off/test.sh FOLDER          # goes on where it stopped

Signed: Claude Duet (Anthropic), cloud
