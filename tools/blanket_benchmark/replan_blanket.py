"""Small first pull + replan from observed cloth motion, vs a fixed two-pull script (plan: REPLAN_PLAN.md).

Builds on PR 23's targeted scene, scoring and joint controller. No paper code copied.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np

from blanket_env import COVER_TOL
from policies import ScriptedUncover, REACHED, MAX_TIP_STEP
from targeted_blanket import TargetedBlanketJacoEnv, CONTACT_CAP

GRASP = (-0.12, -0.10)
Y = -0.10
SINGLE_RELEASE = 0.30
TWO_PULL_FIRST = 0.09
REPLAN_FIRST = 0.02
REPLAN_GRID = tuple(round(0.06 + 0.04 * i, 2) for i in range(9))   # 0.06 .. 0.38
N_STEPS = 250
RELEASE_CLEARANCE = 0.05   # m above the highest cloth within 6 cm of the release point (avoids pressing into the person)
SMOKE_SEED = 101
EVAL_SEEDS = tuple(range(200, 210))
METHODS = ("single_script", "fixed_two_pull", "replan")


def covered_from(env, v, p):
    """env.covered() on a given vertex array v and body points p (same geometric test)."""
    A, B, C = v[env.tris[:, 0]], v[env.tris[:, 1]], v[env.tris[:, 2]]
    v0, v1 = (C - A)[:, :2], (B - A)[:, :2]
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    ok = np.abs(den) > 1e-12
    out = np.zeros(len(p), dtype=bool)
    for k, pt in enumerate(p):
        v2 = pt[:2] - A[:, :2]
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            u = (d11 * d20 - d01 * d21) / den
            w = (d00 * d21 - d01 * d20) / den
        inside = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
        if inside.any():
            z = A[inside, 2] + u[inside] * (C - A)[inside, 2] + w[inside] * (B - A)[inside, 2]
            out[k] = bool((z > pt[2] - COVER_TOL).any())
    return out


def exposure_from(env, cov):
    t = float((env.target_initial & ~cov).sum() / env.target_initial.sum())
    o = float((env.other_initial & ~cov).sum() / env.other_initial.sum())
    return t, o


class MultiPull(ScriptedUncover):
    """Right-forearm pulls along +x. First pull to release x1; then either a fixed second pull to x2, or
    (``replan=True``) a second pull chosen from the observed motion of the first."""

    def __init__(self, x1, x2=None, replan=False):
        super().__init__(grasp_offset=GRASP, release_offset=(x1, Y))
        self.x1, self.x2, self.replan = x1, x2, replan
        self.decision = None

    def reset(self, env):
        super().reset(env)               # builds the PR 23 single-pull plan to (x1, Y)
        self.elbow = env.link_position("right_elbow")[:2].copy()
        self.v_before = env.vertices().copy()
        self.grasped_vertex = None
        r = self.elbow + np.array([self.x1, Y])
        lo = self._release_z(env, r)
        self.plan = [(k, np.array([t[0], t[1], lo]) if (t is not None and k == "move" and abs(t[2] - self.lower) < 1e-9) else t, g)
                     for k, t, g in self.plan]
        if self.x2 is not None or self.replan:
            self.plan[-1] = ("decide", None, False)    # replace the final hold
            self.plan.append(("hold", None, False))

    def _release_z(self, env, r):
        v = env.vertices()
        near = np.linalg.norm(v[:, :2] - r, axis=1) < 0.06
        top = float(v[near, 2].max()) if near.any() else -np.inf
        return max(self.lower, top + RELEASE_CLEARANCE)

    def _second_pull(self, env, x2):
        k = self.grasped_vertex
        v = env.vertices()[k]
        r = self.elbow + np.array([x2, Y])
        lo = self._release_z(env, r)
        return [("move", np.array([v[0], v[1], v[2] + 0.10]), False),
                ("descend", np.array([v[0], v[1], v[2] + 0.005]), False),
                ("grasp", None, True),
                ("move", np.array([v[0], v[1], self.lift]), True),
                ("move", np.array([r[0], r[1], self.lift]), True),
                ("move", np.array([r[0], r[1], lo]), True),
                ("release", None, False),
                ("move", np.array([r[0], r[1], self.lift]), False)]

    def _choose(self, env):
        v_now = env.vertices().copy()
        p = env.body_points()
        d1 = v_now - self.v_before
        k = self.grasped_vertex
        pull1 = float(np.linalg.norm(d1[k, :2]))
        cur_x = float(v_now[k, 0] - self.elbow[0])
        t0, o0 = exposure_from(env, covered_from(env, v_now, p))
        scored = [(None, t0, o0, t0 - 2 * o0)]
        for x2 in REPLAN_GRID:
            extra = x2 - cur_x
            if extra <= 0.01 or pull1 < 0.02:
                continue
            pred = v_now + (extra / pull1) * d1
            t, o = exposure_from(env, covered_from(env, pred, p))
            scored.append((x2, t, o, t - 2 * o))
        best = max(scored, key=lambda s: (round(s[3], 9), -(s[0] or 0)))
        self.decision = dict(first_pull_m=pull1, observed_t=t0, observed_o=o0, chosen_x2=best[0],
                             predicted_t=best[1], predicted_o=best[2],
                             candidates=[dict(x2=s[0], t=s[1], o=s[2]) for s in scored])
        return best[0]

    def act(self, env, stop_cue):
        """Same phase logic as PR 73/PR 23's ScriptedUncover.act, plus the 'decide' phase."""
        if self.grasped_vertex is None and env.grasped is not None:
            self.grasped_vertex = env.grasped
        zero = np.zeros(env.action_robot_len)
        while self.i < len(self.plan):
            kind, target, grasp = self.plan[self.i]
            if kind == "decide":
                x2 = self._choose(env) if self.replan else self.x2
                if self.grasped_vertex is None:
                    x2 = None
                if not self.replan:
                    self.decision = dict(chosen_x2=x2)
                self.plan[self.i:self.i + 1] = self._second_pull(env, x2) if x2 is not None else []
                self.steps_in_phase = 0
                continue
            if kind in ("grasp", "release"):
                self.grasp = grasp
                self.i += 1
                self.steps_in_phase = 0
                return zero, self.grasp
            if kind == "hold":
                return zero, self.grasp
            tip = env.tool_tip()
            err = target - tip
            reached, limit = (0.03, 10) if kind == "descend" else (REACHED, 40)
            if np.linalg.norm(err) < reached or self.steps_in_phase > limit:
                self.i += 1
                self.steps_in_phase = 0
                continue
            self.steps_in_phase += 1
            n = np.linalg.norm(err)
            step = err if n <= MAX_TIP_STEP else err / n * MAX_TIP_STEP
            return self._joint_action(env, tip + step), self.grasp
        return zero, self.grasp


