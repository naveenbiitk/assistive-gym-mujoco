# A part of the robot that comes close to the person slows down

Hub card #428. MuJoCo 4.2.0, simulation only, true friction, tube body, 24 December 2026.

**Result: all four marks pass.** On 600 new people a task the sleeve goes on for 87 instead of 84 %, and comes off for 92 instead of 87 %, with at most 10 N. The robot's own arm presses 7 people instead of 52 when the sleeve goes on, and 11 instead of 42 when it comes off. Nothing is learned or planned. In sleeve off a few people who were already pressed are pressed harder, three of them much harder, up to 105 N.

## The problem

Many runs failed although the sleeve was already where it should be: a link or the gripper of the robot leaned on the person with 20 to 90 N. The older rule (`aside.py`, cards 339 and 342) pushes links away with the movement that leaves the hand where it is. That is not enough where the hand itself takes a link against the person, and it leaves the gripper out.

## What changed

A velocity damper (Faverjon and Tournassoud 1987), `damper.py`, 10 times a second:

- A part of the robot closer than 8 cm to the person may come closer by at most 0.3 of what is left to the limit in a step. The limit is 3 cm.
- Of all movements that keep to this, it takes the one next to what the script asks for, and counts the hand's movement most. So the arm turns away first; the hand goes slower only if that is not enough.
- The robot takes the person to be where it is told, 2 cm wrong. It knows the shape of the body.

Switched on by `slow=0.03` in a script's way, off by default.

## The test, once

People 562000 to 562599, both tasks, script and script with the damper, same scenes, laptop. Plan and marks were on the card, and code pushed (030a0f9), before the run.

| | Script | With the damper | Better / worse |
|---|---:|---:|---|
| **Sleeve on, 10 N** | 84 % (502 of 600) | **87 % (520)** | 22 / 4, p = 0.0005 |
| Sleeve on, 15 N | 84 % (503) | 87 % (521) | 22 / 4, p = 0.0005 |
| **Sleeve off, 10 N** | 87 % (497 of 572) | **92 % (525)** | 29 / 1, p < 0.0001 |
| Sleeve off, 15 N | 91 % (522) | 96 % (547) | 26 / 1, p < 0.0001 |

In sleeve off 28 of the 600 did not have the sleeve on at the start; they are left out for both, as always.

| Pressed | Sleeve on | Sleeve off |
|---|---:|---:|
| over 10 N in all | 60 to 19 | 66 to 36 |
| over 10 N by the robot itself | 52 to 7 | 42 to 11 |
| over 30 N in all | 43 to 3 | 18 to 10 |
| largest | 97 to 45 N | **60 to 105 N** |

| Mark, fixed before | Got | |
|---|---|---|
| 1. Sleeve on better at 10 N, p < 0.025 | p = 0.0005 | pass |
| 2. Sleeve off better at 10 N, p < 0.025 | p < 0.0001 | pass |
| 3. The robot itself presses over 10 N at most half as often, both tasks | 13 % and 26 % of before | pass |
| 4. At most 2 % of the people get worse, each task | 0.7 % and 0.2 % | pass |

**By robot, 10 N, script to damper.** Sleeve on: Panda 89 to 102 of 120, Jaco 107 to 110, Sawyer 112 to 114, Baxter 91 to 93, PR2 103 to 101. Sleeve off: Panda 87 to 103, Jaco 97 to 108, the others 0 or 1 more.

## Is the gain the rule's alone?

The tuned simple controllers of card 390 with the same rule, on the 300 used practice people of each task (not a test):

| Good at 10 / 15 N | Sleeve on (300) | Sleeve off (286) |
|---|---:|---:|
| `follows` | 47 / 49 % | 59 / 92 % |
| `follows` with the rule | 55 / 58 % | 60 / 92 % |
| `gives way` | 47 / 48 % | 59 / 90 % |
| `gives way` with the rule | 55 / 56 % | 59 / 91 % |
| our script | 85 / 85 % | 86 / 89 % |
| **our script with the rule** | **89 / 89 %** | **91 / 94 %** |

- **The rule helps every method that puts the sleeve on:** 25 better and nobody worse for `follows`. The robot itself pressed 45 people over 10 N before, none with it.
- **Our script keeps its lead with the rule on both sides:** sleeve on 111 better, 11 worse; sleeve off 102 and 13 at 10 N (p < 0.0001 both).
- **At 15 N there is no proven lead in sleeve off** (15 better, 8 worse, p = 0.21). There the simple controllers fail by the cloth between 10 and 15 N, not by the robot.

## What does not work

- **Some presses over 10 N get harder in sleeve off:** 11 of 572 people, 8 of them by less than 6 N. Three with the Jaco and a low arm get much harder: 31 to 82 N, 27 to 105 N, 22 to 38 N. None of the 11 had been good before (at 10 N). In runs like the three looked at in practice, the robot's base already touches the person's hand before it begins; the damper cannot move a base. Why the press grows is not worked out. The marks count people who succeed, so they do not show this.
- **What is left in sleeve on (80 misses):** 58 times the sleeve does not get up and nobody is pressed, 19 times somebody is pressed over 10 N (16 by the cloth, 7 by the robot, 4 of them by both), 3 never found a start.
- **What is left in sleeve off (47 misses):** 36 times somebody is pressed over 10 N (29 by the cloth, 11 by the robot, 4 of them by both), 11 times the sleeve stays on and nobody is pressed.
- **Four people get worse in sleeve on:** with the damper the sleeve does not get all the way up.

## Limits

- Thin arms: 22 cm round for women and 27 cm for men, thinner than 95 % of US adults (card 411). Not tried on real sizes.
- One size of error (2 cm) and a known body shape. A robot would need a sensor for the distance or a good body model.
- The damper does not promise the 3 cm: where two limits contradict each other, or a movement is cut to what the joints may do, a part can come closer.
- One thing was known exactly in both methods: the side of the arm on which the chest is, when the robot chooses where to take the cuff. Repaired after the test; it only decides between two sides.
- "Slowly" holds for the movement that is asked for; the servos are taken to make a third of it in a step.

## Tries

Practice on 300 used people a task (446000 to 446299): 85 to 89 % and 86 to 91 %. Before that 16 people picked because the robot had pressed them. Limits tried: 1.5, 2 and 3 cm. 1.5 cm is less than the robot's own error of 2 cm and still touched. The gripper was left out at first. Test size was raised from 300 to 600 before anybody was opened. All rows: `results/card428/`.

Checked by Codex (gpt-6.3-astra): recounted all numbers, none wrong; its remarks are in this text.

Signed: Claude (Anthropic), on Naveen's laptop
