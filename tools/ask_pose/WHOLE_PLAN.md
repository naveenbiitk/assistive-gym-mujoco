# Plan: the whole dressing robot together

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub card #304. Written after practice and before any test person was opened.

**Problem.** Three things worked one at a time: the new path (#288), a script that never looks at the sleeve (#300), and asking the person to raise the arm only when it hangs low (#276). Nobody tried them together, with errors in what the robot is told, and with the stricter goal.

**The whole robot** (`blind path, asks`). Before the start it reads the height of the upper arm with an error (standard deviation 5 degrees, one value per person). Below 30 degrees it asks for 45 and waits until the arm looks higher than 40, at most 6 seconds. Then it dresses with `blind 0.75`: told an arm that is 2 cm off in one direction per person, it never looks at the sleeve after the start.

**The old robot** (`old path, never asks`). `adaptive up far`: the earlier path, which sees the sleeve at every step and never asks. Same errors in the arm.

**Goal.** At the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit. A sleeve that slips off again does not count.

**Practice** (people 304000-304159, `results/whole_dev.csv`, `whole_dev2.csv`):

| 80 people | never asks | asks |
|---|---:|---:|
| old path, sees the sleeve | 34 | 47 |
| new path, sees the sleeve | 51 | 63 |
| blind path | 49 | **57** |

The stop rule of the card (better than the better part alone) is met: 57 against 49. On 160 people pulling to 60, 65, 70 and 75 % gave 67, 79, 103 and 107; asking below 35 instead of 30 degrees gave 102 with 86 instead of 54 requests. So 75 % and 30 degrees stay as they were.

**Test, once.** 300 new people (305000-305299), elbow 55 to 110, arm raised 18 to 50 degrees, 60 for each robot, the same people and the same errors for all six ways of the table above. On `onboard`.

**Marks** (`whole.py --marks`, paired sign test over people, two-sided)
1. The whole robot reaches the goal with more people than the old robot, p < 0.01.
2. It also does so against each of its parts alone: the blind path that never asks, and the old path that asks, each p < 0.01.
3. Fewer people get a force over the limit than with the old robot, p < 0.01.

**Expected.** 1 and 3 pass. 2 is likely, not sure: in practice 11 people better and 3 worse, 16 better and 6 worse. The new path with sight that asks will probably be better than the whole robot; that is reported, without a mark.

Signed: Claude (Anthropic), on Naveen's laptop
