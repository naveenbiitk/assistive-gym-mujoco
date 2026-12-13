"""Cloud pilot: original-action PPO vs PPO residual over a staged Jacobian controller.

Keep the simulator, reward, 200-step horizon, and >=25-scratch success metric.
The assisted variants read privileged simulated state; they are not drop-in
replacements for the original observation-only policy.
"""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import gymnasium as gym
import mujoco
import numpy as np

import assistive_mujoco  # registers the environment
from assistive_mujoco.core.sim import SimulationUnstable

ENV_ID = "assistive_mujoco/ScratchItchJaco-v0"


@dataclass(frozen=True)
class ControllerConfig:
    period: int = 16
    amplitude: float = .021
    press: float = -.016
    adaptive: bool = True
    gain: float = .42
    triangle: bool = False


class Assist(gym.Wrapper):
    """Zero residual exactly reproduces the scripted control baseline."""
    def __init__(self, env, config, residual_scale=.45):
        super().__init__(env)
        self.config = config
        self.residual_scale = residual_scale
        self.action_space = gym.spaces.Box(-1, 1, shape=(3,), dtype=np.float32)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, shape=(39,), dtype=np.float32)

    def augment(self, obs):
        task = self.unwrapped
        phase = 2 * np.pi * self.t / self.config.period
        point = task.target_pos if task.target_contact_pos is None else task.target_contact_pos
        return np.asarray([*obs, np.sin(phase), np.cos(phase), self.offset / .03,
                           task.tool_force_at_target / 10, task.task_success / 25,
                           float(task.target_contact_pos is not None),
                           *((point - task.target_pos) / .025)], dtype=np.float32)

    def reset(self, **kwargs):
        self.t = 0
        self.offset = .026
        obs, info = self.env.reset(**kwargs)
        return self.augment(obs), info

    def step(self, action):
        task = self.unwrapped
        m, d = task.sim.model, task.sim.data
        frame = d.xmat[task.limb].reshape(3, 3)
        normal = frame @ np.array([*task.target_on_arm[:2], 0.])
        ln = np.linalg.norm(normal)
        normal = normal / ln if ln > 1e-10 else frame[:, 0]
        tangent = frame[:, 2]
        across = np.cross(tangent, normal)
        cfg = self.config
        if self.t < 36:
            self.offset = max(cfg.press, .026 - .0013 * self.t)
        elif cfg.adaptive:
            # Retreat on above-target force and close slowly when below it.
            self.offset = float(np.clip(self.offset + .0007 * np.clip(task.tool_force_at_target - 3, -1, 5),
                                        -.032, .040))
        else:
            self.offset = cfg.press
        phase = 2 * np.pi * max(0, self.t - 34) / cfg.period
        ramp = np.clip((self.t - 34) / 10, 0, 1)
        wave = 2 / np.pi * np.arcsin(np.sin(phase)) if cfg.triangle else np.sin(phase)
        rr = np.clip(action, -1, 1) * self.residual_scale
        goal = (task.target_pos + (self.offset + .014 * rr[0]) * normal
                + ramp * (cfg.amplitude * wave + .015 * rr[1]) * tangent
                + .015 * rr[2] * across)
        err = goal - d.site_xpos[task.tool_tip_site]
        jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        mujoco.mj_jacSite(m, d, jp, jr, task.tool_tip_site)
        j = jp[:, task.robot_dofadr]
        dq = j.T @ np.linalg.solve(j @ j.T + .02**2 * np.eye(3), err)
        scale = task.ACTION_SCALE * task.ACTION_REPEAT * task.action_scale()
        base_action = np.clip(cfg.gain * dq / scale, -1, 1).astype(np.float32)
        obs, reward, terminated, truncated, info = self.env.step(base_action)
        self.t += 1
        return self.augment(obs), reward, terminated, truncated, info


def make(mode, cfg):
    env = gym.make(ENV_ID)
    return Assist(env, cfg) if mode in {"teacher", "assist"} else env


