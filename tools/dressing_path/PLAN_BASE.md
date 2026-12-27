# The foot of the robot out of the way of an arm that bends: plan and marks before the test (card 505)

MuJoCo 4.2.0, true cloth friction, physics step 0.005 s, every robot told the person 2 cm wrong, card 499's slow-down rule (`ASSISTIVE_LIMITS=all`). Usual body and real US sizes on the repaired body (card 453). Dry skin.

**Question.** With every repair of card 499, 26 known runs on 4 people still end with the hand pressed onto the Jaco's first link, up to 97 N, under every method. That link turns about its own axis, so no joint takes it away. Does another place of the base end that, and what does it cost?

## What was found on used people

**The cause.** Three of the four belong to the posture "elbow bends mid-pull", the fourth to the same posture held from the start. When the person bends shoulder and elbow 15 degrees further, the hand comes 7 cm down and 8 cm inwards and lands on the first link beside it. The methods have no part in it.

**A correction to card 499.** Its tries of other places went through `ASSISTIVE_ARM=front=0.05` and `out=0.05`. The start already moves the base 5 cm to the front where the sitting arm is closer than 8 cm (`fit`, card 353), so `front=0.05` changed nothing for a person whom it then no longer moved (562286, usual body: the same run). The rule for thick arms writes its own `out=` over the one asked for (604166, 606231: the same runs). "5 cm to the side did not help" was therefore tried on two people, not four. Here a move is always added to what the start did.

**The check** (`base.py`, `clear=1`). Once the person sits there, the robot works out the arm as it would be with shoulder and elbow bent 15 degrees further than now, whoever sits there, and measures the room to the foot and the first link. Under 3 cm the base moves, by the smallest move that leaves 5 cm. The two numbers and the search are card 441's for sleeve off (`tools/sleeve_off/stand.py`); nothing was tuned. The new place must leave 3 cm between the foot and the wheelchair or the legs and must not be closer to the person as they sit. The card's own idea, the arm 7 cm straight down, misses two of the four people and would move a third of all.

| All used people with this step and these bodies | Looked at | Room under 3 cm | Known pressed people among them |
|---|---:|---:|---|
| Jaco, usual body | 383 | 17 (4.4 %) | all |
| Jaco, real sizes | 281 | 14 (5.0 %) | all |
| Panda, usual body | 382 | 4 (1.0 %) | none is pressed |
| Panda, real sizes | 281 | 4 (1.4 %) | none is pressed |

**The 30 pressed runs again** (5 people: the four, and 599096 whom the second link pressed), all on the Jaco:

| | Robot over 10 N | Good at 10 N | at 15 N | Sleeve up |
|---|---:|---:|---:|---:|
| today's place | 30 | 0 | 2 | 22 |
| today's place, every movement of the rule shaken by a thousandth (control) | 27 | 1 | 3 | 22 |
| the base moved as far, for the same people, to where the least room is left (control) | 25 | 1 | 2 | 15 |
| **the check** | **0** | 20 | 24 | 24 |
| the base 10 cm lower for everybody | 0 | 14 | 16 | 16 |

The second control is no full one: for 604166 and 606231 (4 runs) every move of 4 to 6 cm gives some room, and nobody presses. For the other three people 25 of 26 runs stay pressed, up to 58 N.

**What a place costs somebody who did not need it.** 40 used people with the Jaco (card 499's test people), 5 methods, both bodies, against the recorded rows; the base moved for all of them:

| Good at 10 N, at 15 N, of 80 each | Today | 10 cm lower | 6 cm further to the front |
|---|---:|---:|---:|
| our script | 71, 76 | 70, 73 | 69, 73 |
| simple controller | 50, 71 | 53, 69 | 52, 73 |
| PPO | 74, 76 | 73, 75 | 76, 77 |
| plain copying | 65, 71 | 59, 63 | 61, 66 |
| Diffusion Policy | 62, 74 | 57, 69 | 60, 72 |

**So no new place for everybody.** 10 cm lower leaves every one of the 664 used scenes with a Jaco at least 5 cm of room and would be the simplest rule. But it costs the taught methods 12 and 14 good runs of 240 at 10 and 15 N, the two scripts -2 and 5 of 160; they never saw the robot start from there. 6 cm to the front presses one person anew (695091, 55 to 71 N by the third link, four methods), who has 17 cm of room today. The base moves only where it has to.

**The Panda.** Its foot has pressed nobody. The check is the same for both robots on the wheelchair, because nothing about the rule is special to the Jaco. The flagged used people with a Panda ran too: 10 scenes (7 of them move), 50 runs, 31 to 32 good at 10 N and 40 to 45 at 15 N, nobody pressed by the robot before or after.

## What a test can show

The press is rare: about 1 in 100 people with a Jaco, so 1 in 500 of the task's people, and none of cards 487's and 499's 400 new people had it. A test on a few hundred people of the whole task would show nothing. So this test looks at the start of many people, which costs 2 s each, and runs the methods on those whose base moves. About 45 of 1,000 people with a Jaco and 10 of 1,000 with a Panda will be moved on each body, and about 10 of them pressed today. **The rates of the moved people are not rates of the task.** Weighted, the whole change can be at most about 1 point.

**Tries.** The check: one version. Places for everybody: two. Card 499 tried seven on four people. Used people run for this: 30 known runs in 5 versions, 880 practice runs, 100 with the Panda.

## What runs, once

New people 740000 to 744999, reserved on the hub: 1,000 with a Jaco and 1,000 with a Panda. `bash tools/dressing_path/test_base.sh OUT`; tables: `python -m tools.dressing_path.base_table OUT/scan_*.jsonl -- OUT/rows_*.csv`.

1. The start of everybody, on both bodies: whose base moves, where to, and whether the robot still finds a start.
2. Everybody whose base moves, 5 methods (`way, by the elbow`, the simple controller, PPO, plain copying, Diffusion Policy; the first training of each), with today's place and with the check.
3. Of those with a Jaco whose base stays: everybody with less than 5 cm of room, and 10 of each of the six postures, with today's place. Is somebody pressed whom the check misses? Every sixth of them also with the check: must come out identical.

Good: the task's own rule and at most 10 N, all presses added up; beside it 15 N. A stopped run is a miss and not a press.

| Marks | |
|---|---|
| M1. Moved people, runs in which foot or first link press over 10 N | at most a tenth of today's. With fewer than 5 pressed people today the test says nothing about it, and the used people have to carry it |
| M2. New presses over 10 N by any part of the robot | at most a quarter of those that go |
| M3. Moved | at most 1 person in 20 of those looked at on each body (the card's mark), and nobody is without a start who has one today |
| M4. Moved people, all methods together, at 10 N and at 15 N | not fewer good than today; no method loses more than 5 points at either |
| M5. The taught methods (PPO, copying, Diffusion Policy) against the scripts | their change on the moved people, at 15 N, at most 10 points behind the scripts' change. More, and the comparison is not fair without new training |
| M6. People whose base stays | foot or first link over 10 N on at most 1 person; those run both ways all identical |

**If M1 to M6 are met** the check belongs under every method. Whether the final test should take it is another question and is answered with the numbers.

**Not in it.** Moist skin on new people, second and third trainings, sleeve off (it has card 441's check), other tasks.

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
