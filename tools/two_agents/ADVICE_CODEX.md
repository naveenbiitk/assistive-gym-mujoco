Advice of Codex (gpt-6.3-astra, medium effort) on the draft of PLAN.md, 22 December, before any run. Unchanged below this line. Asked for by Naveen.

1. **Replace the best-of-24 go/no-go rule with a test of whether a useful motion transfers to another person.** Keep best-of-24 as a diagnostic.
2. **Make human effort a constraint from day one.** Explicitly implement weakness, reaction delay and limited movement. Otherwise the easiest solution may be a person dressing themselves.
3. **Make the main comparison continuous cooperation versus the strongest one-time pose adjustment**, including the straighter-elbow experiment underway. Beating the old robot again would establish little.

## 1. Is there room for improvement?

Step 1 measures whether a successful trajectory exists among sampled trajectories. That is useful. But even independent plans with only 10% success would reach 92% best-of-24 success. Nobody knows beforehand which plan works.

Smallest change, requiring **zero additional simulations**:

- Keep the same 24 plans across people, including plan 0.
- For each person, select the best plan using the other 63 people, then score it on that person.
- Report this alongside best-of-24 and average success, separately for robot, arm and joint changes.

Add deliberately straightening the elbow by 15° and 30° among the candidates. Random perturbations could miss the most promising mechanism.

Drop the 10-point oracle gate. With 64 people, seven outcomes decide it. Continue if transferable improvements appear or failures reveal a repeatable correction. Eight long-sleeve cases are insufficient to judge that mechanism separately.

## 2. A believable arm

Suggested initial simulation assumptions, subject to sensitivity tests:

| Property | Starting setting |
|---|---|
| Actions | Shoulder lift, swing, elbow flexion |
| Excursion from initial pose | ±30°, ±15°, ±35°, respectively |
| Maximum voluntary speed | Shoulder 20°/s, elbow 30°/s |
| Reaction delay | Random 0.4–1.2 s |
| Observations | Own angles and velocities, approximate gripper and cuff relative to hand/elbow, felt contact |
| Noise | 2° proprioception, 2 cm visual error |
| Impairments | Existing range scaling, tremor and 25–100% strength |

No exact sleeve progress, cloth geometry, future path or robot commands.

**Important implementation trap:** `HumanController.reset()` does not multiply controllable position-motor force by strength. Explicitly scale it. Use the realistic left-arm classifier, validate initial poses and count forced pose resets. Dressing currently uses `Human`, whereas `mouth_task.py` demonstrates controller integration.

Penalize cumulative voluntary angular travel, sustained elevation and squared torque relative to available strength. Initially cap combined voluntary travel at 90°. Report actual travel and normalized effort, separating involuntary tremor.

## 3. Controller first

Try three phases. Present the hand, gradually straighten while threading the forearm, then lift or rotate slightly as the robot rounds the elbow. Let the robot slow or pause when contact rises.

Address `PathTeacher`'s six-second arm smoothing immediately. A moving arm makes that estimate stale. Compare shorter smoothing against the existing filter.

If learning is warranted, use **residual MAPPO**, two separate actors, centralized training critic, initialized to zero corrections around the controller. Arm actions as above. Robot actions are bounded XYZ offsets (±3 cm) and path-speed adjustment, observing noisy arm landmarks, cuff, gripper and contact history.

Shared reward should combine incremental progress, terminal safe success, a large force-violation penalty and human effort. Avoid rewarding repeated progress after slipping.

Budget 3,000 pilot episodes, then up to 20,000 if improving. At 12 workers that is approximately 17 and 111 minutes respectively, before overhead.

## 4. Partners and publication

Randomize partners during training. Test frozen policies against independently developed controllers, other training seeds, passive people, one-time responders, late/partial responders, weak, stiff and trembling people. Cross-test the learned arm with today's robot.

**Primary comparison:** continuous cooperation versus best one-time adjustment under matched sensing, robot capabilities and human effort budget. Include passive, robot-only adaptation and arm-only adaptation as ablations.

Use 480 fresh paired cases, balanced across sleeves and robots. Report safe success %, pressed-too-hard %, counts, paired confidence intervals and effort. Predeclare an additional long-sleeve cohort.

The contribution beyond the cited papers is robust cooperation with limited human effort and unfamiliar partners.

## 5. Stop early

Most likely failure is the robot chasing an outdated arm estimate, increasing force. Check tracking error, forearm stalls and force after the first 64 paired practice cases. Stop and revise if force violations rise five points or effort increases without success gains.

Read-only review. No simulations run or files changed.