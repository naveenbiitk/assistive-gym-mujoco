# Gait belt and ankle towel under the rules of the cloth tasks

Hub card #372. MuJoCo 4.2.0, simulation, the gym's body with real legs, 24 December 2026, one cloud computer. Plan and marks were pushed before the test: [PLAN.md](PLAN.md) (a14201d). New people 571000 to 571099 (ankle towel) and 571200 to 571301 (belt), each once per way. Tables: `python tools/belt_and_ankle/table.py tools/belt_and_ankle/results/test_*.csv`.

**Question.** Both tasks worked under easier rules (dot-tasks PR 94 and PR 93). Do they still work under the rules of our cloth tasks, so that their rates can stand beside them?

**Answer.** Yes, in simulation, with one change to each robot.

| New people | At most 10 N: robot as it was | **changed** | Better / worse | At most 15 N: as it was | changed | Hardest press, as it was and changed |
|---|---:|---:|---:|---:|---:|---:|
| **Belt**, waist told 2 cm and girth 5 % wrong | 70 % (71 of 102) | **91 % (93 of 102)** | 27 / 5, p = 0.0001 | 81 % (83) | 92 % (94) | 52.5, 30.3 N |
| Belt, told exactly | 98 % (50 of 51) | | | 100 % (51) | | 13.8 N |
| **Ankle towel**, legs told 2 cm wrong | 98 % (98 of 100) | **98 % (98 of 100)** | 0 / 0 | 98 % | 98 % | 0.3, 0.3 N |
| **Ankle towel, foot up only 3 cm** | 60 % (60 of 100) | 58 % (58 of 100) | 0 / 2 | 60 % | 58 % | **569, 8.3 N** |

With the foot up only 3 cm the robot as it was pressed 27 of 100 people with more than 10 N; the changed one nobody. Likely ranges (95 %): belt 84 to 95 %, ankle towel 93 to 99 %.

![The belt, robot told wrong](belt-told-wrong.gif)

*A practice person (4005) whom the robot was told is 5 % thinner. The number is what robot and open belt press; a shut belt is meant to press.*

![The ankle towel, foot up only 3 cm](ankle-low-leg.gif)

*A practice person (6013) whose leg tires. Before, the tray goes on below the towel and the leg comes down on it. Now the robot feels the towel being held back and takes it out again.*

## Against the earlier results

| | Earlier | Here |
|---|---|---|
| Belt | 96 % (86 of 90), told exactly, same body, friction 1.0 on the person, on the way 10 N | told exactly 98 % (50 of 51); told wrong **91 % (93 of 102)** |
| Ankle towel | 98 % (118 of 120), told exactly, same body, creeping friction of 1.0 | told wrong **98 % (98 of 100)** |
| Ankle towel, foot up 3 cm | 58 % (23 of 40), up to 89 N, the old tube body | 58 %, **at most 8.3 N** |

The people are not the same, so this is no measured difference. The force of 569 N is larger than the 89 N known before because no run is stopped at the first touch now. Such peaks are short (0.02 s in the middle case) and stiff: a leg comes down on a rigid tray.

## Marks, at 10 N

| | Wanted | Got | |
|---|---|---|---|
| M1. Belt with the errors | at least 85 % | 91 % (93 of 102) | met |
| M2. Belt, better than as it was | p < 0.05 | 27 better, 5 worse, p = 0.0001 | met |
| M3. Belt, every group | at least 75 % | usual 32, leans little 30, sways 31 of 34 | met |
| M4. Ankle towel, force | at most 10 N in every run | 8.3 N the most, 200 runs | met |
| M5. Ankle towel, usual lift | at least 95 % | 98 % (98 of 100) | met |
| M6. Ankle towel, foot up 3 cm | at most 3 people fewer | 2 fewer | met |

## The causes and the changes

**A fault of ours first.** In both old scenes the cloth had a friction of 1.0 on the person, not the 0.6 written down: MuJoCo takes the larger number of the two that touch, and the body's own is 1.0. The towel also had the usual contacts, which creep (`impratio` 1). Here it is 0.45 on the person, held, and 1.0 between towel and mattress. The robots as they were hold with that too.

**Belt.** The robot pressed the people whom it was told are thinner than they are: of 45 such people 21 were good, of 57 told thicker 50. Its gripper and belt were set for a smaller waist. Changed:
1. It plans for somebody 5 % thicker than it was told. Too thick costs only strap.
2. A force sensor in the gripper's coupling (error 1 N) lets it slow down and give way at a touch, by at most 2.5 cm, as in card 376.
3. The strap gets only 10 N while the gripper is there; the motor in the buckle pulls it to 30 N when the robot has gone. The magnets let go sooner.

Of the 45 told too thin 44 are good now. On 30 used people the thicker plan, 3 and no feeling gripper gave 24, with it 30.

