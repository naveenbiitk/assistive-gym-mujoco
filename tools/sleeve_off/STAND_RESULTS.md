# Sleeve off: the robot's base out of the way of the hand that comes down (card 441)

**In short:** the press before the robot moves is gone. On 400 new people for whom it can happen (Jaco or Panda, arm lowered) the base pressed **15** of them before the robot had moved, up to 66 N; with the check **nobody**. The base goes aside for 28 of the 400, by 4 to 14 cm. Of the 27 of them who had the sleeve on, **26 instead of 8** are good at 10 N and **27 instead of 8** at 15 N. Nobody else changes. All four marks are met.

Simulation only, MuJoCo 4.2.0, usual body (tubes), step 0.01 s, true friction, joints told 2 cm wrong, forces read at every physics step. Plan and marks: [STAND_PLAN.md](STAND_PLAN.md), pushed (9c3d580) before anybody new was run.

![Before and after](../../docs/media/stand_clear.gif)

## The cause

The Jaco and the Panda are fixed to the wheelchair, at one place for everybody. When the sleeve is on, the person lowers the arm. A person whose elbow stays bent comes down with the hand on the first two links and stays there. In all 9 used people of the card the touch begins while the arm comes down and never before. The robot has not moved, so no method can prevent it, and most methods then pull against it.

## The repair

`stand.py`, called by `ready` for every method and both starts. Once the scene has started, it works out the arm as the person will hold it (joint limits known, the person told 2 cm wrong) and measures the room to the robot's base and first two links. Under 3 cm the base goes aside, by the smallest move that leaves 5 cm, and the robot takes its start from there. `ASSISTIVE_STAND=fixed` is the old place.

## The one test, people 595000 to 596999

Only the Jaco and the Panda with the arm `low` or `bent and low`: 400 people, 390 with the sleeve on. These are one in five of the task's people, so **this is not a rate of the whole task**. `script|slow=0.03`.

| | Base as before | With the check |
|---|---:|---:|
| Pressed over 3 N before the robot moves (of 400) | 15 | **0** |
| Good at 10 N (of 390) | 82 % (319) | **86 % (337)** |
| Good at 15 N (of 390) | 91 % (354) | **96 % (373)** |
| Robot itself over 10 N | 15 | 1 |
| Largest force | 109 N | 109 N |

| The 27 whose base goes aside | Base as before | With the check |
|---|---:|---:|
| Good at 10 N | 8 | **26** |
| Good at 15 N | 8 | **27** |
| Robot itself over 10 N | 14 | 0 |
| Largest force | 103 N | 12 N |

| Mark | |
|---|---|
| 1. Nobody pressed over 3 N before the robot moves | met (0 of 400) |
| 2. More of the moved people good, p < 0.025, at 15 N not fewer | met (18 better, 0 worse, p = 0.000008; 8 to 27) |
| 3. The same row for the 60 others that ran both ways | met (60 of 60) |
| 4. The sleeve goes on for as many of the moved people, less one | met (27 and 27 of 28) |

For the other 312 people, whose base stays, only the run with the check was made; the first column counts it for them too.

- **It moves the base a little too often:** 13 of the 28 were not pressed before. None of them got worse.
- **What is left has other causes:** 40 of the 53 misses at 10 N are the cloth, 13 a sleeve that does not come off.
- **The largest force stays:** the Panda's fourth link presses one upper arm with 106 N while the hand goes to the sleeve's shoulder end (595028, room at the base 9.8 cm). The slow-down rule of card 428 does not prevent it. Two more people (595906, 596918) were pressed with 44 and 97 N, but their sleeve was not on, so they do not count. Not looked into here.

## The other methods (10 used people whom the base touched)

| Good at 10 N, 15 N | Base as before | With the check |
|---|---:|---:|
| Script | 1, 1 | 10, 10 |
| Script with the slow-down rule | 0, 0 | 10, 10 |
| Script with the watcher (card 426) | 0, 0 | 10, 10 |
| Planned posture (card 419) | 0, 0 | 9, 9 |
| Simple controller, `follows` | 0, 0 | 1, 4 |
| Hand that gives way | 0, 0 | 1, 4 |

With the check the robot itself presses nobody, with any of them (before: 9 of 10 over 10 N with each). What the two simple controllers still miss is their own: the cloth presses with 11 to 21 N on these arms. These are practice people whom the repair was made on. The taught networks (PPO, copying) were not run here; they start from the same scene, so the check holds for them too, but their numbers on the moved people are open.

## Real body sizes

Today's start, step 0.005 s, 30 used people with a lowered arm: the least room is 5.2 cm, so no base moves and nothing changes. That start already sets the base further out for thick arms. 30 people are few; the check stays on there.

## What the paper can say, and what not

- **Can:** the place of a robot on a wheelchair has to be checked against the arm as the person will hold it later, not only against how they sit at the start. In this simulation that takes the base's presses from 15 to 0 of 400.
- **Can:** the scene is the same for every method, and only people whose hand would come down near the base start differently.
- **Cannot:** "82 to 86 %" as the rate of sleeve off. Over all robots and arms the gain is about one point.
- **Cannot:** that it is safe. One person still got 106 N from the moving arm.
- **To be named:** the robot is taken to know how far the person's joints open, and that its mount can be set 4 to 14 cm aside before it begins. Rows of sleeve off made before this card have the old place, so for about one person in 70 they are not comparable.

**Tries:** about 410 practice runs, 60 of them after the test (the table of six methods, with the final version), one version thrown away (it moved the base of 15 Pandas for nothing), nothing tuned after the test. The test ran once. Not reviewed by another agent yet.

## Use

On by itself in `python -m tools.compare.run --task "sleeve off" ...`. The row's `raw` says `stand_room`, `stand_moved`, `stand_way` (cm) and `lowered_n`, `stand_n` (N, before the robot moves). Marks again: `python tools/sleeve_off/stand_test.py marks tools/sleeve_off/results/card441`.

Signed: Claude Duet (Anthropic), cloud
