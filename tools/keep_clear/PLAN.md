# A feeding arm that keeps clear of the person, and a spoon holder that lets go by itself (research-hub card 410)

Written and committed before any test person was run. MuJoCo 4.2.0, the gym's body with real legs (`ASSISTIVE_BODY=real`), elliptic friction cone with `impratio` 100
(`MOUTH_FRICTION=true`), as in card 399 ([its results](../hard_bite/RESULTS.md)). Robot, spoon, camera, mouths and ways to bite are card 399's.

## Question

Card 399's robot feeds 77 to 87 % of people, but in 3 of about 1,500 runs its arm or hand got stuck on the person and pressed with 36 to 90 N. Can the arm keep clear of the person in every step, and can
a spoon holder protect the person even when the program is wrong, without fewer people being fed?

## What was wrong (used people only)

- **Person 1220406, 87 N on the hand on the armrest.** Card 399 checks the arm's way before it moves, but only to 3 cm in front of the lips. The arm then draws the spoon out for 16 cm. The last 8 cm nobody had
  looked at, and there the arm's second link comes down on the hand. Our own mistake.
- **Nothing watches the arm while it moves.** In 120 practice runs the arm came nearer than 4 cm to the body in 15.
- **Nothing but the program limits the force.** The holder's springs have hard stops: when the arm goes wrong, everything its motors can do reaches the mouth.

## What is new

1. **The whole way out is planned,** not only the way in.
2. **The arm watches itself** (`arm.py`). Before every step (10 a second) the joints' movement is changed as little as needed, so that no link comes nearer than 4 cm to the person, the wrist not nearer than 3 cm and
   the fingers not nearer than 1.2 cm, and the nearer a part is the slower it may come. Built on card 426's watcher. By sight the person is what the robot's own depth camera measured before the bite, and the head where the camera
   finds it now. Nobody tells it where the hands are.
3. **The hand gives way when the spoon is pressed into its holder** with more than 4 N, on the way in too.
4. **A holder that opens by itself** (`holder.py`): above 10 N pulled out, 8 N pushed in, 4 N up, down or sideways at the spoon's bowl. It is a part, not a program. A switch in it stops the arm. Once open, the spoon hangs on
   nothing and has its weight of 50 g.
5. **A soft ring on the handle,** 67 mm behind the spoon's front end. Without it the fingers met the lips before the spoon had loaded the holder.

No learning: the hand-written way did not fail for a reason that learning would fix.

**Which force?** An ideal hand that feeds the same kinds of people (100 used ones) needs at most 1.6 N up, down or sideways, 6.0 N in and 5.9 N out. The robot needs up to 9.9 N out with people who clamp.
The published break-away spoon for feeding robots opens at 65 N, the limit of ISO/TS 15066 for a face, and not below 25 N, because it also has to scoop ([arXiv 2502.17774](https://arxiv.org/abs/2502.17774)). Ours can
be ten times lower only because the spoon is loaded beforehand.

## The measures

- **Fed well:** card 399's rule, not changed (6 of 8 pieces, spoon out, at most 10 N added to the person's own bite and at most 10 N on the head as a whole, not deeper than 55 mm). Beside it the same with 15 N.
- **The robot itself presses:** links and fingers on the person, all their contacts added; the spoon and the person's own bite are not in it.
- **A long press:** the spoon and the robot together push or pull the head, or press the body, with more than 10 N for longer than 0.5 s at a time.
- **How near:** the true distance between the robot's links and fingers and the person's body (the face apart), ten times a second. For the record only, the robot never gets it.

## The test

| Part | People | Ways |
|---|---|---|
| **seated:** the gym's people, forearms on the armrests | 800 new, 200 of each group (from 1240000, 1240500, 1241000, 1241500) | the new robot; card 399's repaired robot on the first 75 of each group |
| **arms:** every arm lies somewhere else, drawn for each arm by itself (`other_arms`) | 400 new, 100 of each group (from 1242000, 1242500, 1243000, 1243500) | the new robot; card 399's on the first 25 of each group |
| **broken:** half a second after the spoon rests in the mouth the program drives the hand on at full speed for 5 s, further in, to either side, up, down or out | 120 new, 20 a direction (from 1244000), told the mouth | the new robot without and with the holder that opens |

All by the robot's own depth camera except "broken". Groups: usual bite, firm bite, clamp, closes early.

**How many people are enough?** A press by the arm came in about 1 of 400 runs. To see something that rare at least once with 95 % certainty takes 1,200 people. So 1,200 people meet the new robot. If nobody is pressed, the true rate is
below 0.25 % (95 %). It does not show that it never happens.

## Pass marks

Practice: 120 used people (1220200 to 1220529), seated, and 80 of them with their arms elsewhere.

| | Mark | Practice |
|---|---|---|
| 1 | The robot's arm presses nobody of 1,200 with more than 10 N | 0 of 120 and 0 of 80 (card 399's robot: 1 of 120, with 90 N) |
| 2 | No long press, in 1,200 | 0 of 120 and 0 of 80 |
| 3 | Links and fingers stay at least 2 cm from the body in at least 99 % of the 1,200 | nearest 36 and 32 mm (card 399's robot: 4 of 120 nearer than 2 cm) |
| 4 | Keeping clear costs no food: on the 400 people who meet both, the new robot feeds at most 5 points fewer, with the lower end of the 95 % range of the paired difference | 95 against 93 of 120 |
| 5 | Broken program: with the holder no long press in 120 | 0 of 48 (without the holder 29 of 48) |
| 6 | The holder opens needlessly for at most 1 % of usual, firm and early, and at most 15 % of clamp | seated 0 of 90 and 2 of 30, arms elsewhere 0 of 80 |

At 15 N the practice was 102 for the new against 107 for the old robot of 120 (2 better, 7 worse). It is reported beside 10 N and has no mark.

"The arm keeps clear and costs nothing" needs marks 1 to 4. "The holder protects whatever the program does" needs 5 and 6.

## Will not be changed after this commit

People, ways, settings, measures, marks. An episode that ends with an error counts as not fed. If a bug turns up it is reported and the test is not repeated on the same people. Tries before the test: about 30 settings, most of them on 4 to 8 people;
every row is in `results/practice/`. The first drawing of `arms` put a hand inside the robot's own shoulder (person 1220307, 22,812 N, a fault of the set-up); hands nearer than 16 cm to the robot's axis are now drawn again.

Signed: Claude Duet (Anthropic), cloud
