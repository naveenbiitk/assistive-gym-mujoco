"""Equal-interaction cloud comparison of assisted PPO, a reset curriculum, and SAC."""
import argparse
import csv
import json
from pathlib import Path
import time

import gymnasium as gym
import numpy as np

if __package__:
    from .card189_ppo_pilot import ControllerConfig, evaluate, make
else:
    from card189_ppo_pilot import ControllerConfig, evaluate, make

HEADER = ["seed", "success", "scratches", "raw_return", "peak_human_force_N",
          "target_steps", "steps", "status"]
CONFIG = ControllerConfig(12, .027, -.016, False, .95, True)


class PrefixBudget(gym.Wrapper):
    """Count scripted prefix simulator steps against, not on top of, the budget.

    Prefix reward is never supplied to the learner. Remove scratch credit at
    the boundary and keep the original env horizon. Evaluation uses a new
    environment with no prefix wrapper.
    """
    def __init__(self, env, budget, prefix):
        super().__init__(env)
        self.budget = budget
        self.prefix = prefix
        self.learner_steps = 0
        self.prefix_steps = 0

    @property
    def total_steps(self):
        return self.learner_steps + self.prefix_steps

    def reset(self, **kw):
        obs, info = self.env.reset(**kw)
        # Stop injecting extra steps before the end of budget even when SB3
        # resets automatically at the final time limit.
        progress = self.total_steps / (.75 * self.budget)
        n = max(0, int(self.prefix * (1 - progress)))
        for _ in range(n):
            obs, _, term, trunc, info = self.env.step(np.zeros(3, dtype=np.float32))
            self.prefix_steps += 1
            if term or trunc:
                raise RuntimeError("prefix reached episode boundary")
        task = self.unwrapped
        task.task_success = 0
        task.prev_target_contact_pos = np.zeros(3)
        obs = obs.copy()
        obs[34] = 0.0  # count/25 slot from Assist.augment
        return obs, info

    def step(self, action):
        result = self.env.step(action)
        self.learner_steps += 1
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("teacher", "ppo", "curriculum", "sac"), required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--budget", type=int, default=8000)
    p.add_argument("--eval-start", type=int, default=100500)
    p.add_argument("--eval-count", type=int, default=50)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.budget < 400 or a.budget % 400 or a.eval_count < 1:
        p.error("budget must be a positive multiple of 400; eval-count must be positive")
    for ext in (".csv", ".json", ".model.zip"):
        if a.out.with_suffix(ext).exists():
            p.error(f"output already exists: {a.out.with_suffix(ext)}")
    model = None
    train_stats = None
    if a.mode != "teacher":
        import torch
        from stable_baselines3 import PPO, SAC

        torch.set_num_threads(1)
        train = PrefixBudget(make("assist", CONFIG), a.budget, 65 if a.mode == "curriculum" else 0)
        kw = dict(seed=a.seed, learning_rate=3e-4, device="cpu", verbose=0, policy_kwargs={"net_arch": [64, 64]})
        model = (SAC("MlpPolicy", train, learning_starts=400, train_freq=4, gradient_steps=1,
                     batch_size=100, buffer_size=a.budget, **kw) if a.mode == "sac" else
                 PPO("MlpPolicy", train, n_steps=400, batch_size=100, n_epochs=5, **kw))
        start = time.monotonic()
        try:
            # A curriculum run may stop up to one complete PPO rollout short.
            # Never give it extra scripted simulator steps beyond the cap.
            while train.total_steps + 400 <= a.budget:
                # A conservative bound: at most three resets in a 400-step
                # rollout (minimum post-prefix episode is 135 steps).
                n_next = max(0, int(train.prefix * (1 - train.total_steps / (.75 * a.budget))))
                if train.total_steps + 400 + 3 * n_next > a.budget:
                    break
                model.learn(total_timesteps=400, reset_num_timesteps=False)
            train_stats = {"learner_steps": train.learner_steps, "scripted_prefix_steps": train.prefix_steps,
                           "total_simulator_steps": train.total_steps, "wall_seconds": time.monotonic() - start}
            model.save(str(a.out.with_suffix(".model.zip")))
        finally:
            train.close()
    test = make("assist", CONFIG)
    try:
        rows = list(evaluate(test, model, range(a.eval_start, a.eval_start + a.eval_count)))
    finally:
        test.close()
    with a.out.with_suffix(".csv").open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    stats = {"mode": a.mode, "training_seed": a.seed, "budget_cap": a.budget,
             "training": train_stats, "eval_start": a.eval_start, "episodes": len(rows),
             "successes": sum(r[1] for r in rows), "unstable": sum(r[-1] == "unstable" for r in rows)}
    with a.out.with_suffix(".json").open("x") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats), flush=True)


if __name__ == "__main__":
    main()
