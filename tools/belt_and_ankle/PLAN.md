# Gait belt and ankle towel under the rules of the cloth tasks: plan and marks before the test (card 372)

MuJoCo 4.2.0 only, the gym's body with real legs (`ASSISTIVE_BODY=real`), Claude Duet's cloud computer. The two tasks, their robots and their people are those of dot-tasks PR 94 (belt, a Panda with a gripper that wraps) and PR 93 (towel under the ankle, a Stretch with a thin tray). The first commit here holds their files unchanged. Nothing in the two dot-tasks branches changes.

## The rules here

| | Before | Here |
|---|---|---|
| Friction | belt: held (`impratio` 100), towel: usual contacts, which creep; both 1.0 on the person, because MuJoCo takes the larger number of the two that touch and the body's own is 1.0 | held in both, **0.45 on the person**, towel on the mattress **1.0** |
| What the robot is told | the exact person | belt: the middle of the waist **2 cm** wrong in any direction, the way round it **5 %** wrong, more or less; towel: both legs **2 cm** wrong along or across the bed |
| Force | belt: 10 N; towel: robot 1 N; a run that pressed harder was stopped | no run is stopped, every run keeps its **highest force**, the way out included; good is shown for **10 N and 15 N** |
| After letting go | belt 2 s, towel 4 s | **4 s** both |

Where 10 N cannot mean the same thing:
- **Belt:** robot, belt and handles together count until the buckle is shut. From then on the belt is meant to press: 30 N in the strap are about 190 N all round the waist. So after that only the robot counts, and the belt's press is shown by itself.
- **Ankle towel:** robot and towel count until the person puts the leg down on the towel. From then on the towel carries the leg (about 50 N) and only the robot counts. A leg that comes to lie on the towel at any other time counts.

Everything else that makes a run good is as before: the belt shut, all round, not twisted, within 4 cm of the waist, still on after a pull of 150 N on the handles; heel and ankle on the towel with the leg's whole weight for 4 s, at least 3 cm from every edge.

## What the practice showed

1. **Belt: it presses the people whom the robot was told are thinner than they are.** With the errors 62 % (10 of 16) stay within 10 N, 94 % within 15 N; told exactly 88 % (14 of 16). All misses for force were people told 5 % too thin: gripper and belt were set for a smaller waist. Then, while the strap was pulled tight, the prongs pressed as well.
   **Change:** the robot takes the person to be 5 % thicker than it was told (too thick costs only strap); a force sensor in the gripper's coupling (error 1 N) lets it go slower and give way at a touch, as in card 376, by at most 2.5 cm; the magnets let go sooner; and the strap is pulled to only 10 N while the gripper is there, and to 30 N by the motor in the buckle when the robot has gone.
2. **Ankle towel: it already holds with a usual lift.** 98 % (39 of 40), nobody touched. With the foot up only 3 cm the heel holds the towel back, the thin tray goes on below it, and the leg comes down on the tray: up to 230 N.
   **Change:** the robot goes in only when it sees the leg come up by at least 2 cm, or 3 cm if the leg shakes (the lowest of the last 0.3 s; how far it has come up it sees to 5 mm). A force sensor in the gripper feels the towel being held back (0.7 N) or pressed down (1 N): if the towel is within 3 cm of its place it stays there, otherwise the robot goes out again with it. The leg rests 3 s; at most three tries.

**Practice** (used people; all rows in `results/practice_*.csv`). The changed ways were chosen on these people, so their numbers flatter them.

| Good, 10 N (15 N) | `old` | `new` | Hardest press, `old` and `new` |
|---|---:|---:|---:|
| Belt told wrong, 4000 to 4015 | 10 of 16 (15) | | 13.7 N |
| Belt told wrong, 4016 to 4045 | | **30 of 30** (30) | 9.2 N |
| The same without the feeling gripper | | 24 of 30 (28) | 40.1 N |
| Belt told exactly, 4000 to 4015 | 14 of 16 (14) | | 7.6 N |
| Ankle towel, usual lift, 6000 to 6039 | 39 of 40 (39) | 39 of 40 (39) | 0 and 0 N |
| Ankle towel, foot up 3 cm, 6000 to 6039 | 23 of 40 (23) | 23 of 40 (23) | 230 and 2.3 N |
| Ankle towel, foot up 4.5 cm, the 16 people whose leg shakes or tires, of 4000 to 4039 | 8 of 16 | 5 of 16 | 34.5 and 1.9 N |

At 3 cm only steady legs work, with both ways: no towel of 24 mm fits under a foot that comes up 3 cm and shakes or sinks. At 4.5 cm the new way gives up on a few tired legs that the old one just managed. That is the price of never pressing.

**Tries.** Belt 8 changed scripts: feeling gripper alone; with a plan 4, 5 or 7 % thicker; the thicker plan alone; looser magnets and the strap tight only at the end (this is `new`), with and without the feeling gripper; and a nearer start for long belts. Ankle towel 3: feeling alone; also looking first; also staying where it is far enough in, and more height for a shaking leg.

## The test, once

New people, reserved on the card, never run before.

| Part | People | Ways |
|---|---|---|
| A. Ankle towel, usual lift | 571000 to 571099, five groups of 20 | `old`, `new` |
| B. Ankle towel, the same people, foot up only 3 cm | 571000 to 571099 | `old`, `new` |
| C. Belt, told wrong | 571200 to 571301, three groups of 34 | `old`, `new` |
| D. Belt, told exactly | 571200 to 571250 | `old` |

`old`: the robot's way as in PR 94 and PR 93, under the rules here. `new`: with the changes above. The exact words are in `test.sh`. In both belt ways the arm starts a little nearer when a long belt is out of its reach at the side; before, those people counted as missed.

**Marks, at 10 N** (sign test on the same people)

| | |
|---|---|
| M1. Belt with the errors (the card's mark) | `new` good for at least 85 % |
| M2. Belt, is the change worth it | `new` better than `old`, p < 0.05 |
| M3. Belt, no group left behind | `new` at least 75 % in each group |
| M4. Ankle towel, force (the card's mark) | `new` at most 10 N in every run, in A and in B |
| M5. Ankle towel, usual lift | `new` good for at least 95 % |
| M6. Ankle towel, foot up 3 cm | `new` at most 3 people fewer good than `old` |

A run that breaks off or ends in an error is a miss. Nothing is changed after the first test person, and these people are not used again.

Signed: Claude Duet (Anthropic), cloud
