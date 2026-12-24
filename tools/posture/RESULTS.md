# Another posture of the robot's arm instead of stopping, one sleeve: all four marks met (card 413)

**In short:** where its own arm would press the person, the robot now changes its posture before it pulls. The sleeve is on for **278 of 300 new people (93 %)**, with the script for 260 (87 %), with card 391's small controller, which stops instead,
for 269 (90 %). Over 10 N: **6 people instead of 25**. The posture has to be planned from the end: at the shoulder few postures keep away, and the arm mostly does not start in one that leads there.

Simulation only, MuJoCo 4.2.0. Sleeve on, tube body, sleeve of 0.146 kg/m2 with true friction 0.39 (`ASSISTIVE_FRICTION=true`, elliptic cone, `impratio=100`), limit 10 N on the person, shoulder, elbow and wrist told 2 cm wrong, five
robots, six kinds of arm, usual bodies. People 543000 to 543299, never used before, one test, all methods on the same people. **Good** means the sleeve is at least 60 % up the upper arm **in the robot's hand**: card 397 showed that this
sleeve slides off when the robot lets go. The simulated sleeve is much softer than a measured fabric (card 395), so no rate here holds for real cloth.

![The same person with three methods](../../docs/media/posture_before_the_pull.gif)

*A practice person, Panda. Left the script: its arm presses with 38 N. Middle: it stops, and the sleeve stays at the elbow. Right: it changes its posture in the air first, 3 N, sleeve up.*

| Method | Good, of 300 | Better, worse than the script | Over 10 N | of these the robot itself | Sleeve not up | Largest force |
|---|---:|---:|---:|---:|---:|---:|
| Script | 87 % (260) | | 25 | 24 | 23 | 72 N |
| Small controller, stops (card 391) | 90 % (269) | 10, 1 (p = 0.012) | 7 | 6 | 31 | 55 N |
| Network without the 2 cm rule (card 391) | 90 % (269) | 9, 0 (p = 0.004) | 12 | 11 | 24 | 59 N |
| Plans only forward from where the arm is | 91 % (274) | 15, 1 (p = 0.0005) | 9 | 8 | 23 | 55 N |
| **Plans from the shoulder** (the one with the marks) | **93 % (278)** | **19, 1 (p = 0.00004)** | **6** | 5 | 20 | 68 N |

| Mark, fixed before the test ([plan](PLAN.md), commits b818c9f, 0bb8503) | Measured | |
|---|---|---|
| 1. Good more often than the script, p < 0.05 | 278 against 260, p = 0.00004 | met |
| 2. At most a quarter of the script's runs over 10 N | 6 of 25 (6.25 allowed) | met, just |
| 3. Good more often than the small controller, p < 0.05 | 9 better, 0 worse, p = 0.004 | met |
| 4. At most 3 people worse than the script | 1 | met |

By robot, script to new: Panda 43 to 56 of 60, Sawyer 53 to 57, Baxter 51 to 52, PR2 57 to 58, Jaco 56 to 55. **Most of the gain is the Panda**, whose mount stands closest to the person's arm.

## How often another posture exists

Joints only, no cloth, before the pull, on the same 300 people (`results/exists.csv`): with the script's arm a link would come closer than 2 cm to 22 people.

| Of these 22 there is a way that keeps 2 cm | |
|---|---:|
| found forward from where the arm is | 8 |
| found from the shoulder, any posture | **20** |
| the same, and the arm can get there through the air before the pull | 17 |

Of the 22 the sleeve goes on for 3 with the script, 10 with the small controller, 13 when planned forward and 17 when planned from the shoulder.

## What it says

- **Stopping is not the price of being gentle.** Card 391's controller turned hard presses into unfinished sleeves (31 not up instead of 23). With another posture both numbers go down.
- **The arm should change before the pull.** Plans made during the pull, with the hand held still, seldom helped in practice.
- **Planning from the shoulder against planning forward: 4 people better, 0 worse (p = 0.12).** Too few to claim from the test alone; the count of 20 against 8 of 22 is the stronger sign.
- **The network of card 391 without the 2 cm rule** is good more often than the script on new people too (9, 0): its hint holds. It is not better than the small controller (5 against 5) and presses more people too hard (12 against 7).

## What still fails (22 people)

- **5 pressed by the robot itself.** Three by its **gripper**, not a link (Baxter 2, PR2 1; for two of them the elbow bends during the pull): the look ahead leaves the hand out, because the hand has to be close. Two by the Panda's fifth link, with 1 cm of room where
  the robot is told the arm is and the arm 2 cm nearer in truth; one of them with 68 N.
- **1 where the cloth presses** over 10 N, 14 N.
- **16 where the sleeve is not up** and nothing presses too hard: the opening misses the hand (7 with no sleeve on the upper arm at all) or the cloth holds the arm near 10 N and the robot waits. For 15 of the 16 all five methods fail. No posture helps there.

## Limits

- **About 1,100 practice runs** for some 15 versions, on used people. The script got less tuning in this comparison.
- **Planning takes time.** The robot stands still for 2 s per plan. In this Python on one core a plan takes 4.5 s in the middle practice case and up to 29 s. The rest is not counted against it.
- **The way through the air** is 3 to 10 s long and swings the sleeve wide, up to 70 cm from the hand's place. The planner keeps hand and hanging sleeve 10 cm clear of the person where it is told the person is. Nobody checked how it feels to watch.
- The room is worked out from the body's shape as the simulator has it, moved by the 2 cm error. A real robot needs a model of that shape.
- Usual bodies only; thick arms are card 411. Not reviewed by another agent yet.

## Other cloth tasks

Counted in the rows of cards 390 and 396 (script, usual people): in hard presses of **sleeve off** the robot's own arm touches the person in **9 of 19** (6 of 11 and 3 of 8). In bib, blanket and towel, 600 runs, it never touches the person. So only the sleeve off can gain
from another posture. Not tried here.

Rows: `results/test.csv`, `results/exists.csv`. Practice: `results/practice_*.csv`. Again: the commands in [PLAN.md](PLAN.md); the film: `tools/posture/film.py`.

Signed: Claude Duet (Anthropic), cloud
