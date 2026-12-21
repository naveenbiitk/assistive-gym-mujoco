"""Bodies Uncovered-inspired MuJoCo evaluation; no upstream code or assets copied."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import math

import mujoco
import numpy as np
from assistive_mujoco.core.ik import SiteIK

from blanket_env import BlanketJacoEnv
from policies import NoOp, ScriptedUncover

TARGETS = {
    "right_forearm": ("right_forearm", "right_hand"),
    "left_forearm": ("left_forearm", "left_hand"),
}
CANDIDATES = {
    "scripted": ((-.12, -.10), (.30, -.10)),
    "short_pull": ((-.12, -.10), (.22, -.10)),
    "diagonal_pull": ((-.12, -.10), (.26, -.18)),
}
DEVELOPMENT_TARGET = "right_forearm"
CALIBRATION_SEED = 101
COMPARISON_SEEDS = (103, 104, 105)
N_STEPS = 120
CONTACT_CAP = 1.0


class TargetedBlanketJacoEnv(BlanketJacoEnv):
    """Selectable left/right lower arm, with exposure relative to settled drape."""

    def __init__(self, *, target: str = DEVELOPMENT_TARGET, **kwargs):
        if target not in TARGETS:
            raise ValueError(f"unknown target {target!r}; choose from {tuple(TARGETS)}")
        self.target = target
        super().__init__(**kwargs)

    def _body_points(self):
        super()._body_points()
        m = self.sim.model
        head = [
            g for g in self.human_geoms
            if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").split("/")[-1] == "head"
        ]
        if not head:
            raise ValueError("head geometry unavailable")
        self.point_geoms = np.r_[self.point_geoms, np.asarray(head, dtype=int)]
        self.point_offsets = np.r_[self.point_offsets, np.zeros(len(head))]
        self.point_parts = np.r_[self.point_parts, np.repeat("head", len(head))]
        self.point_is_target = np.isin(self.point_parts, TARGETS[self.target])
        self.point_is_head = self.point_parts == "head"

    def reset(self, *, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        self.target_initial = self.initially_covered & self.point_is_target
        self.other_initial = self.initially_covered & ~(self.point_is_target | self.point_is_head)
        if not self.target_initial.any():
            raise ValueError(f"no initially covered target points for {self.target} (seed={seed})")
        if not self.other_initial.any():
            raise ValueError(f"no initially covered non-target points (seed={seed})")
        return obs, dict(info, target=self.target, initially_covered_target=int(self.target_initial.sum()),
                         initially_covered_other=int(self.other_initial.sum()))

    def exposure(self):
        covered = self.covered()
        self.head_covered_fraction = float(covered[self.point_is_head].mean())
        return float((self.target_initial & ~covered).sum() / self.target_initial.sum()), float(
            (self.other_initial & ~covered).sum() / self.other_initial.sum())

    def blanket_step(self, action, grasp):
        row = super().blanket_step(action, grasp)
        return dict(row, head_covered=self.head_covered_fraction)


class TargetedScript(ScriptedUncover):
    """A grasp/release parameterization on PR73's unchanged joint action."""

    def reset(self, env):
        if env.target == "right_forearm":
            return super().reset(env)
        self.ik = SiteIK(env.sim.model, env.sim.data, env.tool_tip_site, env.robot.joint_ids)
        elbow_points = env.body_points()[env.point_parts == "left_forearm"]
        if not len(elbow_points):
            raise ValueError("missing left forearm body points")
        # Approximate the elbow on the upper-body side of the forearm in the bed plane.
        shoulder = elbow_points[np.argmax(elbow_points[:, 1])]
        g = shoulder[:2] + self.grasp_offset * [-1, 1]
        r = shoulder[:2] + self.release_offset * [-1, 1]
        v = env.vertices()
        gz = v[int(np.argmin(np.linalg.norm(v[:, :2] - g, axis=1))), 2]
        self.plan = [
            ("move", np.r_[g, gz + .10], False), ("descend", np.r_[g, gz + .005], False),
            ("grasp", None, True), ("move", np.r_[g, self.lift], True), ("move", np.r_[r, self.lift], True),
            ("move", np.r_[r, self.lower], True), ("release", None, False),
            ("move", np.r_[r, self.lift], False), ("hold", None, False),
        ]
        self.i, self.stopped, self.grasp, self.steps_in_phase = 0, False, False, 0


