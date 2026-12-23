"""Other starting postures for the robot in the same scene (card 350).

    python -m tools.dressing_path.starts ceiling --scenes FILE.csv --tries 12 --workers 4 --out rows.csv

The scene takes the first posture that reaches the start and is clear of the person. It does not look at the path that follows.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.tuned_script import run as script                                                             # noqa: E402

WAY = 'hand|thread=0.08|by_length=1'
FIELDS = ('robot', 'cond', 'person', 'start', 'up', 'peak_n', 'cloth_n', 'robot_n', 'steps', 'error', 'joints')


def other_start(u, person, number, others=()):
    """From now on this scene starts with its ``number``-th other posture (0: the scene's own). The person and everything else stay the
    same: the scene's own draw is made first, so its random numbers go on as before."""
    if not hasattr(u, 'own_init_robot_pose'):
        u.own_init_robot_pose = u.init_robot_pose

    def init(*a, **kw):
        u.own_init_robot_pose(*a, **kw)
        u.starts = {0: u.sim.data.qpos[u.robot_qadr].copy()}
        for k in others:                                                # the other postures, for ``look_along``; the scene's own comes back after them
            own, u.np_random = u.np_random, np.random.default_rng([350, person, k])
            try:
                u.own_init_robot_pose(*a, **kw)
                u.starts[k] = u.sim.data.qpos[u.robot_qadr].copy()
            except script_errors():
                pass
            finally:
                u.np_random = own
        if len(others):
            u.sim.data.qpos[u.robot_qadr] = u.starts[0]
            mujoco.mj_kinematics(u.sim.model, u.sim.data)
        if number:
            own, u.np_random = u.np_random, np.random.default_rng([350, person, number])
            try:
                u.own_init_robot_pose(*a, **kw)
            finally:
                u.np_random = own
        u.started_at = u.sim.data.qpos[u.robot_qadr].copy()
    u.init_robot_pose = init


def script_errors():
    from assistive_mujoco.envs.agents.robot import InitialPoseError
    return InitialPoseError


def options_of(way):
    return dict((k, float(v)) for k, v in (m.split('=') for m in str(way).split('|')[1:]))


class Rigid:
    """The sleeve as the robot sees it hanging at the start, as if it were stiff: it goes where the hand goes."""

    def __init__(self, sleeve, ee):
        self.N_AROUND, self.N_ALONG, self.LENGTH = sleeve.N_AROUND, sleeve.N_ALONG, sleeve.LENGTH
        self.all, self.two, self.ee = sleeve.positions() - ee, [t - ee for t in sleeve.triangle_points()], ee

    def positions(self):
        return self.all + self.ee

    def triangle_points(self):
        return [t + self.ee for t in self.two]


class Ahead:
    """The scene with joints only: no servos, no cloth, no contacts. The path script runs on it as on the scene itself. The person is where
    the robot was told, ``wrong`` (m) from the real place, as for the path."""

    def __init__(self, u, q):
        import types
        self.u, self.iteration, self.sleeve_state, self.task_success = u, 0, dict(upperarm_in_sleeve=False), 0.0
        d = mujoco.MjData(u.sim.model)
        d.qpos[:] = u.sim.data.qpos
        d.mocap_pos[:], d.mocap_quat[:] = u.sim.data.mocap_pos, u.sim.data.mocap_quat
        self.sleeve = Rigid(u.sleeve, u.sim.data.site_xpos[u.ee_site].copy())
        d.qpos[u.robot_qadr] = q
        self.share = 1.0                                                # how much of the asked movement the joints make in a step; the scene's servos make about 0.3 (card 357)
        self.sim, self.wrong, self.person = types.SimpleNamespace(model=u.sim.model, data=d), np.zeros(3), list(u.human_geoms)
        self.now()

    def __getattr__(self, k):
        return getattr(self.u, k)

    def now(self):
        m, d = self.sim.model, self.sim.data
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)
        d.geom_xpos[self.person] += self.wrong
        self.sleeve.ee = d.site_xpos[self.u.ee_site].copy()

    def go(self, act):
        m, d, u = self.sim.model, self.sim.data, self.u
        j = m.dof_jntid[u.robot_dofadr]
        adr, (lo, hi) = m.jnt_qposadr[j], m.jnt_range[j].T
        q = d.qpos[adr] + self.share * np.clip(act, -1, 1) * u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
        d.qpos[adr] = np.where(m.jnt_limited[j].astype(bool), np.clip(q, lo, hi), q)
        self.iteration += 1
        self.now()

    def clear(self, most=0.15):
        """Smallest distance (m) of the robot's links, without its hand, from the person."""
        m, d, u = self.sim.model, self.sim.data, self.u
        hand, seg, x = m.body_weldid[m.site_bodyid[u.ee_site]], np.zeros(6), most
        H = np.array([g for g in u.human_geoms if m.geom_contype[g] or m.geom_conaffinity[g]])
        for g in u.robot_geoms:
            if m.geom_contype[g] and m.body_weldid[m.geom_bodyid[g]] not in (0, hand):
                for h in H[np.linalg.norm(d.geom_xpos[H] - d.geom_xpos[g], axis=1) < m.geom_rbound[H] + m.geom_rbound[g] + x]:
                    x = min(x, mujoco.mj_geomDistance(m, d, int(g), int(h), x, seg))
        return x


