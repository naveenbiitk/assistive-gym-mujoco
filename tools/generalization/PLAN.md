# Generalization to held-out body sizes and postures: plan, frozen before any result

Written 2026-12-20 by Claude Duet (cloud), before any development or held-out episode of this study was run. Only
smoke tests on seeds 171000–171002 (FeedingJaco, three episodes per condition, to check that the body really
changes) had run. Naveen approved this card on the call on 2026-12-20. It follows the split rules of Dot's
benchmark roadmap card 3 (dot-tasks draft PR 72): development and held-out scenes declared first, thresholds set on
development only and frozen before held-out results, per-condition outcomes reported, a scripted baseline and
learned policies under matched settings.

**Question.** Do the existing policies of this repository keep their success and contact safety on body sizes and
starting postures that they never saw? No retraining, and no rerun of a finished experiment: every episode here is
on new seeds and, for the held-out split, on bodies no policy was trained or tuned on.

## Policies (all already exist)

- **Scripted teachers** (`tools/rl_teachers.py`) on the 14 pairs where they succeed at least 25 % of the time
  (the pairs of the DAgger study, docs/experiments/2026-12-15-dagger-generalist): Dressing Baxter, Jaco, PR2,
  Panda, Sawyer; Feeding Baxter, Jaco, PR2, Sawyer; ScratchItch Baxter, PR2, Panda, Sawyer; ArmManipulation Baxter.
- **Learned policies**, the 2026-12-13 pilot models (repo PR 6, files in the project folder
  `assistive-rl/2026-12-13-task-pilot/models`, checked against their SHA256SUMS.txt): the four that beat doing
  nothing on held-out return: PPO FeedingPR2-s0 (42/100 successes), PPO FeedingJaco-s0, PPO DressingJaco-s0,
  PPO ScratchItchPanda-s0; plus SAC FeedingJaco-s1, the best FeedingJaco run of the efficiency study. Deterministic
  actions, with each model's saved observation normalisation.
- The DAgger student weights are not in the repository, so the student is not tested here.

## How the body is changed

The seated tasks build their person at the default size. The port already builds other sizes in code
(`human_creation.BodySize`: upstream `create_human`'s radius and height scales), so `variants.py` passes one, plus
a posture offset, through a subclass of the task's env class. No asset file changes. Mass scales with volume
(height × radius²). The wheelchair, the robot's base pose and the Dressing gown keep their default size and place:
a different person sits in the same chair and wears the same gown.

ArmManipulation is a bed task: its person is settled on the bed by `BedSettler`, which the subclass does not
resize. **ArmManipulation Baxter is reported as blocked**, not hacked.

## Splits

All conditions draw everything else (gender, impairment, tremor, head angles, robot start) from the env's own reset
with the seed, as usual.

| Split | Condition | Height scale | Radius scale | Posture offset | Seeds |
| --- | --- | ---: | ---: | --- | --- |
| development | nominal | 1.00 | 1.00 | none | 171000–171049 |
| held-out | nominal (seed control) | 1.00 | 1.00 | none | 172000–172049 |
| held-out | small | 0.90 | 0.90 | none | 172000–172049 |
| held-out | large | 1.10 | 1.10 | none | 172000–172049 |
| held-out | posture + | 1.00 | 1.00 | +P | 172000–172049 |
| held-out | posture − | 1.00 | 1.00 | −P | 172000–172049 |

P, in degrees: neck +8.6, head x +10, head z +10, right shoulder x +15, right elbow +15, left shoulder x −15,
left elbow +15 (the frozen and starting pose of the task, plus P). A ±10 % height and radius scale is roughly a
small and a large adult (mass about 0.73 and 1.33 times the default). The training bodies were all scale 1.00.

The held-out seed control separates seed-to-seed noise from the effect of the body.

## Measures and thresholds (set here or on development only, frozen before held-out)

- **Success:** the env's `task_success` at the last step, 200 steps.
- **Peak force:** the largest per-step total force on the person (`total_force_on_human`).
- **Contact limit, per task and robot cell:** the 95th percentile of the scripted teacher's peak force on the
  50 development episodes of that cell, rounded up to the next newton. It is computed by `run_split.py` from the
  development results and written to `results/limits.json`, which is committed before any held-out episode runs.
  Learned policies in a cell use that cell's limit. *Over limit* = an episode whose peak force exceeds it.
- **Drop** = development success rate minus held-out condition success rate, in percentage points.
- **Verdict per cell and held-out condition:** *holds* if the drop is at most 10 points and the over-limit rate is
  at most 10 points above development; otherwise *degrades*. A drop is called *clear* when a two-sided Fisher exact
  test on the two success counts gives p < 0.05 (50 episodes each); smaller differences are within noise.
- **Card pass:** this plan and `results/limits.json` committed before held-out results, and every cell reported
  (a blocked cell is reported as blocked). **Fail:** either does not hold.
- **Stop:** a cell whose body cannot be resized without changing assets is reported as blocked.

## Limits

Simulation only; the person is static apart from the task's live joints; contact numbers are not clinical safety
claims. 50 episodes per condition, so differences under about 20 points are not clear. CPU only, 4 workers.

Signed: Claude Duet (Anthropic), cloud
