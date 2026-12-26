# Bed bath: washing the whole arm of a lying person

Card [362](https://github.com/naveenbiitk/research-hub/issues/362). Plan and pass marks: [PLAN.md](PLAN.md), pushed before the first test person (`8cbe403`). MuJoCo 4.2.0, simulation only,
scripted, nothing learned. Nothing here has been tried on a real robot or a real person.

**Before.** The gym's bathing task is unsolved: the trained controllers got 0 of 50, and only the side of the arm that is reachable while it lies on the bed can
be wiped at all.

**Now.** Two robot arms give 97 of 100 new simulated people a good wash of the whole arm, from the wrist to the armpit and all round: at least 90 % of the skin rubbed three times and never more than 10 N on the person. On average 98.3 % of the skin is washed, the hardest press on anybody was 9.4 N, and no link of a robot touched anyone. Every pass mark is met. With the arm left on the bed, an ideal hand washes 54.8 % of the skin and not one of the 100 is good.

![Two robot arms lift and wash the arm of a lying person](results/bed-bath.gif)

## How it works

1. One robot arm takes the hand in a soft cuff and lifts the arm (at its hardest the pull at the hand is 54 N for the middle person and 77 N at most). **Lifting is what makes it possible**: only then can anything get to the underside. An elbow that will
   not bend is not pushed, and a bent arm is laid down upper arm first, so that the shoulder is not twisted.
2. The other carries a **hook without motors**: open on one side, a soft sponge on each of its three inner sides. Only one sponge touches at a time: the near one is pushed, the one at the side
   pushed sideways, the far one pulled. So the robot stays on one side of the arm and still washes all round it. Half way the hook leaves the arm, turns round and comes in from the other side.
   Six lines, three strokes each.
3. The hook sits on a soft mount with a force sensor; the push is corrected slowly, 4.4 N for a usual arm and up to 6.4 N for a thick one.
4. Before they move, both robots follow their whole way in thought: is every place within reach, with 1 cm (the holding robot: 2 cm) of room to the person, the bed, the other robot and its stand, also when a bent arm swings aside
   under the sponge? If not, the washing robot leans the hook another way on that line, swings its own elbow aside, stops a little earlier, or the arm is held lower. If nothing helps it says so and lays the
   arm down.
5. If a link still comes nearer than 5 mm to anything during a stroke, the sponge goes no further that way.
6. Beside a stout person (more than 1.10 times the usual thickness, or 1.22 when the elbow stays bent) the washing robot's stand is 25 cm further from the holding robot, its hook has a handle of 18 instead of 7.5 cm, and the arm is held
   lower, because a high chest leaves too little room at the armpit.
7. At the end the arm is carried down with its full weight and its elbow is lifted back over the bed, so that it lies where it lay and does not slip off the edge.

Both arms are **KUKA LBR iiwa 14** (model from MuJoCo Menagerie): a limp arm weighs 15 to 50 N at the hand and is pulled straight with up to 77 N, more than a Panda or a Sawyer can hold for minutes at that
reach, and the seventh joint lets the elbow stay out of the way.

## Result on 100 new people

People differ in body size (90 to 110 % of the usual height, 85 to 150 % of the usual thickness), in how they lie, and in what their arm does: usual, very broad, an elbow that stays bent (40 to 75
degrees), a trembling arm, a stiff shoulder. The body is the gym's newer one with real legs, feet and buttocks (`BodySize(shape='real')`). Friction is the true kind (elliptic cone, `impratio` 100).

| Way | Good | Skin washed | Hardest press |
|---|---|---|---|
| **Two robots with hook and cuff**, `robots` | 97 of 100 (97 %) | 98.3 % | 9.4 N |
| The same hook and cuff in ideal hands, `hands` | 98 of 100 (98 %) | 98.6 % | 8.9 N |
| A flat sponge led round the lifted arm by an ideal hand, `sponge` | 98 of 100 (98 %) | 98.4 % | 18.8 N |
| A hugging gripper with a motor finger, ideal hands, `gripper` | 25 of 40 (62.5 %) | 94.2 % | 47.9 N |
| A flat sponge, the arm stays on the bed (the gym's way), ideal hand, `lying` | 0 of 100 (0 %) | 54.8 % | 127.3 N |
| Robots told shoulder, elbow and wrist 2 cm wrong, `robots:wrong=0.02` | 37 of 40 (92.5 %) | 96.1 % | 10.6 N |
| Robots told 4 cm wrong, `robots:wrong=0.04` | 16 of 40 (40 %) | 82.8 % | 120.3 N |
| Robots, very slippery skin, `robots:rub=0.2` | 40 of 40 (100 %) | 98.6 % | 8.2 N |
| Robots, very sticky skin, `robots:rub=0.9` | 38 of 40 (95 %) | 96.1 % | 10.5 N |

Good: at least 90 % of the skin washed (three wipes at every place, the number and pressure from a nursing study), never more than 10 N on the person at any physics step (the cuff on the hand is not counted), robots touch
neither each other nor the bed, the arm's joints stay in their range, and the arm is laid down again with the hand at most 25 cm from where it lay. Everything can be counted again from the lines in
`results/test` with `python summary.py`; the code that ran is commit `8cbe403`, only comments changed since.

Good people by group:

| Group | `robots` | `hands` | `sponge` | told 2 cm wrong |
|---|---|---|---|---|
| usual | 20 of 20 | 20 of 20 | 20 of 20 | 8 of 8 |
| very broad | 17 of 20 | 18 of 20 | 18 of 20 | 6 of 8 |
| elbow stays bent | 20 of 20 | 20 of 20 | 20 of 20 | 8 of 8 |
| arm shakes | 20 of 20 | 20 of 20 | 20 of 20 | 7 of 8 |
| stiff shoulder | 20 of 20 | 20 of 20 | 20 of 20 | 8 of 8 |

## What the comparison says

- **Lifting the arm is the key, not the tool.** With the arm on the bed even an ideal hand washes only 54.8 % of the skin: 88 % of the skin that looks up, 83 % of the outer side, 44 % of the inner side and 7 % of the underside (first 20 people, `sides.py`). The robots wash 97, 99, 98 and 97 % on the same people.
- **The robots lose almost nothing against ideal hands:** 97 instead of 98 of 100. They need 222 s instead of 163 s from the first to the last movement.
- **A plain flat sponge does as well as the hook when an ideal hand leads it** (98 of 100), but only because an ideal hand can go anywhere. With the same flat sponge at its wrist, the washing robot could reach about
  61 % of the lifted arm (`reach.py`, geometry only, 40 people). The hook lets it stay on one side of the arm, and it has no motor.
- The hugging gripper with a motor finger, an earlier idea here, is worse than both: 25 of 40 good, 94.2 % washed, up to 48 N.
- The gym calls a bath done when 30 % of the points are wiped. By that rule the arm on the bed would pass for all 100 people, although its underside stays dirty.

## Pass marks

| Mark, fixed before the test | Result | |
|---|---|---|
| Robots: at least 90 of 100 good, and 16 of 20 in every group | 97 of 100, worst group 17 of 20 | **met** |
| Robots wash more skin than with the arm on the bed, for at least 95 of 100 people | 100 of 100 | **met** |
| Told wrong by 2 cm: at least 32 of 40 good | 37 of 40 | **met** |
| Very slippery skin: at least 32 of 40 good | 40 of 40 | **met** |
| Very sticky skin: at least 32 of 40 good | 38 of 40 | **met** |

## This is the third test

Two tests before it failed, and their lines are kept. The first (`results/first_test`) was stopped after 16 people, 11 of them good: the holding robot had hit two very broad people with 112 and 665 N while it took
the hand. The second (`results/second_test`) had 92 of 100 good, but only 15 of the 20 very broad people, one short of the mark, and the broadest man's hand was swung against the washing robot's foot with 163 N.
After each the robots were improved on practice people only, a new plan was pushed, and 100 new people were used. The marks never changed, except that one was added which makes it harder: the hand has to end near where it lay.
[PLAN.md](PLAN.md) lists every change.

## What fails

**Three of the 100 people, all of them very broad:**

- 730001 (man, 1.39 times the usual thickness) and 730086 (tall man, 1.41 times): 89.1 and 89.5 % washed. The skin next to the armpit is not reached, because the chest stands as high as the arm (81 and 84 % of the upper arm).
  An ideal hand fails on the first of them too, with 86.0 %.
- 730066 (short woman, 1.33 times): washed to 99.6 %, but her wrist is bent 3.6 degrees beyond its range while the arm is laid down; 3 are allowed. The same happens with ideal hands, so the way of laying the arm down is to blame, not the robot.

**Told where the arm is wrong by 2 cm, three of 40:** 88.5 % on the same broad man, and there the two robots touched each other (13.6 N); 10.6 N on another very broad man; 86.1 % on a trembling arm.

**Told where the arm is wrong by 4 cm it does not hold: only 16 of 40 are good.** 17 of 40 people feel more than 10 N, and two are bumped by a robot with 113 and 116 N. On one more the two robots hit each other (185 N), and
three are refused because no plan has enough room. So the place of shoulder, elbow and wrist has to be known to about 2 cm, and a robot that is less sure must not start.

**On very sticky skin, two of 40:** an upper arm twisted 6.4 degrees beyond its range while the arm was laid down; 84.9 % and 10.5 N on the same trembling arm.

**Close to a limit, but not over it:** at 9.4 N the hardest press leaves little room below 10. And very tall and very broad men at once are at the edge of the robots' reach: one of them in the second test, 1.07 times the usual height and
1.50 times the thickness, is now refused, as the holding robot does not get to his hand. Nobody like him was among these 100.

## Not simulated, or known too well

- The robots are told the person's body shape and where shoulder, elbow, wrist and hand are, and see the arm move. Nothing finds the arm by itself yet, and 4 cm of error is too much.
- How the cuff is closed round the hand: once there, it holds. Its stem (22 cm, beside a stout person 16) meets the other robot and the hook but not the person: a straight one would touch a bent or thick
  forearm, so a real one has to be bent.
- Skin is rigid; soap, water and a wet cloth are only a friction number (0.4, with 0.2 and 0.9 as side tests; wet skin measures about 0.4 to 0.95).
- The person does not move on purpose.
- The cuff pulls at the hand for three to four minutes, with up to 54 N for the middle person and 77 N at most. This is not counted in the 10 N, and whether it is comfortable is not known.
- Armpit, hand and fingers are not washed.
- The motors' own limits are kept, but the simulation carries the robots' own weight for free. Counted with it (two people, among them the one whose hand is pulled hardest), a motor would pass its limit for one to three steps of
  2 ms where the robot changes direction, 15 to 20 % over; on average the busiest joint works at 31 % of its limit. A slower start of these moves would take that away.

## Related work

Read as abstracts, not as full papers.

| Work | What it does | What it reports |
|---|---|---|
| Assistive Gym ([1910.04700](https://arxiv.org/abs/1910.04700)) | bathing as one of six simulated tasks, learned; the arm lies on the bed | the wiping stays on the side that is reachable |
| Capacitive sensing ([1904.02111](https://arxiv.org/abs/1904.02111)) | a PR2 follows a limb by feeling it at a distance and wipes along it, with real people | limb followed through wet cloth |
| RABBIT ([2401.15159](https://arxiv.org/abs/2401.15159)) | washes, rinses and dries with a compliant tool; 12 real people | found effective and comfortable |
| SkinGrip ([2405.02772](https://arxiv.org/abs/2405.02772)) | a soft hand that opens round the limb, with sensing of the distance to the skin; 12 real people | 88.8 % of the arm cleaned, 81.4 % of the leg |
| Manip4Care ([2508.02649](https://arxiv.org/abs/2508.02649)) | grasps and moves a limb within its joint limits, also for bathing; simulation and a mannequin | nearest to the lifting here |

These numbers cannot be compared with ours: other bodies, other measures, and most of them with real people, which ours is not.

## Run it

```
python tools/bed_bath/run_test.py robots 730000 100 4      # people, one line each, in results/test
python tools/bed_bath/summary.py                           # the table
python tools/bed_bath/film.py out.gif 40                   # both ways side by side
python -m pytest tests/mujoco/test_bed_bath.py
```
