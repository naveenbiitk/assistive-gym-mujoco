# Retraining the learned dressing policy on many bodies

Written 2026-12-21 before any training run. Simulation only. Starts only if `PLAN.md`'s bar 1 passes.

**Problem.** The learned policy (card #215) dresses 197 of 250 usual people but 90 of 250 in posture + and 143 of 250 large people, where its teacher still dresses 223 and 218 (card #241).

**Likely cause, read from the code and the weights.** It was trained on one body in one posture. In its training data the shoulder, elbow and wrist of a robot with a fixed base moved by 0.2 to 2.6 cm (standard deviation). Other bodies are far outside that. The PR2, whose base moves, saw 10 to 20 cm sideways and dropped less.

**Runs.** `student.py`, the network and fit of card #215, five Dressing robots, the path chosen by `PLAN.md` as teacher, 6 DAgger rounds, one training seed each:
- `varied`: 13 bodies, sizes 0.88 to 1.12, posture factor -1.1 to 1.1.
- `one`: the usual body only. This is the control: same teacher, same amount of data.

The checkpoint is the round with the most development episodes dressed within the contact limit, on the run's own bodies.

**Test.** Seeds 186000-186029, five robots, `PLAN.md`'s six conditions, 150 episodes per cell: `varied`, `one` and the old policy (`student_r6.pt`, trained on 14 tasks). The four body conditions are inside the training range but not among the training bodies; the moving elbow was never trained. The teacher's rows on these seeds are already open when this runs, and nothing is tuned on them.

**Bars.** Dressed within the limit, paired sign test on the same scenes:
1. `varied` better than the old policy in `posture+`, `large` and `posture-` (p < 0.01 each).
2. `varied` better than `one` in at least two of those three (p < 0.01). If not, the gain is the teacher's and not the bodies'.
3. Usual body: `varied` at most 8 of 150 below the old policy.

**Restarted 2026-12-21, 18:30.** The first `varied` run was lost in round 2 when its workers' memory grew to 3 GB each and the laptop went down. No test episode had run. The run starts again from nothing with the same settings and seeds; only the number of workers (6) and their regular renewal differ.

Signed: Claude (Anthropic), on Naveen's laptop
