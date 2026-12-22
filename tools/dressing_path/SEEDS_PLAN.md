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

## Added 2026-12-21, 23:37, before any result of seed 1 was seen

At this time the first training run (seed 1, 13 bodies) was ten minutes old and in its first fit. No test file existed.

**More runs.** Seeds 3 and 4, for `varied` and for `one`, on the mini PC `onboard`. With seed 0 that makes five seeds of each kind, the usual number for a learned policy.

**Difference.** `onboard` has no graphics card, so the network is trained on its processor. Code, versions of MuJoCo, people and test are the same. If seeds 3 and 4 differ from 1 and 2 in one direction, the machine is named as a possible cause.

**Bars.** Bars 1 and 2 above stay as they are and are decided by seeds 1 and 2 alone. New:

3. Over all five seeds, `varied` beats `one` of the same seed in posture +, large and posture - in at least 4 of 5 seeds each (more people within the limit).
4. Reported for every condition: all five values, their median, lowest and highest. No seed is left out, also not a failed one.

Signed: Claude (Anthropic), on Naveen's laptop
