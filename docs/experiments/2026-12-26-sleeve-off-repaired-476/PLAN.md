# Card #476: single repaired sleeve-off action bridge test

Predeclared, 2026-12-26, user-authorized repair. Dot cloud CPU only.
Pinned native code branch card-417-joined commit
`d2f9557f773ea545d4a4200137ad78bbca8bf92a`; prior attempt and review
https://github.com/naveenbiitk/assistive-gym-mujoco/pull/172#issuecomment-8104974882
remain historical. Scope and fixed gate:
https://github.com/naveenbiitk/research-hub/issues/476#issuecomment-8105070779.
Naveen authorized one repair/run; no new people, locked cohorts, paid compute,
model calls, laptop, merge or third version. Used development seeds **421004,
421006–421014 only**. No selection based on new outcomes.

## Methods and common settings

Four paired conditions: current native script `script|slow=0.03`, same scripted
teacher translated through bounded one-second action bridge, fixed hand path
as in previous comparison passed through same bridge with timing repaired,
no-motion control. All use the same scene, usual human body, dry skin,
true friction, MuJoCo 4.2.0, 0.005-second integration, 0.1-second native
control. Native human/contact models and mechanics unchanged. Shared existing
nearest-edge grasp assistance within 8.5 cm, which is disclosed ideal grasp
assistance, not physical fingers. No oracle ring-clear stop for bounded methods;
they explicitly open fingers and then execute terminal release/retention, same
strict sleeve-off-after-release outcome. Native's original endpoint also
reported separately. Report geometry and peak actual each-physics-substep
cloth-person, robot-person, and simultaneous sum forces at 10/15 N. No
numerical instability can count as success. Fixed and no-motion controls remain
comparison controls, not policies. No model or evaluation on hidden populations.

## Translation repair only

- Waypoint progress before issuing an order, avoiding repeated equal-6-cm targets
  due to native less-than-6-cm waypoint threshold.
- At most 6 cm Euclidean Cartesian displacement per order, one order per
  simulated second, at most 59 movement/finger orders then terminal opening/
  retention. Interpolate ten evenly spaced 0.1-s motor goals from measured
  starting hand position to bounded action endpoint, not a 6-cm jump then hold.
- All original timed pauses and rise/retreat intervals converted from native
  0.1-s control steps to elapsed simulated seconds, never count them as seconds
  per native loop iteration. Use native slow=0.03 policy on relevant motion;
  no changing friction, force thresholds, or person.
- Native geometry-aware teacher may use its native path geometry during
  translation preflight; this is a script bridge feasibility test, not proof
  of model-observation sufficiency. Future model-facing view limited to
  permitted two images, robot hand position/previous action and command;
  no privileged sleeve/arm geometry, success labels, or human force feedback.
  Log exact actions and boundaries; no model is called.

## Sequence and stop rule

1. Commit this PLAN alone before any dry test or simulation.
2. Dry test all ten actual planned geometric paths with a perfect hand follower
   (no physics integration, no contact/force data). Each must fit in 59 orders,
   including dwell and open/retreat; dry-only translation fixes allowed.
   If unable, stop with dry failure, no physical runs.
3. Freeze code and hashes after dry pass, before simulations; exactly 40
   no-model physical episodes, one per matched seed/method, no retries or
   post-run tuning. Log every attempt and raw per-person metrics, force
   categories, final retained clearance, grasp outcomes, timings, and actions.
   Save meaningful actual two-view examples if possible without additional
   physics episodes. Verify run entry point and reproducibility instructions.
4. Pass if bounded script reaches **at least 8/10 at 10 N**, sleeve remains off
   after release, and native reference itself reaches >=8/10. If native <8,
   reference is inadequate; report and stop regardless of bridge. If bridge
   <8, stop; no third version or extra seeds, even if 15 N results better.
   Report 15 N alongside 10 N; individual misses distinguished among geometry,
   cloth force, robot force and combined force; do not infer clinical safety.
   Models require a new user decision even if passed.

Signed: Dot (OpenAI), cloud.
