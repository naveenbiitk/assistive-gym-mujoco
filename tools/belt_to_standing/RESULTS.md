# One robot, from the belt on its stand to a standing person: results

Card: research-hub #376. Simulation, MuJoCo 4.2.0, the gym's body with real legs, feet and buttocks (`ASSISTIVE_BODY=real`). Plan and pass marks were [pushed](PLAN.md) before the first test person.

![The whole routine](belt-to-standing.gif)

*Test person 1310003, a knee gives way on the way up. The belt's way is shown 3 to 10 times faster, standing up as it is.*

**Yes, in simulation.** One robot takes the belt from the stand, puts it on, shuts and tightens it, checks it, hooks on and helps the person up: **89 % (107 of 120 new people, likely 82 to 94 %)** get through the
whole chain within every limit. **Nobody falls.** It takes 80 s.

| pass mark | wanted | got | |
|---|---|---|---|
| 1. whole chain good | 85 % | **89 % (107 of 120)** | met |
| 2. in each group | 75 % | both legs weak 100 % (30 of 30), lets others work 93 % (28), one side weaker 83 % (25), a knee gives way 80 % (24) | met |
| 3. falls | at most 3 % | 0 of 120 | met |
| 4. against the two halves simply joined | 5 points more, p < 0.05 | 10 points more: 79 % (95 of 120); 14 people only with ours, 2 only with the joined halves, p = 0.004 | met |
| 5. no more help than needed | at most 45 % of the lifting work | 32 % (middle; 6 to 76 %) | met |
| 6. sits down gently when it fails | 90 % of those | 3 of 3 | met |

## Where the chain breaks

| link | ours: lost | halves joined: lost | why (ours) |
|---|---:|---:|---|
| pick the belt up | 0 of 120 | 0 of 120 | 27 needed more than one go at the stand |
| **put it on** | **8 of 120** | 15 of 120 | 6: gripper or belt pressed 10.9 to 13.5 N, 10 are allowed. 2: the belt touched the person and came off its magnets, so the buckle did not shut |
| shut, tighten, take the gripper away | 0 of 112 | 0 of 105 | |
| hook on to the handles | 0 of 112 | 0 of 105 | |
| does the belt hold? | 0 of 112 | not checked | one person's strap had to be wound tighter |
| help up | 5 of 112 | 10 of 105 | 3 sat down again, 2 were touched by an arm with more than 10 N |

**The weakest link is the belt's way round the person,** not the lift. Told the person's place up to 1 cm wrong on each axis, their lean 2 degrees and their girth 3 %, a gripper that was planned with 1 to 2 cm of room touched 14 of 120 people hard enough to give way.

## Extra checks

The first 40 test people again, one thing changed each time:

| | good | stand | what it says |
|---|---|---:|---|
| **ours** | 85 % (34 of 40) | 36 | |
| ours without any check or second try | 88 % (35 of 40) | 38 | with the usual errors the checks add nothing |
| halves joined | 78 % (31 of 40) | 35 | so it looks like the better lift, not the checks, that beats the joined halves in the main test (4 people more here, too few to be sure) |
| ours, **every error twice as large** | **40 % (16 of 40)** | 17 | 17 times the belt was not picked up, 5 times the buckle stayed open |
| ours without any check, every error twice as large | 10 % (4 of 40) | 6 | **here the checks carry it:** 12 people only with them, none only without, p = 0.0005 (this run was added after the test) |
| halves joined, every error twice as large | 10 % (4 of 40) | 6 | |
| ideal hands instead of arms | 72 % (29 of 40) | 35 | an ideal hand holds the gripper rigidly and presses harder when it touches; the arm gives way a little |
| side handles where a belt made to measure has them | 70 % (28 of 40) | 31 | the lift pulls in front of the hips and tips people back |

**Worst cases** (24 other people): with legs that can do only 45 % all 24 stand up and 22 are good. When **both knees give way for good** half way up, 9 stand, 10 are sat down gently, **5 fall** (21 %). Four of the
five weigh 94 to 110 kg; of the 8 people above 85 kg 4 fell, of the 16 others 1. Two arms rated for 30 kg each cannot hold such a person, and a hook was pulled with up to 379 N while it tried, where 294 N is the rated load.

