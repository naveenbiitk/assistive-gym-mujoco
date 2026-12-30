# Plan: the dressing robot when nothing it is told is exact

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub card #310. Written after practice and before any test person was opened.

**Problem.** In the test of card #304 the best way was the new path that asks for a raised arm and sees the sleeve (227 of 300), but it saw the sleeve without any error. The robot that never looks at the sleeve was not better than its parts. A real robot sees both the arm and the sleeve badly, and a person does not hold a raised arm still.

**Everything imperfect, for all ways.** The told arm is 2 cm off in one direction per person and wanders by 1 cm (standard deviation in every direction, about one second long). The height of the arm before the start is read with an error of 5 degrees (standard deviation). A person who was asked lets the arm sink evenly all the way back while being dressed.

**The realistic robot.** Asks for 45 degrees if the arm looks lower than 30. Averages the told arm over 6 s. Sees the sleeve with a camera that is 2 cm off, wanders by 1 cm and looks twice a second. It knows from its grip how the sleeve hangs at the start, takes the difference to its first look as the camera's error, and averages over 3 s. It judges from what it sees how far the sleeve is up, and stops at 70 % of the upper arm.

**The old robot, averages.** The earlier path (`adaptive up far`), which never asks and sees the sleeve without any error. It gets the same averaging of the arm. That is the harder opponent: without averaging it was worse in practice.

**Goal.** At the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**Practice** (300 people, 305000-305299, the opened test people of #304, `results/sight_dev3.csv`):

| | Goal | Over the limit |
|---|---:|---:|
| old robot | 116 | 134 |
| old robot, averages | 130 | 107 |
| asks, never looks at the sleeve | 206 | 34 |
| asks, camera, stops at 65 / **70** / 75 % | 209 / **216** / 214 | 38 / 39 / 39 |
| asks, sees the sleeve and the 60 % exactly | 231 | 38 |

**Test, once.** 300 new people (306000-306299), elbow 55 to 110, arm raised 18 to 50 degrees, 60 for each robot. The same people and the same errors for six ways: old robot, old robot that averages, asks without sight, asks with perfect sight, the realistic robot, and the realistic robot that never asks. On the laptop.

**Marks** (`whole.py --marks realistic`, paired sign test over people, two-sided)
1. The realistic robot reaches the goal with more people than the old robot that averages, p < 0.01.
2. Fewer people get a force over the limit than with the old robot that averages, p < 0.01.
3. The realistic robot reaches the goal with more people than the same robot that never asks, p < 0.01.

**Expected.** 1 and 2 pass. 3 is likely: with perfect sight and an arm that stays up it was 227 against 195 in #304; with the camera it was not tried in practice. No mark on camera against no sight: in practice 216 against 206, too small to show with 300 people.

Signed: Claude (Anthropic), on Naveen's laptop
