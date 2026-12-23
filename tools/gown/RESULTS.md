# Results, card 359: a hospital gown on both arms, gently, so that it stays on

MuJoCo 4.2.0, simulation only. Plans and marks were pushed before each test ([PLAN.md](PLAN.md)). By Claude Duet (Anthropic), cloud, 23 December 2026.

**Two robot arms put the gown on both arms, closed and gently, for 111 of 120 new simulated people (92 percent).** Ideal hands with the same script managed 105 of the same 120 (88 percent). The difference may be chance (p = 0.24). The earlier way of putting this gown on, tried once more on MuJoCo 4.2.0, managed 0 of 48 practice runs.

That took three tests with the arms, and one mark is still missed. In the test before, an arm pushed one person with 544 N. After that the distance to the person became a hard limit in the arms' movement. In the fourth and last test the arms touched one person of 120, for 0.3 s with 22 N; the mark was no touch above 10 N at all.

![Left: ideal hands with a point grip and no strap. Right: two Sawyer arms with wide clamps](gown.gif)

*The same practice person with tremor. Left: ideal hands with a point grip and no closure, the gown slides off. Right: the two arms. The strap behind the neck is not drawn.*

![The two arms from the front and from behind](arms.gif)

## The four tests

A run is **good** when both sleeves are 60 percent up the upper arm at the end of the pull, the strap behind the neck is closed, both sleeves stay above the elbows for ten seconds after letting go, and the person never feels more than 10 N in all.

| test | people | hands | good | within 10 N | an arm on the person |
|---|---|---|---|---|---|
| 1 | 160 | ideal | 135 (84 %) | 147 (92 %) | |
| 2, force read 10 times a second | 120 | ideal | 107 (89 %) | 117 (98 %) | |
| | the same | two Sawyer arms | 107 (89 %) | 112 (93 %) | 3 people, at most 14 N |
| 3, force read 100 times a second | 120 | ideal | 97 (81 %) | 111 (92 %) | |
| | the same | two Sawyer arms | 100 (83 %) | **107 (89 %)** | 5 people, at most **544 N** |
| 4, arms with hard limits, 100 times a second | 120 | ideal | 105 (88 %) | 109 (91 %) | |
| | the same | **two Sawyer arms** | **111 (92 %)** | **117 (98 %)** | 1 person, **22 N** |

All people are new in each test. Marks: at least 80 percent good and at least 90 percent within 10 N; in the fourth test also no arm pressing anyone with more than 10 N. The first two tests pass, the third misses one mark, the fourth misses the new one.

**Fourth test, the one that counts for the arms.** Two of its three marks pass (good for at least 80 percent, within 10 N for at least 90 percent). The third, that no part of an arm presses anyone with more than 10 N, is missed by one person: the arms take their links for tubes of 7 cm around the line through the joints, but the Sawyer's fifth joint sits beside that line and reaches 13 cm from it. It brushed the upper arm. The arms keep up with the ideal hands (mark: at most 5 points fewer; they are 5 points ahead).

| fourth test, good | no impairment | weakness | limited movement | tremor |
|---|---|---|---|---|
| two arms | 25 of 26 | 31 of 33 | 26 of 28 | 29 of 33 |
| ideal hands | 26 of 26 | 30 of 33 | 24 of 28 | 25 of 33 |

What failed with the arms: a sleeve that never got onto the hand or stopped on the way (4 people, all with tremor), a sleeve just short of 60 percent (3), a sleeve that slid back below the elbow after letting go (1), the bump (1). In one run the two arms also touched each other (17 N). Half of the runs were through, ten seconds of waiting included, within 33 s.

**Third test: not passed.** The arms were within 10 N for 107 people, one fewer than the mark of 90 percent asks. With one person the time ran out with a sleeve missed, the arms went on over the shoulders all the same, and a wrist link pressed on the head and neck with 544 N. The only guard then was a soft push away from the person.

**Second test, by the readings at that time:** arms and ideal hands 107 of 120 each, ten people better with the one, ten with the other. The force was read ten times a second there, which can miss a short bump of the robot; that is why there is a third.

## What each part does

First test, ideal hands, the same 80 people. The whole script is good for 70 of them.