**Half the time step** (16 people): the same 16 of 16.

**The standing half alone on this body** (card 367 as it was, its own two KUKA arms, belt sewn on snug, its own test people 910000 to 910119, `ASSISTIVE_BODY=real`, `impratio` 100): 98 % (118 of 120), no falls. On the old body, with the
old friction, the same 120 people gave 97 % (116 of 120). So the standing half holds on the new body when the belt sits as it should.

## What we learned

1. **The first half decides the second in a way neither half could show.** The belt comes in five lengths, so it is 12 to 22 cm longer than the waist, and what is too long is all in front. That carries the side handles 5 to 7 cm too far
   forward, in front of the hips, and a lift there tips people back on the seat. In card 367's own scene, with the belt sewn on, moving the handles that far cuts 14 of 14 to 7 of 14. We sewed them further back.
2. **What helped, in the order of its size** (practice people): handles further back (first tries that stand: 10 of 16 to 15 of 16); up to 62 % of the weight instead of 50 % (26 to 30 of 32); arms crossed before standing up, so
   that raised elbows do not come down on the robot's wrists; a firmer pull forward once the hips are up; a gripper that slows down and gives way when it touches somebody (for the largest practice person 30 N on the chest became about 8 N).
3. **The second try helps the weak, not the nearly strong.** In the main test 3 of 120 sat down again, and all 3 did it again the second time. (In harder conditions it helped: 5 of 15 when both knees gave way, 4 of 11 with the handles too far forward.) Their legs are nearly strong enough (87 to 93 %). They push as soon as they feel a little help, while their weight is still behind the heels, and slide off the front
   edge of the seat. A harder lift is the wrong answer for them; asking them to lean further first, or holding them back until the weight is over the feet, is the next thing to try.
4. **Checks pay off when things are less exact.** With the usual errors they changed nothing (34 against 35 of 40). With double errors 16 of 40 get through with them and 4 without.
5. **Magnets lost on the way are felt but not used.** The robot knows which magnets still hold. In the 2 cases with an open buckle it pressed the buckle four times, though the belt's end had gone. It should have gone back.

## What the robot is told, and what is new here

Told and sensed: see the table in [PLAN.md](PLAN.md). In short: place, size and lean from a camera with errors and a delay; not how strong the person is, which leg is weaker or whether a knee will give way.

Others have done parts of it. A robot hung the four straps of a lying person's lifting sling on a lift, 78 % in simulation, the sling already under the person and the lifting left out
([CART-MPC, 2025](https://arxiv.org/abs/2501.11149)). Robots that help people up by a belt or harness start with it already worn ([floor robot, 2025](https://arxiv.org/abs/2511.22705), 8 healthy adults;
[robot leg on a gait belt, 2026](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S0263574726103166), 5 healthy men). A simulated robot helped people up under the armpits, without a belt
([2026](https://arxiv.org/abs/2610.17750)). We found no robot that puts the aid on and then lifts by it, and no number for the whole chain. The search was not exhaustive.

## Limits

- Simulation only. Stand, chair and frame always stand in the same place to each other; nobody drives the robot there.
- The person sits still, does what is asked and wants to get up. Their arms are stiff and move from raised to crossed by themselves.
- The camera is not simulated: its picture is the truth plus an error and a delay. Larger errors: see above.
- Flesh and clothes do not give way. The limit of 10 N counts the hard touch of gripper, belt and arms.
- Magnets, buckle and hooks are conditions with a greatest force, not parts. The strap's motor is one we made up.
- One hook pulled up to 294 N, which is what the arm is rated for (30 kg), and in single people a joint reached its greatest torque.
- Not comparable with card 367's 95 % and PR 94's 97 %: other body, larger errors, truer friction.
- Larger errors break it: with every error twice as large 40 % get through, mostly because the belt is not picked up.
- A person over 85 kg whose knees both give way needs stronger arms.

## Rows

`results/test.csv` (main test), `parts.csv`, `front.csv`, `worst.csv`, `half_steps.csv`, `standing_alone.csv`, `no_checks_double_errors.csv`, and the practice people. `python marks.py` makes the numbers above.

Signed: Claude Duet (Anthropic), cloud
