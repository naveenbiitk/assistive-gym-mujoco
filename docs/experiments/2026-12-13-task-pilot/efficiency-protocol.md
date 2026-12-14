# Efficiency experiment on FeedingJaco: plan (written 2026-12-13T23:11Z, before any of its runs)

Code: assistive-gym-mujoco branch rl-pilot-other-tasks, commit 44a541a53df7efc3f4c91e2735f4ca1642053c5b.

Question: at one fixed, small budget of simulator steps on a task that is new to RL in the port, does PPO with the
paper's settings (card #73) use the steps worse than (a) the same PPO with four times as many, smaller updates, or
(b) SAC, which reuses every step many times?

Why FeedingJaco: in the pilot batch its return was still climbing at 504,000 steps and it is the fastest Feeding pair
to simulate. The choice was made after seeing the pilot's training curves (not its held-out results, which did not
exist yet).

Arms (each on assistive_mujoco/FeedingJaco-v0, 252,000 steps, seeds 0 and 1, one environment, one torch thread):
- ppo-paper: configs/pilot_ppo_other_tasks.yaml, 7,200 steps per update (35 updates); the learning rate falls to zero
  over the 252,000 steps.
- ppo-small: configs/efficiency_ppo_small_rollouts.yaml, 1,800 steps per update (140 updates), nothing else changed.
- sac: configs/efficiency_sac_feeding.yaml, Stable-Baselines3 defaults, 5,000 random steps first, buffer = budget.
No arm is tuned.

Measure: 100 held-out episodes per run, seeds 100000 to 100099, mean action, observation statistics frozen: mean
return (first), success count, mean and peak force on the person. Untrained baselines (zero and random actions) on the
same episodes are the pilot batch's FeedingJaco files.

Reading, fixed now: with two seeds an arm is called better than ppo-paper only if both of its seeds have a higher
mean held-out return than both ppo-paper seeds. Anything else is "no clear difference at this budget". Wall-clock
times are reported but not compared: other runs share the four cores.

Stop rule: off in these runs. At its default settings the rule cannot act before 40 updates of 7,200 steps
(288,000 steps), which is beyond this budget; it is replayed on the saved training episodes afterwards.

Not covered: more than two seeds, other tasks, tuning of any arm, budgets other than 252,000 steps.

## Amendment 1 (written 2026-12-13T23:29Z)

The two SAC runs were stopped by hand 17 minutes in, at about 17,600 of 252,000 steps each: with one gradient step per
environment step they ran at about 17 steps a second while nine processes shared the four cores (the PPO arms: about
65), so they would have needed about four hours. Their folders are kept as sac-default-stopped/ and are not
evaluated. Nothing about their returns was used for this decision beyond the step counter.

The SAC arm is restarted from scratch as planned except for one setting: one gradient step every four environment
steps (train_freq 4, gradient_steps 1), the value the card #189 efficiency code used. That is a quarter of the
learning per step of the first attempt, chosen for compute cost and not tuned. Same seeds (0 and 1), same budget.

## Amendment 2 (written 2026-12-13T23:43Z)

At 23:41Z the session's 30-minute limit on a background command ended the launcher of the four PPO runs and the runs
with it, at 108,000 (ppo-paper seed 0), 43,200 (ppo-paper seed 1), 127,800 (ppo-small seed 0) and 46,800 (ppo-small
seed 1) of 252,000 steps. Nothing chose which runs ended; the two SAC runs had another launcher and carried on.
The cut-off folders are kept under cut-off-at-23-41/ and are not evaluated. The four runs are started again from
the beginning with the same configs and seeds, detached from the session's limit. A PPO run with the same seed and
settings replays the same training, so the restart loses time and nothing else.
