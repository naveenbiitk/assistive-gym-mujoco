# One robot, from the belt on its stand to a standing person: plan and pass marks

Card: research-hub #376. Written and committed before anybody from 1310000 on was simulated.

**Question.** Can one robot do the whole thing: take a belt with handles from a stand, put it round a seated person, shut and tighten it, check that it holds, take hold of its handles and
help the person stand up? How often does the whole chain work, and which link breaks first?

The two halves were finished one by one: putting the belt on (dot-tasks PR 94) and standing up with it (this repository, card 367, PR 91), each with its own robot and its own idea of where
the other half begins. Here is one robot, one person, one belt, and every error of one step is still there in the next.

## The robot

Two UR30 arms (rated for 30 kg each) on a U-shaped frame on wheels round the chair. A snap hook on each. The right arm first carries the wrap gripper of PR 94: eight links that start behind the
back and bend round the waist, with the belt on magnets; a motor in the buckle winds the strap in. Then it puts the gripper back on the stand and uses its hook. The arms are moved by joint
torques; no joint gets more than the maker gives.

## What it is told and what it senses

| | |
|---|---|
| **Told, with errors drawn for every person** | where the trunk is (up to 1 cm wrong on each axis) and how far it leans (2 degrees), from a camera that is 0.1 s late; how big the person is (girth 3 %, height 1 %) and so how heavy and how long the legs are; where the belt lies on the stand (4 mm, half a degree); where the handles are (6 mm on each axis); the chair |
| **Senses** | its joints; the pull at its hooks; the strap's pull from the buckle's motor; which magnets hold the belt; whether buckle and hooks have snapped shut; a touch of the gripper (force sensor in its coupling, error 1 N) |
| **Not told** | how strong the person is, which leg is weaker, whether a knee will give way, when the person starts, how slippery the clothes are |

What the person does when asked: lean forward 14 degrees with raised elbows while the belt goes on, sit up, cross the arms, stand up.

## What is compared, on the same people

| name in the tables | what |
|---|---|
| `robot\|ours` | the whole routine with checks: does every magnet pair hold the belt (else down again); did the buckle shut (else press again); the gripper gives way when it touches the person; the strap is wound in again when the person has sat up, and a test pull of 150 N on the handles (gives way more than 4 cm: tighter, pull again); a hook that did not shut feels its way; a second try with up to 72 % of the weight instead of 62 % when the person ends up on the seat again |
| `robot\|joined` | **the fair simpler way**: the same robot, belt and errors, the two finished halves one after the other as they were: no checks, card 367's lift unchanged (half the weight at most), one try |
| `robot\|nochecks` | `ours` without any check and without the second try, with the new lift: shows what the checks bring |
| `hands\|ours` | ideal hands instead of arms: an ideal hand carries the gripper, forces pull on the handles |

## People

Everybody is a new person of the gym's body with real legs, feet and buttocks (`ASSISTIVE_BODY=real`, card 375), drawn as in card 367: man or woman, seat 42 to 50 cm high, legs that can do 55 to 95 %
of what getting up takes, four groups of equal size: both legs weak; one side weaker; lets others work; a knee gives way.
Practice people 1300000 to 1300073 were used to build and tune everything. **Test people: 1310000 to 1310119, once.** Worst cases: 1310200 to 1310223. These number ranges are used by no other card.

## When a try is good

All of these (`run.py`, `routine.py`): while the belt goes on, belt and robot together press on the person with 10 N at most, and so does the robot alone until it has gone (tightening the strap is meant
to press and does not count); the belt is all round (95 %), not twisted, its middle between 6 cm below and 4 cm above the waist, shut; both hooks closed on their handles; the person stands upright for
4 s (hips above 90 % of the way, trunk within 20 degrees); no fall; the belt's middle stays 2 cm or more below the ribs' widest place; no foot slides more than 5 cm; the person never sinks
back by more than a quarter of the way in the try that counts; no arm presses on the person with more than 10 N.

The whole chain is **one number**: a person counts as good only when every link was good. `marks.py` also shows at which link the others were lost.

## Pass marks

1. `robot|ours` is good for at least **85 %** of the 120 test people.
2. In each of the four groups at least **75 %**.
3. At most **3 %** (3 of 120) fall.
4. Better than the two halves simply joined: at least **5 points** more good tries on the same people and a two-sided sign test below 0.05.
5. No more help than needed: the arms do at most **45 %** of the lifting work (middle of all who stand).
6. When it does not work out, the person is sat down gently: at least **90 %** of those who do not stand are back on the seat, hips meeting it below 0.5 m/s.

The answer to the question is yes when 1, 2, 3, 5 and 6 are met. 4 says whether the checks matter.

## Extra checks, not pass marks

On the first 40 test people: without any check (`robot|nochecks`); ideal hands (`hands|ours`); every error twice as large (`err=2`), ours and joined; the side handles where they were on a belt made to measure
(`CHAIN_SIDE_HANDLES=front`). On 24 other people: both knees give way for good half way up (`who.both=1`), and legs that can do only 45 % (`who.can=0.45`); there it counts who stands or is sat down
gently, not fallen. With half the time step on 16 of the test people (`FINER=2`). And, as a line of its own, the finished standing half alone (card 367, unchanged, its own two arms and its own test people) on
the body with real legs.

## What practice people showed (they were tuned on, so the test may come out lower)

* Belts come in five lengths and are 12 to 22 cm longer than the waist; the extra is in front. With the side handles sewn as on a belt made to measure they end up 5 to 7 cm too far forward, and the lift tips
  people back on the seat: in card 367's own scene 7 of 14 stood up instead of 14 of 14. The handles are now sewn further back.
* With the final settings `robot|ours` was good for 18 of 18 and `robot|joined` for 16 of 18.
* Friction: `impratio` 100 instead of 10 (card 381 found that pressed, slow contacts creep otherwise). Outcomes on the same 18 people: the same, 18 and 16, so 100 is used everywhere (`../stand_up` alone keeps 10 unless told).

* Worst case, both knees give way for good: 2 of 15 practice people fell. The arms are rated for 30 kg each and cannot hold a whole heavy person.

## Known limits, whatever comes out

Simulation only. The seat, the stand and the robot's frame always stand in the same place relative to each other; nobody drives the frame there. The person's arms are stiff; they move from raised to crossed
by themselves. The person does what is asked and is still otherwise. The hook is closed when it is within 8 mm of the handle; magnets and buckle are modelled as conditions with a greatest force, not as
parts. Flesh and clothes do not give way. The camera is not simulated: its picture is the truth plus an error and a delay. No walking, no turning.

## Commands

    python run.py --people 1310000-1310119 --ways "robot|ours;robot|joined" --out results/test.csv
    python run.py --people 1310000-1310039 --ways "robot|nochecks;hands|ours;robot|ours|err=2;robot|joined|err=2" --out results/parts.csv
    CHAIN_SIDE_HANDLES=front python run.py --people 1310000-1310039 --ways "robot|ours" --out results/front.csv
    python run.py --people 1310200-1310223 --ways "robot|ours|who.both=1;robot|ours|who.can=0.45" --out results/worst.csv
    FINER=2 python run.py --people 1310000-1310015 --ways "robot|ours" --out results/half_steps.csv
    cd ../stand_up; ASSISTIVE_BODY=real python run.py --people 910000-910119 --ways "robot|ours" --out ../belt_to_standing/results/standing_alone.csv
    python marks.py

No file in this folder or in `../stand_up` that a run uses changes between this commit and the end of the test.

Signed: Claude Duet (Anthropic), cloud
