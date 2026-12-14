# Protocol, written 2026-12-13T22:19Z before any run of this batch

Code: naveenbiitk/assistive-gym-mujoco, branch rl-pilot-other-tasks, commit 466e929dcfca0d30f0a311c1a9feffb3bb84b9fc (main 1c0fe91 plus tools/task_pilot.py and configs/pilot_ppo_other_tasks.yaml).
Machine: cloud container, 4 CPU cores, 15 GB RAM, no GPU used. Python 3.13.18, MuJoCo 3.17.0, Stable-Baselines3 2.9.2, torch 2.15.0.

Pairs (7), one training seed (0) each, PPO, 504,000 steps (70 updates of 7,200), card #73's settings otherwise:
DressingJaco, FeedingSawyer, FeedingPR2, ArmManipulationJaco, FeedingJaco, ScratchItchSawyer, ScratchItchPanda.
Why these: three tasks never trained on the port (Feeding, ArmManipulation, Dressing) with the Jaco, the best-checked robot;
Feeding also with the Sawyer and the PR2 (a wheelchair-side arm and a mobile base placed by the base search); ScratchItch with
the Sawyer and the Panda, to see whether card #73's result is specific to the Jaco.
Left out, and why: Drinking (about 28 env steps/s here, 504,000 steps would take 5 hours); BedBathing (the hub's state file asks
for card #181, the force readings, before any BedBathing training); the *Human envs (the trainer is single-agent); Baxter and
Stretch (time; the Stretch keeps less food and water than the original under random actions).

Evaluation: held-out seeds 100000-100099 (100 episodes), the same for the trained policy (mean action, frozen observation
statistics), the zero action and uniform random actions.
Reading rule: a pair is "better than untrained" only if the trained policy's mean return exceeds the better baseline's with a
paired 95 % bootstrap interval (10,000 draws over episodes) above zero. Successes are reported as counts. One seed per pair:
nothing here speaks about other seeds. No setting is changed after seeing a result; anything run afterwards is labelled as such.

## Amendment 1, 2026-12-13T22:30Z, while the first runs were still training

The first DressingJaco run (commit 466e929) stopped after 245 episodes (about 49,000 steps): its 246th reset raised
InitialPoseError (no start pose out of 100 IK restarts for the scene drawn). Its folder is kept in failed/. A scan of
reset(seed=s) for DressingJaco found 3 failing seeds in 0-399 (76, 233, 384) and none in the held-out seeds 100000-100099.
Change, made before any evaluation and without looking at a result: commit 4ee8b7e7f5faffacad38bf4e26c7152eb5800080 adds the trainer key
reset_retries (a failed reset is repeated with the stream's next scene and logged) and the pilot's config sets it to 10.
DressingJaco is run again from the start with it, same seed. Runs already started at 466e929 (FeedingSawyer, FeedingPR2,
ArmManipulationJaco, FeedingJaco) and the two still queued with configs written at 466e929 (ScratchItchSawyer, ScratchItchPanda)
continue without it: a run without the key that finishes met no failed reset, and the key changes nothing in such a run. A run
that stops with the same error is run again with the key. The evaluation uses the same repeat for every pair and policy and
counts the episodes it touched.

## Amendment 2 (written 2026-12-13T23:08Z, before ScratchItchSawyer and ScratchItchPanda start)

Naveen asked at 22:53Z for a pipeline that ends a run that is failing instead of spending the whole budget. At that
moment five runs were training (FeedingJaco, FeedingSawyer, FeedingPR2, ArmManipulationJaco, DressingJaco) and two
were queued. Changes:

- The queued ScratchItchSawyer and ScratchItchPanda runs were held back and now run with the trainer's new stop rule
  (`stop_if_not_learning`, commit 5135583) at its default settings: windows of 10 updates, patience 3, at least
  20 updates, a window is failing at a training success rate of 0.02 or less or a mean return not above the
  reference. The reference is the better untrained baseline's mean return on the 100 held-out episodes, evaluated
  before training. Everything else is as in the plan above.
- The five runs that were already training finish without the rule (it cannot be added to a running process). The
  rule is replayed on their saved training episodes afterwards, and the report says where it would have ended them.
- The default settings were chosen after replaying the rule on card #73's six saved 5,004,000-step runs (three in the
  port that never succeeded, three in the original code that did) and after seeing this batch's ArmManipulationJaco
  curve. They are therefore fitted to those runs, on one task, and not tested on runs they have not seen.
- A stopped run is evaluated like any other: its model.zip is the policy after the last update.

## Amendment 3 (written 2026-12-14T00:40Z, before any Dressing model was evaluated)

The second DressingJaco run (the one of amendment 1, started 22:30Z) was ended from outside at 00:30Z, after 68 of its
70 updates (489,600 of 504,000 steps): the session stops a background command after two hours, and this run shared four
cores with up to six other runs and needed longer. The trainer writes model.zip only at the end, so that run left no
final model; its folder (progress, Monitor file, the 252,000-step checkpoint) is kept in
failed/DressingJaco-s0-attempt2-cut-off/. Nothing of it was evaluated.

Change: DressingJaco is run a third time from the start, with the same config file and seed and no stop rule (it is
the same run as planned in amendment 1, not a new arm), started detached from the session so the limit does not apply.
Its training log is compared with the cut-off run's for the 68 updates both have, as a check of whether the trainer
repeats a run exactly. The other six pairs are unaffected.

## Amendment 4 (written 2026-12-14T01:25Z, before any Dressing model was evaluated)

The third DressingJaco run (amendment 3) was ended at 01:16Z, after 28 of 70 updates (201,600 steps), when the cloud
machine itself restarted; being detached from the session did not protect it. Its folder is kept in
failed/DressingJaco-s0-attempt3-restart/. For the 28 updates it has, its training repeats the second run's exactly.
A fourth run from the start would need about 95 minutes on a machine that has now ended two runs, so the plan changes:

- The reported DressingJaco model is the second run continued from the checkpoint it saved at 252,000 steps (update 35
  of 70), with the trainer's own continuation (`train(..., resume_from=<checkpoint>, part=1)`, written for card #73):
  policy, optimiser state and normalisation statistics are restored, the learning-rate schedule carries on, and the
  second half draws new training scenes (worker seed 100 instead of 0). It is therefore 504,000 steps of the planned
  training in two parts, and not the single uninterrupted run the other six pairs have.
- The continuation saves a checkpoint every 36,000 steps instead of only at 252,000 (config
  configs/DressingJaco.continued.yaml, no other difference), so that a further restart is continued from the newest
  checkpoint as the next part. Parts are written to parts/; the part that finishes becomes runs/DressingJaco-s0.
- Evaluation and reading rule are unchanged. The report reads the training curve across the parts.
