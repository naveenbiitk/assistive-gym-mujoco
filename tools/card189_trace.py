"""ScratchItchJaco reward traces and a same-trajectory contact-point ablation.

Run in the intended destination's environment. For the exact PyBullet baseline
use upstream_gym_env from this directory and the original fb799c3 installed in
a separate venv; do not run that command from this repository's root.

A seed fixes actions, not physical reset state across engines. JSONL reports
the starting observation, the action stream, actual terms, and ordered
contacts. The alternate MuJoCo gate is a shadow counter: it changes no physics
or rewards, and is not a policy training ablation.
"""
import argparse
import importlib
import json
from pathlib import Path

import numpy as np

RADIUS_M = 0.025
MOVE_M = 0.01
MAX_FORCE_N = 10.0


def position(value):
    return None if value is None else np.asarray(value, dtype=float).tolist()


def distance(a, b):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def gate(candidates, target, previous, point_key):
    """Apply the actual ordered aggregation and strict gates to one point definition."""
    accepted = []
    force = 0.0
    last = None
    for idx, contact in enumerate(candidates):
        pt = contact[point_key]
        if contact["eligible"] and distance(pt, target) < RADIUS_M:
            accepted.append(idx)
            force += contact["normal_force_N"]
            last = pt
    travel = None if last is None else distance(last, previous)
    hit = travel is not None and travel > MOVE_M and force < MAX_FORCE_N
    return {"accepted_indices": accepted, "force_N": force, "position_m": last,
            "movement_m": travel, "reward_gate": bool(hit)}


def mujoco_candidates(task):
    sim = task.sim
    midpoints = list(sim.contacts(task.tool_geoms, task.human_geoms))
    surfaces = list(sim.contact_points(task.tool_geoms, task.human_geoms))
    if len(midpoints) != len(surfaces):
        raise RuntimeError("contact iterators disagree on length")
    result = []
    for (tool, human, mid, force), (st, sh, pos_b, sf, depth) in zip(midpoints, surfaces):
        if (tool, human, force) != (st, sh, sf):
            raise RuntimeError("contact iterators disagree on ordering or force")
        result.append({"tool": tool, "human": human, "eligible": tool in task.tool_target_geoms,
                       "midpoint_m": position(mid), "human_side_m": position(pos_b),
                       "normal_force_N": force, "signed_separation_m": depth})
    return result


def bullet_candidates(task):
    return [{"tool": int(a), "human": int(b), "eligible": a in (0, 1),
             "human_side_m": position(pb), "normal_force_N": float(force)}
            for a, b, _, pb, force in zip(*task.tool.get_contact_points(task.human))]


def trace(env, engine, seed, actions):
    obs, _ = env.reset(seed=seed)
    task = env.unwrapped
    if engine == "upstream":
        task = task.env
    port = engine == "mujoco"
    if np.shape(obs) != (30,) or env.action_space.shape != (7,):
        raise RuntimeError("expected ScratchItchJaco with 30 observations and 7 actions")
    shadow_previous = position(task.prev_target_contact_pos)
    yield {"event": "reset", "engine": engine, "seed": seed, "observation": position(obs),
           "target_m": position(task.target_pos)}
    for t, action in enumerate(actions):
        previous = position(task.prev_target_contact_pos)
        count = task.task_success
        obs, reward, terminated, truncated, info = env.step(action)
        candidates = mujoco_candidates(task) if port else bullet_candidates(task)
        target = position(task.target_pos)
        actual = gate(candidates, target, previous, "midpoint_m" if port else "human_side_m")
        if (actual["reward_gate"] != bool(task.task_success - count)
                or not np.isclose(actual["force_N"], task.tool_force_at_target, rtol=0, atol=1e-8)
                or (actual["position_m"] is None) != (task.target_contact_pos is None)
                or (actual["position_m"] is not None
                    and not np.allclose(actual["position_m"], task.target_contact_pos, rtol=0, atol=1e-8))):
            raise RuntimeError(f"contact trace disagrees with environment at seed {seed} step {t}")
        if port:
            shadow = gate(candidates, target, shadow_previous, "human_side_m")
            if shadow["reward_gate"]:
                shadow_previous = shadow["position_m"]
            terms = info["reward_terms"]  # reward_terms() mutates the task. Never call it again.
        else:
            shadow = None
            dist = -float(task.config("distance_weight")) * distance(task.target_pos, task.tool.get_pos_orient(1)[0])
            effort = -float(task.config("action_weight")) * float(np.linalg.norm(action))
            scratch = float(task.config("scratch_reward_weight")) * 5 * actual["reward_gate"]
            terms = {"distance": dist, "action": effort, "scratch": scratch,
                     "preferences": float(reward) - (dist + effort + scratch)}
        yield {"event": "step", "engine": engine, "seed": seed, "step": t,
               "target_m": target, "candidates": candidates, "actual": actual, "shadow_human_side": shadow,
               "action": position(action), "observation": position(obs), "reward": float(reward),
               "terms": {key: float(value) for key, value in terms.items()},
               "total_force_N": float(info["total_force_on_human"]), "scratch_count": int(task.task_success)}
        if terminated or truncated:
            break


