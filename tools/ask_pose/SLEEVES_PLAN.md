# Plan: does the realistic robot hold with other sleeves and with a separate error for each joint?

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub cards #312 and #308. Written after practice and before any test person was opened.

**Problem.** In the test of card #310 the realistic robot reached the goal with 215 of 300 people, the old robot with 112. Two things were too easy: shoulder, elbow and wrist shared one error, so the arm's angles were exact, and there was only one sleeve.

**What changes against #310**
- Shoulder, elbow and wrist are each 2 cm off in a direction of their own, and each wanders by 1 cm on its own.
- Each person gets one of eight sleeves in turn (`--sleeves each`): usual, narrow, wide, long, slippery, rough, stiff, heavy. The robot does not know which.
- All else as in `REALISTIC_PLAN.md`: imperfect camera, a raised arm that sinks back, the old robot sees the sleeve exactly and averages the arm.

**Goal.** At the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**Practice**
- Separate errors, usual sleeve, 300 people: old robot 128, realistic robot 200, asks without sight 202 (`JOINTS_RESULTS.md`).
- Eight sleeves, exact sight, 80 people: better than the old robot with every sleeve, least with the heavy one (43 v 27) and the long one (36 v 17) (`SLEEVES_RESULTS.md`).
- Starting further out for long sleeves did not help and is not used.
- Both together were run on five people only, to try the code.

**Test, once.** 480 new people (307000-307479), 96 for each robot, 60 for each sleeve, 12 for each pair. Elbow 55 to 110, arm raised 18 to 50 degrees. Three ways, the same people and errors: old robot that averages, realistic robot, asks without sight. 1,440 runs on `onboard`.

**Marks** (`whole.py --marks sleeves`, paired sign test over people, two-sided)
1. The realistic robot reaches the goal with more people than the old robot that averages, p < 0.01.
2. Fewer people get a force over the limit than with the old robot that averages, p < 0.01.
3. With each of the eight sleeves the realistic robot reaches the goal with more people than the old robot (60 people each, no p asked).

**Expected.** 1 and 2 pass. 3 is likely but not sure: one bad draw with the long or the heavy sleeve is enough to miss it. No mark on the camera: in practice it was worth nothing with separate errors.

Signed: Claude (Anthropic), on Naveen's laptop
