# Results: turn a person who cannot move onto their side in bed (card #379)

**Yes, in simulation, for people who cannot move at all.** Two robot arms turned 95 % (152 of 160 new people) well: chest and hips lie about 33 degrees over, the press on the sacrum is a third of
before, no arm is trapped, and they still lie so after 15 s, 4 s of shaking and 5 s more. **The weak spot is what comes after:** shaken once a minute for ten minutes, only 5 of 8 people still lay
well. And friction decides a lot: with a wedge half as grippy only 40 % (16 of 40) stay, and when the skin sticks to the bed twice as much, only 52 % (21 of 40) go well, because the lower arm can no
longer be slid aside gently.

![One turn, a man of 125 kg](results/turn.gif)

MuJoCo 4.2.0, the body with real legs (card #375), limp. Seven of the eight pass marks of [PLAN.md](PLAN.md) are met, one of them exactly and one only just; the ten minutes are missed. Plan and method were pushed (6abab01)
before the first test person. Every row is in `results/`; `python marks.py results/test.csv --why` and `python compare.py` print what is written here.

## Main test

| People who cannot move | Turned well | 95 % range |
|---|---|---|
| **A. Robots, by feeling** | **95 % (152 of 160)** | 90 to 97 % |
| usual, heavy (100 to 144 kg), light (from 41 kg) | 100 % (40 of 40 each) | 91 to 100 % |
| stiff (trunk 2.5 to 5 times as stiff, bent hips and knees) | 80 % (32 of 40) | 65 to 90 % |
| **B. Robots, the simpler way**: a fixed movement for the person's size | 86 % (137 of 160) | 79 to 90 % |
| C. Ideal hands, by feeling (first 80 people; the robots there: 75) | 92 % (74 of 80) | 85 to 97 % |
| *People who stir by themselves all the time, robots, by feeling* | *40 % (16 of 40)* | *26 to 55 %* |

A against B, same people: only A 17, only B 2 (chance 0.0007). The simpler way mostly fails with heavy people, whose trunk rolls onto the lower arm on the way (up to 152 N).

**What went wrong in A (all 8 are stiff people):** in 4 the arm could not be laid far enough aside; the robot stops there and leaves the person on the back. 2 lie with the hips 51 and 55 degrees
over. In 2 the lower arm was pressed with 60 and 70 N on the way (mark: 50 N).

## Pass marks

| | Mark | Result | |
|---|---|---|---|
| 1 | A: at least 90 % turned well | 95 % (152 of 160) | met |
| 2 | A: no group below 80 % | stiff 80 % (32 of 40) | met, exactly |
| 3 | A: at least 95 % finish and lie 20 to 50 degrees over | 96 % (154 of 160) | met |
| 4 | Press on the sacrum halved in the middle person | 28 to 9 mmHg, to 34 % of before | met |
| 5 | No bump of a robot | none in 200 runs | met |
| 6 | Without laying the arm aside at least half get it pressed by more than 50 N, with it at most 5 % | 70 % (56 of 80) against 1 % (2 of 160) | met |
| 7 | Everything told and sensed twice as wrong: feeling at least 5 points better | 86 % (69 of 80) against 81 % (65 of 80) | met by a hair; could be chance (0.29) |
| 8 | All 8 still lie well after ten minutes, shaken every minute | **5 of 8** | **missed** |

In the ten minutes two people (59 and 43 kg) sank to 12 and 18 degrees at the hips, and one had not been turned in the first place. It is the hips that roll back: watched again, the first one's went
from 32 to 13 degrees in four minutes, while the chest stayed above 25 and the wedge moved by 2 cm. So the wedge holds the chest better than the pelvis.

## How gentle

| Middle person (most) | |
|---|---|
| Pull of the sheet | 121 N (215 N); about 50 kg: 95 N, 77 kg: 123 N, 140 kg: 188 N. Carers: 70, 117, 197 N (Wiggermann 2021) |
| Press of the sheet where it bends round the body, for seconds | 158 mmHg (288) |
| **Hardest spot on the trunk, lying** | **77 mmHg before, 98 after (151)**: the sacrum is relieved, but the hip and shoulder underneath carry more |
| Bar on the lower arm, laying it aside | 35 N (70 N); on hips and chest by accident at most 50 N |
| Trunk twisted, neck turned | 8 degrees (17), 12 degrees (33) |
| Time | 87 s, 24 s of it only watching |

## What makes it work

- **Pull, do not push.** With ideal hands, two padded hands at shoulder blade and buttock needed about 200 N for a man of 78 kg and pressed the skin with 300 to 1200 mmHg. A sheet needs about half
  (practice, few people, not part of the test).
- **The lower arm first.** 40 to 50 degrees away from the trunk it is never lain on. Without this step 29 % (23 of 80) are turned well. The turning arm does it with the same bar that takes the sheet.
- **Tie the sheet over the wedge.** With a wedge half as grippy: tied 40 % (16 of 40), not tied 20 % (8 of 40); only tied 9, only untied 1, chance 0.02. It helps, but does not replace a grippy
  wedge (93 %, 37 of the same 40). In people with a wide trunk the sheet is too long to come tight.
- **Feeling the tilt** matters for heavy people, not for the others.

## Is the simulation believable?

`python check.py`. The mattress carries exactly the person's weight; the body sinks in 5.4 cm; the sacrum feels 28 mmHg on average, the hardest spot 64 mmHg (pressure mats: 52 to 65 mmHg at the sacrum). The sheet's pull on a log agrees with a sum by
hand within 4 %. Pushed with nine tenths of what friction can hold, the wedge does not creep in a minute. Half the time step gives the same people the same result (4 people).

**Contacts that slide too easily (card #381).** Mattress, pillow, wedge and sheet have their own friction here, which holds. MuJoCo's own contacts (body on body, bar on arm) were run again with
`impratio` 100 on 40 of the test people: 37 and 37 turned well, the same people, tilt changed by 0.3 degrees in the middle person and at most 2.4. The numbers above stand.

**How strongly the bed holds.** Skin and sheet hold on the mattress with a friction of 0.35 to 0.55, drawn for each person; the wedge with 0.6. Run again on 40 of the test people (`results/friction.csv`):

| Friction | Turned well |
|---|---|
| as in the test | 92 % (37 of 40) |
| the sheet on the mattress 1.0, as decided for cloth in new bed experiments (comment on card #379) | 92 % (37 of 40, the same people) |
| skin, sheet and mattress all 1.0 | **52 % (21 of 40)** |

With skin at 1.0, damp or bare skin perhaps, the arm lies like on rubber. In 8 people the robot could not lay it aside and stopped; in 11 it pressed the arm with more than the 80 N allowed (at most 107 N), and 2
of these also came to lie on it. Turning and staying are no problem then: 32 of the 32 who were turned lie 20 to 50 degrees over. The arm should be lifted there, not slid.

## Limits

- Simulation only. No real robot, sheet, wedge or person.
- **Told, not seen:** a camera is assumed to say where chest, hips, lower arm and rod are, with errors of up to 2 cm (rod 5 mm) and 6 % in size. With twice these errors it is 86 % (69 of 80).
- **The sheet already lies under the person**, its rod beside them. Nobody has put it there. Clips and hook tape close by themselves when they are near.
- The sheet is made of six strips without folds and without friction along the skin outside the part that is lain on. So shear on the skin, which matters for sores, is not measured.
- The body has no bones and no soft tissue. Presses can be compared with each other, not with what skin stands.
- The hand of the lower arm ends beyond the edge of the 90 cm bed in 106 of 156 people, by up to 29 cm. It needs a wider bed or a board at the side, or the person further on the robots' side.
- Not for people with an injured spine, who need the head held.
- The motors reach their limit for moments (heavy or stiff people). The arm is rated for 30 kg; the pull is at most 22 kg.

## Not as planned

- Runs B to I leave out the restless people, who do not count for any mark (B has the first ten of them).
- J, the run with `impratio` 100, was added after the plan, on the word of card #381. For it `scene.py` got a switch; its usual setting is what it was.
- The two runs with friction 1.0 were added after the test as well.

## What others have

- Simulated people rolled from front to back by two learned forces out of nothing; no robot, no bed ([2611.37831](https://arxiv.org/abs/2611.37831)).
- An iiwa 7 on a care bed that takes over part of a carer's push, with a mannequin of 83 kg ([10.1007/s41315-022-00266-8](https://doi.org/10.1007/s41315-022-00266-8)).
- A humanoid that lifts the upper body of a mannequin of 8 kg ([2407.13376](https://arxiv.org/abs/2407.13376)).
- Pillows let people sink back too: from 27 to 17 degrees in two hours ([PMC7949259](https://pmc.ncbi.nlm.nih.gov/articles/PMC7949259)).

Not found (the search was not exhaustive): robot arms that do the whole turn alone with limp people of 40 to 145 kg on a soft bed, and that check whether they stay.

## Next

1. **Staying for hours:** something under the pelvis as well (a longer wedge, or a pillow between the knees), and a robot that looks again after a while. This is the weak spot.
2. The lower arm lifted aside instead of slid: for stiff people and for skin that sticks.
3. The sheet put under the person by the robot; turning back and to the other side.
