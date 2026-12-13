"""Record card 73 upstream seed-0 policy actions and replay them on the port."""
import argparse
import csv
import sys
from pathlib import Path
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("sim", choices=["upstream", "mujoco"])
parser.add_argument("root", type=Path)
parser.add_argument("model", type=Path)
args = parser.parse_args()
root = args.root.resolve()
sys.path.insert(0, str(root / "tools"))
import card73_run as run
import gymnasium as gym
cfg, trainer = run.setup(str(root / "configs" / ("card73_ppo_scratchitch_jaco_" + args.sim + ".yaml")))
trainer.register_envs(cfg["env_module"])
env = gym.make(cfg["env_id"])
upstream = args.sim == "upstream"
task = env.unwrapped.env if upstream else env.unwrapped
if upstream:
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(1)
    model = PPO.load(str(args.model), device="cpu")
    normalize = trainer.obs_normalizer(cfg, str(args.model))
with open(args.sim + "-trace.csv", "w", newline="") as trace:
    writer = csv.writer(trace)
    writer.writerow(["seed","step","distance","action","scratch","force","velocity","target_contact","target_force","total_force","return_step","count"])
    for seed in (100000, 100001, 100002):
        obs, _ = env.reset(seed=seed)
        np.save(args.sim + "-reset-" + str(seed), obs)
        actions_file = "actions-" + str(seed) + ".npy"
        actions = [] if upstream else np.load(actions_file)
        count = 0
        for t in range(200):
            if upstream:
                action, _ = model.predict(normalize(obs), deterministic=True)
                actions.append(action.copy())
            else:
                action = actions[t]
            obs, reward, _, _, info = env.step(action)
            f = task.total_force_on_human
            target = task.tool_force_at_target
            dist = -float(np.linalg.norm(obs[7:10]))
            act = -0.01 * float(np.linalg.norm(action))
            scratch = 5 * (task.task_success - count)
            count = task.task_success
            force = -0.01 * (f - target) - (0.05 * target if target >= 10 else 0)
            speed = (np.linalg.norm(task.robot.get_velocity(task.robot.left_end_effector)) if upstream
                     else np.linalg.norm(task.sim.site_linear_velocity(task.ee_site)))
            velocity = -0.25 * speed
            assert abs(reward - (dist + act + scratch + force + velocity)) < 1e-5
            writer.writerow([seed,t+1,dist,act,scratch,force,velocity,int(task.target_contact_pos is not None),target,f,reward,count])
        if upstream:
            np.save(actions_file, actions)
env.close()
