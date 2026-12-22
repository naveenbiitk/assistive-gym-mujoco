"""Plan in a simulation that is a little wrong, act once in the real scene (card #330).

    python tools/blanket_two_grips/plan_model.py run --seeds 9040-9059 --workers 8 --out rows.csv
    python tools/blanket_two_grips/plan_model.py table rows.csv

World 0 is the real scene: there the robot takes elbow and wrist to be ``ARM`` m from where they are. Worlds 1 to 3 are the robot's own
simulations: arm where the robot takes it to be, but another friction, weight and place of the blanket.
"""
import csv
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import two_grips as T

ARM = 0.02                                    # m, elbow and wrist each in a direction of its own, level
FRICTION, WEIGHT, PLACE = (0.6, 1.4), (0.7, 1.3), 0.02       # factors, and the spread of the blanket's place in m (each of x and y)
WORLDS = 3
SCRIPT = tuple(json.loads(Path(__file__).with_name('path.json').read_text())['paths']['two']['params'])


def library(n=16):
    """The script's path and n - 1 around it, the same for every scene."""
    rng = np.random.default_rng(330)
    return [SCRIPT] + [tuple(np.clip(rng.normal(SCRIPT, T.SPREAD), T.LOW, T.HIGH).round(4)) for _ in range(n - 1)]


def world_env():
    env = T.make_env()

    class World(type(env)):
        world, error = None, None             # what is wrong in this simulation; what is wrong in the robot's idea of the arm

        def reset(self, **kw):
            self.fresh, self.seeing = True, False
            out = super().reset(**kw)
            self.seeing = True
            return out

        def take_step(self, action):
            if self.fresh:                    # after the person was laid down, before the blanket falls
                self.fresh = False
                m = self.sim.model
                if not hasattr(self, 'as_built') or self.as_built[0] is not m:
                    self.as_built = m, m.flex_friction.copy(), m.body_mass.copy(), m.body_pos.copy()
                _, friction, mass, pos = self.as_built
                f, w, dx, dy = self.world or (1.0, 1.0, 0.0, 0.0)
                b = self.vert_bodies
                m.flex_friction[:], m.body_mass[:], m.body_pos[:] = friction, mass, pos
                m.flex_friction[self.flex_id, 0] *= f
                m.body_mass[b] *= w
                m.body_pos[b] += (dx, dy, 0.0)
            return super().take_step(action)

        def link_position(self, link):
            p = super().link_position(link)
            return p + self.error[link] if self.seeing and self.error and link in self.error else p
    env.__class__ = World
    return env


def one(job):
    path, params, seed, world = job
    if type(T._E.get('env')).__name__ != 'World':
        T._E['env'] = world_env()
    env = T._E['env']
    rng = np.random.default_rng([330, seed, world])
    if world:
        env.world, env.error = (rng.uniform(*FRICTION), rng.uniform(*WEIGHT), *rng.normal(0, PLACE, 2)), None
    else:
        turn = rng.uniform(0, 2 * np.pi, 2)
        env.world, env.error = None, {k: ARM * np.array([np.cos(t), np.sin(t), 0.0]) for k, t in zip(('right_elbow', 'right_wrist'), turn)}
    return [path, world, *T.episode(('p%d' % path, params, seed, 130 if world else 250))]


def run(seeds, workers, out):
    from scene_check import seeds as numbers
    jobs = [(i, p, s, w) for s in numbers(seeds) for w in range(WORLDS + 1) for i, p in enumerate(library())]
    with open(out, 'x', newline='') as f, ProcessPoolExecutor(workers) as ex:
        w = csv.writer(f)
        w.writerow(['path', 'world', *T.FIELDS])
        for x in as_completed([ex.submit(one, j) for j in jobs]):
            w.writerow(x.result())
            f.flush()
    table(out)


def table(path):
    rows = list(csv.DictReader(open(path)))
    S, P = sorted({int(r['seed']) for r in rows}), sorted({int(r['path']) for r in rows})
    ok, val = np.full((len(S), WORLDS + 1, len(P)), np.nan), np.full((len(S), WORLDS + 1, len(P)), np.nan)
    for r in rows:
        k = S.index(int(r['seed'])), int(r['world']), P.index(int(r['path']))
        for c in ('target', 'rest', 'head', 'cloth_n'):
            r[c] = float(r[c])
        ok[k], val[k] = int(r['success']), T.score(dict(r, success=int(r['success'])))
    whole = ~np.isnan(ok).any(axis=(1, 2))
    ok, val, S = ok[whole], val[whole], [s for s, w in zip(S, whole) if w]
    n, here = len(S), np.arange(len(S))
    picks = {'script': np.zeros(n, int),
             'one other path for all': np.array([np.argmax(np.delete(val[:, 0], i, 0).mean(0)) for i in here]) if n > 1 else np.zeros(n, int),
             'chosen in 1 simulation': val[:, 1].argmax(1), 'chosen in %d simulations' % WORLDS: val[:, 1:].mean(1).argmax(1),
             'best of all, hindsight': val[:, 0].argmax(1)}
    base = ok[here, 0, picks['script']]
    print('%d whole scenes, errors %d | any of the paths works in %.0f %% of the tries' % (n, sum(bool(r['error']) for r in rows), 100 * ok[:, 0].mean()))
    for name, k in picks.items():
        v = ok[here, 0, k]
        b, w = int((v > base).sum()), int((v < base).sum())
        print('%-26s good %3.0f %% (%d of %d) | against the script: better %d, worse %d, p = %.2g' % (name, 100 * v.mean(), v.sum(), n, b, w, T.sign_test(b, w)))
    a = val[:, 0] - val[:, 0].mean(1, keepdims=True)
    for w in range(1, WORLDS + 1):
        b = val[:, w] - val[:, w].mean(1, keepdims=True)
        print('  simulation %d and the real scene, same scene: correlation of the scores %.2f, same outcome %.0f %%' % (w, (a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum()), 100 * (ok[:, 0] == ok[:, w]).mean()))


if __name__ == '__main__':
    if sys.argv[1] == 'table':
        table(sys.argv[2])
    else:
        import argparse
        a = argparse.ArgumentParser()
        a.add_argument('--seeds', required=True)
        a.add_argument('--workers', type=int, default=8)
        a.add_argument('--out', required=True)
        a = a.parse_args(sys.argv[2:])
        run(a.seeds, a.workers, a.out)
