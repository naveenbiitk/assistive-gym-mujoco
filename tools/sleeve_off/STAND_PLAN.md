# Sleeve off: the robot's base out of the way of the hand that comes down, plan and marks (card 441)

Written and pushed before anybody new is run.

**Cause, on 10 used people.** The base of the Jaco and the Panda is fixed to the wheelchair, at the same place for everybody. When the sleeve is on, the person lowers the arm, and the hand comes down on the base's first two links and stays there. All 10 have joints that do not open far; their elbow stays at 65 to 75 degrees, so the hand does not go out in front. No touch before the arm comes down. The robot has not moved, so no method can prevent it.

**Repair, for every method alike.** When the scene has started and before anything moves, the robot looks at the arm as the person will hold it afterwards (joint limits known, the person told 2 cm wrong) and measures the room to its own base and first two links, in the posture it stands in. Under 3 cm the base goes aside, by the smallest of the moves in `stand.py` that leaves 5 cm, not into the wheelchair and not closer to the person; the robot takes its start from there, and the room is measured again. Everybody else starts as before.

**Why 3 cm.** Of 150 used people with these two robots and a lowered arm (446000 to 446149, 562000 to 562599) the 10 whom the base touched had -5.7 to 1.1 cm, all others 4.0 cm or more.

## The one test

- **People:** 595000 to 596999, only the Jaco and the Panda with the arm `low` or `bent and low`: 400 people. Elsewhere it does not happen (0 of 585 people of 561000 to 561599 and of 540 others). So a rate of this test is not a rate of the whole task: these are 1 in 5 of its people.
- **Runs:** `script|slow=0.03`, everybody with the check; the people whose base goes aside, and the first 60 of the others, also with the base where it always was (`ASSISTIVE_STAND=fixed`). For the others the check changes nothing, and the 60 show that. Usual body, step 0.01 s, true friction, MuJoCo 4.2.0, joints told 2 cm wrong. The forces are read at every physics step.
- **Command:** `python tools/sleeve_off/stand_test.py run --out FOLDER`, marks `python tools/sleeve_off/stand_test.py marks FOLDER`.

## Marks

1. With the check the robot presses nobody over 3 N while the arm comes down or before it moves itself (`lowered_n`, `stand_n`).
2. Of the people whose base goes aside, more are good at 10 N than before, exact sign test p < 0.025; and at 15 N not fewer than before.
3. The 60 people whose base stays have the same row both ways, to the last digit.
4. The sleeve goes on for at least as many of the moved people as before, less one.

Beside them, without a mark: good at 10 and 15 N of all 400, how many bases move and how far, largest force.

**Tried before on used people:** about 350 runs, and 150 people only until the arm was down. The 10 people above: 0 good before, 10 good at 10 N with the check. The low arms of 446000 to 446149: 1 of 30 bases moves, the other 29 rows are the same. A first version measured the room before the robot had its start posture and moved the base of all 15 Pandas for nothing; that is repaired. Six methods with that version on the 10 people: the robot presses nobody before it moves, with any of them. Two directions of the move were compared (always forward: one arm pressed with 53 N while the sleeve went on; the smallest move of all: none), so the smallest stays.

**Real body sizes** (today's start, step 0.005 s, low arms of 446000 to 446149): nobody comes near the base, the least room is 5.2 cm, so no base moves and there is nothing to test. The script of that start sets the base further out for thick arms.

One test. What it finds is written down, also if a mark is missed.

Signed: Claude Duet (Anthropic), cloud
