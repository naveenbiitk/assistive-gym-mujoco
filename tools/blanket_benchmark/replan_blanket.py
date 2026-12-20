"""Blanket replanning check: a small first pull, then a second pull chosen from the observed cloth motion,
against a fixed two-pull script, on matched fresh scenes.

Builds on Dot's targeted-uncovering prototype in this folder (``targeted_blanket.py``): same Jaco bed scene,
same right-forearm target, same exposure, head and contact measures, same reward. Only the controllers are new.

Controllers (all use the same small first pull and the same joint controller):
  one_pull        Dot's stock one-pull script, for reference (120-step plan, run for the same step budget).
  fixed_two_pull  small first pull, then a second pull fixed in the elbow frame (calibrated on dev seeds).
  replan          small first pull, then: measure how the cloth actually moved, fit a two-number motion
                  model (gain, reach) to that motion, predict the cloth after every candidate second pull
                  (and after no second pull), and execute the one with the best predicted
                  target exposure minus twice unintended exposure.

The replanner reads privileged simulator state (cloth vertices, body sample points), as Dot's RoBE slice does.
It is not a perception system. Simulated contact is not a safety claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from assistive_mujoco.core.ik import SiteIK

from blanket_env import COVER_TOL
from policies import MAX_TIP_STEP, REACHED
from targeted_blanket import CONTACT_CAP, TargetedBlanketJacoEnv, TargetedScript, reward

N_STEPS = 360                       # budget for every controller (two pulls fit inside)
SETTLE_STEPS = 15                   # hold still after a pull so the cloth stops sliding before it is measured
RELEASE_Z = 0.92                    # tool height when letting go (Dot's script: 0.92)
FIRST_GRASP = (-0.12, -0.10)        # elbow frame, same grasp as Dot's script
FIRST_RELEASE = (0.10, -0.10)       # small first pull: 0.22 m, about half the stock 0.42 m
FIXED_SECOND = ((0.0, -0.10), (0.22, -0.10))   # chosen on dev seeds 100-102 (REPLAN_PLAN.md)
STOCK = ((-0.12, -0.10), (0.30, -0.10))

# replan candidate grid (elbow frame); the fixed second pull is one of them
GRASP_X = (-0.12, -0.06, 0.0, 0.06)
GRASP_Y = (-0.18, -0.10, -0.02)
LENGTH = (0.08, 0.15, 0.22, 0.30)
DRIFT_Y = (-0.08, 0.0, 0.08)
MAX_GRASP_GAP = 0.04                # a candidate grasp needs cloth within this xy distance
REACH_GRID = np.linspace(0.04, 0.40, 37)


def candidate_pulls():
    out = []
    for gx in GRASP_X:
        for gy in GRASP_Y:
            for L in LENGTH:
                for dy in DRIFT_Y:
                    out.append(((gx, gy), (round(gx + L, 3), round(gy + dy, 3))))
    return out


# ------------------------------------------------------------------ geometry helpers
def coverage(vertices, points, tris):
    """Same test as BlanketJacoEnv.covered, vectorised, on given vertex positions."""
    aa, bb, cc = np.moveaxis(vertices[tris], 1, 0)
    x = points[:, None, :2] - aa[None, :, :2]
    u = bb[:, :2] - aa[:, :2]
    v = cc[:, :2] - aa[:, :2]
    den = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    with np.errstate(divide='ignore', invalid='ignore'):
        b = (x[..., 0] * v[:, 1] - x[..., 1] * v[:, 0]) / den
        c = (u[:, 0] * x[..., 1] - u[:, 1] * x[..., 0]) / den
        top = aa[:, 2] + b * (bb[:, 2] - aa[:, 2]) + c * (cc[:, 2] - aa[:, 2])
    inside = (np.abs(den) > 1e-12) & (b >= 0) & (c >= 0) & (b + c <= 1)
    return np.any(inside & (top > points[:, None, 2] - COVER_TOL), axis=1)


class MotionModel:
    """Observed-motion model: a vertex at xy distance r from the grasped vertex moves by
    gain * exp(-r^2 / (2 reach^2)) times the commanded xy pull. Fitted to one observed pull."""

    def __init__(self, gain, reach, fit_rmse, static_rmse):
        self.gain, self.reach, self.fit_rmse, self.static_rmse = gain, reach, fit_rmse, static_rmse

    @classmethod
    def fit(cls, v_before, v_after, grasp_xy, pull_xy):
        disp = (v_after - v_before)[:, :2]
        r2 = np.sum((v_before[:, :2] - grasp_xy) ** 2, axis=1)
        best = None
        for w in REACH_GRID:
            basis = np.exp(-r2 / (2 * w * w))[:, None] * pull_xy[None, :]
            den = float(np.sum(basis * basis))
            a = float(np.sum(basis * disp) / den) if den > 1e-12 else 0.0
            a = min(max(a, 0.0), 1.5)
            err = float(np.sqrt(np.mean(np.sum((disp - a * basis) ** 2, axis=1))))
            if best is None or err < best[2]:
                best = (a, float(w), err)
        static = float(np.sqrt(np.mean(np.sum(disp ** 2, axis=1))))
        return cls(best[0], best[1], best[2], static)

    def predict(self, v, grasp_xy, pull_xy, points):
        r2 = np.sum((v[:, :2] - grasp_xy) ** 2, axis=1)
        k = self.gain * np.exp(-r2 / (2 * self.reach ** 2))
        out = v.copy()
        out[:, :2] += k[:, None] * pull_xy[None, :]
        # cloth carried over the body rests on it: a moved vertex sits at least 1 cm above the nearest body point
        moved = k * np.linalg.norm(pull_xy) > 0.02
        if moved.any():
            d = np.linalg.norm(out[moved, None, :2] - points[None, :, :2], axis=2)
            near = np.argmin(d, axis=1)
            over = d[np.arange(len(near)), near] < 0.06
            z_floor = points[near, 2] + 0.01
            idx = np.flatnonzero(moved)
            out[idx[over], 2] = np.maximum(out[idx[over], 2], z_floor[over])
        return out


def elbow_xy(env):
    return env.link_position('right_elbow')[:2].copy()


# ------------------------------------------------------------------ controller
class MultiPull(TargetedScript):
    """Run a sequence of grasp/lift/carry/lower/release pulls with Dot's joint controller. After each pull,
    ``next_pull(env)`` may return another (grasp, release) pair in the elbow frame, or None to hold."""

    def __init__(self, first, chooser=None, second=None):
        super().__init__(grasp_offset=first[0], release_offset=first[1], lower=RELEASE_Z)
        self.chooser = chooser
        self.second = second
        self.log = {}

    def _pull_plan(self, env, g, r):
        v = env.vertices()
        gz = v[int(np.argmin(np.linalg.norm(v[:, :2] - g, axis=1))), 2]
        return [('move', np.r_[g, gz + .10], False), ('descend', np.r_[g, gz + .005], False),
                ('grasp', None, True), ('move', np.r_[g, self.lift], True), ('move', np.r_[r, self.lift], True),
                ('move', np.r_[r, self.lower], True), ('release', None, False),
                ('move', np.r_[r, self.lift], False), ('settle', None, False)]

    def reset(self, env):
        self.ik = SiteIK(env.sim.model, env.sim.data, env.tool_tip_site, env.robot.joint_ids)
        self.elbow0 = elbow_xy(env)
        g = self.elbow0 + self.grasp_offset
        r = self.elbow0 + self.release_offset
        self.v_start = env.vertices().copy()
        self.first_xy = (g, r)
        self.plan = self._pull_plan(env, g, r) + [('decide', None, False)]
        self.i, self.stopped, self.grasp, self.steps_in_phase = 0, False, False, 0
        self.pulls_done = 0

    def _decide(self, env):
        self.pulls_done += 1
        nxt = None
        if self.pulls_done == 1:
            nxt = self.chooser(self, env) if self.chooser is not None else self.second
        if nxt is None:
            self.plan.append(('hold', None, False))
        else:
            e = self.elbow0
            self.plan += self._pull_plan(env, e + np.asarray(nxt[0]), e + np.asarray(nxt[1])) + [('decide', None, False)]
            self.log['second_pull'] = [list(nxt[0]), list(nxt[1])]

    def act(self, env, stop_cue):
        """Dot's ScriptedUncover.act loop, plus the 'decide' phase."""
        zero = np.zeros(env.action_robot_len)
        while self.i < len(self.plan):
            kind, target, grasp = self.plan[self.i]
            if kind == 'decide':
                self.i += 1
                self._decide(env)
                continue
            if kind in ('grasp', 'release'):
                self.grasp = grasp
                self.i += 1
                self.steps_in_phase = 0
                return zero, self.grasp
            if kind == 'hold':
                return zero, self.grasp
            if kind == 'settle':
                if self.steps_in_phase >= SETTLE_STEPS:
                    self.i += 1
                    self.steps_in_phase = 0
                    continue
                self.steps_in_phase += 1
                return zero, self.grasp
            tip = env.tool_tip()
            err = target - tip
            reached, limit = (0.03, 10) if kind == 'descend' else (REACHED, 40)
            if np.linalg.norm(err) < reached or self.steps_in_phase > limit:
                self.i += 1
                self.steps_in_phase = 0
                continue
            self.steps_in_phase += 1
            step = err if np.linalg.norm(err) <= MAX_TIP_STEP else err / np.linalg.norm(err) * MAX_TIP_STEP
            return self._joint_action(env, tip + step), self.grasp
        return zero, self.grasp


