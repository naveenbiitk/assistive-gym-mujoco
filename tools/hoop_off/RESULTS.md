# The hoop lets go gently, works on arms of real size, and the robot notices an empty sleeve (card 421)

Plan and marks: [PLAN.md](PLAN.md), pushed before the test (941639a). What the hoop is, and which numbers are assumed: [HOOP.md](HOOP.md). MuJoCo 4.2.0, simulation, physics step 0.01 s, true friction (0.39 on the person), cotton of card 408, five robots, new people 551000 to 551249, each once per way.

**Answer.**
- **Real arm sizes: 93 of 100 US adults, card 420's hoop 69 on the same people** (24 better, nobody worse, p < 0.0001). The hoop's upper end ran into the thick upper arm before the hoop had begun to turn. Now the turn begins as early as the arm's thickness asks for.
- **Letting go is gentle, but a lone sleeve does not stay up.** The hoop comes away with 0.7 N in the middle. The sleeve slides down at once and rests at the bent elbow: 10 s later in place for 0 of 144 people, still above the elbow for 133.
- **The robot notices when the hand has missed the sleeve,** without one false alarm in 150 runs, goes back and starts again.

![The hoop turns at the elbow, opens and comes away; the sleeve slides to the elbow](hoop-lets-go.gif)

*A man with an upper arm of 36 cm around (practice person 446013) with the wide hoop. On him card 420's hoop pressed with 22 N.*

