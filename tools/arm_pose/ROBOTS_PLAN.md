# Does raising the arm also help real robots? (card #269)

Written 2026-12-21 after the development run and before the test people. Simulation only.

**Before.** With an ideal hand and no robot, raising the arm by 15 degrees made a sleeve go on gently, straightening the elbow by 15 did not (`RESULTS.md`).

**Now with robots.** The five robots of `tools/dressing_path`, their grippers keep the sleeve's direction. Three controllers on the same people: `old` script, `adaptive` script (PR 34) and the policy trained on 13 bodies. Dressed by the task's own rule; within the limit means never above the robot's contact limit of PR 27.

**Development** (`results/robots_dev.csv`, 6 people, 30 episodes per cell), within the limit, old / adaptive / policy: 90/30 12 / 12 / 8, 75/30 4 / 4 / 6, 90/45 15 / 24 / 19, 90/60 20 / 21 / 11, 105/30 0 / 13 / 9, 105/45 13 / 28 / 13. (Elbow bend / arm raised.) The policy gets worse at 60, which it never saw in training.

**Test.** 30 new people (5300-5329) of size 0.92 to 1.08, up to 5 degrees off the pose, five robots, six poses, three controllers: 2,700 episodes, once. No start pose counts as not dressed.

**Bars, within the limit, paired sign test on the same people and robots, p < 0.01.**
1. `adaptive`: from 90/30, raising (90/45) beats straightening (75/30).
2. `adaptive`: from 105/30, raising (105/45) beats straightening (90/30).
3. Policy: 90/45 beats both 90/30 and 75/30.
4. `old`: 105/45 beats 105/30, so that its failure on "bent elbows" was largely the low arm.

Five robots share each person, so the same test on the 30 people's totals is reported beside each bar.

Signed: Claude (Anthropic), on Naveen's laptop
