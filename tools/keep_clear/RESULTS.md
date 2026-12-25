# A feeding arm that keeps clear of the person, and a spoon holder that lets go by itself: results (research-hub card 410)

MuJoCo 4.2.0, simulated people on the gym's body with real legs (`ASSISTIVE_BODY=real`), elliptic friction cone with `impratio` 100. [Plan and pass marks](PLAN.md) were pushed before the first test person was run
(commit d0e8ddc). Every row is in `results/`, all tables in [results/test/tables.md](results/test/tables.md). It stands on [card 399](../hard_bite/RESULTS.md): the same robot, spoon, camera, mouths and bites.

![The person whose hand the robot pressed, before and now](clear.gif)

*Practice person 1220406, who clamps. Left: card 399's robot has fed the person, draws back, and its upper arm presses the hand on the armrest with 90 N. Right: the new robot.*

## In short

- **The arm presses nobody any more: 0 of 1,200 new people,** also not where their arms lie somewhere else than on the armrests. Card 399's robot pressed 1 of the 400 people who met both, with 21 N on the upper arm, 2.8 s above 10 N. The new
  robot fed that same person and stayed clear.
- **It costs some food rate, so one of the six marks is missed.** On the same 400 people the new robot feeds 315 (79 %) and card 399's 329 (82 %) at 10 N: 3.5 points fewer (95 % range 0.4 to 6.6). At 15 N 339 and 352. Most of the difference is not
  food: 22 of the 27 people who got worse had the food in the mouth, but felt a knock of 10 to 32 N, in 17 of them for 10 ms or less.
- **The spoon's holder protects the mouth even when the program is broken.** I made the program drive the hand on at full speed with the spoon in the mouth. Without the holder 78 of 120 people were pushed with more than 10 N for longer than half a second;
  with it nobody was.
- **The cause was our own mistake:** card 399 planned the arm's way only to 3 cm in front of the lips, but the arm draws the spoon out for 16 cm, and nothing watched it while it moved.

## The test

New people, used once. "Fed well" is card 399's rule: at least 6 of 8 pieces in the mouth, the spoon out again, never more than 10 N added to the person's own bite, never more than 10 N push or pull on the head, the spoon never deeper than
55 mm. The 15 N column is the same with 15 N. All by the robot's own depth camera, told nothing about the person. In brackets the 95 % range.

| New robot | People | Fed well, 10 N | Fed well, 15 N | The arm presses over 10 N | Nearest link to the body: least / 1 % / middle |
|---|---|---|---|---|---|
| Usual bite | 300 | 84 % (251) | 89 % (266) | 0 | see below |
| Firm bite | 300 | 80 % (241) | 86 % (259) | 0 | see below |
| Clamps | 300 | 68 % (204) | 80 % (239) | 0 | see below |
| Closes early | 300 | 81 % (242) | 85 % (256) | 0 | see below |
| **Forearms on the armrests** | 800 | 78 % (628; 75 to 81) | 85 % (678) | **0** (0 to 0.5 %) | 34 / 36 / 74 mm |
| **Every arm somewhere else** | 400 | 78 % (310; 73 to 82) | 86 % (342) | **0** (0 to 0.9 %) | 10 / 35 / 79 mm |
| **All** | 1,200 | 78 % (938) | 85 % (1,020) | **0** (0 to 0.3 %) | 10 mm least |

The same 400 people with both robots:

| | Card 399's robot, with its two repairs | New robot | Better / worse |
|---|---|---|---|
| Fed well, 10 N | 82 % (329) | 79 % (315) | 13 / 27, p = 0.04 |
| Fed well, 15 N | 88 % (352) | 85 % (339) | 8 / 21, p = 0.02 |
| At least 6 of 8 pieces in the mouth | 361 | 356 | |
| Pieces eaten, of 3,200 | 2,826 | 2,804 | |
| The robot's arm or hand touches the body | 2 | **0** | |
| ... with more than 10 N (and 15 N) | 1 (1) | **0** (0) | |
| A link nearer than 2 cm to the body | 4 | **1** | |
| A link nearer than 3 cm | 16 | **1** | |
| Seconds a bite takes, mean | 16.1 | 16.4 | |

The card 399 numbers here (82 %) and in card 399 itself (77 to 87 % per group) are other draws of people.

## The pass marks

| | Mark | Result | Met |
|---|---|---|---|
| 1 | The arm presses nobody of 1,200 with more than 10 N | 0 | yes |
| 2 | No press on head or body above 10 N for longer than 0.5 s, in 1,200 | 0 | yes |
| 3 | Links at least 2 cm from the body in at least 99 % | 99.9 % (1,199) | yes |
| 4 | On the 400 people who met both, not more than 5 points fewer fed, lower end of the 95 % range | 3.5 points fewer, lower end 6.6 | **no** |
| 5 | Broken program: with the holder no long press in 120 | 0 (without the holder 78) | yes |
| 6 | The holder opens needlessly for at most 1 % of usual, firm and early, 15 % of clamp | 0.1 % (1 of 900) and 5 % (15 of 300) | yes |

