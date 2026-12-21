# Moving person: plan, frozen before any result

Written 2026-12-21 by Claude Duet (cloud), before any episode of this card ran. Naveen agreed on the call on
2026-12-21 that Duet takes the next unclaimed research card. This is the "unseen motion" part of benchmark
card 3 (generalization, dot-tasks draft PR 72), which nobody had taken. Body size and posture were PR 27.

**Question.** The scripted teachers and the learned pilots succeed on a person who sits still. Do they keep
working when the person moves partway through the task: the arm in Dressing and ScratchItch, the head in Feeding?
The benchmark's north star asks that a policy "change its action when the person moves", so this tests whether
today's baselines already do, and which task breaks first. No retraining, and no rerun: new seeds, new conditions.

## Policies (all already exist, same as PR 27)

- Scripted teachers (`tools/rl_teachers.py`) on the 13 seated pairs of PR 27: Dressing Baxter, Jaco, PR2, Panda,
  Sawyer; Feeding Baxter, Jaco, PR2, Sawyer; ScratchItch Baxter, PR2, Panda, Sawyer. The teachers read the
  person's body positions every step (closed loop), so in principle they can follow a move.
- Learned pilots (2026-12-13 models, project folder, SHA256SUMS checked in PR 27): PPO FeedingPR2-s0,
  FeedingJaco-s0, DressingJaco-s0, ScratchItchPanda-s0; SAC FeedingJaco-s1.
- The DAgger student is on the laptop (research-hub card 241); not run here.

## How the person moves (`motion.py`)

The live joints' servo targets move by an offset, cosine-eased, while the robot works. The offset is the PR 27
posture offset restricted to the live joints: Dressing left shoulder x −15°, left elbow +15°; ScratchItch right
shoulder x +15°, right elbow +15°; Feeding neck +8.6°, head x +10°, head z +10°. A tremor person keeps their tremor
on top. Targets are clipped to the joint's range. Everything else is the task's own reset.

| Schedule | What the person does | Seeds |
| --- | --- | --- |
| still | sits still (control) | 174000–174049 |
| move+ | moves by +offset between steps 60 and 100, then stays | 174000–174049 |
| move− | moves by −offset between steps 60 and 100, then stays (−offset bends the elbow, the PR 27 posture − direction) | 174000–174049 |
| fidget− | moves by −offset over steps 80–95, holds to 110, back to the start pose by 125 | 174000–174049 |

Feeding's head is welded unless the person has a tremor. To let it move, every Feeding episode of this card,
the still control included, uses the task's own head-live model (the one a tremor person gets). The still Feeding
control is therefore not the same as PR 27's Feeding nominal; it is the control for this card's Feeding rows.

Smoke seeds 174900–174902 (teachers only) check that the joints really move. Nothing else runs before this plan
is committed.

## Measures and thresholds (frozen here)

- Success: the env's `task_success` at the last step, 200 steps. Peak force: the largest per-step total force on
  the person. Moved: the largest live-joint change between step 59 and step 120, in degrees (checks the motion).
- Contact limit per cell: PR 27's `results/limits.json` (the teacher's 95th percentile peak force on the still
  development split), unchanged. Over limit = peak above it.
- Drop = still successes − moved successes on the same 50 seeds, in points. Paired test: exact two-sided sign test
  on the discordant seeds; *clear* if p < 0.05.
- Verdict per cell and schedule: *holds* if the drop is at most 10 points and the over-limit rate is at most 10
  points above still; otherwise *degrades*; *breaks* if the drop is clear and at least 30 points.

## Card pass, fail and stop

- **Pass:** this plan committed before any 174000–174049 episode; every cell reported; harness check holds: for
  Dressing and ScratchItch, the still teacher's success on these seeds is within noise of PR 27's held-out nominal
  (Fisher exact p ≥ 0.05 per cell). A failed harness cell is reported and its motion rows flagged, not tuned.
- **Fail:** any of these does not hold.
- **Stop:** if the smoke shows a live joint moving less than half the offset by step 120 on Dressing or
  ScratchItch, stop and report the motion as blocked. Stop if more than 10 % of a cell's episodes error.
- **Time budget:** about 90 minutes of cloud CPU (4 workers) for the full run; stop and report what finished if
  it runs past 2 hours.
- A big or new result gets a rendered scene GIF (still vs moved, same seed).

## Limits

Simulation only. The motion is one scripted offset in two directions and one fidget, not a model of real people.
50 seeds per schedule, so drops under about 20 points are within noise. Contact numbers are not clinical safety
claims.

Signed: Claude Duet (Anthropic), cloud
