# The larger blanket stays off the face: plan and marks before the test (card 450)

MuJoCo 4.2.0, physics step 0.01 s, true cloth friction, `ASSISTIVE_BODY=real`, two Stretch robots told the person 2 cm wrong and never told the friction. Real US sizes only on the body repaired in card 453 (`ASSISTIVE_CHEST=measured`). The blanket is card 429's `bath70`: 1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg, held 1.0 m apart. The bed goes down by at most 12 cm, as before.

## Why it lands on the face

We ran the 11 runs of card 429's test again (they come out the same to the last digit) and wrote down every tenth of a second (`face.py`).

1. **In all 11 the edge is on the chin before the hands let go**, not after. While the hands carry the edge up the bed, the cloth behind them is caught on a knee or drags on the belly. The hands pull 4 to 8 N instead of 2.5 to 3. Near the chin it comes free, and in 0.2 to 0.4 s the edge swings 4 to 10 cm forward, over the chin. Then the hands go back, but the edge stays where it lies.
2. **How far it swings depends on how high the hands are above the chest.** 14 cm and more above it (a flat chest) the edge ends 5 cm before the hands; 5 cm above it (a person on the side) it ends behind them.
3. **A second, smaller step:** when the hands start to go down, the edge falls up to 3 cm further forward.

On the repaired body it still happens, less often: 5 of 340 practice runs with real sizes count as misses for the face, all with the person on the back, and 2 of 120 with the usual body.

## The change (`stays` in `run.py`: `springs=True|retreat=0.2`)

Only the path of the hands. Nothing new is told to the robots: they use the camera's view of the edge and the chin (1 cm wrong), the place of the body they were told (2 cm wrong) and the pull they feel, as before.

- **On the back, stop earlier.** The hands go only so far past the chin (0.5 to 8.5 cm, less the higher they are above the chest). When one feels that the cloth is caught (more than 3.4 to 4.4 N), they stop at the latest 4 cm before to 3 cm past the chin.
- **Then bring the edge on from below.** If it is still more than 8 cm from the chin, the hands go down until the edge rests on the chest, bring it on from there, go back to loosen it, and go down the rest. Cloth that comes free now slides over the chest instead of swinging.
- **Go back in time.** An edge nearer than 3.5 cm to the chin (on the side: 1 cm) is brought back before the hands go down, and while they do.

## What runs, once

People nobody has used. `today` is the common command's blanket (1.3 x 1.8 m, 0.32 kg per square metre) with card 415's path.

| Part | People | Body | Runs |
|---|---|---|---|
| A | 610000 to 610199 | real US sizes, repaired | larger blanket, old and new path, moist (0.65) and dry skin (0.45): 800 |
| B | 610300 to 610379 | usual | the same: 320 |
| C | 610000 to 610099 | real US sizes, repaired | today's blanket, moist and dry: 200 |

Good is the task's own rule: at least 90 % of the body covered all the time after letting go, at most 2 % of the head covered then and at most 10 % on the way, at most 10 N on the person, all presses added up; beside it 15 N. A run that stops or does not start is a miss.

**Marks** (sign tests on the same people)

| | |
|---|---|
| F1. The face at the end | new path: over 2 % of the head covered after letting go in at most 1 % of the 560 runs of A and B (the card's mark) |
| F2. Fewer covered faces | new path against old path, face misses of A and B: fewer, p < 0.05 |
| F3. Enough covered | new path, 10 N: at least 85 % on real sizes, moist and dry each; at least 97 % on the usual body, both skins together |
| F4. It costs little | new path at most 2 points worse than the old path at 10 N, in A moist, A dry, B moist and B dry each |
| F5. Forces | no robot on the person with more than 10 N; cloth over 15 N in no more runs than with the old path |

Part C has no mark. It is card 429's comparison again on the repaired body, which its reader asked for.

## Practice (used people)

| Good, 10 N | Old path | New path | Better / worse | Face misses, old and new |
|---|---:|---:|---:|---:|
| Real sizes, moist (170) | 157 | 157 | 2 / 2 | 2, 0 |
| Real sizes, dry (170) | 156 | 156 | 2 / 2 | 3, 0 |
| Usual body, moist (60) | 58 | 60 | 2 / 0 | 2, 0 |
| Usual body, dry (60) | 60 | 60 | 0 / 0 | 0, 0 |
| 36 hard runs: 24 people with one bent knee, 12 old face runs | not all run | 36 | | 0 with the new |

The limits were set on 124 recorded runs of these people, so the numbers flatter the new path. The new way loses thick people on the back whose cloth is caught and who then stay bare at the chest, and now and then on dry skin the edge slides back down (2 of 170).

**Tried and dropped, one change at a time** (robots; most rows in `results/face_practice.csv`)

| Change | What happened |
|---|---|
| Go back until the edge is off the chin (`retreat`) alone | the swing itself is not stopped: 8 of 12 old face runs still swing over a tenth of the head |
| Bed 25 instead of 12 cm lower | fewer are caught, but 2 of the first 24 people still get it on the face |
| One stop for everybody, 3 cm before the chin | face free, but thick people and people on the side stay too bare |
| Hands 0.8 instead of 1.0 m apart | fewer swings, less cover on thick people |

**Ideal hands** in place of the robots, 30 people with real sizes, moist skin: 29 good with the old and with the new path, nobody's face covered with either. That is too few people to see a mistake of 2 in 100; it shows that the new path itself costs nothing.

**Tries on used people:** about 37 changed paths, most of them on 10 to 36 people, and about 2,300 practice runs. The rows of the first small looks (12 old face runs, the 10 least covered people) were only printed, not kept. Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