| Mark | Needed | Result | |
|---|---|---|---|
| A1. Real sizes: the sleeve goes on | 88 of 100 | 93 | pass |
| A2. Against card 420's hoop | 10 more, p < 0.05 | 24 more, p < 0.0001 | pass |
| A3. More than 10 N on the person | at most 5 | 2 (card 420's hoop: 21) | pass |
| A4. Each robot | 15 of 20 | Baxter 18, Jaco 17, PR2 18, Panda 20, Sawyer 20 | pass |
| A5. The hoop comes out with at most 10 N | 95 % | 98 % (92 of 94) | pass |
| B1. Told 5 cm wrong, noticing against not noticing | 8 points more, p < 0.05 | 80 against 57 % (48 and 34 of 60), p = 0.0005 | pass |
| B2. False alarms, told 2 cm wrong | at most 3 of 150 runs | 0 | pass |
| C1. Card 420's kinds of people | 45 of 50 | 50 | pass |

Good: at least 60 % of the upper arm covered **in the robot's hand** and never more than 10 N on the person from cloth, hoop and robot together.

## Arms of real size

| Same 100 people | New, at most 10 N | New, at most 15 N | Card 420's hoop, 10 N | 15 N |
|---|---:|---:|---:|---:|
| **All** | **93** | 93 | 69 | 69 |
| Women | 47 of 51 | 47 | 40 | 40 |
| Men | 46 of 49 | 46 | 29 | 29 |
| Arm under 31.4 cm around | 45 of 45 | 45 | 41 | 41 |
| 31.4 to 38 cm | 37 of 41 | 37 | 23 | 23 |
| 38 to 43 cm, these get the wide hoop | 11 of 14 | 11 | 5 | 5 |

Upper arms 24.8 to 42.7 cm around (means: women 31.1, men 34.2), with trunk, legs, neck and shoulders to match, from tables of US adults (`sizes.py`, body `real`). Card 411's 85 % is another sleeve (stretchy), another body and other people: do not compare.

**Two repairs did it.**
1. **The turn at the elbow begins earlier** for a thick arm, or one that leans over the forearm. The arm's thickness comes from a tape measure.
2. **The person comes to rest first, then the robot looks.** The gym starts thick arms inside the trunk; they jumped up to 20 cm in the first second, after the robot had made its plan. Card 420's hoop has this repair too in the table above, so the difference is not from it.

A wide hoop for everybody is not needed: in practice the usual size did 39 of 40, the wide one 40 of 40.

**The seven misses.** Three robots never start: the plan was made with the stem on one side of the arm and the driver took the other (found after the test, see below). Two sleeves jam, one hoop presses on the hand of a man with 43 cm around, and once the hoop's end presses on the chest at the shoulder (28 N).

## Letting go

Two thin half hoops, one on each finger of the gripper, pinch the hem. The gripper opens, the hoop draws back 22 cm along its stem.

| | Real sizes, 94 sleeves that were up | Card 420's kinds of people, 50 |
|---|---:|---:|
| Highest force while the hoop leaves, median | 0.7 N | 0.5 N |
| Over 10 N meanwhile | 1 (29 N, the hoop was on the chest already) | 0 |
| Middle of the sleeve on the upper arm, in the hand | 0.65 | 0.65 |
| just after the hoop is out | 0.41 | 0.30 |
| 10 s later | 0.40 | 0.29 |
| In place 10 s later (0.6, rule of card 397) | **0** | **0** |
| Middle still above the elbow 10 s later | **88** | **45** |

- One robot (PR2) stopped 9 cm before the hoop was right out.
- **Cotton slides less far than the stretchy sleeve.** That one was in place for 0 of 100 too, but its middle was below the elbow for 82 of 100 (card 397: other people, other holder); here for 11 of 144.
- **It is geometry, not the way of letting go.** The upper arm is 30 to 60 degrees steep, and friction of 0.39 holds up to 21. Pulled up to 0.82 before the hoop opens (ideal hand, 18 practice people) the sleeve ends at the same place.
- **More grip does not solve it.** With friction 0.6 the sleeve ends at 0.48, in place for 0 of 19 practice people (ideal hand). With 1.0 it ends at 0.53 and is in place for 2 of 10, but then the sleeve no longer goes on for 9 of 19.
- What keeps a sleeve up is the rest of the gown, closed behind the neck (cards 404 and 407). The hoop can now hand a sleeve over to it; that is the next card.

## The empty sleeve

The rule: 9 cm past the finger tips the told arm has to go through the opening that the robot sees. More than 2 cm beside it, three looks in a row, means empty. The robot goes back, moves the hoop 3 cm aside and tries again, at most four times. It also goes back when it has not come further for 4 s.

| | Said empty | True | Good in the end |
|---|---:|---:|---:|
| Told 2 cm wrong, 150 people | 7 people (10 times) | 10 of 10 times | 6 of 7 |
| Told 5 cm wrong, 60 people, says so but goes on | 14 | 14 of 14 | 1 of 14 |
| Told 5 cm wrong, 60 people, tries again | 17 (19 times) | 18 of 19 times | 15 of 17 |

- Without noticing, 15 of the 60 sleeves were empty and stayed so; the robot said it for 13 of them.
- It does not make a badly told arm safe: told 5 cm wrong, 10 of 60 people felt more than 10 N (8 without noticing), at most 35 N, from the hoop's end on arm or chest.
- It uses the same senses as all methods of card 389: the arm as it is told, and where the sleeve's opening is.

## Does it depend on the simulation? Practice, used people

| New way, real sizes | Good | Hoop out, most | Above the elbow 10 s later |
|---|---:|---:|---:|
| As in the test, 0.01 s | 40 of 40 | 2.6 N | 39 of 40 |
| Half the step, 0.005 s | 20 of 20 | 2.2 N | 19 of 20 |
| Friction 0.6 instead of 0.39, ideal hand | 19 of 19 | 2.2 N | 19 of 19 |
| Friction 1.0, ideal hand | 10 of 19 | 2.8 N | 10 of 10 |

One of the 20 people with the ideal hand did not start, because the gym found no posture for the parked robot.

## After the test

The three robots that never started led to two mistakes of ours in the start: the stem's side could change over between plan and drive when the elbow's axis points straight ahead, and a very thick arm was not yet at rest after one second. Both are repaired **after** the test, so the numbers above are without it. One of the three is good now, two still fail for other reasons. The repaired version does 40 of 40 on the practice people, as before; it was not tested on new ones.

## What the paper can say

- Cotton of measured stiffness goes on for 93 of 100 simulated US adults of real sizes within 10 N, with one passive hoop in two sizes and any of five robot arms.
- The hoop lets go without a motor of its own and comes away with less than 4 N on 143 of 144 people.
- The robot can tell an empty sleeve from a full one with what it is told and sees.

## What it cannot say

- **Not "dressed".** The rates are in the robot's hand. A lone sleeve slides to the elbow.
- **Nobody has built the hoop.** Rods, padding, weights and handles are assumed; that a gripper's pinch holds the hem, and how the hem gets between the hoops, is not simulated.
- **Not a rate for missed sleeves in reality.** The 5 cm error is there to provoke misses.
- The person sits still or bends the elbow once; nobody pulls away. The told error is the same for all joints.
- Bodies end at the 5th and 95th percentile; arms over 38 cm are only 14 people.

## Tries counted

648 runs in rounds and about 45 single ones, all on used people (548 before the test); one test of 370 runs. Rows: `results/`.

    python -m tools.hoop_off.results                                        # the counts above
    python -m tools.hoop_off.run --table tools/hoop_off/results/practice/real.csv
    MUJOCO_GL=egl python -m tools.hoop_off.film "wrist,front=75,clip,wide=1.2" real 446013 out.gif

Signed: Claude Duet (Anthropic), cloud