def replan_chooser(policy, env):
    """Fit the motion model to the first pull, then score every candidate second pull (and no pull)."""
    v0, v1 = policy.v_start, env.vertices().copy()
    g, r = policy.first_xy
    k0 = int(np.argmin(np.linalg.norm(v0[:, :2] - g, axis=1)))
    model = MotionModel.fit(v0, v1, v0[k0, :2], r - g)
    pts = env.body_points()
    t0, o0 = env.target_initial, env.other_initial

    def score(v):
        cov = coverage(v, pts, env.tris)
        t = float((t0 & ~cov).sum() / t0.sum())
        o = float((o0 & ~cov).sum() / o0.sum())
        return t, o, t - 2 * o

    now = score(v1)
    best = (now[2], 0.0, None, now)            # (utility, -length, pull, predicted)
    e = policy.elbow0
    n_ok = 0
    for gg, rr in candidate_pulls():
        gxy = e + np.asarray(gg)
        dist = np.linalg.norm(v1[:, :2] - gxy, axis=1)
        k = int(np.argmin(dist))
        if dist[k] > MAX_GRASP_GAP:
            continue
        n_ok += 1
        pull = np.asarray(rr) - np.asarray(gg)
        pred = score(model.predict(v1, v1[k, :2], pull, pts))
        key = (pred[2], -float(np.linalg.norm(pull)))
        if key > best[:2]:
            best = (pred[2], key[1], (gg, rr), pred)
    policy.log.update(model=dict(gain=model.gain, reach=model.reach, fit_rmse_m=model.fit_rmse,
                                 static_rmse_m=model.static_rmse),
                      after_first=dict(t=now[0], o=now[1]), candidates_scored=n_ok,
                      predicted=dict(t=best[3][0], o=best[3][1]), chose_stop=best[2] is None)
    return best[2]


