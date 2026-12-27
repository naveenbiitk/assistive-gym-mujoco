"""Where should the two arms stand, on which track, and in which posture? (card #369; this is how the numbers in robots.ARMS were found)

python -m tools.limp_arm.place record 1000200-1000215 paths.npz            the ideal hands' ways with practice people, every 0.1 s
python -m tools.limp_arm.place a paths.npz 600 1 found.json [start.json]     ten minutes of search for the first arm (b: the second)

Kinematics only: an arm follows the recorded ways, and what counts is how much of them it reaches within 1 cm and 7 degrees while its links keep 1 cm from the person, the chair
and the floor. Nothing is simulated here; robots.py is the real thing."""
import json
import os
import sys
import time
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                             # noqa: E402
import numpy as np                                                                                        # noqa: E402

from tools.limp_arm import slim                                                                          # noqa: E402
from tools.limp_arm.robots import ARMS, LIMIT, MARGIN, SLIM_ON_FLANGE, TORQUE, Robot, clamp_on_flange, stem_way   # noqa: E402
from tools.limp_arm.scene import TOOL_BIT, Scene, draw                                                   # noqa: E402

POSTURES = [(a, b, 0, c, 0, d, 0) for a in (0, 1.2, -1.2) for b, c, d in ((0.6, -1.6, 0.8), (0.2, -1.9, 1.0), (-0.6, 1.6, -0.8), (1.0, -1.2, 0.6))]


# ----------------------------------------------------------------- the ways
def way(person):
    from tools.limp_arm.hands import Hands
    out, due = [], [0.0]

    def watch(s):
        if s.d.time >= due[0]:
            due[0] = s.d.time + 0.1
            x, X = s.tube_at()
            out.append(np.concatenate([s.d.qpos[s.adr], x, X.ravel(), s.cx, s.cR.ravel(), s.felt_pull]))
    Hands(draw(person), watch=watch).run()
    return person, np.array(out)


# ----------------------------------------------------------------- one arm along them
class Dry(Scene):
    def __init__(self, who, arms, which):
        self.arms, self.which = arms, which
        super().__init__(who, cloth=False)

    def tools(self, spec):
        w, k = self.arms, self.which
        self.cup = slim.cup(float(spec.geom('human/left_hand').size[0]))
        for g in spec.geoms:
            if g.type == mujoco.mjtGeom.mjGEOM_PLANE:
                g.conaffinity |= TOOL_BIT
        self.r = Robot(k, w['base_' + k], w['rest_' + k], *((16, 32) if k == 'a' else (32, 16)), w['track_' + k], int(k == 'b'))
        look = dict(type=mujoco.mjtGeom.mjGEOM_CAPSULE, contype=TOOL_BIT, gap=MARGIN)
        if k == 'a':
            self.r.build(spec, [0, 0, w['long']], SLIM_ON_FLANGE).add_geom(name='rod', fromto=[0, -0.1, 0, 0, -w['long'], 0], size=[0.018, 0, 0], mass=0.45, **look)
        else:
            up = stem_way(w['lean'])
            self.r.build(spec, [0, 0, w['stem']], clamp_on_flange(w['lean'])).add_geom(name='rod', fromto=[*(0.05 * up), *(w['stem'] * up)], size=[0.014, 0, 0], mass=0.35, **look)

    def bind_tools(self):
        self.r.bind(self.m)
        self.r.links |= np.array([self.m.geom(g).name == 'rod' for g in range(self.m.ngeom)] + [False])


def walk(s, P):
    """The arm follows one way: for each moment what it misses (m, rad), the room it has, how far its joints are from their ends, and the share of its torque that the hold takes."""
    m, d, r, w, at, out = s.m, s.d, s.r, s.arms, 10 if s.which == 'a' else 22, []
    d.qpos[r.adr] = r.rest

    def tick(row, n):
        d.qpos[s.adr], x, R = row[:10], row[at:at + 3], row[at + 3:at + 12].reshape(3, 3)
        d.qpos[r.cadr] = r.stand(x - (w['long'] + 0.126) * R[:, 1] if s.which == 'a' else x + R @ stem_way(w['lean']) * (w['stem'] + 0.126))
        for _ in range(n):
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            mujoco.mj_collision(m, d)
            e = r.follow(m, d, x, R, 2.0 * r.clear(m, d, 0.07), 0.5, 0.35)
        return e
    tick(P[0], 60)
    for row in P:
        e = tick(row, 6)
        load = float(np.max(np.abs(r.jacobian(m, d)[:3].T @ row[34:37]) / TORQUE)) if s.which == 'a' else 0.0
        out.append((*e, r.room, float(np.min(1 - np.abs(d.qpos[r.adr]) / LIMIT)), load))
    return np.array(out)