def evaluate(env, policy, seeds):
    for seed in seeds:
        done, total, peak, near, steps = False, 0., 0., 0, 0
        try:
            obs, _ = env.reset(seed=seed)
            while not done:
                action = (np.zeros(env.action_space.shape, dtype=np.float32) if policy is None
                          else policy.predict(obs, deterministic=True)[0])
                obs, reward, term, trunc, info = env.step(action)
                done = term or trunc
                total += reward
                peak = max(peak, info["total_force_on_human"])
                near += env.unwrapped.target_contact_pos is not None
                steps += 1
        except SimulationUnstable:
            # Count every requested seed. The incomplete rollout is a failure,
            # and its force/return cannot represent a whole episode.
            yield [seed, 0, 0, "", "", near, steps, "unstable"]
            continue
        count = int(env.unwrapped.task_success)
        if int(count >= 25) != info["task_success"] or steps != 200:
            raise RuntimeError("original task success or horizon changed")
        yield [seed, int(info["task_success"]), count, float(total), float(peak), near, steps, "complete"]



def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["teacher", "assist", "original"], required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--steps", type=int, default=0)
    p.add_argument("--model", type=Path, help="Load a saved PPO checkpoint for evaluation only")
    p.add_argument("--train-seed", type=int, default=0)
    p.add_argument("--eval-start", type=int, default=100100)
    p.add_argument("--eval-count", type=int, default=20)
    p.add_argument("--period", type=int, default=16)
    p.add_argument("--amplitude", type=float, default=.021)
    p.add_argument("--press", type=float, default=-.016)
    p.add_argument("--fixed-press", action="store_true")
    p.add_argument("--gain", type=float, default=.42)
    p.add_argument("--triangle", action="store_true")
    a = p.parse_args()
    if a.model and (a.mode == "teacher" or a.steps):
        p.error("--model is evaluation-only and requires a PPO mode")
    if not a.model and a.mode != "teacher" and (a.steps <= 0 or a.steps % 400):
        p.error("PPO steps must be a positive multiple of 400")
    if not 0 < a.gain <= 2 or a.period <= 0 or a.eval_count < 1 or a.eval_start < 100000:
        p.error("invalid period, evaluation range, or episode count")
    model_path = a.out.with_suffix(".model.zip")
    if a.out.exists() or (a.mode != "teacher" and not a.model and model_path.exists()):
        p.error(f"output already exists for {a.out}")
    if a.mode != "teacher":
        import torch
        from stable_baselines3 import PPO

        torch.set_num_threads(1)
    cfg = ControllerConfig(a.period, a.amplitude, a.press, not a.fixed_press, a.gain, a.triangle)
    env = make(a.mode, cfg)
    model = None
    try:
        if a.model:
            model = PPO.load(str(a.model), env=env, device="cpu")
        elif a.mode != "teacher":
            model = PPO("MlpPolicy", env, seed=a.train_seed, n_steps=400, batch_size=100, n_epochs=5,
                        policy_kwargs={"net_arch": [64, 64]},
                        learning_rate=3e-4, device="cpu", verbose=0)
            model.learn(total_timesteps=a.steps)
            model.save(str(model_path))
        with a.out.open("x", newline="") as f:
            w = csv.writer(f)
            w.writerow(["seed", "success", "scratches", "raw_return", "peak_human_force_N", "target_steps", "steps", "status"])
            rows = list(evaluate(env, model, range(a.eval_start, a.eval_start + a.eval_count)))
            w.writerows(rows)
        completed = [r for r in rows if r[7] == "complete"]
        peak = float(np.mean([r[4] for r in completed])) if completed else float("nan")
        print(f"{a.mode}: {sum(r[1] for r in rows)}/{len(rows)} successes; "
              f"{np.mean([r[2] for r in rows]):.2f} scratches; {peak:.2f} N mean completed-episode peak; "
              f"{len(rows) - len(completed)} unstable", flush=True)
    finally:
        env.close()


if __name__ == "__main__":
    main()
