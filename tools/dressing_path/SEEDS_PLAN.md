# Does the 13-body gain hold with other training seeds? (card #270)

Written 2026-12-21 before any of these runs. Simulation only.

**Before.** One run on 13 bodies and one on the usual body only (seed 0, `STUDENT_RESULTS.md`). Dressed within the contact limit, 13 bodies against one: posture + 121 and 46, large 109 and 85, posture - 86 and 11 of 150.

**Runs.** `student.py train` with `--seed 1` and `--seed 2`, for `varied` and for `one`. The seed changes the network's start and the training people (from 200000 and 210000 on). Everything else as before: teacher `adaptive`, 6 rounds, same development people, same rule for the best round.

**Test.** The same test people as before (186000-186029, six conditions, five robots), so that all seeds are comparable. Nothing was or is tuned on them.

**Bars, dressed within the contact limit, paired sign test on the same people.**
1. For seed 1 and for seed 2, `varied` beats `one` in posture +, large and posture - (p < 0.01 each): six comparisons, all must pass.
2. Usual body: no `varied` run is more than 8 of 150 below its `one` run.

If one of the six fails, the gain is reported as depending on the seed for that condition.

Signed: Claude (Anthropic), on Naveen's laptop