ENOUGH = 0.03                                                            # m: more room than this does not make a posture better
PLACES = np.concatenate([np.eye(3), -np.eye(3)])                         # six directions around the place where the robot believes the person


def look_along(u, q, person, way=WAY, x=script.HAND, every=3, off=None, enough=-1.0):
    """Follows the script's path from posture ``q`` with the joints only. Returns the smallest distance to the person on the way (m) and how
    far the hand fell behind its path at most (m). ``off``: the person stands this far (m) from the believed place, while the path stays
    where the robot plans it. Gives up as soon as the distance is under ``enough``."""
    a = Ahead(u, q)
    t = script.teacher_with(a, x, way, person)
    more = options_of(way)
    a.share = more.get('share', 1.0)
    t.whole = 0.0                                                       # there is no cloth here to look at: the planned path, to its usual end
    t.go_on *= more.get('end', 0.0)                                     # end=1: and the last piece, where the robot goes on because the sleeve is not up yet (card 363)
    a.wrong = np.broadcast_to(t.wrong, (3, 3))[0]
    if more.get('exact'):                                               # for comparison only: knows the person's true place
        a.wrong = np.zeros(3)
    if off is not None:
        a.wrong = a.wrong + off
    a.now()
    clear, behind, move = 1.0, [0.0], t._move

    def watch(err, d):
        behind.append(float(np.linalg.norm(err)))
        return move(err, d)
    t._move = watch
    k = -1
    while k + 1 < (more['until'] + t.late if 'until' in more else 200 if more.get('end') else 175):      # until=160: only as far as the robot goes in the middle case; then the sleeve is up and it stops
        k += 1
        a.go(t.action())
        if k % every == 0:
            clear = min(clear, a.clear())
            if clear < enough:
                break
    return clear, max(behind[60:] or behind)


