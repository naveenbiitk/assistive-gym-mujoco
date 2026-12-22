"""Two ideal grips fold the blanket off the right forearm; the present one-arm script and no touch on the same scenes.

    python tools/blanket_two_grips/two_grips.py run --seeds 9000-9007 --methods none,script,two --workers 4 --out rows.csv
    python tools/blanket_two_grips/two_grips.py search --seeds 9030-9037 --workers 4 --out search.csv

The idea of two neighbouring grips over the forearm, moved together, is Dot's (dot-tasks PR 72, 2026-12-21); this code is new.
The grips are two points without a body: each holds one blanket point by a connect constraint and moves at most SPEED.
They are not a robot, and the force they can pull with has no limit. In the two-grip and no-touch runs the robot holds still.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from math import comb
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools/blanket_benchmark'), str(ROOT)]

import mujoco
import numpy as np

SPEED = 0.15               # m/s: the grips' highest speed (the script's tool is told up to 0.4 m/s)
CLEAR = 0.03               # m above the blanket when letting go
PAUSE = 10                 # control steps (1 s) held there first, so that the blanket has come to rest
# In the forearm's frame, m: a = upper grip beyond the elbow toward the hand, b = lower grip beyond the wrist, side = both grips
# outward of the arm's line; across, along = the common carry, toward the body's middle and toward the hand; height = above the elbow
NAMES = ('a', 'b', 'side', 'across', 'along', 'height')
START = (0.00, 0.08, 0.13, 0.35, 0.00, 0.16)                              # the best of a few tries by hand on scenes 9000 and 9001
SPREAD = (0.05, 0.05, 0.04, 0.07, 0.06, 0.06)
LOW, HIGH = (-0.25, -0.15, -0.03, 0.15, -0.15, 0.10), (0.12, 0.18, 0.18, 0.55, 0.40, 0.40)
FIELDS = ('method seed gender impairment target rest head robot_n success cloth_n cloth_n_rest arm_n arm_n_rest grip_n lost_parts scene seconds error').split()
_E = {}
# How the fold ends (card 287). Each: extra carry across before lowering (m), extra carry across while lowering (m),
# lowering speed (m/s, None = SPEED), the order of letting go (grip 0 at the elbow, 1 at the wrist) with the control steps held
# after each. 'two' is the ending of card 264.
ENDINGS = {
    'two': dict(extra=0.0, glide=0.0, lower=None, release=(((0, 1), 0),)),
    'far8': dict(extra=0.08, glide=0.0, lower=None, release=(((0, 1), 0),)),                 # carry 8 cm further
    'glide8': dict(extra=0.0, glide=0.08, lower=None, release=(((0, 1), 0),)),               # 8 cm further while lowering
    'wrist_first': dict(extra=0.0, glide=0.0, lower=None, release=(((1,), 15), ((0,), 0))),   # the wrist grip 1.5 s before the elbow grip
    'elbow_first': dict(extra=0.0, glide=0.0, lower=None, release=(((0,), 15), ((1,), 0))),   # the elbow grip 1.5 s before the wrist grip
    'wrist_first3': dict(extra=0.0, glide=0.0, lower=None, release=(((1,), 30), ((0,), 0))),  # the wrist grip 3 s before the elbow grip
    'slow': dict(extra=0.0, glide=0.0, lower=0.03, release=(((0, 1), 0),)),                  # lower at 3 cm/s instead of 15
}
# Card 290: the way down. down='below': each grip goes down to `clear` m above the blanket straight below its own end point
# (the highest start position of the blanket within 4.5 cm, or if none so near, the mean of the nearest three weighted by
# 1/distance), not above the highest blanket within 10 cm. arc (m): the edge also moves this far inward while it sinks, on a
# quarter ellipse (first mostly down, at the bottom mostly inward), in ARC_STEPS pieces; no piece goes below `clear` above the
# blanket under it.
ARC_STEPS = 6
ENDINGS.update({
    'low3': dict(ENDINGS['two'], down='below', clear=0.03),                 # (a)
    'low15': dict(ENDINGS['two'], down='below', clear=0.015),               # (b)
    'arc6': dict(ENDINGS['two'], down='below', clear=0.03, arc=0.06),       # (c) 6 cm inward while sinking
    'arc6_a5': dict(ENDINGS['two'], down='below', clear=0.03, arc=0.06, da=0.05),  # as arc6, elbow grip 5 cm further toward the hand
})


def make_env(scene='task'):
    import assistive_mujoco  # noqa: F401
    from assistive_mujoco.envs import blanket_uncover as B
    from assistive_mujoco.envs.blanket_uncover_envs import BlanketUncoverJacoEnv

    class TwoGripScene(BlanketUncoverJacoEnv):
        """The registered task with two free grips added; unused, they change nothing."""

        @classmethod
        def add_targets(cls, spec, gender):
            super().add_targets(spec, gender)
            for i in (0, 1):
                b = spec.worldbody.add_body(name='grip_%d' % i, mocap=True, pos=[0, 0, 3 + i])
                b.add_site(name='grip_%d' % i, size=[0.02, 0, 0], rgba=[0.9, 0.2, 0.1, 1])
                spec.add_equality(type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='grip_%d' % i,
                                  name2=B.PREFIX + 'blanket_0', active=False, name='free_grip_%d' % i)

        def _resolve_ids(self):
            super()._resolve_ids()
            m = self.sim.model
            name = lambda kind, n: mujoco.mj_name2id(m, kind, n)                                    # noqa: E731
            self.grip_eq = [name(mujoco.mjtObj.mjOBJ_EQUALITY, 'free_grip_%d' % i) for i in (0, 1)]
            self.grip_mocap = [m.body_mocapid[name(mujoco.mjtObj.mjOBJ_BODY, 'grip_%d' % i)] for i in (0, 1)]
            self.is_person = np.isin(np.arange(m.ngeom), list(self.human_geoms))
            part = [(mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(b)) or '').split('/')[-1] for b in m.geom_bodyid]
            self.is_arm = self.is_person & np.isin(part, ('right_forearm', 'right_hand'))

        def reset(self, **kw):
            out = super().reset(**kw)
            self.sim.data.eq_active[self.grip_eq] = 0
            self.goal, self.peak, self.speed = None, np.zeros(3), SPEED
            self.sim.substep_hooks.append(self.after_substep)
            return out

        def hold(self, vertices):
            m, d = self.sim.model, self.sim.data
            for eq, mo, k in zip(self.grip_eq, self.grip_mocap, vertices):
                m.eq_obj2id[eq] = self.vert_bodies[k]
                m.eq_data[eq, :6] = 0.0
                d.mocap_pos[mo] = self.vertices()[k]
                d.eq_active[eq] = 1
            self.goal = d.mocap_pos[self.grip_mocap].copy()

        def let_go(self, grips=(0, 1)):
            for i in grips:
                self.sim.data.eq_active[self.grip_eq[i]] = 0
            if not self.sim.data.eq_active[self.grip_eq].any():
                self.goal = None

        def after_substep(self):
            d = self.sim.data
            grip = 0.0
            if self.goal is not None:
                rows = (d.efc_type[:d.nefc] == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & np.isin(d.efc_id[:d.nefc], self.grip_eq)
                f = d.efc_force[:d.nefc][rows]
                grip = float(np.linalg.norm(f.reshape(-1, 3), axis=1).max()) if len(f) else 0.0
                step = self.goal - d.mocap_pos[self.grip_mocap]          # both have the same step to go, so they move together
                far = np.linalg.norm(step, axis=1).max()
                d.mocap_pos[self.grip_mocap] += step * min(1.0, self.speed * self.sim.model.opt.timestep / max(far, 1e-9))
            self.peak = np.maximum(self.peak, [*self.cloth_force(), grip])

        def cloth_force(self):
            """Normal force of the blanket on the person and on the right forearm with the hand, summed over the contacts, N."""
            d = self.sim.data
            c = d.contact
            g = c.geom.max(axis=1)                                        # the flex side holds -1
            use = (c.flex.max(axis=1) == self.flex_id) & (c.efc_address >= 0) & self.is_person[g]
            # condim 3, pyramidal cone: the normal force is the sum of the contact's four edge forces
            f = d.efc_force[c.efc_address[use][:, None] + np.arange(4)].sum(axis=1) if use.any() else np.zeros(0)
            return float(f.sum()), float(f[self.is_arm[g[use]]].sum())
    if scene == 'task':
        return TwoGripScene()
    from scene_check import SCENES                                       # a scene tried before the task was changed
    return type('TwoGripScene_' + scene, (TwoGripScene,), dict(zip(('CLOTH', 'PLACE'), SCENES[scene]), __module__=__name__))()


class Fold:
    """Hold two blanket points, lift, carry across, lower, let go (in the order of the ending)."""

    def __init__(self, env, params, ending='two'):
        p, e = dict(zip(NAMES, params)), ENDINGS[ending]
        p['a'] += e.get('da', 0.0)                                       # card 290: where the elbow-side grip takes hold
        elbow, wrist = env.link_position('right_elbow'), env.link_position('right_wrist')
        u = (wrist - elbow)[:2] / np.linalg.norm((wrist - elbow)[:2])
        n = np.array([-u[1], u[0]])                                      # the arm points down the bed (-y): n points to +x, the body's middle
        v = env.vertices()
        spots = [elbow[:2] + p['a'] * u - p['side'] * n, wrist[:2] + p['b'] * u - p['side'] * n]
        self.k = [int(np.argmin(np.linalg.norm(v[:, :2] - s, axis=1))) for s in spots]
        carry = np.r_[(p['across'] + e['extra'] + e['glide']) * n + p['along'] * u, 0.0]      # to the end of the carry
        glide = np.r_[e['glide'] * n, 0.0]                               # the part of it made while lowering
        env.hold(self.k)
        at = env.goal.copy()
        # a point has no body: without this it would push the blanket into the person's side. Highest blanket near the end points:
        near = np.linalg.norm(v[:, None, :2] - (at + carry)[None, :, :2], axis=2).min(axis=1) < 0.10
        clear = v[near, 2].max() + CLEAR if near.any() else elbow[2]
        lift = np.array([0, 0, max(elbow[2] + p['height'], clear) - at[:, 2].min()])        # the same for both
        drop = np.array([0, 0, max(elbow[2] + p['height'], clear) - clear])
        up = at + lift
        over = up + carry - glide
        low = over + glide - drop
        self.way, self.wait, self.lower = [up, over, low], PAUSE, e['lower']
        if e.get('down') == 'below':
            self.way = [up, over] + self.way_down(v, over, n, e)
        self.release = [list(r) for r in e['release']]

    @staticmethod
    def floor(v, xy):
        """Height of the blanket (start position) straight below the point xy."""
        d = np.linalg.norm(v[:, :2] - xy, axis=1)
        if (d < 0.045).any():
            return float(v[d < 0.045, 2].max())
        i = np.argsort(d)[:3]
        w = 1 / np.maximum(d[i], 1e-3)
        return float((v[i, 2] * w).sum() / w.sum())

    def way_down(self, v, over, n, e):
        clr, arc = e.get('clear', CLEAR), e.get('arc', 0.0)
        K = ARC_STEPS if arc else 1
        end = over + np.r_[arc * n, 0.0]
        z_end = np.array([self.floor(v, p[:2]) + clr for p in end])
        way = []
        for j in range(1, K + 1):
            th = 0.5 * np.pi * j / K
            p = over + np.r_[arc * (1 - np.cos(th)) * n, 0.0] if arc else over.copy()
            frac = np.sin(th) if arc else 1.0
            p[:, 2] = over[:, 2] - frac * (over[:, 2] - z_end)
            p[:, 2] = np.maximum(p[:, 2], [self.floor(v, q[:2]) + clr for q in p])
            way.append(p)
        return way

    def act(self, env):
        if env.goal is None or not np.allclose(env.sim.data.mocap_pos[env.grip_mocap], env.goal, atol=1e-4):
            return
        if self.way:
            env.goal = self.way.pop(0)
            if not self.way and self.lower:
                env.speed = self.lower
        elif self.wait:
            self.wait -= 1
        elif self.release:
            grips, self.wait = self.release.pop(0)
            env.let_go(grips)


def episode(job, frame=None):
    method, params, seed, steps = job[:4]
    ending = job[4] if len(job) > 4 else 'two'
    t0 = time.time()
    try:
        if 'env' not in _E:
            _E['env'] = make_env()
        env = _E['env']
        env.EPISODE_STEPS = steps
        env.reset(seed=seed)
        d = env.sim.data
        scene = hashlib.sha256(np.concatenate((d.qpos, env.vertices().ravel(), env.body_points().ravel())).round(9).tobytes()).hexdigest()[:10]
        rest_force, head = env.cloth_force(), 0.0
        still, script, fold = np.r_[np.zeros(env.action_robot_len), -1.0], None, None
        if method == 'script':
            from one_arm_path import OLD, policy
            script = policy(env, OLD)
        elif params is not None:
            fold = Fold(env, params, ending)
        while True:
            a = still
            if script:
                move, g = script.act(env, False)
                a = np.r_[move, 1.0 if g else -1.0]
            if fold:
                fold.act(env)
            _, _, _, end, info = env.step(a)
            head = max(head, info['head_covered'])
            if frame:
                frame(env)
            if end:
                break
        lost = env.point_parts[env.other_initial & ~env.covered()]
        parts = ' '.join('%s:%d' % (k, n) for k, n in zip(*np.unique(lost, return_counts=True)))
        ok = bool(info['task_success'] and head == 0 and env.goal is None)
        return (method, seed, env.gender, env.impairment, round(info['target_exposed'], 3), round(info['unintended_exposed'], 3), round(head, 2), round(info['peak_force'], 2), int(ok),
                *np.round([env.peak[0], rest_force[0], env.peak[1], rest_force[1], env.peak[2]], 2), parts, scene, round(time.time() - t0), '')
    except Exception as e:                                                # noqa: BLE001 - an episode that fails is a failed episode, with its reason in the row
        _E.pop('env', None)
        return (method, seed, '', '', 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, '', '', round(time.time() - t0), '%s: %s' % (type(e).__name__, str(e)[:80]))


def score(r):
    """Half for the whole goal, half for: target less twice the rest beyond 5 %, a covered head and 0.04 per 10 N of the blanket's
    peak force on the person above 20 N (at most 0.4)."""
    return 0.5 * r['success'] + 0.5 * (r['target'] - 2 * max(r['rest'] - 0.05, 0) - r['head'] - min(0.004 * max(float(r['cloth_n']) - 20, 0), 0.4))


def sign_test(better, worse):
    n = better + worse
    return min(1.0, 2 * sum(comb(n, i) for i in range(max(better, worse), n + 1)) / 2 ** n) if n else 1.0


def table(rows):
    print('| method | scenes | target | rest | target >= 80 % | rest <= 10 % | head covered | robot > 1 N | whole goal | cloth on person, peak N median (max) | at rest N | on forearm, peak N median (max) | grip N max |')
    print('|---|' + '---:|' * 12)
    for k in dict.fromkeys(r['method'] for r in rows):
        v = [r for r in rows if r['method'] == k]
        c = lambda n: np.array([r[n] for r in v], dtype=float)                                          # noqa: E731
        print('| %s | %d | %.2f | %.3f | %d | %d | %d | %d | **%d** | %.1f (%.1f) | %.1f | %.1f (%.1f) | %.1f |' % (k, len(v), c('target').mean(), c('rest').mean(), (c('target') >= .8).sum(), (c('rest') <= .1).sum(),
              (c('head') > 0).sum(), (c('robot_n') > 1).sum(), c('success').sum(), np.median(c('cloth_n')), c('cloth_n').max(), np.median(c('cloth_n_rest')), np.median(c('arm_n')), c('arm_n').max(), c('grip_n').max()))
    print('errors %d; different start scenes %d of %d seeds' % (sum(bool(r['error']) for r in rows), len({r['scene'] for r in rows}), len({r['seed'] for r in rows})))
    won = {k: {r['seed']: r['success'] for r in rows if r['method'] == k} for k in ('two', 'script')}
    if won['two'] and won['script']:
        d = [won['two'][s] - won['script'][s] for s in won['two']]
        print('two grips against the script: better in %d scenes, worse in %d, sign test p = %.4f' % (d.count(1), d.count(-1), sign_test(d.count(1), d.count(-1))), flush=True)


def search(go, S, rounds, population, out):
    """Cross-entropy method: draw paths around the mean, keep the best third, move there. The draws are seeded."""
    rng, mean, sd, seen = np.random.default_rng(0), np.array(START), np.array(SPREAD), {}
    for g in range(rounds):
        pop = [mean] + [np.clip(rng.normal(mean, sd), LOW, HIGH) for _ in range(population - 1)]
        pop = {'g%d_%d' % (g, i): [round(float(x), 4) for x in p] for i, p in enumerate(pop)}
        rows = go([(k, tuple(p), s, 130) for s in S for k, p in pop.items()])
        val = {k: float(np.mean([score(r) for r in rows if r['method'] == k])) for k in pop}
        seen.update({k: dict(score=round(val[k], 3), success=sum(r['success'] for r in rows if r['method'] == k), params=p) for k, p in pop.items()})
        top = sorted(pop, key=lambda k: -val[k])[:max(population // 3, 2)]
        print(time.strftime('%H:%M:%S'), 'round', g, [(k, seen[k]['score'], seen[k]['success']) for k in top], 'mean path', round(val['g%d_0' % g], 3), flush=True)
        e = np.array([pop[k] for k in top])
        mean, sd = e.mean(0), np.maximum(e.std(0), np.array(SPREAD) * 0.2)
        Path(out).with_suffix('.json').write_text(json.dumps(dict(names=NAMES, seeds=S, mean=[round(float(x), 4) for x in mean], paths=dict(sorted(seen.items(), key=lambda x: -x[1]['score']))), indent=1))


def main():
    from scene_check import seeds
    a = argparse.ArgumentParser()
    a.add_argument('what', choices=('run', 'search'))
    a.add_argument('--seeds', required=True)
    a.add_argument('--methods', default='none,script,two', help='none, script, two, names of paths in --path or endings in ENDINGS')
    a.add_argument('--path', default=str(Path(__file__).with_name('path.json')), help='JSON file with "paths": name -> {"params": [...]}')
    a.add_argument('--rounds', type=int, default=4)
    a.add_argument('--population', type=int, default=12)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    S = seeds(a.seeds)
    with open(a.out, 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        w.writerow(FIELDS)

        def go(jobs):
            rows = []
            for r in as_completed([ex.submit(episode, j) for j in jobs]):
                rows.append(dict(zip(FIELDS, r.result())))
                w.writerow(r.result())
                f.flush()
            return rows
        if a.what == 'search':
            return search(go, S, a.rounds, a.population, a.out)
        M = a.methods.split(',')
        paths = json.loads(Path(a.path).read_text())['paths'] if set(M) - {'none', 'script'} else {}
        # a method is a path in --path (ended as 'two'), an ending of ENDINGS (on the path 'two'), or none / script
        job = lambda m, s: (m, tuple(paths[m if m in paths else 'two']['params']), s, 250, m if m in ENDINGS else 'two') if m in paths or m in ENDINGS else (m, None, s, 250)  # noqa: E731
        rows = go([job(m, s) for s in S for m in M])
        table(sorted(rows, key=lambda r: M.index(r['method'])))


if __name__ == '__main__':
    main()
