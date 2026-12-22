"""One-arm blanket uncovering through the registered task: a two-pull path with free grip and release points.

    python tools/blanket_benchmark/one_arm_path.py run --seeds 8000-8019 --paths noop,old --workers 4 --out rows.csv
    python tools/blanket_benchmark/one_arm_path.py search --seeds 7000-7003 --workers 4 --out search.csv
"""
import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]

import numpy as np

# grip x, y; first release x, y; second release x, y (m from the right elbow, + x over the body); carrying height
OLD = (-0.12, -0.10, 0.09, -0.10, 0.30, -0.10, 1.05)
SPREAD = (0.05, 0.08, 0.10, 0.10, 0.12, 0.12, 0.06)
LOW, HIGH = (-0.25, -0.35, -0.15, -0.40, -0.10, -0.45, 0.95), (0.05, 0.10, 0.30, 0.25, 0.45, 0.35, 1.25)
FIELDS = ('path', 'cloth', 'seed', 'target', 'rest', 'head', 'peak_n', 'success', 'grips', 'lost_parts', 'seconds', 'error')
_E = {}


def env_of(cloth):
    from assistive_mujoco.envs import blanket_uncover as B
    from assistive_mujoco.envs.blanket_uncover_envs import BlanketUncoverJacoEnv
    if cloth not in _E:
        old = {'CLOTH': (B.COUNT, B.SPACING), 'DRAPE': B.DRAPE_SECONDS, 'PLACE': B.CENTER, '__module__': __name__}        # the prototype's
        cls = BlanketUncoverJacoEnv if cloth == 'task' else type('PrototypeBlanketJaco', (BlanketUncoverJacoEnv,), old)
        _E[cloth] = cls()
    return _E[cloth]


def policy(env, params):
    from replan_blanket import MultiPull

    class Path2(MultiPull):
        """replan_blanket's fixed two-pull with the points of ``params``; with OLD it is that script."""

        def __init__(self, p):
            super().__init__(p[2], x2=p[4])
            self.grasp_offset, self.release_offset = np.array(p[:2]), np.array(p[2:4])
            self.second, self.lift = np.array(p[4:6]), p[6]

        def _second_pull(self, env, x2):
            plan = super()._second_pull(env, x2)
            r = self.elbow + self.second
            lo = self._release_z(env, r)
            return [(k, t if t is None or i < 4 else np.array([r[0], r[1], lo if i == 5 else self.lift]), g) for i, (k, t, g) in enumerate(plan)]

    q = Path2(params)
    q.reset(env)
    # the first release's height belongs to its own point
    lo = q._release_z(env, q.elbow + q.release_offset)
    q.plan = [(k, np.array([*(q.elbow + q.release_offset), lo]) if i == 5 else t, g) for i, (k, t, g) in enumerate(q.plan)]
    return q


def episode(job):
    name, params, cloth, seed = job
    t0 = time.time()
    try:
        import assistive_mujoco  # noqa: F401
        env = env_of(cloth)
        env.reset(seed=seed)
        p, grips, was, head = (policy(env, params) if params is not None else None), 0, False, 0.0
        while True:
            a, g = p.act(env, False) if p else (np.zeros(env.action_robot_len), False)
            _, _, _, end, info = env.step(np.r_[a, 1.0 if g else -1.0])
            now, head = env.grasped is not None, max(head, info['head_covered'])
            grips, was = grips + (now and not was), now
            if end:
                break
        lost = env.point_parts[env.other_initial & ~env.covered()]
        parts = ' '.join('%s:%d' % (k, n) for k, n in zip(*np.unique(lost, return_counts=True)))
        return name, cloth, seed, round(info['target_exposed'], 3), round(info['unintended_exposed'], 3), head, round(info['peak_force'], 2), int(info['task_success'] and head == 0), grips, parts, round(time.time() - t0), ''
    except Exception as e:
        _E.pop(cloth, None)
        return name, cloth, seed, 0, 1, 0, 0, 0, 0, '', round(time.time() - t0), '%s: %s' % (type(e).__name__, str(e)[:80])


def seeds(s):
    a, _, b = s.partition('-')
    return list(range(int(a), int(b or a) + 1))