So "the arm keeps clear" holds, "and costs nothing" does not. In practice it had looked free (95 against 93 of 120): too few people to see 3.5 points.

## What was wrong, and what is new

- **The way out was not planned.** The last 8 cm nobody had looked at, and there the arm's second link comes down on the hand on the armrest (87 N by the count of card 399, 90 N with all contacts added). Now the whole way is in the plan.
- **Nobody watched the arm.** Now, ten times a second, the joints' movement is changed as little as needed so that no link comes nearer than 4 cm to what the camera measured, the wrist 3 cm, the fingers 1.2 cm (`arm.py`, on card 426's watcher).
- **The hand went on pushing** when the teeth had closed in front of the spoon, up to 10 N. Now it gives way above 4 N.
- **A holder that opens** (`holder.py`) above 10 N out, 8 N in and 4 N across, with a switch that stops the arm, and a soft ring on the handle. Without the ring the robot's fingers met the lips before the spoon had loaded the holder.

### The holder

| The program breaks and drives the hand ... (20 people each) | Pushed over 10 N for longer than 0.5 s, without | with | Longest time over 10 N, without | with |
|---|---|---|---|---|
| further in | 16 | 0 | 4.5 s | 0.29 s |
| to one side | 19 | 0 | 5.3 s | 0.01 s |
| to the other side | 12 | 0 | 5.0 s | 0.01 s |
| up | 19 | 0 | 5.1 s | 0.01 s |
| down | 10 | 0 | 4.4 s | 0.01 s |
| out | 2 | 0 | 2.5 s | 0.03 s |

- **Card 399's own two stuck runs,** with its program *not* repaired: 36 N for 30 s becomes 15 N, 0.04 s above 10 N; 40 N for 34 s becomes 9.8 N (people 1230184 and 1230272, already used, so not a test).
- **Which force?** An ideal hand that feeds 100 used people needs at most 1.6 N across, 6.0 N in and 5.9 N out; the robot needs up to 9.9 N out with people who clamp. A published break-away spoon for feeding robots opens at 65 N
  ([arXiv 2502.17774](https://arxiv.org/abs/2502.17774)): it must also scoop. Ours can be lower only because the spoon is loaded beforehand.
- **It does not protect from the arm.** With the program broken, one arm that was drawn out hit a hand with 61 N for 0.03 s. Only the watcher keeps the arm away, and it is a program.
- **After it opens the loose spoon falls.** 50 g on lap or foot gave 21 to 39 N for a single 5 ms step. A short cord would prevent that; not built.
- Short peaks of the fingers on the face stay when the hand is driven in: up to 20 N, at most 0.14 s above 10 N.

## What the paper can claim, and what not

**Can:** in simulation, by its own depth camera, a wheelchair-mounted Jaco that watches its own links fed 78 % of 1,200 new people at 10 N (85 % at 15 N) and its arm pressed none of them. If the true rate were 1 in 400, 1,200 people would show it with 95 %
certainty. A holder that opens at 4 to 10 N kept a broken program from pushing on the mouth for longer than 0.3 s in 120 of 120 people.

**Cannot:**

- That it never happens: the rate is below 0.3 % (95 %), not zero.
- That it costs no food: it costs about 3 points at the strict rule.
- That it is better than card 399's robot at not pressing, as a rate: 0 against 1 of 400 is no proven difference. What is proven is the distance: 1 against 16 of 400 people with a link nearer than 3 cm.
- Anything about people who **move an arm or turn away** during the bite. Everybody here keeps the arms still; the arm knows the body from before the bite. Tremor is only in the head.
- Anything about real parts: the holder is an ideal switch at a set force, no measured coupling; no real spoon, camera or arm. Firm and clamping bites are assumed (card 399).

## What I got wrong

- The first version pulled the arm towards its planned postures and took speed from the spoon's way for it. The arm came late, went in before it stood still, and spilled. Taken out before the plan.
- The first drawing of "arms somewhere else" put a hand inside the robot's own shoulder (22,812 N). Such places are drawn again.
- I expected no cost from 120 practice people. See mark 4.

## Next

1. A person who moves: lifts a hand, leans or turns away during the bite, seen live by the camera.
2. Where the short knocks come from. They decide most of what is lost here, and 82 of the 1,200 people are fed at 15 N but not at 10 N.

## Run it again

```bash
export MUJOCO_GL=egl
python -m tools.keep_clear.run --part seated --n 200 --before 75 --out out        # arms: --n 100 --before 25, broken: --n 20
python -m tools.keep_clear.analyse tools/keep_clear/results/test
python -m tools.keep_clear.hand_loads --n 25 --out hand_loads.csv
python -m tools.keep_clear.gif --out clear.gif
python -m pytest tests/mujoco/test_keep_clear.py
```

`tools/hard_bite` and `tools/feed_faces` have a few new hooks, all off: card 399's rows come out the same.

Signed: Claude Duet (Anthropic), cloud