def aim_actions(task, steps):
    """Generate contact-rich MuJoCo diagnostic attempts, not a learned policy."""
    import mujoco

    for t in range(steps):
        sim = task.sim
        m, d = sim.model, sim.data
        body_q = d.xmat[task.limb].reshape(3, 3)
        normal = body_q @ np.array([*task.target_on_arm[:2], 0.0])
        normal_length = np.linalg.norm(normal)
        normal = normal / normal_length if normal_length > 1e-10 else body_q[:, 0]
        tangent = body_q[:, 2]
        near = max(-0.012, 0.025 - 0.001 * t)
        slide = 0.016 * np.sin(max(t - 40, 0) / 10)
        goal = task.target_pos + near * normal + slide * tangent
        err = goal - d.site_xpos[task.tool_tip_site]
        jp = np.zeros((3, m.nv))
        jr = np.zeros((3, m.nv))
        mujoco.mj_jacSite(m, d, jp, jr, task.tool_tip_site)
        j = jp[:, task.robot_dofadr]
        dq = j.T @ np.linalg.solve(j @ j.T + .02**2 * np.eye(3), err)
        scale = task.ACTION_SCALE * task.ACTION_REPEAT * task.action_scale()
        yield np.clip(0.35 * dq / scale, -1, 1).astype(np.float32)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("mujoco", "upstream"), default="mujoco")
    parser.add_argument("--seeds", nargs="+", type=int, default=[100000])
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--action-seed", type=int, default=189)
    parser.add_argument("--actions", type=Path, help="Optional common (steps, 7) NumPy action array")
    parser.add_argument("--aim", action="store_true", help="MuJoCo-only scripted approach and slide")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.steps <= 200:
        parser.error("--steps must be in [1, 200]")
    if args.aim and (args.actions or args.engine != "mujoco"):
        parser.error("--aim requires MuJoCo and cannot be combined with --actions")
    actions = (np.load(args.actions, allow_pickle=False) if args.actions else
               np.random.default_rng(args.action_seed).uniform(-1, 1, (args.steps, 7)))
    if actions.ndim != 2 or actions.shape[1] != 7 or not len(actions) or not np.all(np.isfinite(actions)) or np.any(np.abs(actions) > 1):
        parser.error("actions must be a non-empty (steps, 7) array within [-1, 1]")
    actions = actions[:args.steps].astype(np.float32)
    import gymnasium as gym
    importlib.import_module("assistive_mujoco" if args.engine == "mujoco" else "upstream_gym_env")
    env = gym.make("assistive_mujoco/ScratchItchJaco-v0" if args.engine == "mujoco" else "Upstream/ScratchItchJaco-v1")
    try:
        with args.out.open("x") as output:
            for seed in args.seeds:
                stream = aim_actions(env.unwrapped, args.steps) if args.aim else actions
                for record in trace(env, args.engine, seed, stream):
                    output.write(json.dumps(record, allow_nan=False) + "\n")
    finally:
        env.close()


if __name__ == "__main__":
    main()
