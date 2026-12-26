# The slow-down rule knows the joints' limits: plan and marks before the test (card 487)

MuJoCo 4.2.0, true cloth friction, physics step 0.005 s, every robot told the person 2 cm wrong. Usual body and real US sizes on the repaired body (card 453). Dry skin.

**Question.** The slow-down rule of card 428 (`damper.py`) is under every sleeve method of the final test that has `slow=0.03`, and under `way, by the elbow`. It counts on joints that stand at their limit. Card 472 has a repair. Does it belong under every method in the final test, and what does it change there?

**What was counted first.** In 25,770 recorded runs with the rule, today's bodies and this step, the robot itself pressed over 10 N in 64 of 11,115 (sleeve on, usual body), 80 of 8,425 (sleeve on, real sizes), 19 of 5,096 and 1 of 1,134 (sleeve off). It happens under every method, scripts, PPO, copying, Diffusion Policy and the simple controller, mostly to the same people.

**The pressed runs again, on used people.** All that can run here, 142 (methods whose network is on GitHub). 129 press over 10 N again, 124 of them in sleeve on, 37 people. The other 13 are from before the robot's base was moved in sleeve off (card 441).

| | Runs | Still pressed over 10 N by the robot |
|---|---:|---:|
| Old rule counts on a joint that cannot go so far, in at least half of the steps with a press | 63 | 5 (`limits`), 6 (`needed`) |
| It does not | 66 | 63, 63 |
| All | 129 | 68, 69 |

`limits` is card 472's repair, in every step. `needed` is the same repair only in the steps in which the old rule's answer counts on a joint that cannot go so far; every other step stays bit by bit as it was. They cure the same but for one run (604098, PPO, real sizes: 14 N instead of 0). **`needed` goes into the test**, because a run in which it is not needed comes out identical, so fewer rows of the comparison change. These two versions are all that was tried; nothing was tuned.

A control runs beside it: the old rule with every movement shaken by a thousandth (`sham:1`). It says how many presses vanish by themselves when anything changes: none of the first 31.

**What the other presses are, seen on three people.** The Jaco's first link turns about its own axis, so no joint takes it away: a bending arm's hand comes down on it (562286). A Panda's link 5 is told to leave the upper arm by 5 mm a step and does not go: under the load its servos stay behind (604068, 594048). And a robot that is done stands still, the rule is not asked any more, and the person moves against it. The repair is not for these.

**What runs, once.** New people 692000 to 692199, reserved on the hub. `bash tools/dressing_path/test_limits.sh OUT`; tables: `python -m tools.dressing_path.limits OUT/*.csv`.

| Task | People | Methods, on each body |
|---|---|---|
| Sleeve on | 200 | `way, by the elbow`, the simple controller (`follows`), PPO, plain copying, Diffusion Policy (the first training of each) |
| Sleeve off | 692000 to 692059 | our script, the simple controller, PPO (first training) |

Everybody runs with the rule as it was. The repair then runs for all in whom the old rule ever counted on a joint that cannot go so far, and for every tenth person besides, who must come out identical. The others are taken as identical.

Good: the task's own rule and at most 10 N, all presses added up; beside it 15 N. Who has no sleeve on at the start of sleeve off counts for nothing; a stopped run is a miss and not a press.

| Marks | |
|---|---|
| M1. Sleeve on, runs in which the robot itself presses over 10 N | at most half as many (the card's mark) |
| M2. Of those in which the old rule counted on a joint at its limit in at least half of the steps with a press | at most a quarter left |
| M3. Robot presses over 10 N that are there only with the repair | at most a quarter of those that go |
| M4. Good in sleeve on, all runs together, at 10 N and at 15 N | each at most 1 point fewer; no method, both bodies together, more than 3 points fewer at 10 N |
| M5. Sleeve off, all runs together | at 10 N at most 2 points fewer, and nobody pressed over 10 N by the robot who was not before |

**The repair belongs under every method in the final test if M2 to M5 are met.** M1 will probably be missed: on used people 53 % of the presses stay because they have another cause. With about 15 presses expected in 2,000 runs, the test says more about harm than about cure; the cure rests on the 129 pressed runs above.

**Not in it.** Moist skin, second and third trainings, bib, blanket and towel (they don't use the rule), `posture=` and `foresee=` (they don't use it either), `both=` (its own copy of the rule, not in the final test).

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
