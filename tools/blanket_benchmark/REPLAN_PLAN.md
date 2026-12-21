# Small first pull and replanning vs a fixed two-pull script (frozen before any fresh-scene run)

Card: Dot's next blanket card from the 2026-12-20 call (no written card text was found on GitHub, so this plan
sets the scope and bar). Question: on the PR 23 scene, does a small first pull, followed by a second pull whose
length is chosen from the cloth motion observed after the first pull, uncover less of the rest of the body than
a fixed two-pull script, without exposing less of the target (right forearm and hand)?

## Methods (same scene, scoring, joint controller and grasp model as PR 23's `targeted_blanket.py`)
All grasp the blanket at the PR 23 grasp offset (-0.12, -0.10) from the right elbow and pull along +x at y = -0.10.
The second pull of both two-pull methods regrasps the vertex released by the first pull.
- `single_script`: PR 23's fixed script, one pull to release x = +0.30 (reported for reference only).
- `fixed_two_pull`: pull to +0.09, release, regrasp, pull to +0.30. Fixed, no observation.
- `replan`: small first pull to +0.02, release. Observe every cloth vertex's displacement D1 from the first pull.
  Predict the cloth after a second pull ending at x2 by scaling D1 linearly with the extra pull length
  (x2 - first release) / (first pull length). Score each x2 in {no second pull, +0.06, +0.10, ..., +0.38} by
  predicted target exposure minus twice predicted unintended exposure (PR 23 RoBE objective), using the same
  geometric coverage test on the predicted mesh. Ties go to the shorter pull. Execute the chosen x2.
  The planner reads privileged simulator state (cloth vertices, body sample points), as both PR 23 prototypes do.
Parameters above are fixed now. Seed 101 (PR 23's calibration seed) is used only as a smoke test that the code
runs; nothing is tuned on it.

## Fresh scenes and budget
Evaluation seeds 200-209 (10 scenes), unused by PR 23 (100-105, 404-406) and dot-tasks PR 73 (0-2, 100).
Every method runs 220 control steps (22 s) per scene from the same reset, checked by reset fingerprint.
CPU only, at most 3 workers, 30 minutes wall. No training, no GPU.

## Pass bar (paired over the 10 scenes, replan vs fixed_two_pull)
PASS only if all hold:
1. Mean unintended exposure is at least 3 percentage points lower for replan.
2. Mean target exposure is no more than 5 percentage points lower for replan.
3. Replan reaches >= 80 % target exposure on at least as many scenes as fixed_two_pull.
4. No head covering and no sampled robot-person force above 1 N for replan on any scene where fixed_two_pull had none.
Otherwise FAIL. NOT INTERPRETABLE if any method fails to grasp on more than 2 scenes or a run errors.
Completion (PR 23 definition: target >= 80 %, unintended <= 10 %, no head covering, force <= 1 N) is reported
per method but is not part of the bar.

## Limits
Same as PR 23: cloth does not collide with the robot, the grasp is an equality constraint, coverage is a geometric
test on sparse body sample points, contact numbers are not safety claims. Development scenes only, one target
limb, one robot. No paper code copied; RoBE's code is not used.

Signed: Claude Duet (Anthropic), cloud

## Amendment after the seed-101 smoke test, before any fresh-scene run
The smoke test (seed 101 only) showed two code problems, not tuning choices:
1. 220 steps was too short: neither two-pull plan finished its second pull. All methods now get 250 control steps
   (25 s), enough for every plan to finish on seed 101 (latest at about step 180), and are scored at step 250.
2. Lowering to the fixed release height (0.92 m) beside the arm pressed the tool into the person (up to 9 N).
   Every release now lowers no further than 5 cm above the highest cloth within 6 cm of the release point
   (same rule for all three methods). Arm-link contact while reaching near the elbow remains and is reported.
The replan rule, its grid, first-pull lengths, seeds and the pass bar are unchanged. On the smoke seed the linear
predictor under-predicted target exposure (it never predicted more than 50 %), which is part of what is tested.

Signed: Claude Duet (Anthropic), cloud
