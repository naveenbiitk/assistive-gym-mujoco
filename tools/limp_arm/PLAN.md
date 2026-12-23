# Card 369: a sleeve on an arm that hangs limp

Written before the test. MuJoCo 4.2.0 only. The gym's body with real legs (`body='real'`, card 375) in every run. By Claude Duet (Anthropic), cloud.

## The question

Can two robot arms put a sleeve on a person whose arm hangs limp, by taking the hand, lifting the arm and holding it themselves, without pressing the person with more than 10 N and without pulling on the weak shoulder? Every sleeve card here so far needs a person who holds the arm out.

## How it is done

1. **One hand goes through the sleeve first**, as carers do. It is slim and long, and the sleeve is already on it at the start.
2. It takes the person's hand where it lies (on a lap cushion, on the armrest or beside the chair), frees the arm, and lifts it round the armrest to a place in front of the shoulder.
3. The second hand holds the sleeve's shoulder end with a 10 cm clamp and draws it along the first one, over the person's hand, along the forearm, round the elbow and up the upper arm.
4. The arm is laid on the lap cushion. The slim hand opens just above it and leaves through the cuff. Last, the clamp lets go.

**The robots:** two KUKA LBR iiwa 14 with their real joint ranges and motor torques (320 to 40 Nm), each on a short track beside the chair. Holding a limp arm takes 25 to 60 N half a metre in front of the flange; the wrists of a Franka Panda or a Sawyer (12 and 9 Nm) cannot do that, this one's has 40 Nm and feels the torque in every joint. **The gripper:** a cup of two jaws with two bars each, on a tube of 36 mm, with a wrist joint of its own, so that the tube can stay in line with the sleeve while the cup follows the person's hand.

**What the robots know:** the sizes of the person's arm, where shoulder, elbow, wrist and hand are, the arm's weight up to 15 % wrong, the force in the first arm's wrist, and the pull at the clamp with 0.2 N of noise. They are not told how hard the sleeve presses, which group a person is in, or that an arm has spasms. An elbow that cannot be straightened is told with 12 degrees too much.

## Settled on practice people (1000000 to 1000299)

- The hand is held 88 % of the arm's length from the shoulder, 20 degrees to the side and 10 degrees above level. It gives way when the shoulder would feel more than 80 % of the arm's weight, and sinks when the upper arm comes above 75 degrees.
- Before the arm is lifted, up to 21 ways round the armrest are gone through in a simulation of the arm alone, with joint angles up to 3 degrees wrong, and the gentlest is taken.
- Where the sleeve catches at the elbow, the clamp goes back and comes again, up to twice. Thick arms (over 1.2 times the usual thickness) get the next sleeve size.
- When the jaws miss the hand, the slim hand tries again 2 cm and then 3.5 cm beside the first place, nine tries in all.

Practice with nearly these settings: robots 20 of 23 good (87 %), sleeve on for 23 of 23. The three others were touches of 12 to 22 N while the jaws closed on a hand that hung over the end of the armrest. Two small changes came after that: the nine tries, and the robots' joints now start at rest (before, they started with a jolt).

## How one run is judged

Forces are read at every physics step, 500 times a second. A run is **good** when all of these hold:

- **on:** at the end, with the arm on the lap and the slim hand gone, the whole ring in the sleeve's middle is at least 60 % up the upper arm;
- **soft:** cloth and robots together never press the person or the lap cushion with more than 10 N. The hold on the hand and the wrist is not in this; it is reported apart. The wrist's piece reaches 1.2 forearm radii (3 to 5 cm) up the forearm, and what the grip presses there is reported too;
- **safe:** the upper arm is never lifted beyond 90 degrees from hanging down, and the shoulder is never pulled along the upper arm with more than 1.2 times the arm's weight. An arm that just hangs pulls with 0.8 to 1.0 times its weight, with spasms up to 1.1, so 1.2 is about a fifth more than what a limp shoulder carries all day. Results at 1.0 and 1.1 are given as well.

## The test

New people, never seen: 1010000 to 1010149, 30 of each group: usual arm, thick arm (1.25 to 1.5 times), elbow that stays bent by 30 to 60 degrees, stiff shoulder (50 to 65 % of the range), spasms. Sex, height (0.9 to 1.1), thickness and resting place come from the person's number. Run once.