def make_policy(name, fixed_second):
    if name == 'one_pull':
        return TargetedScript(grasp_offset=STOCK[0], release_offset=STOCK[1])
    if name == 'fixed_two_pull':
        return MultiPull((FIRST_GRASP, FIRST_RELEASE), second=fixed_second)
    if name == 'replan':
        return MultiPull((FIRST_GRASP, FIRST_RELEASE), chooser=replan_chooser)
    if name == 'first_pull_only':
        return MultiPull((FIRST_GRASP, FIRST_RELEASE))
    raise ValueError(name)


def run_one(job):
    seed, controller, fixed_second = job
    st = time.monotonic()
    env = TargetedBlanketJacoEnv(target='right_forearm')
    try:
        _, info = env.reset(seed=seed)
        fp = hashlib.sha256(np.ascontiguousarray(
            np.concatenate((env.sim.data.qpos, env.vertices().ravel(), env.body_points().ravel()))).tobytes()).hexdigest()
        policy = make_policy(controller, None if fixed_second is None else tuple(map(tuple, fixed_second)))
        policy.reset(env)
        peak = peak_head = 0.0
        grasped = False
        trace = []
        for step in range(N_STEPS):
            action, grasp = policy.act(env, False)
            if not np.isfinite(action).all():
                raise ValueError('non-finite command')
            row = env.blanket_step(action, grasp)
            peak = max(peak, row['robot_person_force'])
            peak_head = max(peak_head, row['head_covered'])
            grasped |= row['grasp']
            if (step + 1) % 20 == 0:
                trace.append([step + 1, round(row['target_exposed'], 3), round(row['unintended_exposed'], 3)])
        t, o, h = row['target_exposed'], row['unintended_exposed'], row['head_covered']
        if controller == 'one_pull':
            distance = math.dist(*STOCK)
        else:
            distance = math.dist(FIRST_GRASP, FIRST_RELEASE)
            sp = getattr(policy, 'log', {}).get('second_pull')
            if sp:
                distance += math.dist(*sp)
        res = dict(seed=seed, controller=controller, t=t, o=o, h=h, peak_head=peak_head,
                   reward=reward(t, o, h, distance),
                   completion=bool(t >= .8 and o <= .1 and peak_head == 0 and peak <= CONTACT_CAP),
                   grasped=grasped, peak_force_n=peak, steps=N_STEPS, reset_sha=fp,
                   target_covered=info['initially_covered_target'], other_covered=info['initially_covered_other'],
                   plan_finished=bool(policy.i < len(policy.plan) and policy.plan[policy.i][0] == 'hold'),
                   log=getattr(policy, 'log', {}), trace=trace, seconds=round(time.monotonic() - st, 1))
        print(json.dumps(res, allow_nan=False), flush=True)
        return res
    except ValueError as exc:      # a scene without covered target points is skipped, and recorded
        res = dict(seed=seed, controller=controller, error=str(exc))
        print(json.dumps(res), flush=True)
        return res
    finally:
        env.close()


def main():
    global RELEASE_Z
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seeds', required=True, help='e.g. 1000-1039 or 100,101')
    p.add_argument('--controllers', default='one_pull,fixed_two_pull,replan')
    p.add_argument('--fixed-second', default=None, help='JSON [[gx,gy],[rx,ry]] elbow frame')
    p.add_argument('--release-z', type=float, default=RELEASE_Z)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('output already exists')
    RELEASE_Z = a.release_z      # read by MultiPull; workers are forked after this
    seeds = []
    for part in a.seeds.split(','):
        lo, _, hi = part.partition('-')
        seeds += list(range(int(lo), int(hi or lo) + 1))
    fixed = json.loads(a.fixed_second) if a.fixed_second else [list(x) for x in FIXED_SECOND]
    jobs = [(s, c, fixed) for s in seeds for c in a.controllers.split(',')]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        results = list(ex.map(run_one, jobs))
    with a.output.open('x') as f:
        json.dump(dict(seeds=seeds, fixed_second=fixed, first_pull=[FIRST_GRASP, FIRST_RELEASE], release_z=RELEASE_Z, settle_steps=SETTLE_STEPS,
                       n_steps=N_STEPS, results=results), f, indent=1, allow_nan=False)


if __name__ == '__main__':
    main()
