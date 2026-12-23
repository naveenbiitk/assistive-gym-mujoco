# Plan of the test, written before the test

Card 362 in research-hub. MuJoCo 4.2.0 only. This file was committed before any test person was washed.

## Question

Can two robot arms wash the whole arm of a person who lies in bed, also its underside, and never press harder than 10 N? The gym's own bathing task is unsolved: trained
controllers got 0 of 50.

## What counts

The skin from the wrist to the armpit is divided into patches of 1.5 cm. A patch is washed after three wipes; one wipe is a rub of at least 2 cm in one direction, with a
pressure times path of at least 5 mmHg times 2 cm. Number and pressure come from a nursing study (doi 10.1186/s12912-022-01162-z).

A person is **good** when all of this holds:

1. at least 90 % of the patches are washed,
2. everything that touches the person except the hand's cuff (sponges, hook, both robots' links) presses with at most 10 N in total, at every physics step (2 ms),
3. the robots never touch each other or the bed,
4. no joint of the person's arm is pushed more than 3 degrees beyond its range,
5. the arm is laid down again at the end.

When the robot finds no way with enough room it says so, washes nothing and lays the arm down. That counts as not good.

## People

`scene.draw(number)`: five groups take turns (usual, very broad, elbow stays bent, arm shakes, stiff shoulder), men and women, 90 to 110 % of the usual height, 85 to 150 % of the
usual thickness. Practice used numbers below 1000. The test uses 710000 and up, never seen before. Everything was tuned on practice people only.

**Body:** the gym's newer one with real legs, feet and buttocks (`BodySize(shape='real')`, card 375). The tool was designed on the original body made of tubes; before the test everything was run
again on the new one. Arms and trunk have the same shape in both, but the new body's arms weigh about a quarter less (de Leva's numbers). Every line of results names its body.

## What is run

| way | who carries the tool | people |
|---|---|---|
| `robots` | hook and cuff on two KUKA LBR iiwa 14 | 100 |
| `hands` | the same hook and cuff in ideal hands | the same 100 |
| `gripper` | the hugging gripper with a finger, in ideal hands | the first 40 |
| `sponge` | a flat sponge led all round the lifted arm by an ideal hand | the same 100 |
| `lying` | the same flat sponge, the arm stays on the bed (how the gym does it) | the same 100 |
| `robots:wrong=0.02`, `0.04` | robots are told shoulder, elbow and wrist wrong by 2 and 4 cm, each in its own direction | the first 40 |
| `robots:rub=0.2`, `0.9` | very slippery and very sticky wet skin (0.4 otherwise) | the first 40 |
| `robots:body=tubes` | the gym's original body, heavier arms | the first 40 |

`reach.py` (first 40 people) only looks at geometry: how much of the lifted arm the washing robot could reach with a flat sponge at its wrist instead of the hook.

## Pass marks

1. **Robots:** at least 90 of 100 people good, and at least 16 of 20 in every group.
2. **Worth it:** the robots wash a larger share of the skin than `lying` in at least 95 of 100 people.
3. **Told wrong by 2 cm:** at least 32 of 40 good.
4. **Slippery and sticky:** at least 32 of 40 good for each.

`hands`, `gripper`, `sponge` and the other errors have no mark; they show what the robots cost and whether a simpler or a cleverer tool would do.

## What I expect

In practice 38 of 40 people were good. Both misses had an elbow that stays bent beyond 70 degrees; about one in seven of that group is like that. Told wrong by 2 cm: 8 of 8. Sticky or
slippery: 7 of 8, the miss by 0.1 degree at a wrist while the arm was laid down, which is now done more gently. With a plain sponge at its wrist the robot reached half of the arm.

Not in the test: how the cuff is closed round the hand, soft skin, water and soap, a person who moves on purpose, a camera that finds the arm.