def make_policy(method):
    if method == "single_script":
        return MultiPull(SINGLE_RELEASE)
    if method == "fixed_two_pull":
        return MultiPull(TWO_PULL_FIRST, x2=SINGLE_RELEASE)
    if method == "replan":
        return MultiPull(REPLAN_FIRST, replan=True)
    raise ValueError(method)


def run_one(job):
    seed, method = job
    st = time.monotonic()
    env = TargetedBlanketJacoEnv(target="right_forearm")
    try:
        _, info = env.reset(seed=seed)
        fp = hashlib.sha256(np.ascontiguousarray(np.concatenate(
            (env.sim.data.qpos, env.vertices().ravel(), env.body_points().ravel()))).tobytes()).hexdigest()
        policy = make_policy(method)
        policy.reset(env)
        peak = peak_head = 0.0
        grasps = 0
        was = False
        for _ in range(N_STEPS):
            action, grasp = policy.act(env, False)
            if not np.isfinite(action).all():
                raise ValueError("non-finite command")
            row = env.blanket_step(action, grasp)
            peak = max(peak, row["robot_person_force"])
            peak_head = max(peak_head, row["head_covered"])
            grasps += int(row["grasp"] and not was)
            was = row["grasp"]
        t, o, h = row["target_exposed"], row["unintended_exposed"], row["head_covered"]
        out = dict(seed=seed, method=method, t=t, o=o, h=h, peak_head=peak_head, peak_force_n=peak,
                   grasps=grasps, plan_finished=policy.i >= len(policy.plan) - 1,
                   completion=bool(t >= .8 and o <= .1 and peak_head == 0 and peak <= CONTACT_CAP),
                   decision=policy.decision, reset_sha=fp, steps=N_STEPS,
                   target_points=info["initially_covered_target"], other_points=info["initially_covered_other"],
                   wall_s=round(time.monotonic() - st, 1))
        print(json.dumps({k: v for k, v in out.items() if k != "decision"}), flush=True)
        return out
    finally:
        env.close()


