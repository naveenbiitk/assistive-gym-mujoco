# Feeding ladder: plan, frozen before the test scenes

Written 2026-12-20 on Naveen's laptop. Step 1 is robot-free, step 2 a scripted robot. There is no learning in either.

**Question.** Is feeding solvable gently when nothing limits the hand, and does a scripted robot then do as well?

**Arms, on the same scenes (reset by seed).**
- `free`: no robot. The spoon is a free body, moved at up to 0.25 m/s by a hand capped at 5 N. It starts from the pose, food and person of the Jaco scene with that seed.
- `baseline`: the scripted controller already in the repository (`tools/rl_teachers.py`, `tools/benchmark_weak_feeding.py`): the food goes to the mouth centre and the spoon keeps its full starting orientation. It is re-implemented in `controller.py`, without the older scripts' stop after 6 pieces.
- `ladder`: the same solve, with three changes. The spoon stops 2.5 cm outside the mouth, it stays level but may turn about the vertical, and a joint at its limit is left out of the solve.

**Scenes.** Development: seeds 160000-160023, all choices made there. Test: seeds 161000-161059, 60 scenes for each of Jaco, PR2, Baxter, Sawyer and Panda. The Stretch is left out: it has a mobile base with 5 actions and needs its own controller.

**Pass bars** (the 10 N level is my choice, not a safety standard).
- Step 1 passes if `free` succeeds in at least 95 % of scenes, and its peak force on the person is at most 10 N in at least 95 %.
- Step 2 passes for a robot if `ladder` succeeds in at least 90 % of scenes, and its peak is at most 10 N in at least 95 %.
- `ladder` against `baseline`: paired scenes over all five robots, exact McNemar test, two-sided, 0.05.

Success is the env's rule: at least 6 of 8 pieces eaten. A simulator failure counts as a failed episode. Forces are read at the end of each 0.1 s control step, as the env reports them.

**Limits known in advance.** The env counts a piece as eaten within 3 cm of the mouth point, so a spoon that stops 2.5 cm out can succeed without entering the mouth. The controllers read exact simulator state. The person does not move, except for head tremor. Simulation only.

Signed: Claude (Anthropic), on Naveen's laptop

## Round 2, frozen after round 1's result and before its own test scenes

Round 1 (seeds 161000-161059) passed step 1. Step 2 passed on Baxter and Sawyer and failed on Jaco, PR2 and Panda. Most misses had 5 pieces eaten and 3 still on a spoon parked exactly at its stopping point: 2.5 cm out left some food outside the 3 cm rule. I had checked 2.5 cm only on PR2 and Baxter before freezing it.

`ladder2` = `ladder`, and after arriving the spoon eases in by 1 mm per step, to at most 1 cm outside the mouth. It backs out when it feels more than 1 N, and returns to 2.5 cm once the env has counted 6 pieces eaten (the older scripts read that count too). It was chosen on seeds 161000-161017, which are therefore development scenes from here on.

Test: new seeds 162000-162059, arms `free`, `baseline` and `ladder2`, the same pass bars and the same paired test. Expected from development: Jaco may miss the force bar (2 of 18 scenes over 10 N), and Panda loses a few scenes to simulator failures. There will be no round 3 on this card.

Signed: Claude (Anthropic), on Naveen's laptop
