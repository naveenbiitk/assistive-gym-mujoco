# RL on task and robot pairs beyond ScratchItchJaco: a PPO pilot, a stop rule, and a first efficiency comparison

Date: 2026-12-13. Branch `rl-pilot-other-tasks`. Run in one cloud session (4 CPU cores, no GPU; Python 3.13.18,
MuJoCo 3.17.0, Stable-Baselines3 2.9.2, torch 2.15.0, gymnasium 1.4.0; each run's `versions.txt` has the full list).

There is no research-hub card for this work: it was asked for in chat. Nothing in the hub was changed.

## What was asked

1. Train RL on environments and tasks other than ScratchItchJaco, the only pair with RL results so far.
2. A pipeline in which a run that is failing stops instead of using its whole budget.
3. Explore the RL efficiency files (card #189's patch and report) and start experiments on making learning cheaper.

## Short answers

1. Seven new pairs were trained with PPO for 504,000 steps each, one seed per pair, and evaluated on 100 held-out
   episodes against doing nothing and random actions. **One pair learned its task (FeedingPR2, 42 of 100 episodes).
   Three more are better than doing nothing in return but rarely or never complete their task (FeedingJaco,
   ScratchItchPanda, DressingJaco), and three are not better than doing nothing (FeedingSawyer, ScratchItchSawyer,
   ArmManipulationJaco).** The models are not in Git; their hashes are in `pilot/per-run/*/model_sha256.txt`.
2. The trainer has a new opt-in rule, `stop_if_not_learning`, that ends a run which is failing and no longer
   improving. Replayed on card #73's six 5-million-step runs it ends the three failed port runs after 0.7 to 1.6
   million steps (68 to 86 % of each run saved) and leaves the three successful runs alone. In this batch it ended one
   run early (ScratchItchSawyer, at 360,000 of 504,000 steps), and that policy is worse than doing nothing.
3. A first efficiency comparison on FeedingJaco at 252,000 steps, two seeds per arm: **SAC used the steps better than
   the paper's PPO settings** (both SAC runs above both PPO runs in held-out return), at about twice the peak force on
   the person. PPO with four times smaller updates did not help.

All of this is a pilot: one or two seeds, a tenth of card #73's training budget, no tuning. See "What was not checked".

## 1. Pilot: PPO on seven new pairs

Plan, written before the runs, with its four amendments: [`pilot/protocol.md`](pilot/protocol.md).

- Trainer: `assistive_mujoco/train_sb3.py` with `configs/pilot_ppo_other_tasks.yaml`: card #73's PPO settings,
  504,000 steps (70 updates of 7,200), one environment, one seed (0) per pair.
- Evaluation: 100 held-out episodes per pair (seeds 100000 to 100099), the same episodes for the trained policy (mean
  action, observation statistics frozen), for the zero action and for uniform random actions.
- Reading rule, fixed beforehand: "better than untrained" only if the trained policy's mean return is above the
  better baseline's with a paired 95 % bootstrap interval (10,000 draws) above zero.
- Commands: `python tools/task_pilot.py train|eval|report --batch <folder>`.

| Pair | Policy | Successes | Mean return (SD) | Task progress | Mean / peak force | 
| --- | --- | ---: | ---: | ---: | ---: |
| ArmManipulationJaco-s0 | trained | 0/100 | -212.0 (26.8) | -1.25 | 2.4 / 23.0 |
|  | zero | 0/100 | -154.4 (5.7) | -1.26 | 0.0 / 0.0 |
|  | random | 0/100 | -195.9 (16.2) | -1.26 | 0.0 / 6.2 |
| DressingJaco-s0 | trained | 0/100 | -13.4 (30.9) | 0.17 | 6.9 / 24.5 |
|  | zero | 0/100 | -24.3 (8.1) | 0.00 | 0.0 / 0.0 |
|  | random | 1/100 | -75.1 (24.8) | 0.04 | 0.8 / 12.0 |
| FeedingJaco-s0 | trained | 5/100 | -70.4 (61.4) | 0.51 | 2.2 / 13.1 |
|  | zero | 0/100 | -101.6 (7.4) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -136.4 (29.2) | 0.00 | 0.0 / 0.1 |
| FeedingPR2-s0 | trained | 42/100 | 39.4 (79.1) | 3.54 | 1.4 / 13.5 |
|  | zero | 0/100 | -101.5 (7.5) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -133.9 (21.0) | 0.00 | 0.0 / 0.0 |
| FeedingSawyer-s0 | trained | 4/100 | -106.0 (56.9) | 0.32 | 0.9 / 11.6 |
|  | zero | 0/100 | -103.8 (7.6) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -148.9 (35.2) | 0.01 | 0.0 / 0.9 |
| ScratchItchPanda-s0 | trained | 0/100 | -35.8 (19.9) | 0.56 | 2.2 / 17.7 |
|  | zero | 0/100 | -56.5 (11.4) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -80.9 (27.2) | 0.02 | 0.0 / 2.5 |
| ScratchItchSawyer-s0 | trained | 0/100 | -82.4 (29.7) | 0.02 | 0.4 / 4.3 |
|  | zero | 0/100 | -56.3 (12.2) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -107.5 (30.5) | 0.00 | 0.0 / 0.7 |

| Pair | Better baseline | Return gain over it (95 % interval) | Better than untrained | Training return, first to last tenth of updates |
| --- | --- | ---: | --- | ---: |
| ArmManipulationJaco-s0 | zero | -57.7 (-63.1 to -52.5) | no | -201.3 to -227.1 |
| DressingJaco-s0 | zero | +10.9 (+4.5 to +17.0) | yes | -88.7 to -38.8 |
| FeedingJaco-s0 | zero | +31.1 (+19.2 to +43.4) | yes | -144.9 to -76.3 |
| FeedingPR2-s0 | zero | +140.9 (+126.0 to +156.7) | yes | -120.1 to 31.1 |
| FeedingSawyer-s0 | zero | -2.3 (-13.7 to +8.9) | no | -150.6 to -120.3 |
| ScratchItchPanda-s0 | zero | +20.7 (+16.8 to +24.6) | yes | -78.8 to -42.4 |
| ScratchItchSawyer-s0 | zero | -26.1 (-32.5 to -20.0) | no | -119.5 to -100.5 |

Force is the env's `total_force_on_human`, in newtons: the mean over the episode's steps and the episode's peak,
each averaged over the 100 episodes. Task progress is the env's own counter (`env.task_success`): food eaten as a
count for Feeding, scratch strokes for ScratchItch, sleeve travel for Dressing, best arm distance for ArmManipulation.

![training curves](pilot/curves.png)

What the table supports:

- **FeedingPR2 is the one pair that learned its task at this budget**: 42 of 100 held-out episodes succeed, and its
  return is 140.9 above doing nothing.
- **FeedingJaco and ScratchItchPanda are better than doing nothing in return** (+31.1 and +20.7, intervals clear of
  zero) **but hardly do the task**: 5 of 100 and 0 of 100 successes.
- **FeedingSawyer is no better than doing nothing** (-2.3, interval across zero), with 4 of 100 successes.
- **ArmManipulationJaco and ScratchItchSawyer are worse than doing nothing** (-57.7 and -26.1). ArmManipulationJaco's
  training return fell while it trained (-201.3 to -227.1).
- **DressingJaco is better than doing nothing in return** (+10.9, interval +4.5 to +17.0) **and never completes the
  task** on held-out episodes (0 of 100, where random actions happen to succeed once; in training, with sampled
  actions, about 5 % of its late episodes count as successes). It presses hardest on the person of the seven
  policies: mean force 6.9 N, mean peak 24.5 N. Its model comes from a run in two parts (see below).
- The zero action is the better baseline for every pair: random actions score lower than not moving.
- The same task gives very different results on different robots (Feeding: 42, 5 and 4 successes on PR2, Jaco and
  Sawyer). With one seed per pair this cannot be told apart from seed-to-seed spread.
- Every trained policy touches the person (mean force 0.4 to 6.9 N, peaks of 4 to 25 N averaged over episodes); the
  baselines hardly do. The largest peak in any single episode runs from 30 N (ScratchItchSawyer) to 370 N
  (ArmManipulationJaco); `pilot/summary.json` has it per pair as `peak_force_max`.

What happened on the way:

- The first DressingJaco run ended at its 246th reset with `InitialPoseError`: the port found no clean start pose for
  the scene it drew (3 of the seeds 0 to 399 do this, none of the held-out seeds). The trainer got an opt-in key,
  `reset_retries`, that repeats such a reset with the next scene and logs it; Dressing was run again from the start
  with it. The failed attempt's last log lines are in `pilot/failed-DressingJaco-s0-attempt1/`.
- **The DressingJaco model comes from a run in two parts** (amendments 3 and 4). The second Dressing run was ended
  from outside after 68 of its 70 updates (489,600 steps): the cloud session stops a background command after two
  hours. The trainer saves the model only at the end, so it left none. A third run from the start was ended at
  201,600 steps when the cloud machine restarted; up to there its training repeats the second run's exactly
  (`pilot/failed-DressingJaco-s0-attempt3-restart/repeat-check.txt`). The reported model continues the second run
  from the checkpoint it saved at 252,000 steps, with the trainer's continuation written for card #73: policy,
  optimiser state, normalisation statistics and learning-rate schedule carry on, and the second half draws new
  training scenes. Its first half is the cut-off run's; that run's own last 237,600 steps are not part of the model.
  The two second halves are different samples of the same training: at 489,600 steps the mean training return over
  the last 100 episodes was -32.1 in the cut-off run and -36.9 in the continued one (each part's `progress.csv`).
- ScratchItchSawyer and ScratchItchPanda were started after the stop rule existed and ran with it on
  (amendment 2 of the plan). The rule ended ScratchItchSawyer after 360,000 of 504,000 steps.

## 2. The stop rule

Config key `stop_if_not_learning` (off by default; card #73's configs train as before). The decision is the pure
function `train_sb3.not_learning`; the trainer's callback and the replay tool both call it.

- Training episodes are grouped in windows of 10 updates.
- A window **improves** when its mean return, or its success rate, beats the best earlier window by more than two
  standard errors of the difference.
- A window is **failing** when its training success rate is at most 2 %, or its mean return is not above the mean
  return of the better untrained baseline (`reference_return`).
- The run ends after 3 windows in a row without an improvement, the last of them failing, and never before 20
  updates. The model is saved as usual; `learning_checks.csv` has every check and `stopped_early.json` the reason.
- A run that does succeed is never ended unless `patience_when_succeeding` is set.

Why it has the failing test: on card #73's saved runs a plain "no improvement" rule cannot tell the failures from the
successes. The three port runs never succeed but their return creeps up for 5 million steps; the three original-code
runs succeed early and then also creep up. Replayed with the same patience on all six
([`stop-rule/card73-plateau-only.txt`](stop-rule/card73-plateau-only.txt)), a plateau-only rule ends the three good
runs at 0.9 to 1.7 million steps, before the 13 to 17 points of training success they still had to gain.

Replay of the rule as shipped on card #73's six runs (training episodes from
`projects/hri-assistive-sim/experiments/files/2026-12-10-card73-ppo/results/` in research-hub at `d36d78f`;
[`stop-rule/card73-replay.txt`](stop-rule/card73-replay.txt), `tools/stop_rule_replay.py`):

| Run (5,004,000 steps each) | Rule's verdict | Steps spent | Share of the run saved | What the run did afterwards |
| --- | --- | ---: | ---: | --- |
| port, seed 0 | stop: no task success and no further gain | 1,584,000 | 68 % | +15.5 return, training success 0.6 % at the end |
| port, seed 1 | stop: no task success and no further gain | 720,000 | 86 % | +18.6 return, no success |
| port, seed 2 | stop: no task success and no further gain | 864,000 | 83 % | +18.9 return, no success |
| original code, seeds 0, 1, 2 | no stop | 5,004,000 | 0 % | training success 82 to 85 % in the last window |

On this batch:

- **Run with the rule on, ended by it: ScratchItchSawyer**, at update 50 (360,000 of 504,000 steps, 29 % of the run
  saved), reason "no better than the untrained baseline": training return -98.9 in its last window against -56.3 for
  the zero action, and no training success. Held out, the stopped policy is 26 return below doing nothing, so the rule
  did not cut off a policy that was ahead. What it cannot show is what the last 144,000 steps would have added: the
  run's return was still creeping up (+4.5 over the three windows, under the rule's noise bar of 4.9).
- **Run with the rule on, left alone: ScratchItchPanda.** Its return improved in every window (-78.8 to -42.4 over
  the run) with no training success, and held out it beats doing nothing by 20.7 return, still with no success.
- **Replayed afterwards on the five runs that trained without it**, each against its own baseline
  ([`stop-rule/pilot-replay.txt`](stop-rule/pilot-replay.txt)): ArmManipulationJaco would have ended at update 40
  (288,000 steps, 43 % saved); its return fell a further 4.0 after that point and held out it is worse than doing
  nothing. FeedingJaco, FeedingPR2 and FeedingSawyer would not have been stopped. FeedingSawyer is the one the rule
  lets through although its held-out return is no better than doing nothing: its training return was still rising.
  DressingJaco, read across its two parts, would not have been stopped either: its return improved in every window.
- At this budget the rule can save little: it cannot act before update 40 of 70. It is meant for budgets like card
  #73's 5 million steps, where the replay above saves 68 to 86 % of each failed run.

Limits of the rule, as it stands:

- Its default settings were chosen on card #73's six runs and this batch's ArmManipulationJaco curve. They are fitted
  to those runs. The two ScratchItch runs of this batch are the only ones it met without having seen them first.
- It reads training episodes (sampled actions), not held-out ones.
- It needs a success signal that a learning policy reaches at least sometimes. A task whose success is out of reach
  for every policy is always "failing", and the rule then ends the run as soon as return stops rising.
- It counts from the start of a part: a run continued from a checkpoint starts a fresh history.
- Card #189's branch adds another stop (`early_stop`: hand-set gates, "at S steps the training return must be at
  least R"). The two are independent and can both be set. This branch was arranged so the two merge without a
  conflict; a trial merge ran both rules' tests together.

## 3. First efficiency comparison (FeedingJaco, 252,000 steps)

Plan with its two amendments: [`efficiency-protocol.md`](efficiency-protocol.md).

Question: at one small, fixed budget on a task that is new to RL in the port, does PPO with the paper's settings
use its simulator steps worse than (a) the same PPO with four times as many, smaller updates, or (b) SAC, which
learns from every step many times?

- Task and budget: FeedingJaco, 252,000 steps, seeds 0 and 1, one environment.
- `ppo-paper`: `configs/pilot_ppo_other_tasks.yaml` (7,200 steps per update, 35 updates).
- `ppo-small`: `configs/efficiency_ppo_small_rollouts.yaml` (1,800 steps per update, 140 updates), nothing else changed.
- `sac`: `configs/efficiency_sac_feeding.yaml`: Stable-Baselines3's SAC, 256x256 networks, 5,000 random steps first,
  one gradient step every four environment steps, observations normalised, reward not.
- Measure: the pilot's 100 held-out episodes and baselines. Reading rule, fixed before the runs: an arm is better than
  `ppo-paper` only if both of its seeds have a higher mean held-out return than both `ppo-paper` seeds.
- No arm is tuned.

| Arm | Run | Steps | Successes | Mean return (SD) | Gain over better baseline (95 % interval) | Mean / peak force |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ppo-paper | FeedingJaco-s0 | 252000 | 3/100 | -114.7 (42.0) | -13.1 (-21.0 to -4.7) | 1.2 / 10.9 |
| ppo-paper | FeedingJaco-s1 | 252000 | 4/100 | -92.5 (47.5) | +9.0 (-0.2 to +18.9) | 1.4 / 9.9 |
| ppo-small | FeedingJaco-s0 | 252000 | 1/100 | -113.1 (34.5) | -11.6 (-18.3 to -4.1) | 1.7 / 11.6 |
| ppo-small | FeedingJaco-s1 | 252000 | 0/100 | -131.7 (33.3) | -30.1 (-37.0 to -23.7) | 4.5 / 22.5 |
| sac | FeedingJaco-s0 | 252000 | 4/100 | -76.7 (55.9) | +24.8 (+14.2 to +36.0) | 2.7 / 19.5 |
| sac | FeedingJaco-s1 | 252000 | 9/100 | -46.1 (68.1) | +55.5 (+42.3 to +69.0) | 2.3 / 21.9 |

| Arm | Mean held-out return over its runs (lowest to highest run) | Successes, all runs | Every run above every ppo-paper run |
| --- | ---: | ---: | --- |
| ppo-paper | -103.6 (-114.7 to -92.5) | 7 |  |
| ppo-small | -122.4 (-131.7 to -113.1) | 1 | no |
| sac | -61.4 (-76.7 to -46.1) | 13 | yes |

Force as in the pilot table. The better baseline is the zero action (mean return -101.6).

What the table supports:

- **SAC used the 252,000 steps better than the paper's PPO on this task.** Both SAC runs (-76.7 and -46.1) are above
  both `ppo-paper` runs (-114.7 and -92.5), which is the rule fixed beforehand. Both SAC runs are above doing nothing
  with an interval clear of zero; neither `ppo-paper` run is.
- For scale: the pilot's PPO run on the same task with twice the steps (504,000) reached -70.4 and 5 successes in 100.
  SAC is at that level or above with half the steps. That is one PPO run against two SAC runs, so it is an indication
  and not a measured factor.
- **Smaller PPO updates did not help.** Neither `ppo-small` run is above both `ppo-paper` runs, and seed 1 is the worst
  run of the six.
- Success is still rare in every arm (13 of 200 episodes for SAC, 7 of 200 for `ppo-paper`, 1 of 200 for `ppo-small`).
  The difference in successes is not tested and is small; the result above is about return.
- **SAC pressed harder on the person**: peak force 19.5 and 21.9 N against 9.9 and 10.9 N for `ppo-paper`. Whether
  that is the price of reaching the mouth more often or a worse habit was not looked at.

Limits: two seeds per arm, one task, one budget, no tuning. The SAC arm is not Stable-Baselines3's default: the default
(one gradient step per environment step) ran at under 20 steps a second on the shared cores and was stopped after
about 18,000 steps without being evaluated (amendment 1 of the plan); a quarter of the gradient steps was chosen for
compute cost. `ppo-paper` at 252,000 steps is not the first half of the pilot's run: its learning rate falls to zero
over 252,000 steps instead of 504,000. The four PPO runs were cut off once by the session's limit on background
commands and started again from scratch (amendment 2). Wall-clock times (about 36 to 42 minutes per run, in each
run's `train_end.txt`) are not compared: up to nine processes shared four cores.

The stop rule was off in these runs and was replayed afterwards
([`stop-rule/efficiency-replay.txt`](stop-rule/efficiency-replay.txt), reference -101.556): no stop for the two
`ppo-paper` runs (the rule cannot act before 40 updates, they have 35). It would have ended both `ppo-small` runs
(at 162,000 and 108,000 steps), which counts updates and so judges a run with small updates four times as early; with
windows scaled to the same number of steps (40 updates, at least 80) it ends neither
([`stop-rule/efficiency-replay-scaled-windows.txt`](stop-rule/efficiency-replay-scaled-windows.txt)). For anything but 7,200-step updates the window has to be
set by hand today.

What I read in card #189's efficiency material (patch and report, applied on that card's branch) and how it bears
on this: its controller-assisted PPO, curriculum and SAC arms are specific to ScratchItchJaco (a scripted controller
for that task, and privileged simulator state in the observation), at an 8,000-step budget with 2 seeds; none of the
arms there separated from the scripted controller (2 to 4 successes in 50 episodes). The new tasks have no scripted
controller, so that design does not carry over as is. Its suggested next steps (demonstrations in SAC's replay
buffer, TD3, HER) are not started here.

## What was not checked

- **One seed per pair** in the pilot and **two per arm** in the efficiency comparison. The two `ppo-paper` seeds of the efficiency
  comparison differ by 22 in held-out return, which is more than some of the gaps between pairs. Nothing here is a ranking of robots or tasks.
- **Whether the weak pairs fail because of the port.** Card #189's diagnosis (pull request 5 here, 205 in research-hub)
  reports that the port makes about twice the force on the person after first contact compared with the original code
  on ScratchItchJaco, and that a contact margin and a smaller physics step did not close the gap. I read those reports
  and did not rerun them. If the cause is in the port's contact model, tasks that need sustained contact (ScratchItch,
  Dressing, ArmManipulation) may fail however long they train, and more steps are not the answer there. None of
  these pairs was trained in the original code, so there is no reference to compare against.
- **The 504,000-step budget is a tenth of card #73's.** "Not better than untrained" at this budget does not say a
  pair cannot be learned. FeedingJaco's return was still rising when its run ended.
- **The stop rule's settings** are fitted to card #73's six runs (see its limits above).
- **The whole test suite was run by CI only** (Python 3.10 and 3.12, on the pull request). Locally I ran the three test
  files this branch touches.
- **Every evaluation except DressingJaco's** ran without the evaluation's torch thread limit (it changes speed when
  several evaluations run side by side; the policies and episodes are the same). They were not repeated.
- **Whether an uninterrupted Dressing run gives the same result.** Dressing's model is a run continued from a
  checkpoint; the other six are single runs. The cut-off run it continues had a training return 5 higher at the
  same step, and was never evaluated because it left no model.
- **Not trained**: Drinking and BedBathing (any robot), the Baxter and Stretch robots, and the two-agent `*Human`
  environments (the trainer refuses those).
- **Not started** from card #189's efficiency report: demonstrations in SAC's replay buffer, TD3, HER.
- **No research-hub card, plan entry or worklog** exists for this work, and the hub's checks were not run on it.
- Forces are the port's own `total_force_on_human`; see the second point before reading them as physical forces.

## Files

- `pilot/`: plan, per-pair config, held-out episodes (`eval/<pair>-s0.<policy>.csv`), `summary.json`, `summary.md`,
  `curves.png`, and under `per-run/` for each run its `config.yaml`, `progress.csv`, Monitor file, `versions.txt`, `model_sha256.txt`,
  `train_end.txt`, and where they exist `learning_checks.csv`, `stopped_early.json`, `reset_failures/`.
- `efficiency/`: the same per arm, plus `compare.md` and `compare.json`.
- `stop-rule/`: the replays (`.txt` is what the tool printed, `.json` every check).
- `pilot/failed-DressingJaco-s0-attempt1/`, `pilot/failed-DressingJaco-s0-attempt2-cut-off/` (the first half of the
  reported Dressing run, with its checkpoint's hashes) and `pilot/failed-DressingJaco-s0-attempt3-restart/`: what the
  Dressing runs that did not finish left behind.
- Not in Git: the models (`model.zip`, `vecnormalize.pkl`; hashes in each run's `model_sha256.txt`), checkpoints, the
  per-episode start hashes (`starts/`) and the trainers' console logs.

## Reproduce

```
pip install -e ".[mujoco,train,test]"
python tools/task_pilot.py train --batch runs/pilot --pairs DressingJaco FeedingSawyer FeedingPR2 ArmManipulationJaco FeedingJaco
python tools/task_pilot.py train --batch runs/pilot --pairs ScratchItchSawyer ScratchItchPanda --stop-if-not-learning --jobs 2
python tools/task_pilot.py eval --batch runs/pilot
python tools/task_pilot.py report --batch runs/pilot
python tools/task_pilot.py train --batch runs/eff/ppo-small --pairs FeedingJaco --seed 0 --config configs/efficiency_ppo_small_rollouts.yaml --timesteps 252000
python tools/stop_rule_replay.py --out replay.json <run folder> [...]
```