def reward(target, other, head, distance):
    for x in (target, other, head):
        if not math.isfinite(x) or not 0 <= x <= 1:
            raise ValueError("invalid exposure fraction")
    if not math.isfinite(distance) or distance < 0:
        raise ValueError("invalid distance")
    return 100 * target - 100 * other - 200 * head - 150 * (distance >= 1.5)


def run_one(job):
    seed, target, controller = job
    env = TargetedBlanketJacoEnv(target=target)
    try:
        _, info = env.reset(seed=seed)
        fingerprint = hashlib.sha256(np.ascontiguousarray(
            np.concatenate((env.sim.data.qpos, env.vertices().ravel(), env.body_points().ravel()))
        ).tobytes()).hexdigest()
        if controller == "noop":
            policy, distance = NoOp(), 0.
        else:
            g, r = CANDIDATES[controller]
            policy = TargetedScript(grasp_offset=g, release_offset=r)
            distance = math.dist(g, r)
        policy.reset(env)
        peak = peak_head = 0.
        grasped = False
        for _ in range(N_STEPS):
            action, grasp = policy.act(env, False)
            if not np.isfinite(action).all():
                raise ValueError("non-finite command")
            row = env.blanket_step(action, grasp)
            force = row["robot_person_force"]
            if not math.isfinite(force) or force < 0:
                raise ValueError("invalid force")
            peak = max(peak, force)
            peak_head = max(peak_head, row["head_covered"])
            grasped |= row["grasp"]
        t, o, h = row["target_exposed"], row["unintended_exposed"], row["head_covered"]
        result = dict(seed=seed, target=target, controller=controller, t=t, o=o, h=h, peak_head=peak_head,
                      reward=reward(t, o, h, distance), completion=t >= .8 and o <= .1 and peak_head == 0 and peak <= CONTACT_CAP,
                      grasped=grasped, peak_force_n=peak, steps=N_STEPS, reset_sha=fingerprint,
                      target_covered=info["initially_covered_target"], other_covered=info["initially_covered_other"])
        print(json.dumps(result, allow_nan=False), flush=True)
        return result
    finally:
        env.close()


def compare(workers):
    with ProcessPoolExecutor(max_workers=workers) as ex:
        calibration = list(ex.map(run_one, [(CALIBRATION_SEED, DEVELOPMENT_TARGET, c) for c in CANDIDATES]))
        assert len({r["reset_sha"] for r in calibration}) == 1
        valid = [r for r in calibration if r["grasped"] and r["peak_head"] == 0 and r["peak_force_n"] <= CONTACT_CAP]
        if not valid:
            raise ValueError("no calibration candidate meets contact/head/grasp requirements")
        selected = max(valid, key=lambda r: (r["reward"], -r["o"], -list(CANDIDATES).index(r["controller"])))["controller"]
        jobs = [(s, DEVELOPMENT_TARGET, c) for s in COMPARISON_SEEDS for c in dict.fromkeys(("noop", "scripted", selected))]
        results = list(ex.map(run_one, jobs))
    per_seed = {s: {r["controller"]: r for r in results if r["seed"] == s} for s in COMPARISON_SEEDS}
    assert all(len({r["reset_sha"] for r in per.values()}) == 1 for per in per_seed.values())
    matched = [(per["scripted"], per[selected]) for per in per_seed.values()]
    mean_gain = sum(b["reward"] - a["reward"] for a,b in matched)/len(matched)
    advances = (selected != "scripted" and mean_gain >= 10 and
                all(not a["completion"] or b["completion"] for a,b in matched) and
                all(b["peak_head"] == 0 and b["peak_force_n"] <= CONTACT_CAP for _,b in matched) and
                any(b["completion"] for _,b in matched))
    return dict(target=DEVELOPMENT_TARGET, selected=selected, calibration=calibration,
                development_comparison=results, mean_gain=mean_gain, advances=advances)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=2, choices=(1,2))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--seed", type=int)
    p.add_argument("--target", default=DEVELOPMENT_TARGET, choices=TARGETS)
    p.add_argument("--controller", default="scripted", choices=(*CANDIDATES,"noop"))
    a = p.parse_args()
    if a.output.exists():
        p.error("output already exists")
    result = compare(a.workers) if a.seed is None else run_one((a.seed,a.target,a.controller))
    with a.output.open("x") as f:
        json.dump(result, f, allow_nan=False, indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ("calibration","development_comparison")}, allow_nan=False))

if __name__ == "__main__":
    main()