**Ankle towel.** With the foot up only 3 cm the heel held the towel back, and the thin tray went on below it. Changed: the robot goes in only if it sees the leg come up 2 cm (3 cm if it shakes), feels when the towel is held back (0.7 N) or pressed down (1 N), and then goes out again with it, up to three times. The hardest press left, 8.3 N, is a shaking leg that struck the waiting towel.

## What the 10 N mean here

- **Until the buckle is shut** robot, belt and handles count together, **afterwards only the robot**. A belt pulled tight has to press: 25 to 30 N in the strap are about 200 N all round the waist, spread over the belt (most 403 N). That is not within any 10 N rule and is shown here by itself.
- **Until the person puts the leg down** robot and towel count together, **afterwards only the robot**. The towel then carries the leg, about 50 N. While the tray slides out the towel pulls the heel along with 1.2 N in the middle case, 2.4 N at most (usual lift).

## The misses

**Belt, 9 of 102.**
- **5: the buckle did not close. All five had a belt longer than 1.25 m, and no belt that long worked,** with either way (0 of 5, 0 of 1). The cause is the gripper's size: its left finger is then longer than the 62 cm boom and catches on the robot's own wrist. Two of the three people pressed over 10 N are among them (15 and 30 N). Planning for a thicker person makes this more frequent. Tried afterwards on these five, so no proof: with a boom of 72 cm (`BELT_BOOM=0.72`) three belts close and two of the five are good; for the other two the robot's own plan already had 2.5 cm too little room, which it could have said before it started.
- 3: the belt lies more than 4 cm below the waist (43 to 68 mm), nobody pressed.
- 1: 10.06 N, by the boom, while the strap was pulled.

**Ankle towel.** Usual lift: twice the middle of the weight was less than 3 cm from the towel's edge. Foot up 3 cm: all 40 people whose leg shakes or tires stay without a towel. A towel of 24 mm does not fit there, and the robot says so instead of pressing. At 4.5 cm (16 used people with such legs) it gives up on 3 whom the robot as it was managed.

## Checks that change no result (used people)

The same people with the usual step and friction are beside them; every person had the same outcome. These are practice people, so read the change, not the rate.

| | Usual step, friction 0.45 | Half the time step | Friction 0.3 |
|---|---|---|---|
| Belt, told wrong, 16 people | 16 good | 16 good, at most 8.3 N | 16 good, at most 7.7 N |
| Ankle towel, 20 people | 20 good | 20 good, 0.0 N | not run |
| Ankle towel, foot up 3 cm, the same 20 | 12 good, at most 2.2 N | 12 good, at most 2.3 N | not run |

Rows: `results/extra_*.csv`. Repeat with `FINER=2` before `run.py`, or `|skin=0.3` after the belt's way.

## What the paper can and cannot say

**Can:** in simulation, at most 10 N from the robot, told 2 cm and 5 % wrong: the belt is on, shut, at the waist and holds a pull of 150 N for 91 % of 102 new people; the towel lies under the ankle for 98 % of 100. If the foot comes up only 3 cm, the robot presses nobody over 10 N.

**Cannot:**
- **that the belt itself stays under 10 N.** It must not. Put the two rows beside the cloth tasks only with this said.
- belts above 1.25 m, so waists above about 1.03 m, with this gripper.
- a rate for a leg that shakes or tires and comes up only 3 to 4.5 cm.
- real clothes: 0.45 is dry skin on a hospital fabric. Under the pull of 150 N the belt climbs 39 mm in the middle case and 125 mm at most; with the 1.0 of before it was 2 and 41 mm.
- safe. The mattress is hard, body and tray are stiff, the person does not react, the gripper exists only in simulation, and the belt starts on it.
- real body sizes (cards 411, 418). The people here are the two tasks' own: height 0.9 to 1.1, thickness 0.85 to 1.25 (ankle towel up to 1.6) times the usual.

**More to know**
- The robot sees the sway of the trunk without error, 0.1 s late. How far a leg has come up it sees to 5 mm; its place only to 2 cm.
- The first `old` belt rows would have been lower without one repair that both ways have: when a long belt is out of the arm's reach far out at the side, the robot starts nearer.
- In the practice files `feel`, `fat`, `wide` and `base` of the belt, the columns `waist` and `thickness` are partly what the robot was told. In the test files they are the person's own.
- PR 91 and PR 110 (standing up with the belt) are not touched. PR 110's belt has 0.45 on the person already.
- Tries: belt 8, ankle towel 3 (PLAN.md); 524 practice runs, all rows kept.

## Again

```bash
bash tools/belt_and_ankle/test.sh <folder>          # needs mujoco 4.2.0, numpy, scipy, gymnasium; about 2.5 hours on 4 cores
python tools/belt_and_ankle/table.py <folder>/*.csv
```

Builds on the gym's `main` alone. The first commit holds the files of dot-tasks PR 94 and PR 93 unchanged; those branches are as they were.

Signed: Claude Duet (Anthropic), cloud
