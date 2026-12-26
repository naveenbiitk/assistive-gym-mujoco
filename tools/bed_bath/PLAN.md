# Plan of the test, written before the test

Card 362 in research-hub. MuJoCo 4.2.0 only. This file was committed before any of the people 730000 and up was washed.

## Question

Can two robot arms wash the whole arm of a person who lies in bed, also its underside, and never press harder than 10 N? The gym's own bathing task is unsolved: trained
controllers got 0 of 50.

## Two tests failed, this is the third and last

**First test** (plan in commit db9cfdc, people 710000 and up, 23 December 2026): stopped after 16 people, because 5 were not good. The holding robot had hit two very broad people with 112 and 665 N
while it took the hand; one bent elbow was washed only to 79 %. Practice had held only eight very broad people, none above 1.40 times the usual thickness. Lines in `results/first_test`.

**Second test** (plan in commit 1309e72, people 720000 to 720099, the same day): 92 of 100 good, but only 15 of the 20 very broad ones, so the mark of 16 in every group was missed. Four tall, very broad people
were washed to 87 to 89 % only. Three people were bumped by a robot: the hand of the broadest man was swung against the washing robot's foot (163 N) while his arm was lifted, two others with 20 and 7 N.
And I found that the robots' stands were not solid in the simulation, and that no plan looked at them. The side tests were stopped after one person. Lines in `results/second_test`.

These people count as practice from then on. The third test uses new numbers, and whatever it says is the result.

What changed after the first test:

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

And after the second:

- both robots' stands are solid, and both plans keep clear of them,
- the plan also looks at the person's own lifted arm: it must not meet the other robot,
- the holding robot plans with 2 cm of room instead of 1, time stands still (at most 4 s) while it is more than 2.5 cm from where it should be, and when it does not get to the hand it says so and lets the person be,
- the stem between the holding robot and its cuff is 22 instead of 16 cm long, except beside a stout person, so that it reaches the hands of tall people. The stem meets the other robot and the hook,
  but not the person: a straight one would touch a bent or thick forearm at the wrist, so a real one has to be bent away from it. That is not simulated,
- for very broad people the second way to hold the arm is higher (55 instead of 30 degrees),
- a heavy arm is carried fully on the way down and its elbow is lifted back over the bed to where it lay. Before, the arm of 8 people slipped off the edge of the bed when the hand was let go,
  33 to 67 cm from where it had been, and with solid stands it met one of them,
- when a link of the washing robot comes too near to a trembling arm, the robot steps back calmly and does not dart forward again,
- when the arm is led back to an earlier hold, the robot thinks again if it hangs differently now.

## What counts

The skin from the wrist to the armpit is divided into patches of 1.5 cm. A patch is washed after three wipes; one wipe is a rub of at least 2 cm in one direction, with a
pressure times path of at least 5 mmHg times 2 cm. Number and pressure come from a nursing study (doi 10.1186/s12912-022-01162-z).

A person is **good** when all of this holds:

1. at least 90 % of the patches are washed,
2. everything that touches the person except the hand's cuff (sponges, hook and its handle, both robots' links) presses with at most 10 N in total, at every physics step (2 ms),
3. the robots never touch each other or the bed,
4. no joint of the person's arm is pushed more than 3 degrees beyond its range (counted once the simulated arm has come to rest on the bed, before the robots start),
5. the arm is laid down again, and the hand ends at most 25 cm from where it lay. (The 25 cm are new and make the mark harder: counted this way the second test had 88 of 100.)

When the robot finds no way with enough room it says so, washes nothing and lays the arm down. That counts as not good.

## People

`scene.draw(number)`: five groups take turns (usual, very broad, elbow stays bent, arm shakes, stiff shoulder), men and women, 90 to 110 % of the usual height, 85 to 150 % of the
usual thickness. Practice used numbers below 1000 and the people of the first two tests. This test uses 730000 and up, never seen before.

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

## Pass marks, the same as in both earlier plans

1. **Robots:** at least 90 of 100 people good, and at least 16 of 20 in every group.
2. **Worth it:** the robots wash a larger share of the skin than `lying` in at least 95 of 100 people.
3. **Told wrong by 2 cm:** at least 32 of 40 good.
4. **Slippery and sticky:** at least 32 of 40 good for each.

`hands`, `gripper`, `sponge` and the error of 4 cm have no mark; they show what the robots cost and whether a simpler or a cleverer tool would do.

## What I expect

From practice with nearly this code (`results/practice`; since then the washing robot also sees the lower half of the cuff's stem): on 25 fresh people, 240 to 264, `robots` 25 of 25 good, 98.9 % washed on average,
at most 8.0 N. Told wrong by 2 cm: 9 of 11. Older practice of the other ways, on people 40 to 51 and 240 to 241: very sticky skin 8 of 8, very slippery 3 of 3, `hands` 10 of 10, `sponge` 11 of 12, `gripper` 6 of 12, `lying` 0 of 12
with 48 % of the skin washed. I expect about 95 of 100 good for the robots and all four marks met, the one for the very broad people with the least room. The very broadest and tallest, as number 720096, will be
refused: the robot does not reach their hand.

Not in the test: how the cuff is closed round the hand, the bent stem that a real cuff needs, how the hook is changed or the stand is wheeled, soft skin, water and soap, a person who moves on purpose, a camera that finds the arm.