def judge(job):
    which, arms, ways = job
    s, kept = [], []
    for person, P in ways:
        E = walk(Dry(draw(person), arms, which), P)
        ok = float(np.mean((E[:, 0] < 0.01) & (E[:, 1] < 0.12) & (E[:, 2] > 0.01)))
        s.append(ok + 1.2 * min(E[:, 2].min(), 0.05) + 1.25 * min(E[:, 3].min(), 0.12) - 0.1 * max(0.0, E[:, 4].max() - 0.7))
        kept.append(round(ok, 2))
    return float(np.mean(s) + 0.5 * np.min(s)), arms, kept


# ----------------------------------------------------------------- the search
def other(which, rng, c=None, step=1.0):
    """A new place, or one near ``c``."""
    A, n = dict(ARMS), lambda x, by: tuple(np.array(x) + rng.normal(0, by * step, len(x)))
    u = lambda *r: tuple(rng.uniform(lo, hi) for lo, hi in r)                                              # noqa: E731
    if which == 'a':
        A['base_a'] = (0.6, *u((-1.6, -0.7), (0.1, 0.8))) if c is None else (0.6, *n(c['base_a'], 0.08)[1:])
        A['track_a'] = (*u((-0.5, 0.7)), 0.0, 1.1) if c is None else n(c['track_a'], 0.08)
        A['track_a'] = (A['track_a'][0], float(np.clip(A['track_a'][1], 0, 0.4)), float(np.clip(A['track_a'][2], 0.8, 1.3)))
    else:
        A['base_b'] = u((0.85, 1.2), (0.05, 0.05), (0.3, 1.2)) if c is None else tuple(np.maximum(n(c['base_b'], 0.08), [0.85, -0.15, 0.2]))
        A['track_b'] = (*u((-0.6, 0.8)), -0.45, 0.4) if c is None else n(c['track_b'], 0.08)
        A['track_b'] = (A['track_b'][0], float(np.clip(A['track_b'][1], -0.45, 0)), float(np.clip(A['track_b'][2], 0.1, 0.6)))
        A['lean'] = u((-0.2, 1.2), (-0.3, 0.8)) if c is None else tuple(np.clip(n(c['lean'], 0.15), [-0.2, -0.3], [1.2, 0.8]))
        A['stem'] = u((0.2, 0.36))[0] if c is None else float(np.clip(c['stem'] + rng.normal(0, 0.03 * step), 0.18, 0.40))
    A['rest_' + which] = POSTURES[rng.integers(len(POSTURES))] if c is None else n(c['rest_' + which], 0.3)
    return {k: tuple(round(float(x), 3) for x in v) if isinstance(v, tuple) else v for k, v in A.items()}


def main():
    if sys.argv[1] == 'record':
        lo, _, hi = sys.argv[2].partition('-')
        with Pool(4) as pool:
            np.savez(sys.argv[3], **{str(p): P for p, P in pool.imap_unordered(way, range(int(lo), int(hi or lo) + 1))})
        return
    which, paths, seconds, seed, out = sys.argv[1], np.load(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng, t, best = np.random.default_rng(seed), time.time(), []
    old = [A for _, A, _ in json.load(open(sys.argv[6]))][:6] if len(sys.argv) > 6 else []
    ways = [(int(p), paths[p][::12]) for p in rng.permutation(sorted(paths.files))[:6 if old else 3]]
    with Pool(4) as pool:
        while time.time() - t < seconds:
            near = best and (old or time.time() - t > 0.5 * seconds)
            jobs = [(which, other(which, rng, best[rng.integers(min(4, len(best)))][1] if near else None, rng.choice([0.3, 1.0])), ways) for _ in range(16)]
            jobs += [(which, A, ways) for A in old] if not best else []
            best = sorted(best + pool.map(judge, jobs, chunksize=1), key=lambda r: -r[0])[:12]
    json.dump(best, open(out, 'w'))
    for r in best[:3]:
        print(round(r[0], 3), r[2], {k: v for k, v in r[1].items() if k.endswith('_' + which) or which == 'b' and k in ('lean', 'stem')})


if __name__ == '__main__':
    main()
