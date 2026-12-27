# Does the new path really cover fewer faces? Plan and marks before the test (card 493)

Card 450 changed the path of the hands so that the larger blanket stays off the face. In its test the face counted as a miss in 3 of 560 runs, before in 7, and that is not enough to say "fewer" (p = 0.22). This test asks the same question again with enough new people. **The path is card 450's, frozen, not changed for this card.**

MuJoCo 4.2.0, physics step 0.01 s, true cloth friction, `ASSISTIVE_BODY=real`, real US sizes on the body repaired in card 453 (`ASSISTIVE_CHEST=measured`), two Stretch robots told the person 2 cm wrong and never told the friction. The blanket is `bath70`: 1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg. The person does not move.

## How many people

- **Count people, not runs.** The moist and the dry run of one person are alike, so a person counts once: has the face counted as a miss on at least one of the two skins?
- **It happens on the back.** Card 450's test, people with a face miss on at least one skin:

| | People | Old path | New path | No longer | Newly |
|---|---:|---:|---:|---:|---:|
| On the back (four poses) | 161 | 6 (3.7 %) | 1 (0.6 %) | 5 | 0 |
| On the side (three poses) | 119 | 1 (0.8 %) | 2 (1.7 %) | 0 | 1 |

 On the side card 450 changed nearly nothing: 231 of 238 pairs are the same run, step for step. More people on the side cannot answer the question, they only thin it out.
- **Chance that the test shows it** (p < 0.05, exact paired test), by the share of people on the back whose face the new path saves and the share it newly covers:

| People on the back | 3.1 % and 0.3 % (as seen) | 2.5 % and 0.5 % | 2.0 % and 0.5 % | 1.5 % and 0.3 % |
|---:|---:|---:|---:|---:|
| 160 (card 450) | 27 % | 11 % | 5 % | 2 % |
| 400 | 87 % | 56 % | 36 % | 28 % |
| **800 (this test)** | **100 %** | **90 %** | **73 %** | **67 %** |
| 1200 | 100 % | 98 % | 90 % | 87 % |

 800 people on the back take about 6 hours on one cloud computer with 4 cores. That is in reach.

## What runs, once

New people 730000 to 730699 (real US sizes) and 731000 to 731699 (usual body), each with the old and the new path, on moist (0.65) and dry skin (0.45).

| Part | People | Pairs of runs |
|---|---|---:|
| **On the back**: on the back, arms apart, knees bent, one knee bent; every such person of both groups | 400 + 400 | 1,600 |
| On the side: left, right, curled up; those among the first 350 numbers of each group | 150 + 150 | 600 |

A person's pose follows from the number, so nobody is picked by hand or by a result. For "everybody" the two parts are weighed 4 to 3, as the poses are drawn.

The new path runs first. The scene notes whether that path did anything the old one would not do (`acted`). Where it did not, the old run is the same step for step, and its row is a copy, marked `copied`. Checked on 42 used people before the test: in 24 it had done nothing, and all 24 pairs were the same to the last digit. Every tenth new person still runs both ways.

## Marks

"Face counts as a miss" is the task's own rule: over 2 % of the head covered after letting go, or over 10 % at any time.

| | |
|---|---|
| **G1. Fewer covered faces (the question)** | among the 800 people on the back fewer whose face counts as a miss with the new path than with the old, p < 0.05, two-sided exact paired test over people |
| G2. Seldom at all | new path, on the back: over 2 % of the head covered after letting go in at most 1 % of the 1,600 runs |
| G3. No less cover | on the back, good at 10 N, new minus old: the 95 % interval over people lies above -2 points; and in none of the four groups (body x skin) more than 2 points worse |
| G4. No more force | no robot on the person with more than 10 N; cloth over 15 N, and over 10 N, on no more people than with the old path |

Without a mark, reported all the same: the head crossed on the way (over 2 %, over 10 %, touched at all), 15 N beside 10 N, each pose, the people on the side, and the rates for everybody.

Whatever comes out, nothing is tuned or run again on these people. **If G1 is missed**, the paper may not say "fewer", and the card says how large the difference can still be.

Signed: Claude Duet (Anthropic), cloud