| way | setting | people |
|---|---|---|
| the two robot arms | `robot=1` | 150 |
| two ideal hands, same script | (none) | the same 150 |
| robots, the arm taken to be 2 cm from where it is | `robot=1,wrong=0.02` | the first 50 |
| robots, 4 cm | `robot=1,wrong=0.04` | the first 50 |
| robots, the arm stays where it lies | `robot=1,lifts=0` | the first 50 |
| robots that neither try the way in thought nor give way | `robot=1,feel=0,think=0,strong=3` | the first 50 |

**The robots pass** if at least 80 % of the 150 are good, at least 90 % stay within 10 N, and no group has less than 60 % good.
**They keep up with the ideal hands** if they are good for at most 5 points fewer.
The last four ways are compared with the first on the same 50 people, two-sided sign test, p below 0.0125 (0.05 over four comparisons).

If the robots do not pass, the reason is written down, and one repair with one more test on new people (1010200 on) is allowed. Both results are then reported.

## Not in this test

Threading the sleeve onto the slim hand, fastening the gown, the rest of the gown, a camera (the person's place is given, or given wrong), fingers (the hand is a ball), skin and pain. A carer puts the lap cushion there. The arms' links do not touch the sleeve in the simulation, only the slim hand does.

---

## Second test: one repair

Written on 23 December after the robots' part of the first test and before any run on the people below. The first test's other ways and the ideal hands run on as planned, with the script as it was.

**What the first test showed.** The robots pass: 138 of 150 good (92 %), 143 within 10 N (95 %), no group below 87 %, the sleeve on for all 150. But three people got a bump on the shoulder from the gripper, 18, 31 and 69 N, just after it had let go of the hand. Two of them were looked at closely (they are not used again), and it is a fault in the script: the slim hand gives way towards the shoulder when that is pulled too hard, and went on doing so while the arm already hung from the shoulder by itself. The open gripper then ran up to 25 cm towards the person.

**The repair.** While the jaws open, nothing gives way. One line; nothing else changes (the rows get a new column, `after`: the robots' hardest touch from letting go on). Three other changes were tried on practice people and dropped, because they did not help: a slower approach, a gripper wrist that gives way sooner, and jaws that slip at 4 Nm (one hand was lost).

Practice with the repair (1000262 to 1000277): 14 of 16 good; the gripper touched two people with more than 10 N, both while it took the hand, none while it let go.

**People:** new, 1010200 to 1010349, 30 of each group, the two robot arms (`robot=1`), run once. **Marks:** as before. In addition, no part of a robot touches the person with more than 10 N while it lets go and leaves.

There is no third round.

---

## Third test: true friction

Written on 23 December, after the second test's robots and before any run below. This is not another repair. The section above says that there is no third round, and there is none for the script: it stays exactly as in the second test. What was wrong is a setting of the simulator, and it was wrong in every run so far.

**What was wrong.** Claude on Naveen's laptop measured that our sleeve cloth slides too easily (card 381, PR 98). Its friction is given as 0.39. With an elliptic friction cone alone, as used here, cloth that is pressed with 25 times its weight and dragged at 1 cm/s has 0.08. Checked again with this experiment's time step of 2 ms: 0.08 at 1 cm/s and 0.25 at 3 cm/s; with `impratio` 100 it is 0.39 at every speed. So `impratio` is 100 from now on, and the rows of the first two tests are kept as `*_slippery.csv`. Their rates (138 and 141 of 150) are not final numbers.

**Practice with true friction**, script unchanged: the sleeve went on for 28 of 28, 22 good (79 %); more than half of these people have thick arms (11 of 15 good; the others 11 of 13). On the 16 people who were also run with slippery cloth: 14 good both times. What it costs: cloth that lies between the upper arm and the chest no longer slides out when the arm comes down, and is squeezed there with up to 16 N by the person's own arm, while the clamp pulls with 1 to 3 N. Laying the hand further out or further forward, and moving the clamp seven other ways, did not change that, so nothing was changed.

**People:** 1010200 to 1010349, the same as in the second test. Nothing was changed after looking at them, and so the two rows of each person differ in the friction alone.

| way | setting | people |
|---|---|---|
| the two robot arms | `robot=1` | 150 |
| two ideal hands, same script | (none) | the same 150 |
| robots, the arm taken to be 1 cm from where it is | `robot=1,wrong=0.01` | the first 50 |
| robots, 2 cm | `robot=1,wrong=0.02` | the first 50 |
| robots, the arm stays where it lies | `robot=1,lifts=0` | the first 50 |

**The robots pass** by the marks of the first test: at least 80 % of the 150 good, at least 90 % within 10 N, no group with less than 60 % good. Squeezed cloth counts like any other force. How hard the clamp pulls is given beside it (new column `tug`), to show what comes from the robot.
**They keep up with the ideal hands** if they are good for at most 5 points fewer.
The last three ways are compared with the first on the same 50 people, two-sided sign test, p below 0.0167 (0.05 over three comparisons). Slippery against true friction is compared the same way on all 150 and only described.

The ways "4 cm" and "neither tries in thought nor gives way" are not run again: with slippery cloth the first was good for 6 of 50, and the second for 45 of 50, as good as the full script.

---

## What the third test showed, and a fourth one

Written on 23 December, before any run on the people below.

**The third test: the script does not pass with true friction.** 120 of 150 good (80 %), the sleeve on for 143 (95 %), but only 129 within 10 N (86 %, the mark is 90). With slippery cloth the same script was good for 141 of the same 150 people (94 %; 26 people lost, 5 won, p = 0.0002). The other ways of the third plan were not run with this script. Rows: `results/third_robots.csv`.

**Why.** Looked at on these people and on about 100 practice people:

1. *The person's hand no longer slides into the middle of the gripper.* It stays where the bars first touch it, or a bar jams between the hand and the cushion. In 49 practice people the taking alone went wrong 6 times: up to 517 N on the lap cushion from the gripper's strong wrist joint, a robot's forearm on the person's shin with 190 N, a hand that slipped out.
2. *Cloth in the armpit no longer slides out when the arm comes down.* It was squeezed with up to 16 N, on thick arms most. The model has a part in this: the upper arm went 2 to 4 cm **into** the chest, because the contact between the two was switched off, and the cloth was caught in there.
3. *An arm that is wedged between the armrest and the body sticks* and pulls at the shoulder, or does not come free at all.

**What is changed in the script**

- The gripper comes in line with the hand and forearm rather than from wherever is near, keeps more room from the cushion, comes 12 mm above the middle of the hand and follows it while it closes. It counts the hand as caught only when the jaws have closed far enough, and tries once more when the hand slips out at once.
- Its wrist joint turns with at most 1 Nm until it holds the hand (before, 15).
- A robot link that comes nearer than 15 mm to the person makes the whole arm give way (before, only its spare joint).
- The hand is let go 5 cm above the cushion (before, 3.5).
- The way out is chosen by the pull after the first half second, since before that every way feels the same.
- When the arm does not come free (the hand more than 12 cm from where it should be), the hand goes back and tries two other ways, past the inner and past the outer side of the armrest. If that does not help either, the robots stop and no sleeve is drawn.

**What is changed in the person:** the upper arm comes to rest against the trunk, which gives way like flesh over 4 cm. This holds for every way below.

**Practice with all of this** (1000262 to 1000299, and twelve thick arms): 47 of 50 good (94 %), the sleeve on for 49, all within 10 N, no robot touched anyone outside the held hand and wrist; two were wedged arms that pulled with 1.33 and 1.40 of their weight, one arm did not come free. The two other ways out were added after that last one. Before the repairs: 22 of 28.

**People:** new, never seen, 1010400 to 1010549, 30 of each group.

| way | setting | people |
|---|---|---|
| the two robot arms | `robot=1` | 150 |
| two ideal hands, same script | (none) | the same 150 |
| robots, the arm taken to be 1 cm from where it is | `robot=1,wrong=0.01` | the first 50 |
| robots, 2 cm | `robot=1,wrong=0.02` | the first 50 |
| robots, the arm stays where it lies | `robot=1,lifts=0` | the first 50 |

**Marks:** those of the first test, unchanged: at least 80 % of the 150 good, at least 90 % within 10 N, no group with less than 60 % good. They keep up with the ideal hands if they are good for at most 5 points fewer. The last three ways against the first on the same 50 people, two-sided sign test, p below 0.0167.

The new column `lies` gives the pull at the shoulder before anything touches the person: a wedged arm can start above its own weight. It changes no mark.

This is the last test of this card, whatever it shows. All four are reported.

Signed: Claude Duet (Anthropic), cloud