def score(r):
    """Target less twice the rest beyond 5 %, a covered head and force above 1 N."""
    return r[3] - 2 * max(r[4] - 0.05, 0) - r[5] - 0.1 * max(r[6] - 1, 0)


def table(rows):
    print('| path | cloth | scenes | target | rest | target >= 0.8 | rest <= 0.1 | force > 1 N | head | success |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for k in dict.fromkeys((r[0], r[1]) for r in rows):
        v = [r for r in rows if (r[0], r[1]) == k]
        print('| %s | %s | %d | %.2f | %.3f | %d | %d | %d | %d | %d |' % (*k, len(v), np.mean([r[3] for r in v]), np.mean([r[4] for r in v]), sum(r[3] >= .8 for r in v),
              sum(r[4] <= .1 for r in v), sum(r[6] > 1 for r in v), sum(r[5] > 0 for r in v), sum(r[7] for r in v)))
    print('errors', sum(bool(r[-1]) for r in rows), flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('what', choices=('run', 'search'))
    a.add_argument('--seeds', required=True)
    a.add_argument('--paths', default='old', help='noop, old, or a JSON file with "params"')
    a.add_argument('--cloth', default='task', help='task, or prototype')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--generations', type=int, default=8)
    a.add_argument('--population', type=int, default=16)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    S, rows = seeds(a.seeds), []
    known = {}
    if a.what == 'search' and os.path.exists(a.out):      # an interrupted search: the draws are seeded, so its finished episodes are used again
        with open(a.out) as f:
            for r in csv.DictReader(f):
                if None not in r.values():
                    known[r['path'], int(r['seed'])] = (r['path'], r['cloth'], int(r['seed']), float(r['target']), float(r['rest']), float(r['head']), float(r['peak_n']),
                                                        int(r['success']), int(r['grips']), r['lost_parts'], int(r['seconds']), r['error'])
        print('taken over from the interrupted search:', len(known), 'episodes', flush=True)
    with open(a.out, 'a' if known else 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        if not known:
            w.writerow(FIELDS)

        def go(jobs):
            out = [known[j[0], j[3]] for j in jobs if (j[0], j[3]) in known]
            jobs = [j for j in jobs if (j[0], j[3]) not in known]
            for d in as_completed([ex.submit(episode, j) for j in jobs]):
                out.append(d.result())
                w.writerow(out[-1])
                f.flush()
            return out
        if a.what == 'run':
            named = {'noop': None, 'old': OLD}
            jobs = [(Path(p).stem, named[p] if p in named else json.loads(Path(p).read_text())['params'], c, s) for c in a.cloth.split(',') for s in S for p in a.paths.split(',')]
            return table(go(jobs))
        rng, mean, sd, best = np.random.default_rng(0), np.array(OLD), np.array(SPREAD), None
        for g in range(a.generations):
            pop = [np.clip(rng.normal(mean, sd), LOW, HIGH) for _ in range(a.population)] + [mean]
            res = go([('g%d_%d' % (g, i), tuple(p), a.cloth, s) for i, p in enumerate(pop) for s in S])
            val = [np.mean([score(r) for r in res if r[0] == 'g%d_%d' % (g, i)]) for i in range(len(pop))]
            top = np.argsort(val)[::-1][:5]
            i = top[0]
            v = [r for r in res if r[0] == 'g%d_%d' % (g, i)]
            if best is None or val[i] > best['score']:
                best = dict(params=[round(float(x), 4) for x in pop[i]], score=float(val[i]), generation=g, target=float(np.mean([r[3] for r in v])), rest=float(np.mean([r[4] for r in v])), success=sum(r[7] for r in v), seeds=a.seeds, cloth=a.cloth)
                Path(a.out).with_suffix('.json').write_text(json.dumps(best, indent=1))
            print(time.strftime('%H:%M:%S'), 'generation', g, 'best here %.3f' % val[i], 'mean path %.3f' % val[-1], best, flush=True)
            e = np.array([pop[k] for k in top])
            mean, sd = e.mean(0), np.maximum(e.std(0), np.array(SPREAD) * 0.15)


if __name__ == '__main__':
    main()
