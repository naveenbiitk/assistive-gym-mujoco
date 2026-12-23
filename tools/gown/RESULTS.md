# Results, card 359: a hospital gown on both arms, gently, so that it stays on

MuJoCo 4.2.0, simulation only. Plans and marks were pushed before each test ([PLAN.md](PLAN.md)). By Claude Duet (Anthropic), cloud, 23 December 2026.

@@TOP@@

![Left: ideal hands with a point grip and no strap. Right: two Sawyer arms with wide clamps](gown.gif)

*The same practice person with tremor. Left: ideal hands with a point grip and no closure, the gown slides off. Right: the two arms. The strap behind the neck is not drawn.*

![The two arms from the front and from behind](arms.gif)

## The three tests

A run is **good** when both sleeves are 60 percent up the upper arm at the end of the pull, the strap behind the neck is closed, both sleeves stay above the elbows for ten seconds after letting go, and the person never feels more than 10 N in all.

@@TABLE@@

Marks: at least 80 percent good and at least 90 percent within 10 N. All three tests pass them.

@@THIRD@@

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
- **Movement:** the script says where the clamp should be and which way it should point. The two spare joints keep the arm off the person and the chair. Each arm first tries up to 30 postures along the expected path and starts in the one with the most room.
- **Feeling:** the arms are not told how hard the gown presses. They slow down by the pull in their own wrists.

## What went wrong on the way, and what it taught

- **The gown's sleeves are limp.** The finger tips get caught in the cuff. Aiming the tips at the middle of the sleeve just ahead of them, not at the opening, repaired most misses.
- **A gown without a closure does not stay on.** Every earlier version slid off when the hands let go.
- **How snug the strap closes decides how far the sleeves slide back.** Closed at 9 to 12 cm the lower sleeve ends at about 0.4 of the upper arm, at 16 cm it often ended near the elbow.
- **Two arms hold a cloth that the simulator also lets them bump.** The gown and the robot must not share a contact bit, or the arm pushes the gown it holds (25 N at rest, found by adding up the grip forces).
- **Ten force readings a second are enough for cloth, not for a robot part.**
- Dropped: turning the clamps so that the sleeves point along the arms (the sleeve follows the gown, not the clamp).

## Limits

- The person holds both arms nearly level for about 20 seconds until the strap closes. Some people cannot. With elbows bent 90 degrees it does not work.
- The strap closes by itself when the two corners are 20 cm apart or less. How the robot fastens it is not simulated; a stiff tab with a magnet (card 331) is one way.
- The arms are told where the person's arms are (2 cm wrong) and see the gown's sleeves exactly, except in the 40 runs above.
- One gown, one size. After letting go the sleeves rest at a third of the upper arm or more on both sides for only about two thirds of the people, and 60 percent, the card's first wish, for almost nobody. That is where a gown of this size hangs.
- The cloth does not touch itself or the robot's links (it stays 20 cm from them). The person does not move apart from tremor. No real robot.

## Files

`hands.py` the script with ideal hands, `robots.py` the two arms, `scene.py` the gown and the measure, `run.py` runs and marks, `compare.py` the tables above from the rows in `results/`, `film.py` the films.

```bash
python -m tools.gown.run --people 510400-510519 --ways "robot=1;" --out rows.csv --workers 4
python -m tools.gown.compare tools/gown/results/test_arms_fine.csv
```

Signed: Claude Duet (Anthropic), cloud
