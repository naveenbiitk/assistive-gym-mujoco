# Helping a weak person out of a chair by the belt's handles: plan and pass marks

Card: research-hub #367. Written and committed before anybody from 910000 on was simulated.

**Question.** Can a robot help a person who is too weak to get up alone stand up from a chair by the handles of the waist belt
(dot-tasks PR 94), when nobody tells it how strong the person is, without the belt sliding up to the ribs and with no more help than is needed?

## What is compared

| name in the tables | who pulls | how |
|---|---|---|
| `robot\|ours` | two KUKA iiwa 14 on a frame with wheels, a snap hook on each side handle | feels its way: a light pull forward, then a lift that grows only while the person does not come up at 12 cm/s and shrinks when they do; more on the side that hangs lower; holds on when a knee gives way; sits the person down again when it does not work out |
| `robot\|lead\|time=5` | same robot | the hands go a set way, forward and then up over the feet, in 5 s, stiff. Best of 3, 5 and 7 s on practice people |
| `robot\|up\|top=0.4` | same robot | straight up. Best of 30, 40 and 50 % of the body weight on practice people |
| `hands\|ours` | ideal hands: forces on the handles, no robot | as `robot\|ours` |
| `hands\|none` | nobody | the floor: these people must not get up alone |

All ways may pull with half the body weight at most, both hands together; `ours` up to 80 % while it catches a person who drops.

What the robot knows: the person's size, the chair, and, with errors drawn for every person, where the feet are (up to 2 cm wrong), how much higher the
belt will be when they stand (up to 3 cm wrong) and the weight (up to 5 % wrong). It is **not** told how strong the person is, which side is
weaker, whether a knee will give way or when the person starts.

## People

Practice people 900000 to 900079 were used to build and tune everything. **Test people: 910000 to 910199, once.** Extra checks: 910200 to 910259.
Every number is a new person (`people.py`): man or woman, about 48 to 110 kg, seat 42 to 50 cm high, legs that can do 55 to 95 % of what getting up takes, in four
groups of equal size: both legs weak; one side weaker; lets others work (does less the more help there is); a knee gives way on the way up.

## When a try is good

All of these (`run.py`): stands upright for 4 s (hips above 90 % of the way, trunk within 20 degrees); did not fall; the belt's middle stayed 2 cm or more below the ribs'
widest place; no foot slid more than 5 cm; the person never sank back by more than a quarter of the way; the robot itself did not press on the person with more than
10 N (belt and hooks aside); both hooks closed on the handles.

## Pass marks

1. `robot|ours` is good for at least **85 %** of the 200 test people.
2. In each of the four groups at least **75 %**.
3. At most **3 %** (6 of 200) fall.
4. Better than the set way (`robot|lead|time=5`), in two parts. a) On the 200 people: at least **5 points** more good tries and a two-sided sign test below 0.05. b) When both knees
   give way for good (60 other people, below): at least **20 points** fewer falls.
5. No more help than needed: the robot does at most **40 %** of the lifting work (middle of all people who stand).
6. At most **5 points** behind the ideal hands.
7. When it does not work out, the person is sat down gently: at least **90 %** of those who do not stand with `robot|ours` are back on the seat, hips meeting it below 0.5 m/s.

The answer to the question is yes when 1, 2, 3, 5 and 7 are met. 4 and 6 say whether the method matters and what the robot costs.

Checked before the test: the floor. If `hands|none` gets more than 5 % of the test people up, the people were not weak enough and the result does not count.

What practice people showed (they were tuned on, so the test may come out lower): `robot|ours` 95 % of 40 with the final settings, `robot|lead|time=5` 85 % of 20 and 92 % of another 40,
`robot|up|top=0.4` 40 % of 20, `hands|ours` 92 % of 40.

## Extra checks (60 more people); only 4 b) above is a pass mark

- Parts taken away: the same lift for everybody (`fixed=0.4`, the best of 20, 30 and 40 % on practice people); a lift set from the true strength (`told=1`); no pull forward (`level=0`).
- Worst cases: both knees give way for good half way up (`who.both=1`); legs that can do only 45 % (`who.can=0.45`). Here "safe" counts: standing or sat down gently, not fallen. Same for `robot|lead|time=5`.

## Known limits, whatever comes out

Simulation only. The belt starts on the person, pulled snug to 50 N. The hook is closed when it is within 8 mm of the handle; hook and handle do not rub on each other. The person is a jointed
body with measured strength for people over 65, wants to get up, leans forward and keeps the balance as well as the legs allow; people who resist, are confused
or cannot hold their trunk are not in it. No walking, no turning.

## Commands

    export STAND_UP_ARM=<menagerie>/kuka_iiwa_14        # get_arm.sh
    python run.py --people 910000-910199 --ways "robot|ours;robot|lead|time=5;hands|ours;hands|none;robot|up|top=0.4" --out results/test.csv
    python run.py --people 910200-910259 --ways "robot|ours|who.both=1;robot|lead|time=5|who.both=1;robot|ours|who.can=0.45;robot|lead|time=5|who.can=0.45" --out results/worst.csv
    python run.py --people 910200-910259 --ways "robot|ours;robot|ours|fixed=0.4;robot|ours|told=1;robot|ours|level=0" --out results/parts.csv

Nothing in `body.py`, `scene.py`, `people.py`, `help.py`, `robot.py` or `run.py` changes between this commit and the end of the test.