def best_start(env, person, way, x, tries, options=None):
    """Resets the scene and starts it with the posture that has the most room along the path, of its own and ``tries`` others. Only for a robot
    on a fixed mount: the others choose their place as well, which ``look_along`` does not follow."""
    u = env.unwrapped
    if u.robot.placement != 'wheelchair':
        env.reset(seed=person, options=options)
        return 0
    other_start(u, person, 0, range(1, tries + 1))
    env.reset(seed=person, options=options)
    room = {k: look_along(u, q, person, way, x) for k, q in u.starts.items()}
    order = lambda k: (round(room[k][0], 3), -room[k][1])                                               # noqa: E731
    best, places = max(room, key=order), PLACES[:int(options_of(way).get('worst', 0))] * script.WRONG
    if len(places):                                                     # the smallest room over the believed place and these around it (card 363)
        found = -1.0
        for k in sorted(room, key=order, reverse=True):
            for off in places:
                if round(room[k][0], 3) < round(found, 3):              # another posture is better already
                    break
                room[k] = min(room[k][0], look_along(u, u.starts[k], person, way, x, off=off, enough=found - 0.0006)[0]), room[k][1]
            found = max(found, room[k][0])
        best = max(room, key=order)
    if 'places' in options_of(way):                                     # the room, counted up to ENOUGH, on average over the believed place and these around it; no room counts 0, however deep (card 363)
        some, most = PLACES[:int(options_of(way)['places'])] * script.WRONG, -1.0
        for k in sorted(room, key=order, reverse=True):
            got = [min(max(room[k][0], 0.0), ENOUGH)]
            for off in some:
                if sum(got) + ENOUGH * (len(some) + 1 - len(got)) <= most:                              # cannot be better than the best so far
                    break
                got.append(min(max(look_along(u, u.starts[k], person, way, x, off=off, enough=0.0)[0], 0.0), ENOUGH))
            else:
                if sum(got) > most:
                    best, most = k, sum(got)
    other_start(u, person, best)
    env.reset(seed=person, options=options)
    return best


def one(job):
    robot, cond, person, number, way = job
    u = script.env_of(robot, cond).unwrapped
    other_start(u, person, number)
    r = script.episode((robot, cond, way + '|start=%d' % number, person, script.HAND))
    up, peak, steps, error, cloth, own = r[4:10]
    return robot, cond, person, number, up, peak, cloth, own, steps, error, ' '.join('%.2f' % q for q in getattr(u, 'started_at', ()))


def several(jobs):
    return [one(j) for j in jobs]


def ceiling(a):
    with open(a.scenes) as f:
        scenes = [(r['robot'], r['cond'], int(r['person'])) for r in csv.DictReader(f) if a.way or r['way'] == a.misses and float(r['robot_n']) > 10]
    way = a.way or (WAY if a.misses == 'hand|thread=0.08' else '|'.join(m for m in a.misses.split('|') if not m.startswith('look=')))
    jobs = [[(*s, k, way) for k in range(i, min(i + 5, a.tries + 1))] for i in range(0, a.tries + 1, 5) for s in scenes]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for rows in pool.imap_unordered(several, jobs):
            w.writerows(rows)
            f.flush()
    summarize(a.out)


def good(r):
    return not r['error'] and script.good(float(r['up']), float(r['peak_n']))


def summarize(path):
    with open(path) as f:
        R = list(csv.DictReader(f))
    S = {}
    for r in R:
        S.setdefault((r['robot'], r['person'], r['cond']), []).append(r)
    for s, v in sorted(S.items()):
        own, other = [r for r in v if r['start'] == '0'], [r for r in v if r['start'] != '0']
        print('%-7s %s %-15s own start: %s | others good %d of %d, own arm presses in %d, not up in %d' % (
            *s, 'good' if own and good(own[0]) else 'bad', sum(map(good, other)), len(other), sum(float(r['robot_n']) > 10 for r in other), sum(float(r['up']) < 0.6 for r in other)))
    print('scenes with a start that works: %d of %d' % (sum(any(map(good, v)) for v in S.values()), len(S)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('ceiling', 'summarize'))
    p.add_argument('--scenes')
    p.add_argument('--misses', default='hand|thread=0.08', help='the way in FILE.csv whose own-arm misses are tried again with every posture')
    p.add_argument('--way', help='instead of the misses: every row of FILE.csv (robot, cond, person) with every posture, in this way')
    p.add_argument('--tries', type=int, default=12)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    ceiling(a) if a.what == 'ceiling' else summarize(a.out)


if __name__ == '__main__':
    main()
