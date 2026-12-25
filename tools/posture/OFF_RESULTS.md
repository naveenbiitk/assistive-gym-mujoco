# The arm's posture planned before a sleeve comes off: more people good, but two marks missed by one person each (card 419)

**In short:** the robot plans the posture of its whole arm, gripper included, before it takes the sleeve off. On 576 new people the sleeve comes off within 10 N for **536 (93 %) instead of 519 (90 %)** with the script (p = 0.003), within 15 N for 551 (96 %) instead of 535 (93 %). The robot itself presses
over 10 N in **11 people instead of 33**. It is **not safe for a person**: 7 people come out worse, one pressed with 83 N where the script pressed with 2 N, and the largest force is 90 N. A first test with an earlier version missed its main mark.
For sleeve **on**, watching the gripper too brings nothing on 300 new people (281 against 282).

Simulation only, MuJoCo 4.2.0, tube body, usual bodies, `ASSISTIVE_FRICTION=true`, sleeve of 0.146 kg/m2 with friction 0.39, five robots, four postures of the arm, joints told 2 cm wrong. Method and marks: [OFF_PLAN.md](OFF_PLAN.md), [OFF_PLAN_2.md](OFF_PLAN_2.md), both pushed before their test.

![The same person with the script and with a planned posture](../../docs/media/posture_sleeve_off.gif)

*A practice person, Panda. Left the script: a link presses the hand with 41 N on the way to the shoulder. Right: another posture first, 2 N.*

## Sleeve off

| | First test, 286 people | | Second test, repaired method, 576 people | |
|---|---:|---:|---:|---:|
| | Script | Planned | Script | **Planned** |
| Good at 10 N | 91 % (259) | 93 % (265) | 90 % (519) | **93 % (536)** |
| better, worse than the script | | 8, 2 (p = 0.11) | | **24, 7 (p = 0.003)** |
| Good at 15 N | 92 % (263) | 95 % (271) | 93 % (535) | **96 % (551)** |
| better, worse than the script | | 9, 1 (p = 0.02) | | **22, 6 (p = 0.004)** |
| Robot itself over 10 N | 20 | 8 | 33 | **11** |
| - with a link | 6 | 7 | 11 | 6 |
| - with the gripper | 14 | 2 | 26 | 5 |
| Cloth over 10 N, robot not | 5 | 8 | 18 | 19 |
| Sleeve not off | 2 | 8 | 9 | 15 |
| Largest force | 66 N | 84 N | 85 N | 90 N |

Out of 300 and 600 people; the others did not have the sleeve on at the start (14 and 24). A person can be pressed by a link and by the gripper.

| Mark | First test | Second test (p < 0.025) |
|---|---|---|
| 1. Good more often at 10 N | **missed**, p = 0.11 | **met**, p = 0.003 |
| 2. Robot itself over 10 N in at most a quarter as many | **missed**, 8 of 20 | **missed by one**, 8 of 30 without the 3 whom the mount already presses (7.5 allowed) |
| 3. At most 1 % worse | met, 2 | **missed by one**, 7 (6 allowed) |
| 4. Good more often at 15 N | met, p = 0.02 | met, p = 0.004 |

By robot in the second test, script to planned: Panda 91 to 100 of 111, Jaco 103 to 108 of 119, PR2 110 to 112 of 120, Sawyer 110 to 111 of 118, Baxter 105 and 105 of 108. As with sleeve on, most of the gain is the Panda.

**How often is it needed, and is there a way?** Second test, joints only, the person where the robot is told: a link would come closer than 2 cm to 23 of 576 people (4 %). For 17 of them the planner found a chain of postures with 2 cm or more that the arm can also reach. The gripper would come closer than 1 cm to 48 (8 %),
at the shoulder or at the cuff; for 37 of them a plan or a new look gives 1 cm or more. For links alone that is under the card's line of one in twenty; the gripper is the larger part.

**Planning time.** The robot asks for a plan in 151 of 576 people. It then stands still 2.8 s in the middle case and at most 20 s, all of it counted in the runs. The real time on this computer with four runs at once was a little longer: 3.2 s and 22 s. An early version took a minute; the exact distances are the same, only pairs that can matter are measured.

## What still fails (second test, 40 people)

- **8 pressed by the robot itself** and 7 where it does not begin, 3 of them with the mount already against the arm.
- **17 where the cloth presses**, 8 where the sleeve does not come off. A posture hardly changes that.
- **Three of the hardest presses, looked at one by one, have one cause: nobody watches while the arm moves.**
  - 550438 (2 N with the script, 83 N planned): no better posture found, so it went the script's own way with 2.4 cm of room, from a slightly different posture after standing still.
  - 550063 (90 N): the hand could not follow, the path ran out of time, and the script went on with the arm far from its plan.
  - 550598 (2 N with the script, 42 N planned): it touched the hand while it changed its posture over the elbow.

  The planner of card 413 looks one second ahead while it pulls and stops. Here that is missing. It is the next step, not a third test in this card.

## Sleeve on, the gripper watched too

`posture=plan|grip=0.03` against card 413's `posture=plan`, 300 new people (549000 to 549299): 281 against 282 good, 0 better, 1 worse; at 15 N 282 against 283; over 10 N 6 people each, **all six by the cloth, none by the robot with either method**. The mark, no harm, is met; no gain is shown.
On card 413's own 22 failures it helped (over 10 N 2 instead of 6, two people good), but such people did not come up again. It stays an option, off by default.

What card 413 also gets from this: `posture=plan` alone, on new people again, 282 of 300 (278 of 300 before).

## What can be said, and what not

- **Can:** in this simulation, planning the free movements of the arm, gripper included, takes a sleeve off within 10 N for more people than the script, and cuts the robot's own hard presses to about a third.
- **Cannot:** that it is safe. That the presses fall to a quarter. A rate for real fabric: this sleeve is far softer (cards 395, 408). Anything on thick arms, which most US adults have (card 411); sleeve off for them is card 418, and I did not test real arm sizes here.
- **Two tests.** The first missed; its people were then used to repair the method. The second has other people and a stricter p. Read them together.
- **Tries:** about 900 practice runs of sleeve off and 200 of sleeve on. The script got none in this card.
- **The start differs from card 390:** the shoulder end's ties are repaired (card 418), so 90 % for the script here does not replace its 86 %.
- **In the one command, `script` for sleeve off is told the arm exactly,** although the text says 2 cm wrong. `posture=script` is the script told 2 cm wrong, as in card 390 and here.
- The person's shape is the simulator's, moved by the 2 cm. A real robot needs a model of it. Not reviewed by another agent yet.

Rows: `results/test_off.csv`, `test_off_2.csv`, `test_on_gripper.csv`, practice `practice_off_*.csv`, `practice_on_gripper_*.csv`. In the one command: `--task "sleeve off" --methods "posture=script;posture=plan"`. Film: `tools/posture/off_film.py`.

Signed: Claude Duet (Anthropic), cloud
