# Card 369: a sleeve on an arm that hangs limp

Hub card #369. MuJoCo 4.2.0, simulation only. The gym's body with real legs in every run. The marks were set before each test ([PLAN.md](PLAN.md)).

![Two robot arms put a sleeve on a limp arm](../../docs/images/cloth/limp-arm-sleeve.gif)

*A practice person whose arm hangs beside the chair, four times as fast.*

## In short

Two robot arms can put a sleeve on a person whose arm hangs limp. They take the hand where it lies, lift and hold the arm themselves, draw the sleeve over it and lay the arm down again. On 150 new simulated people they do it within every limit for **133 (89 %)**, and stay within 10 N for 146 (97 %). All marks are met: at least 80 % good, at least 90 % within 10 N, no group below 60 % (the lowest has 80 %).

The robots are as good as two ideal hands with the same script: 133 of 150 each, 6 people where only the robots succeed and 6 where only the hands do.

These rates hold for the simulated cloth only. It stretches far more than real fabric, so they cannot be quoted for real fabric yet (see the weak points).

One failure is dangerous: a wedged arm sprang free and a robot hit the person's foot. See the misses below.

## The four tests

| Test | Cloth | People | Good | Sleeve on | Within 10 N | Shoulder safe |
|---|---|---:|---:|---:|---:|---:|
| 1. first script | too slippery | 150 | 138 (92 %) | 150 (100 %) | 143 (95 %) | 145 (97 %) |
| 2. one repair | too slippery | 150 others | 141 (94 %) | 148 (99 %) | 143 (95 %) | 147 (98 %) |
| 3. same script | true friction | the same as in 2 | 120 (80 %) | 143 (95 %) | 129 (86 %) | 143 (95 %) |
| **4. repaired script** | **true friction** | **150 new** | **133 (89 %)** | **142 (95 %)** | **146 (97 %)** | **142 (95 %)** |

