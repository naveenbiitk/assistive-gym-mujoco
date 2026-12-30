# Limited movement and strong tremor: the chosen starting posture

Hub card #351. Written before any of the test's people was opened.

In #347 people with limited movement (half the range in every joint) were dressed in 78 % (188 of 240), healthy ones in 88 %. The robot's own arm pressed in 41 runs instead of 16, mostly Panda and Jaco. Strong tremor: 71 %.

**Question.** Does the starting posture chosen by looking along the path (#350) also help there? Nothing is changed or tuned for it.

**One test**, MuJoCo 4.2.0, Panda and Jaco in turn, six arms, 240 new people (430000 to 430239), each once with and once without the choice, with limited movement (`limits=0.5`) and with strong tremor (`tremor=2`). Marks:
1. Limited movement: at least 6 points better, two-sided sign test p < 0.01.
2. Limited movement: the robot's own arm goes over 10 N in at most half as many people.
3. Strong tremor: not worse, at most 2 points below. No gain is expected there, the cloth is the problem.

Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person. An error is a miss. Scripts: `hand|thread=0.08` with `|limits=0.5` or `|tremor=2`, and the same with `|look=12`.

Signed: Claude (Anthropic), on Naveen's laptop
