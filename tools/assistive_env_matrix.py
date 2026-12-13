"""Inventory registered assistive tasks and optionally reset/step each one once."""
import argparse
import csv
from pathlib import Path
import time

import gymnasium as gym
import numpy as np

import assistive_mujoco as ag


GROUPS = (
    ("ScratchItch", ag.SCRATCH_ITCH_IDS, "25 scratches"),
    ("Feeding", ag.FEEDING_IDS, ">=75% food eaten"),
    ("Drinking", ag.DRINKING_IDS, ">=75% water drunk"),
    ("Feeding + human", ag.FEEDING_HUMAN_IDS, ">=75% food eaten"),
    ("Drinking + human", ag.DRINKING_HUMAN_IDS, ">=75% water drunk"),
    ("BedBathing", ag.BED_BATHING_IDS, ">=30% of points wiped"),
    ("ArmManipulation", ag.ARM_MANIPULATION_IDS, "Elbow–stomach + wrist–waist distance <=0.7 m"),
    ("Dressing", ag.DRESSING_IDS, ">=0.4 m sleeve progress"),
    ("HumanTesting", ("assistive_mujoco/HumanTesting-v0",), "Human-control diagnostic, not a robot policy"),
)


def robot_of(env_id):
    return next((r for r in ag.ROBOTS if r in env_id), "Human only")


def zero(space):
    if isinstance(space, gym.spaces.Dict):
        return {k: zero(v) for k, v in space.spaces.items()}
    if isinstance(space, gym.spaces.Tuple):
        return tuple(zero(s) for s in space.spaces)
    if isinstance(space, gym.spaces.Box):
        return np.clip(np.zeros(space.shape, dtype=space.dtype), space.low, space.high)
    raise TypeError(f"unhandled action space: {space}")


def finite(values):
    if isinstance(values, dict):
        return all(finite(v) for v in values.values())
    if isinstance(values, (list, tuple)):
        return all(finite(v) for v in values)
    return bool(np.all(np.isfinite(values)))


def inventory(smoke=False, seed=189):
    for task, ids, success in GROUPS:
        for env_id in ids:
            spec = gym.spec(env_id)
            result = dict(task=task, robot=robot_of(env_id), env_id=env_id,
                          entry_point=spec.entry_point, horizon=spec.max_episode_steps,
                          success_rule=success, smoke="not run", actions="", observations="",
                          elapsed_s="", detail="")
            if smoke:
                env = None
                start = time.monotonic()
                try:
                    env = gym.make(env_id)
                    result["actions"] = str(env.action_space)
                    result["observations"] = str(env.observation_space)
                    obs, _ = env.reset(seed=seed)
                    if not finite(obs) or not env.observation_space.contains(obs):
                        raise ValueError("reset observation failed finiteness or space check")
                    obs, reward, _, _, _ = env.step(zero(env.action_space))
                    if not finite(obs) or not finite(reward) or not env.observation_space.contains(obs):
                        raise ValueError("step observation or reward failed validation")
                    result["smoke"] = "pass"
                except Exception as exc:
                    result["smoke"] = "fail"
                    result["detail"] = f"{type(exc).__name__}: {exc}"
                finally:
                    if env is not None:
                        env.close()
                    result["elapsed_s"] = round(time.monotonic() - start, 3)
            yield result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--seed", type=int, default=189)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    with a.out.open("x", newline="") as f:
        w = None
        for r in inventory(a.smoke, a.seed):
            if w is None:
                w = csv.DictWriter(f, r.keys())
                w.writeheader()
            w.writerow(r)
            f.flush()


if __name__ == "__main__":
    main()
