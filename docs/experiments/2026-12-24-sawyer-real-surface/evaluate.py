"""Compare a fixed elliptical and circular Sawyer stroke using stock actions."""
import argparse
import csv
import hashlib
import time

import gymnasium as gym
import numpy as np

from tools.benchmark_weak_scratch import ScratchController
from surface import SurfaceController


def run(first, count, candidate, out):
    # The controller is reproduced from the pinned source by run.sh, changing
    # only the multiplier on the across-arm component (1.0 is the original).
    cfg = argparse.Namespace(robot="Sawyer", press=-.024, force=3.5, approach=40,
                             rot=0., k=3., period=18, amp=.022, circle=True,
                             standoff=False, event=False, joint=False, adapt=True,
                             aspect=.5)
    env = gym.make("assistive_mujoco/ScratchItchSawyer-v0")
    e = env.unwrapped
    with open(out, "x", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["seed", "success", "scratches", "return", "peak_n", "mean_n",
                    "contact_steps", "under_10n_contact_steps", "steps",
                    "retries", "start_sha", "elapsed_s", "axis_angle_mean_deg", "shaft_contact_steps", "tip_contact_steps"])
        for seed in range(first, first + count):
            start = time.monotonic()
            obs, info = env.reset(seed=seed)  # No retry; fail fast on reset errors.
            h = hashlib.sha256(obs.tobytes()).hexdigest()
            assert np.isfinite(obs).all()
            policy = (SurfaceController if candidate else ScratchController)(e, cfg)
            rewards, forces = [], []
            near = low = 0
            axis_errors, shaft_steps, tip_steps = [], 0, 0
            term = trunc = False
            while not (term or trunc):
                action = policy.action()
                assert np.isfinite(action).all()
                obs, r, term, trunc, info = env.step(action)
                force = info["total_force_on_human"]
                frame=e.sim.data.xmat[e.limb].reshape(3,3)
                normal=frame@np.array([*e.target_on_arm[:2],0.]); normal/=np.linalg.norm(normal)
                axis=e.sim.data.site_xmat[e.tool_tip_site].reshape(3,3)[:,0]
                axis_errors.append(np.degrees(np.arccos(np.clip(axis@(-normal),-1,1))))
                tip_steps+=int(any(e.sim.model.geom(g).name.endswith("scratcher_tip") for g,_,_,_ in e.sim.contacts(e.tool_geoms,e.human_geoms)))
                shaft_steps+=int(any(e.sim.model.geom(g).name.endswith("shaft") for g,_,_,_ in e.sim.contacts(e.tool_geoms,e.human_geoms)))
                assert np.isfinite(obs).all() and np.isfinite([r, force]).all()
                rewards.append(r)
                forces.append(force)
                if e.target_contact_pos is not None:
                    near += 1
                    low += e.tool_force_at_target < 10
            w.writerow([seed, int(info["task_success"]), e.task_success, sum(rewards),
                        max(forces), np.mean(forces), near, low, len(rewards), 0,
                        h, time.monotonic()-start, np.mean(axis_errors), shaft_steps, tip_steps])
            stream.flush()
    env.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--first", type=int, default=159000)
    p.add_argument("--count", type=int, default=32)
    p.add_argument("--candidate", action="store_true")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    run(a.first, a.count, a.candidate, a.out)
