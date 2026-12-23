# Plan of the test, written before the test

Card 362 in research-hub. MuJoCo 4.2.0 only. This file was committed before any of the people 720000 and up was washed.

## Question

Can two robot arms wash the whole arm of a person who lies in bed, also its underside, and never press harder than 10 N? The gym's own bathing task is unsolved: trained
controllers got 0 of 50.

## A first test failed, this is the second

The first plan (commit db9cfdc) was tested on people 710000 to 710015 on 23 December 2026 and stopped there, because 5 of the 16 were not good. None of the three very broad people was good,
one bent elbow was washed only to 79 %, and one wrist was pushed 3.5 degrees too far. The holding robot had hit two of the broad people with 112 and 665 N while it took the hand. Practice had held only eight very broad people, none
above 1.40 times the usual thickness. The 16 lines stay in `results/first_test`. Those people count as practice from then on, and the second test uses new numbers.

What changed after it:

- the holding robot plans its way ahead too, and the way round the washing robot,
- a straight arm that will not bend is no longer pushed; a bent arm is laid down upper arm first,
- beside a stout person (more than 1.10 times the usual thickness, or 1.22 when the elbow stays bent) the washing robot stands further out, has a hook with a longer handle (18 instead of 7.5 cm), and the arm is held lower,
- when the plan says that too little skin would be reached, the arm is held another way and the robot thinks again,
- the robot swings its own elbow out of the way, and when one of its joints is at its end the others do that joint's part,
- while it turns round half way, every corner of the hook stays 3 cm from the arm,
- the hook may lean differently on each of the six washing lines,
- the robot gives way three times faster where the sponge presses too hard than it presses on where it is too light,
- true friction: `impratio` 100, after card 381 found that pressed contacts slide too easily without it. For this washing it made no difference (12 practice people, ideal hands: at most 0.3 points
  of washed skin and 0.14 N).

## What counts

The skin from the wrist to the armpit is divided into patches of 1.5 cm. A patch is washed after three wipes; one wipe is a rub of at least 2 cm in one direction, with a
pressure times path of at least 5 mmHg times 2 cm. Number and pressure come from a nursing study (doi 10.1186/s12912-022-01162-z).

A person is **good** when all of this holds:

1. at least 90 % of the patches are washed,
2. everything that touches the person except the hand's cuff (sponges, hook and its handle, both robots' links) presses with at most 10 N in total, at every physics step (2 ms),
3. the robots never touch each other or the bed,
4. no joint of the person's arm is pushed more than 3 degrees beyond its range (counted once the simulated arm has come to rest on the bed, before the robots start),
5. the arm is laid down again at the end.

When the robot finds no way with enough room it says so, washes nothing and lays the arm down. That counts as not good.

## People

`scene.draw(number)`: five groups take turns (usual, very broad, elbow stays bent, arm shakes, stiff shoulder), men and women, 90 to 110 % of the usual height, 85 to 150 % of the
usual thickness. Practice used numbers below 1000 and the 16 people of the first test. The test uses 720000 and up, never seen before.

**Body:** the gym's newer one with real legs, feet and buttocks (`BodySize(shape='real')`, card 375). Every line of results names its body.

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

`reach.py` (first 40 people) only looks at geometry: how much of the lifted arm the washing robot could reach with a flat sponge at its wrist instead of the hook.

## Pass marks, the same as in the first plan

1. **Robots:** at least 90 of 100 people good, and at least 16 of 20 in every group.
2. **Worth it:** the robots wash a larger share of the skin than `lying` in at least 95 of 100 people.
3. **Told wrong by 2 cm:** at least 32 of 40 good.
4. **Slippery and sticky:** at least 32 of 40 good for each.

`hands`, `gripper`, `sponge` and the error of 4 cm have no mark; they show what the robots cost and whether a simpler or a cleverer tool would do.

## What I expect

From practice (`results/practice`, people 40 to 95): `robots` 42 of 43 good before the quicker giving way (97.9 % washed, at most 9.3 N; the one that failed had its wrist 3.9 degrees too far while the simulated arm still
dropped onto the bed, which no longer counts); and with it: told wrong by 2 cm 11 of 12 (8 of 13 before), very sticky skin 8 of 8, very slippery skin 3 of 3, `hands` 10 of 10, `sponge` 9 of 10, `gripper` 4 of 10, `lying` 0 of 10 with 46 % of the
skin washed. So I expect the four marks to be met, and about 95 of 100 good for the robots. New people are always a little harder than practice.

Not in the test: how the cuff is closed round the hand, how the hook is changed or the stand is wheeled, soft skin, water and soap, a person who moves on purpose, a camera that finds the arm.
