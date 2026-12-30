# Why the person's hand rises in the second before the pull, and whether it matters

Hub card #370, follows card 368. MuJoCo 4.2.0, simulation only.

**Result.** The cause is clear: thick people start with the upper arm inside the chest and are pushed out. Usual arms do not rise. A repair works as built, but in practice it does not raise the success rate: 91 % (273 of 300) before, 88 % (265) with it, 14 better and 22 worse (p = 0.24). So it stays an option, off by default, and the test people (447000 to 447299) were not opened.

## The problem

The robot's start is checked for 5 cm to the person. Then the sleeve hangs for one second before the pull. In this second the hand of a person with arms and body 1.6 times thicker rises by about 5 cm. When the pull began, 21 of 300 practice people had under 1 cm left and 3 of them were touched.

Card 368 first said this happens to everybody. That was wrong, see the table.

## The cause

20 people for each kind of arm, joints, targets, torques and contacts over that second (`results/rise_cause.csv`):

| Arm | Hand rises, middle | Upper arm inside the chest at the start |
|---|---:|---|
| the six usual kinds | 0 mm (once 3 mm, a forearm on the wheelchair) | no |
| 1.1 to 1.4 times thicker | 0 mm (one weak arm sinks 15 mm at 1.4) | no |
| 1.5 times | 22 mm | 4 to 7 mm |
| 1.6 times | 51 mm | 13 to 15 mm |
| 1.8 times | 98 mm | 29 to 31 mm |
| 2 times | 99 mm | 46 to 47 mm |

- The seated posture is the same for every body. A chest and an upper arm 1.6 times thicker do not both fit there.
- The contact pushes the arm out. Only one joint turns, the shoulder's, by 6.5 degrees at 1.6 times. The others stay within 0.2 degrees there.
- The joint targets are the starting angles, as the reviewer of card 368 suspected. They do not start the movement, but they pull the arm back, so at the end the chest still presses on the arm with about 100 N. This force is between two parts of the person and is not in the 10 N limit.
- Counter-test at 1.6 times: without contacts of the chest the middle rise is 0 mm. Without contacts of the robot it stays 51 mm. In these 20 people the sleeve gives at most 0.1 N at the end of the second and the robot nothing. At 1.8 and 2 times the robot already presses there, with up to 22 and 27 N.

So all results with usual arms are untouched by this. It concerns the runs with 1.5 times and thicker: the tests of cards 358 and 368 at 1.6 times, and some practice of card 358. The test of card 358 at 1.4 times is not touched.

## Does it cost anything?

In the finished test of card 368 it looked so. With the Jaco all 7 presses of the robot's own arm were among the 27 people with under 2 cm of room, none among the 123 others. That was the reason to try a repair.

300 new people do not confirm it for the Jaco: 23 of the 25 with under 2 cm were good. With the Panda little room and misses do go together:

| Room when the pull begins, Panda | People | Good before | Good with the repair |
|---|---:|---:|---:|
| under 2 cm | 14 | 6 | 8 |
| 2 to 5 cm | 28 | 22 | 18 |
| over 5 cm | 108 | 102 | 99 |

But the repair gives all of them at least 5 cm, and of the 42 with little room before 28 were good and 26 are now. Little room is a sign of who sits close to the robot, not what makes them fail. The Panda's arm presses later, during the pull.

## The change that was tried

`rest=1`: before the robot is placed, the person's shoulder opens by quarter degrees until arm and chest no longer touch, and the person holds that posture. The robot is then checked against the place where the hand really is.

It does what it should: the hand no longer rises, and everybody has at least 5 cm when the pull begins. But the hand is then higher when the start is searched, so more people need the higher start of card 368: 94 of 300 instead of 23.

Practice, 446000 to 446299, arms 1.6 times thicker, the way of card 368 without and with `rest=1`, Nano:

| | People | Before | With `rest=1` | Better / worse | Robot's own arm presses | No start |
|---|---:|---:|---:|---:|---:|---:|
| All | 300 | 91 % (273) | 88 % (265) | 14 / 22 | 17 / 16 | 0 / 1 |
| Panda | 150 | 87 % (130) | 83 % (125) | 9 / 14 | 16 / 16 | 0 / 0 |
| Jaco | 150 | 95 % (143) | 93 % (140) | 5 / 8 | 1 / 0 | 0 / 1 |

People whose greatest force is a press of the robot over 10 N in the first half second: 2 before, none with it.

There was no gain, so there are no marks and no test. The idea was not tuned further.

## What to do with it

- For the success rate: nothing. The old set-up stays the default and the old numbers can be repeated.
- If the 5 cm must really hold when the pull begins, for example in a statement about safety, use `rest=1` for thick people. Its price in practice is 3 points, which may be chance.
- The largest group left are the Panda's own presses during the pull. More room at the start does not repair them.

## Not verified

- Why more people are worse than better with `rest=1`. The difference may be chance. The distances of card 358 were chosen with the arm that rises, which could also play a part.
- `rest=1` at 1.5, 1.8 and 2 times thicker in full runs. For usual arms it changes nothing by its rule, and one full run gave the same numbers.
- Whether the angle at which a real thick arm rests is the one found here. It is only the smallest angle at which the two shapes do not overlap.
- The room of the practice people was measured on the laptop. For the 300 people of card 368 laptop and Nano agree within 1 mm for everybody.

## Run it again

`python -m tools.dressing_path.rising_hand cause --out ROWS.csv`, `... without`, `... cost --gap tools/dressing_path/results/rise_room_practice.csv --runs tools/dressing_path/results/rise_practice_a.csv tools/dressing_path/results/rise_practice_b.csv`

Nano jobs 89, 90 and 92, 59 minutes together. The runs are from commit `d0d0553`.

Not reviewed yet.

Signed: Claude (Anthropic), on Naveen's laptop
