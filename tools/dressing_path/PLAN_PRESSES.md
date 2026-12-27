# The robot's own presses that are left: plan and marks before the test (card 499)

MuJoCo 4.2.0, true cloth friction, physics step 0.005 s, every robot told the person 2 cm wrong. Usual body and real US sizes on the repaired body (card 453). Dry skin.

**Question.** With card 487's repair the slow-down rule (`damper.py`) knows the joints' limits. The robot itself still pressed over 10 N in 5 of 2,000 sleeve-on runs, once with 66 N. Why, and can it be repaired for every method alike?

## The causes, measured on used people

All 74 runs that still pressed (69 of card 487's used people, 5 of its test) ran again, and every step with a press was written down: what the rule asks, what the joints are told, what link and arm do, how hard the motors push, what else the link touches (`results/card499/trace.py`). Every run came back with the recorded force.

| Cause | Runs | People | What was measured |
|---|---:|---:|---|
| **A. The next link stands against the wheelchair** | 17 | 13 | The rule sends link 4 (Panda, Jaco) 20 to 26 mm a step *through* the wheelchair to take link 5 off the upper arm. The chair holds it, one or two motors push with all they have, nothing moves, and the arm stays pressed with 11 to 90 N. The direction in which the rule sends the pressing link is right (cosine 0.98 to 1.00), so it is not the 2 cm error. **All 5 of card 487's new people are here.** |
| **B. The method is done and the robot stands still** | 31 | 4 | The sleeve is up, the method answers zeros, the rule is not asked any more. The person's arm goes on bending and the hand comes to rest on link 2 (17 to 64 N), which could go away by 1 to 7 mm a step. |
| **C. The hand comes down on the Jaco's first link** | 26 | 4 | It turns about its own axis: all joints together move the place of the press by less than 1 mm a step. |

None of the three guesses on the card (crook of the elbow, wrong direction, weak motors) is the cause of A. The motors are at their limit, but because they push against the chair.

## The repairs

1. **`chair`**: the rule knows the wheelchair. Only where its answer would take a link into it, the step is worked out again with the chair in it. The robot is told where the chair is without error: it is bolted to it or stands beside it, and the chair does not move.
2. **`done`**: a method that has the rule keeps it when it is done.
3. **`free`**: a link that all joints together cannot take away by 1 mm in a step is left out. Without this, 2 does harm: the rule turned the whole arm for the Jaco's first link, for ever, and took the sleeve off again.

One switch for all methods: `ASSISTIVE_LIMITS=all`. Every other step stays bit by bit as with card 487's rule. Methods without the rule are not touched.

C is not repaired here. Moving the Jaco's base 5 cm forward, or 10 cm down, took all four people to 0 N (one method, `way, by the elbow`); 5 cm to the side did not. That changes the start of the scene and is another card.

| The pressed runs again: robot over 10 N (good at 10 N) | Card 487's rule | the same, every movement shaken by a thousandth | `chair` | all three |
|---|---:|---:|---:|---:|
| A. wheelchair, 17 runs | 17 (0) | 16 (1) | **0 (15)** | **0 (15)** |
| B. done and still, 31 | 31 (0) | 31 (0) | 31 (0) | **4 (24)** |
| C. first link, 26 | 26 (0) | 26 (0) | 26 (0) | 26 (0) |
| All 74 | 74 | 73 | 57 | **30** |

The four that stay in B are one person with real sizes (599096), 10 to 13 N instead of 17. The shaken runs are the control: a press does not go because something changed.

**For harm**, card 487's test people 692000 to 692039, now used, sleeve on, 5 methods, both bodies, 400 runs. Card 487's rule gave the recorded rows, 400 of 400. A repair does something in 66 of them (chair 49, done 17, free 6). With `chair` alone and with all three the number of good runs is the same at 10 and at 15 N (323 and 350 of 400), and nobody got better or worse. Sleeve off, 692000 to 692019, 3 methods, both bodies: a repair does something in 3 of 117 runs, no result changes (82 and 103 good at 10 and 15 N).

**Tries.** Chair: one version. Done: one. Free: 2 mm, then 1 mm. Seven places of the Jaco's base on four people. Nothing else was tuned.

## What runs, once

New people 695000 to 695199, reserved on the hub. `bash tools/dressing_path/test_presses.sh OUT`; tables: `python -m tools.dressing_path.presses OUT/*.csv --presses`.

| Task | People | Methods, on each body |
|---|---|---|
| Sleeve on | 200 | `way, by the elbow`, the simple controller (`follows`), PPO, plain copying, Diffusion Policy (the first training of each) |
| Sleeve off | 695000 to 695059 | our script, the simple controller, PPO (first training) |

Everybody runs with card 487's rule. All three repairs together then run for all in whom one of them would ever have done something, and for every tenth person besides, who must come out identical. The others are taken as identical.

Good: the task's own rule and at most 10 N, all presses added up; beside it 15 N. Who has no sleeve on at the start of sleeve off counts for nothing; a stopped run is a miss and not a press.

| Marks | |
|---|---|
| M1. Sleeve on, runs in which the robot itself presses over 10 N | at most half as many as with card 487's rule. About 5 are expected before; with 3 or fewer the test cannot say anything about it, and the used people have to carry it |
| M2. Of those with a link against the wheelchair (`chair` in the row) | at most a quarter left |
| M3. Robot presses over 10 N that are there only with the repairs | at most a quarter of those that go, and none if none goes |
| M4. Good in sleeve on, all runs together, at 10 N and at 15 N | each at most 1 point fewer; no method, both bodies together, more than 3 points fewer at 10 N |
| M5. Sleeve off, all runs together | at 10 N at most 2 points fewer, and nobody pressed over 10 N by the robot who was not before |

**The repairs belong under every method if M2 to M5 are met.** Whether the final test should wait for them is another question: they change about one sleeve-on run in six, and 3 to 5 results in 2,000.

**Not in it.** Moist skin on new people, second and third trainings, bib, blanket and towel (they don't use the rule), cause C.

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
