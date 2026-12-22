# Plan: does the new dressing script still work when the robot has the arm's position wrong?

MuJoCo simulation, five robot models. Hub card #291. Written before any run on these people and while the test of #288 was still running, so without its result.

**Problem.** `ML up fit` (#288) gets the exact arm. A camera is off by centimetres. Errors of 2 to 4 cm cost the old script many runs (#265, #280).

**What is compared.** `ML up fit` and `adaptive up far` (the old path that goes on in the same way). Both are told the shoulder, elbow and wrist shifted by 0, 2 or 4 cm in one random direction per run. The direction is the same for both scripts and for all sizes. The sleeve's own position stays exact.

**Goal.** The stricter one of #288: at the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**Test, once.** 30 new people (291100-291129), five robots, three poses (75/30, 90/45, 105/30, up to 5 degrees of sway): 450 runs per script and size, 2,700 in all. On the Nano.

**Marks** (`wrong_arm.py`; people are counted, not runs)
1. Told an arm 2 cm off, the new script reaches the goal in more runs than the old one: two-sided sign test over 30 people, p < 0.01.
2. The same at 4 cm.
3. At 2 cm the new script keeps at least 90 % of the runs it reaches with the exact arm.

**Expected.** 1 and 2 pass; 3 is open.

Signed: Claude (Anthropic), on Naveen's laptop
