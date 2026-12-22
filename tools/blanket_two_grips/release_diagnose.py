"""After letting go: how the folded blanket moves back over the forearm (card 287). Development scenes only.

    python tools/blanket_two_grips/release_diagnose.py --seeds 9000-9051 --method two --workers 4 --out rows.csv [--npz dir]

One row per scene: the exposure of target and rest at the last held step, 0.2, 0.5, 1 and 3 s after letting go and at the end;
the blanket points that cover a target point at the end (their grid place and how far and how fast they moved after letting go).
With --npz every control step's blanket points, target points and coverage are kept for a closer look.
"""
import argparse
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import two_grips as T

LATER = (2, 5, 10, 30)            # control steps of 0.1 s: 0.2, 0.5, 1 and 3 s
FIELDS = ('method seed success target rest cloth_n held_steps t_held r_held t_0.2 r_0.2 t_0.5 r_0.5 t_1 r_1 t_3 r_3 t_end r_end '
          'first_cover_s grip_rows cover_rows cover_cols cover_back_cm cover_back_max_cm_s cover_drop_cm flap_rows_under arm_n grip_n lost_parts error').split()


def run(job):
    method, params, seed, steps, npz = job
    ending = method if method in T.ENDINGS else 'two'
    seen = []

    def frame(env):
        v = env.vertices().copy()
        cov = env.covered()
        seen.append((bool(env.sim.data.eq_active[env.grip_eq].any()), *env.exposed, v, env.body_points()[env.target_initial], cov[env.target_initial]))
        if len(seen) == 1:
            nx, ny = env.CLOTH[0]
            m = env.sim.model
            body = list(env.vert_bodies)
            frame.grips = [body.index(m.eq_obj2id[e]) for e in env.grip_eq]
            frame.shape = (nx, ny)
    row = dict(zip(T.FIELDS, T.episode((method, params, seed, steps, ending), frame)))
    held = np.array([s[0] for s in seen])
    n = int(held.sum())                                       # held control steps; letting go happens in step n
    ex = np.array([s[1:3] for s in seen])
    V = np.array([s[3] for s in seen])                        # steps x vertices x 3
    P = np.array([s[4] for s in seen])
    C = np.array([s[5] for s in seen])
    nx, ny = frame.shape
    at = lambda k: ex[min(n - 1 + k, len(ex) - 1)]             # noqa: E731
    out = dict(method=method, seed=seed, success=row['success'], target=row['target'], rest=row['rest'], cloth_n=row['cloth_n'], held_steps=n)
    for name, k in (('held', 0), *zip(('0.2', '0.5', '1', '3'), LATER)):
        out['t_' + name], out['r_' + name] = np.round(at(k), 3)
    out['t_end'], out['r_end'] = np.round(ex[-1], 3)
    out.update({k: row[k] for k in ('arm_n', 'grip_n', 'lost_parts', 'error')})
    out['grip_rows'] = ' '.join('%d,%d' % divmod(k, ny) for k in frame.grips)
    # the first step after letting go at which a target point uncovered while held is covered again
    bare = ~C[n - 1]
    again = np.where((C[n:] & bare).any(axis=1))[0]
    out['first_cover_s'] = round(0.1 * (again[0] + 1), 1) if len(again) else ''
    # which blanket points lie over the target points at the end: vertices within 6 cm in x, y and above the point minus 3 cm
    d = np.linalg.norm(V[-1][:, None, :2] - P[-1][None, :, :2], axis=2)
    over = np.where(((d < 0.06) & (V[-1][:, None, 2] > P[-1][None, :, 2] - 0.03)).any(axis=1))[0]
    if len(over):
        i, j = np.divmod(over, ny)
        out['cover_rows'], out['cover_cols'] = ' '.join(map(str, sorted(set(i)))), ' '.join(map(str, sorted(set(j))))
        move = V[-1, over, :2] - V[n - 1, over, :2]                # how far they moved from the moment of letting go
        out['cover_back_cm'] = round(100 * float(np.linalg.norm(move, axis=1).mean()), 1)
        speed = np.linalg.norm(np.diff(V[n - 1:, over, :2], axis=0), axis=2) / 0.1
        out['cover_back_max_cm_s'] = round(100 * float(speed.max()), 1)
        out['cover_drop_cm'] = round(100 * float((V[n - 1, over, 2] - V[-1, over, 2]).mean()), 1)
        # those that were lying higher than the layer below them while held: the flap (it was folded over, now under?)
        g = np.array(frame.grips)
        out['flap_rows_under'] = int(np.isin(i, np.divmod(g, ny)[0]).sum())
    if npz:
        np.savez_compressed(Path(npz) / ('%s-%d.npz' % (method, seed)), held=held, ex=ex, V=V.astype(np.float32), P=P.astype(np.float32), C=C,
                            grips=np.array(frame.grips), shape=np.array(frame.shape))
    return [out.get(k, '') for k in FIELDS]


def main():
    from scene_check import seeds
    a = argparse.ArgumentParser()
    a.add_argument('--seeds', required=True)
    a.add_argument('--method', default='two')
    a.add_argument('--path', default=str(Path(__file__).with_name('path.json')))
    a.add_argument('--steps', type=int, default=250)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--npz', default='')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    paths = json.loads(Path(a.path).read_text())['paths']
    params = tuple(paths[a.method if a.method in paths else 'two']['params'])
    with open(a.out, 'x', newline='') as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in ex.map(run, [(a.method, params, s, a.steps, a.npz) for s in seeds(a.seeds)]):
            w.writerow(r)
            f.flush()
            print(*r, flush=True)


if __name__ == '__main__':
    main()
