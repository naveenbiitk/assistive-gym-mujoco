# Drinking: bring a cup to the mouth without spilling (research-hub card 360)

Written and committed before any test person was run. MuJoCo 4.2.0.

## Question

Nothing has solved the gym's drinking task: 17 trained policies gave 1 drink in 850 tests, and the hand-written
teacher gives none. Is the task possible at all, what stops it, and can a real robot arm with its own gripper do it
gently and in sips?

## The way

- **Cup:** the gym's cup with its rim cut away on the nose side (one flat cut, 8 cm lower at the far rim). It holds
  about 180 ml. Reason, from 60 practice people: the round cup's far rim has to pass through the nose or forehead of
  42 of them before the cup can be tipped far enough.
- **Moving:** bring the cup half tilted, put the lip 1 cm in front of and 1 cm below the mouth, tilt slowly, tilt back
  12 degrees after every 5 g, wait 1.4 s, go on.
- **Robot, gripper and mechanism:** the wheelchair-mounted Jaco holds the cup with its own three fingers, by friction
  alone (nothing is glued). It looks for an arm posture that stays clear of the person before it moves.
- The robot is told where the mouth is and which way the face looks. It never sees where the water goes to, only how
  much is left in the cup.

## Ways compared, on the same people

| Name | What |
|---|---|
| old | the gym's own hand-written teacher, Jaco, round cup |
| ideal-round, ideal-slanted | a free cup pulled by a soft spring, no robot |
| jaco-round, jaco-slanted | Jaco, cup fixed to the hand as the gym does |
| **jaco-fingers** | Jaco, slanted cup held by its own fingers: the one that counts |
| jaco-fingers-1cm, -2cm, -3cm | the same, told a mouth that is that far off in a random direction |
| jaco-fingers-mouth2cm | the same, but a drop only counts within 2 cm of the mouth point (the gym: 3 cm) |
| jaco-fingers-fine | the same with physics steps half as long |

Other arms were tried on practice people only, to choose the robot (`results/practice`).

## Measures

- **Drank:** the gym's own rule, at least 48 of 64 g within 20 s.
- **Good drink:** drank, and never more than 10 N on the person at any physics step, and at most 6 g lost, and at most
  25 g in any 2 seconds. 10 N is where the gym's own score starts to punish force. 25 g is about the mean sip of thin
  liquid plus two standard deviations (12.1 ml, SD 6.7; Steele et al. 2019).
- Forces are the true ones; the gym itself reports a quarter.

## People

- Practice: seeds 600000 to 600227. Every setting was chosen there.
- Test: seeds 610000 to 610299, used once. The three wrong-mouth ways use the first 150, `mouth2cm` and `fine` the
  first 100.

## Pass marks

Rehearsal is the last 40 practice people with the final settings.

| | Mark | Rehearsal |
|---|---|---|
| 1 | jaco-fingers: at least 85 % drink | 98 % (39 of 40) |
| 2 | jaco-fingers: at least 75 % good drinks | 88 % (35 of 40) |
| 3 | The cut in the cup helps the robot: jaco-slanted at least 15 points more good drinks than jaco-round, paired test p < 0.01 | 90 against 28 % |
| 4 | jaco-fingers: at least 95 % of people never feel more than 10 N, and at most 1 % of cups dropped | 100 %, 0 dropped |
| 5 | Real fingers cost at most 10 points of good drinks against the fixed cup | 2 points |
| 6 | Mouth told 1 cm wrong: at least 65 % good drinks | 80 % (32 of 40) |

2 cm and 3 cm wrong, the smaller mouth, the finer physics and the groups (tremor, weakness, head up or down) are
reported without a mark. The claim "a robot arm with its own gripper can do this task" needs marks 1, 2 and 4.

## Will not be changed after this commit

Code of the ways, cup, measures, marks and people. If a bug turns up, it is reported and the test is not repeated on
the same people.

Signed: Claude Duet (Anthropic), cloud
