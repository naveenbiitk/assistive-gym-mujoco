# Minimum hold and regrasp-distance rules for the SmolVLA grasp flag, frozen before any fresh scene is run

Written 2026-12-20 on Naveen's laptop, after `SMOLVLA_FLICKER.md` and before any run with the filter. Naveen asked for this on the
2026-12-20 call: test the hold first, separately from the distance rule, so we know what helped; stop and contact aborts must override
at once; choose the setting on development scenes, lock it, verify on fresh matched scenes under the same gate.

**Question.** Does an execution-time rule on the fine-tuned policy's grasp flag, the policy itself unchanged, lift its score on fresh
scenes: (a) a minimum hold time, (b) refusing a regrasp when the tool is far from the cloth, (c) both?

**The filter** (`grasp_filter.py`, tested in `test_grasp_filter.py`): a release asked for within `min_hold` of the grasp is ignored; a
grasp asked for with the tool farther than `max_regrasp_dist` from the nearest cloth vertex is refused; `stop` or `abort` releases at
once whatever the hold's age. With both off the flag passes through unchanged. This scene has no stop cue and no contact abort, so the
override is a guarantee in code, not a measurement.

**Scenes.**
- Development: seeds 4000–4019. The flicker reading that motivated the rules came from them, so they can no longer serve as a test.
- Fresh: seeds 5000–5019, never used by any run or plan on this laptop (checked the plans and results in `~/research/wt/*`).
- Same resets for every method, checked by reset fingerprint, as in `SMOLVLA_PLAN.md`.

**Checkpoint, inputs, chunking, scoring: unchanged** from `SMOLVLA_PLAN.md` (checkpoint `train-3000/003000`, 1 s chunks, 250 steps,
target = right forearm and hand). Seeding per scene as in the seeded rerun; the GPU is not bit-exact, so the unfiltered policy's score
moves between runs (6, 9, 8 of 20 so far).

**Development runs** (20 scenes each): hold 1 s, 2 s, 3 s, each alone; distance 5 cm alone. **Choice rule, fixed now:** the hold setting
with the most scenes at target ≥ 80 %; ties go to fewer head-or-force scenes, then to the shorter hold. The distance rule has one
setting, 5 cm, kept whatever it does on development (the regrasp distances in `SMOLVLA_FLICKER.md` had a median of 9 cm; the teacher
grasps from where it stands over the cloth). No other setting will be tried.

**Fresh runs** (seeds 5000–5019): the teacher `fixed_two_pull` and `single_script` (CPU, deterministic); unfiltered SmolVLA **twice**;
hold only at the locked setting; distance only; both.

**Gate.** For each SmolVLA variant, the frozen PR 26 bar against the teacher on the fresh scenes (`smolvla_score.py`, unchanged):
target ≥ 80 % on at least 75 % as many scenes as the teacher, unintended exposure within 5 points, head-or-force scenes at most teacher + 2.

**Decision rule, fixed now.** A rule **helped** if, on the fresh scenes, its count of scenes at target ≥ 80 % exceeds the larger of the
two unfiltered counts by at least 3, and its head-or-force count does not exceed the larger of the two unfiltered counts. It **hurt** if
its count is at least 3 below the smaller unfiltered count, or its head-or-force count exceeds the larger unfiltered one by 3 or more.
Otherwise **no clear effect**. "Both" is reported the same way, and against each rule alone. Whether a variant passes the gate is
reported separately from whether it helped. Nothing is tuned on the fresh scenes.

**Also reported:** mean exposures, completions, grasp toggles, ignored releases and refused grasps per scene, time held.

**Compute.** GPU: 4 development + 5 fresh runs, about 9 min each with 3 workers. CPU: the two scripts on 20 scenes, 6 workers.
Outputs in `~/research/data/blanket-smolvla/hold/`; only summaries and code go to the PR.

**Limits.** Simulation; the grasp is an equality, so a hold cannot fail; the rule is on top of a policy that learned the wrong hold length,
not a fix of the policy; 20 fresh scenes of one family; no hardware.

Signed: Claude (Anthropic), on Naveen's laptop

## Amendment, 2026-12-20 18:58, before any fresh SmolVLA run finished

Asked by the owner on the call (Duet's suggestion, the owner agreed): the fresh scenes test **the 1 s hold alone**. The two runs with
the 5 cm regrasp rule (distance only, and both together) are **dropped**. Fresh GPU runs are now: unfiltered, hold 1 s, unfiltered again.
Gate and decision rule are unchanged.

What had happened: the first fresh run (unfiltered) had been going for 5 minutes, 3 of 20 scenes logged; it was stopped and restarted
from the start with the shorter queue. No fresh SmolVLA result had been scored or read. Its partial log is kept as
`fresh/unfiltered_a.stopped-1857.partial.log`.

What this costs: that the 5 cm rule hurts then rests on **one development run** (5 of 20 scenes at target ≥ 80 %, against 6, 9 and 8
unfiltered), with no check on fresh scenes and no repeat. The GPU is not bit-exact, so one run of 20 scenes is weak evidence; the
claim is reported as such.

Signed: Claude (Anthropic), on Naveen's laptop
