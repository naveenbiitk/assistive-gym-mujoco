# Dressing a bent arm: the wide sleeve path on the five robots

Written 2026-12-21 before the development sweep and the test. Simulation only.

**Problem.** The scripted teacher dresses 224 of 250 people in the usual posture and 25 of 250 with the elbow bent 15 degrees more (PR 27). When the elbow bends mid-pull it dresses about 20 of 50 per robot (PR 30). Without a robot, a path 16 cm past the elbow and 6 cm higher worked (`tools/sleeve_bend`). No robot had run it.

**Change.** `teacher.py`: the original teacher with that path. With the setting `old` its actions equal the original's exactly (checked, one episode).

**Seen before this plan.** 8 scenes per cell on Sawyer and Panda, seeds 185900-185903: bent posture `old` 0, `wide` 8, `wide slow` 8, `mid` 1, `mid slow` 2; usual posture `old` 5, the others 8. `mid` and `mid slow` are dropped.

**Development.** Seeds 185000-185005, five robots, six conditions, paths `old`, `wide`, `wide slow`. The path with more scenes dressed within the contact limit over all conditions goes on; a tie goes to `wide`.

**Test.** Seeds 186000-186049, never opened before, five robots, six conditions, the chosen path against `old` on the same scenes: 3,000 episodes. Contact limits are PR 27's, per robot, set from the original script. An error counts as not dressed.

**Bars.**
1. Bent posture (`posture-`): at least 150 of 250 dressed within the limit, and better than `old` (paired sign test, p < 0.01).
2. Elbow bends mid-pull: better than `old` within the limit (p < 0.01).
3. No harm: in each of the other four conditions, dressed within the limit is at most 5 of 250 below `old`.

Nothing is tuned after the test is opened.

Signed: Claude (Anthropic), on Naveen's laptop
