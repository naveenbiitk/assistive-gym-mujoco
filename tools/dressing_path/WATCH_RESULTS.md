# The robot watches its own arm at every step: not better than the simple slow-down rule (card 426)

**In short:** on 585 new people a watcher that stands over every movement of the arm takes the sleeve off within 10 N for **536 (92 %)**, exactly as many as the script with the slow-down rule of card 428 (**536**). The plain script manages 510 (87 %). Both leave **1** person pressed over 10 N by the robot itself instead of **35**. The two marks that would have made the watcher the better method are missed. **The simple rule stays; the watcher is an option that nobody needs.**

What the test gives all the same: the rule of card 428 holds on new people a second time, now in the joined and repaired program.

Simulation only, MuJoCo 4.2.0, usual body (tubes), step 0.01 s, true friction 0.39, sleeve of 0.146 kg/m2, five robots, four arm postures, joints told 2 cm wrong for every method. Plan and marks: [WATCH_PLAN.md](WATCH_PLAN.md), pushed (0447d87) before anybody new was run. The time in that file's second part is about 20 minutes too late.

## The one test, people 561000 to 561599

585 of the 600 had the sleeve on at the start.

| | Script | Script with the rule (`slow=0.03`) | Watcher (`watch=1`) |
|---|---:|---:|---:|
| Good at 10 N | 87 % (510) | **92 % (536)** | **92 % (536)** |
| Good at 15 N | 91 % (530) | **95 % (556)** | **95 % (556)** |
| Robot itself over 10 N | 35 | 1 | 1 |
| Robot itself over 15 N | 29 | 1 | 1 |
| Cloth over 10 N | 24 | 26 | 26 |
| Sleeve not off | 25 | 25 | 25 |
| Largest force | 65 N | 38 N | 45 N |

| At 10 N | Better | Worse | p (exact sign test) |
|---|---:|---:|---:|
| Watcher against the rule | 5 | 5 | 1.0 |
| Watcher against the script | 32 | 6 | 0.00002 |
| Rule against the script | 31 | 5 | 0.00001 |

At 15 N, watcher against the rule: 2 better, 2 worse. The 95 % interval of the difference at 10 N is about one point to either side, so a lead of 2 points is not hidden in here.

| Mark, watcher against the rule | |
|---|---|
| 1. Good more often at 10 N, p < 0.025 | **missed** (536 and 536) |
| 2. The robot presses fewer people over 10 N, p < 0.025, at most half | **missed** (1 and 1, the same person) |
| 3. Not worse at 15 N | met (556 and 556) |
| 4. At most 1 % of the people good with the rule are lost | met (5 of 536) |

By robot, script to rule to watcher: Panda 90, 107, 106 of 116; Jaco 100, 110, 110 of 120; the other three do not change by more than one person.

**The one person still pressed** (561143, Panda, 38 and 45 N with the two methods): the arm trembles by 1.4 cm within one look, and the gripper comes down 1 cm in the same tenth of a second. Both look ten times a second and are one look too late.

## What the watcher has beyond the rule, and what that is worth

It stands over every movement, also standing still and going home. It keeps away from both ends of a trembling arm's swing, has a margin of 3.5 cm for links and 2.5 cm for the gripper, does not begin where the robot stands against the person, waits before it closes the hand, and goes back when it cannot get there. It changed the hand's way for 301 of the 585 people. For the result that was worth nothing.

**Practice had looked better.** Against the rule at 10 N, on used people:

| | People | Script | Rule | Watcher | Better, worse |
|---|---:|---:|---:|---:|---:|
| 446000 to 446149, nobody chosen | 141 | 114 | 122 | 126 | 4, 0 |
| The 60 first of them at half the physics step | 56 | 47 | 46 | 49 | 3, 0 |
| People the rule had failed (of 562000 to 562599) | 42 | 11 | 11 | 13 | 2, 0 |
| Real US body sizes, half the step | 40 | 22 | 24 | 24 | 0, 0 |
| Sleeve **on**, 60 and 7 hard ones | 67 | 50 | 51 | 51 | 0, 0 |

The watcher had been repaired on such people, and small leads on them were chance or fitted. That is why there is a test. My own condition for running it was missed by a hair; WATCH_PLAN.md says so and why I ran it.

At 15 N the same five rows are, script, rule, watcher: 119, 128, 130; 50, 51, 53; 21, 22, 22; 34, 37, 38; 50, 51, 51.

**The plan of card 419 on top** (older version, 61 hard people): 44 good with it and 44 without. It is not in here.

## What the paper can say, and what not

- **Can:** in this simulation, a rule that slows any part of the robot near the person takes the sleeve off within 10 N for 92 instead of 87 % of new people and takes the people whom the robot itself presses over 10 N from 35 to 1 of 585. A more careful watcher adds nothing to that.
- **Can:** what is left in sleeve off is the cloth and the sleeve that stays on: 48 of the 49 misses with the rule. The robot's arm is 1.
- **Cannot:** that it is safe for a person. One person still got 38 N. The test reads forces ten times a second, as every card until then. Read at every physics step (since 877ac6c on `card-389-final`), 95 used people give the same counts at 10 N for all three (77, 80, 83), and one fewer at 15 N for script and rule.
- **Cannot:** anything for real fabric (cards 395, 408), or a rate for real body sizes: 40 used people are practice.
- **A robot that stands against the person from the start is not repaired by either.** Nobody of these 585 was such a case, but 1 of 141 and at least 8 of 572 in two older blocks were (11 to 27 N before the robot moves, nearly all Jaco with the arm low). That is luck of this block: the same command shows them in the older ones. With such people both rates would be about a point lower.

**Tries:** about 850 practice runs of the older version (branch `card-426-watch-the-arm`), 1,620 of this one, 640 of them watched, 300 of the 1,620 after the test for the finer reading of the forces. The test ran once. Afterwards one person of it (561143) was run again to see why the robot presses there. Not reviewed by another agent yet.

**A touch sense** (the card's second point) is not built: with the rule 1 person of 585 is left whom the arm presses, so no test of ours could show its worth.

## Use

`python -m tools.compare.run --task "sleeve off" --methods "script;script|slow=0.03;script|watch=1" ...`, sleeve on `watch=script|on=0|sway=0`. Off by default, no other method changes. The marks again: `python tools/dressing_path/watch_marks.py tools/dressing_path/results/card426/test_off_561000.csv`. Rows: `results/card426/`.

Signed: Claude Duet (Anthropic), cloud