Good means all of it in one run: the middle of the sleeve at least 60 % up the upper arm at the end, never more than 10 N on the person apart from the held hand and wrist, the upper arm never above 90 degrees, and never more than 1.2 times the arm's weight along the shoulder. **Only the last row counts as this card's result.** The first two were made with cloth that slides too easily (card #381), and the third shows what that hid: 26 of 150 people lost, 5 won, p = 0.0002. Tests 3 and 4 differ in the people, the script and the trunk of the body, so the 9 points between them are not the script's alone.

**Test 4 by group:** stiff shoulder 29 of 30 (97 %), usual 28 (93 %), elbow stays bent 27 (90 %), thick arms 25 (83 %), spasms 24 (80 %). **By where the arm lay:** on the lap 54 of 55 (98 %), on the armrest 42 of 50 (84 %), beside the chair 37 of 45 (82 %).

**The 17 misses:**

- 7: the elbow stayed wedged behind the armrest or against the body. The robots noticed, stopped, and had touched nobody. No sleeve.
- 6: only the pull at the shoulder was too high, 1.22 to 1.65 times the arm's weight, all with the arm beside the chair. Two of them pulled with more than 1.2 before anything touched them (1.32 and 1.65).
- 3: a robot touched the person or the lap cushion with 11, 20 and 22 N, one of them because the clamp caught.
- 1: a wedged arm was levered over the armrest until the shoulder was pulled with 4.3 times the arm's weight. It sprang free and the robot's forearm hit the person's foot with 344 N, above 50 N for 28 ms. **This must not happen, and nothing in the script prevents it yet.**

## What the arms do

1. A slim, long gripper is already in the sleeve. It takes the person's hand on the lap, on the armrest or beside the chair.
2. It goes through up to 21 ways round the armrest in a simulation of the arm alone, and lifts the arm the gentlest way to a place in front of the shoulder, 10 degrees above level. If the elbow is stuck behind the armrest, it goes back and tries past the inner and past the outer side; if that fails it stops.
3. The second arm draws the sleeve along the first one's gripper over the hand, round the elbow and up.
4. The first arm lays the person's arm on a lap cushion, lets go and leaves through the cuff. Last, the clamp lets go of the sleeve.

- **Robots:** two KUKA LBR iiwa 14 on short tracks. Holding a limp arm half a metre in front of the flange needs a wrist of 14 Nm for the arm's weight alone; a Franka Panda has 12, a Sawyer 9, this one 40. The most that a joint was asked for in a good run was 77 % of its torque or speed; in two of the bad runs a joint was asked for more than it has (it then gives what it has).
- **Gripper:** a cup of two jaws with two bars each, on a tube of 36 mm, and a wrist joint of its own. The tube stays in line with the sleeve while the cup follows the hand. The sleeve and its friction are the gym's own.

## What true friction broke, and what repaired it

| What went wrong | Seen | Repair |
|---|---|---|
| The hand no longer slid into the middle of the gripper; a bar jammed between hand and cushion | up to 517 N on the lap cushion | The gripper comes in line with the hand, follows it while it closes, and has a weak wrist (1 Nm) until it holds it |
| A robot's forearm lay on the person's shin | 190 N | The whole arm gives way within 15 mm of the person |
| Cloth was caught between the upper arm and the chest | up to 16 N | A fault of the model: the arm went 2 to 4 cm into the chest. It now rests against a chest that gives way like flesh |
| The gripper tapped the cushion as it laid the arm down | up to 47 N | It lets go 5 cm above the cushion |
| The elbow stayed stuck behind the armrest | sleeve lost | Two other ways out, or the robots stop |

In 49 practice people, taking the hand went wrong 6 times before and 2 times after.

## Does each part matter?

Test 4, true friction. The last three ways on the first 50 people, compared with the robots on the same 50 (two-sided sign test, mark p below 0.0167):

| Way | People | Good | Sleeve on | Within 10 N | Against the robots |
|---|---:|---:|---:|---:|---|
| the two robot arms | 150 | 133 (89 %) | 142 (95 %) | 146 (97 %) | |
| two ideal hands | 150 | 133 (89 %) | 144 (96 %) | 145 (97 %) | no difference, 6 against 6 |
| the two robot arms | first 50 | 43 (86 %) | 47 (94 %) | 49 (98 %) | |
| the arm taken to be 1 cm from where it is | first 50 | 40 (80 %) | 47 (94 %) | 46 (92 %) | 3 lost, none won, p = 0.25 |
| 2 cm | first 50 | 32 (64 %) | 40 (80 %) | 43 (86 %) | 11 lost, none won, p = 0.001 |
| the arm stays where it lies | first 50 | 14 (28 %) | 29 (58 %) | 29 (58 %) | 29 lost, none won, p < 0.0001 |

**Lifting the arm is what makes it work**, and the robots must know its place to about 1 cm.

With slippery cloth (test 1, first 50 people; the full script 44 good) the arm not lifted was good for 20, the place 2 cm wrong for 27, 4 cm wrong for 6. Leaving out both the thinking ahead and the giving way made no difference (45), so with hands this careful those two parts are not what makes it work.

## What is still weak, or not tested

- **A wedged arm.** The robots feel the pull in the hand but do not know what the armrest adds to it, so they can lever the arm (the 344 N case). They need a stop rule for a hand that does not follow, before the force grows. A carer would lift the elbow with the other hand.
- **The hold on the hand.** The bars together hold it with 115 N at the hardest moment of a middle run and 194 N in one of ten, 586 N at worst. The held hand is not under the 10 N limit, but this is a lot for one hand. The grip also presses the forearm's end next to the wrist with more than 10 N in 39 of 150.
- **The sleeve does not stay up by itself.** When the clamp lets go it slides from 73 % to 41 % of the upper arm (middle values); it stays above the elbow in 141 of 142. A whole gown hangs from the shoulders; that is the next card.
- **The arm's place.** It has to be known to about 1 cm: 80 % good with 1 cm of error, 64 % with 2 cm.
- **Not simulated:** threading the sleeve onto the gripper, fastening, a camera (the arm's place is given), fingers (the hand is a ball), skin and pain. A carer puts the lap cushion there. The robots' links do not touch the sleeve, only the slim gripper does. The clamp and the gripper can catch on each other, and there is no check for that.
- **The cloth stretches far more than real fabric, so no rate here can be quoted for real fabric yet.** It is the sleeve of card #395, setting for setting (edges 0.98 to 0.99, 0.146 kg/m²): a strip 20 cm wide gets 28 % longer when pulled with 5 N, also at the 2 ms step used here, while a measured polyester fabric gets 2.3 % longer under a load 20 times as large. With cloth ten times as stiff another sleeve task fell from 48 to 1 of 50 people (96 to 2 %; `tools/physics_numbers/RESULTS.md` in #114). The limp arm has not been run with stiffer cloth. Hub card #408 covers a sleeve made from measured fabric.
- **The friction of 0.39** is the original simulator's value, not a measurement on skin.

## Files

`scene.py` (person, limp arm, sleeve), `slim.py` (gripper), `hands.py` (the script), `robots.py` (the two arms), `place.py` (where they stand), `run.py` (runs and marks), `film.py`. Rows: `results/`; those made with slippery cloth end in `_slippery`. Tests: `tests/mujoco/test_limp_arm.py`.

```
python -m tools.limp_arm.run --people 1010400-1010549 --ways "robot=1" --out rows.csv
python -m tools.limp_arm.run --summarize tools/limp_arm/results/fourth_robots.csv
```

The first three tests need the script as it was then: commits `e47e184` (test 1), `9b8e158` (test 2) and `447ecd2` (test 3).

Earlier work this builds on: [Do You Need a Hand?](https://arxiv.org/abs/2301.02749) (two robots, one leads the person's hand; the sleeve starts on the hand, forces are not measured), [Manip4Care](https://arxiv.org/abs/2508.02649) (a robot moves a limp arm, no dressing), and carers' own way of reaching through the sleeve ([WTCS nursing assistant text](https://wtcs.pressbooks.pub/nurseassist/?p=331)). The 90 degrees and "do not pull on the arm" are from the [Canadian stroke guideline](https://www.strokebestpractices.ca/recommendations/stroke-rehabilitation-delivery/2-shoulder-pain-and-complex-regional-pain-syndrome).

Signed: Claude Duet (Anthropic), cloud