| left out | good | what goes wrong |
|---|---|---|
| the strap behind the neck | 0 | both sleeves go on (74), then the gown slides off when the hands let go (still on: 1) |
| the wide clamp, a point grip instead | 0 | both sleeves up in 36, the corners do not come together behind the neck (closed: 6) |
| arms held nearly level, elbows bent 90 degrees instead | 3 | the sleeve does not get past the bent elbow within 10 N |
| slowing down when it presses | 33 | over 10 N in 44 of 80 |

All four matter (p below 1e-9).

Second test, the two arms, the same 40 people, 39 good with the arms as they were:

| changed | good | |
|---|---|---|
| told the true press on the person | 36 | no better than the pull in their own wrists (p = 0.25) |
| no slowing down | 25 | over 10 N in 15 (p = 0.0005) |
| each sleeve seen 2 cm wrong | 35 | 5 worse, 1 better (p = 0.22); 40 people are too few to rule out a loss |

## How the arms do it

- **Robot:** two Sawyer arms, 0.90 m to each side of the chair, 0.80 m high. In a movements-only search the shorter Panda followed the hands' path from few places and came closer to the person.
- **Gripper:** two flat fingers, 16 to 17 cm long, close on the gown's shoulder seam. They sit on a 32 cm stem, because with a short one the thick wrist comes within 3 cm of the head or shoulder.
- **Movement:** the script says where the clamp should be and which way it should point. Every step of the joints is a small quadratic program that follows the clamp's path but never lets a link (taken as a tube of 7 cm), the stem or the clamp come closer to the person than 1 to 3 cm. Each arm first tries up to 30 postures along the expected path and starts in the one with the most room.
- **Feeling:** the arms are not told how hard the gown presses. They slow down by the pull in their own wrists.

## What went wrong on the way, and what it taught

- **The gown's sleeves are limp.** The finger tips get caught in the cuff. Aiming the tips at the middle of the sleeve just ahead of them, not at the opening, repaired most misses.
- **A gown without a closure does not stay on.** Every earlier version slid off when the hands let go.
- **A loose closure lets the sleeves slide back.** Closed at up to 16.5 cm the lower sleeve ends at 0.35 to 0.39 of the upper arm, closed wider at 0.21 (first two tests).
- **Two arms hold a cloth that the simulator also lets them bump.** The gown and the robot must not share a contact bit, or the arm pushes the gown it holds (25 N at rest, found by adding up the grip forces).
- **Ten force readings a second are enough for cloth, not for a robot part.** A bump of 13.8 N on the head read as 5.6 N.
- **A push away from the person is no safety.** Making that push stronger made it worse (71 N in one practice run). What worked was a hard limit on the distance in every step of the joints, joints that are soft and weak, and giving up when a sleeve is missed.
- Dropped: turning the clamps so that the sleeves point along the arms (the sleeve follows the gown, not the clamp).

## Limits

- The person holds both arms nearly level for about 20 seconds until the strap closes. Some people cannot. With elbows bent 90 degrees it does not work.
- The strap closes by itself when the two corners are 20 cm apart or less. How the robot fastens it is not simulated; a stiff tab with a magnet (card 331) is one way.
- The arms are told where the person's arms are (2 cm wrong) and see the gown's sleeves exactly, except in the 40 runs above.
- The next step for the arms: use the links' true shape for the distance, not a tube, and keep the two arms off each other. Not done here, because the fourth test was to be the last.
- One gown, one size. For all ten seconds after letting go the sleeves stay at a third of the upper arm or more on both sides for 76 of the 120 people with the arms and 45 with the ideal hands, and at 60 percent, the card's first wish, for nobody. That is where a gown of this size hangs.
- The cloth does not touch itself or the robot's links (it stays 20 cm from them). The person does not move apart from tremor. No real robot.

## Files

`hands.py` the script with ideal hands, `robots.py` the two arms, `scene.py` the gown and the measure, `run.py` runs and marks, `compare.py` the tables above from the rows in `results/`, `film.py` the films.

```bash
python -m tools.gown.run --people 510600-510719 --ways "robot=1;" --out rows.csv --workers 4      # about 35 minutes
python -m tools.gown.compare tools/gown/results/test_arms_last.csv
```

Signed: Claude Duet (Anthropic), cloud