def summarise(results, seeds):
    by = {m: [next(r for r in results if r["seed"] == s and r["method"] == m) for s in seeds] for m in METHODS}
    for s in seeds:
        assert len({by[m][i]["reset_sha"] for m in METHODS for i in [seeds.index(s)]}) == 1, "reset mismatch"
    stats = {m: dict(mean_t=float(np.mean([r["t"] for r in rs])), mean_o=float(np.mean([r["o"] for r in rs])),
                     target_ge_80=sum(r["t"] >= .8 for r in rs), completions=sum(r["completion"] for r in rs),
                     no_grasp=sum(r["grasps"] == 0 for r in rs),
                     head_or_force=sum(r["peak_head"] > 0 or r["peak_force_n"] > CONTACT_CAP for r in rs))
             for m, rs in by.items()}
    a, b = by["fixed_two_pull"], by["replan"]
    d_o = stats["replan"]["mean_o"] - stats["fixed_two_pull"]["mean_o"]
    d_t = stats["replan"]["mean_t"] - stats["fixed_two_pull"]["mean_t"]
    checks = {
        "unintended_lower_by_3pp": d_o <= -0.03,
        "target_not_lower_by_5pp": d_t >= -0.05,
        "target80_count_not_lower": stats["replan"]["target_ge_80"] >= stats["fixed_two_pull"]["target_ge_80"],
        "no_new_head_or_force": all(not (y["peak_head"] > 0 or y["peak_force_n"] > CONTACT_CAP)
                                    or (x["peak_head"] > 0 or x["peak_force_n"] > CONTACT_CAP) for x, y in zip(a, b)),
    }
    interpretable = all(stats[m]["no_grasp"] <= 2 for m in METHODS)
    verdict = ("NOT INTERPRETABLE" if not interpretable else "PASS" if all(checks.values()) else "FAIL")
    return dict(stats=stats, delta_mean_o=d_o, delta_mean_t=d_t, checks=checks, verdict=verdict)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=3, choices=(1, 2, 3))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--smoke", action="store_true", help="seed 101 only; checks the code runs, tunes nothing")
    a = p.parse_args()
    if a.output.exists():
        p.error("output already exists")
    seeds = (SMOKE_SEED,) if a.smoke else EVAL_SEEDS
    st = time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        results = list(ex.map(run_one, [(s, m) for s in seeds for m in METHODS]))
    out = dict(plan="tools/blanket_benchmark/REPLAN_PLAN.md", seeds=list(seeds), n_steps=N_STEPS,
               summary=summarise(results, list(seeds)), episodes=results,
               wall_s=round(time.monotonic() - st, 1))
    with a.output.open("x") as f:
        json.dump(out, f, indent=2, allow_nan=False)
    print(json.dumps(out["summary"], indent=2))


if __name__ == "__main__":
    main()
