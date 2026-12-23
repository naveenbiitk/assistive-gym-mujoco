"""Does a sleeve that hangs over the shoulder stay there? By hand, without a robot (card 404).

    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes python -m tools.let_go.shoulder --people 446000-446035 --workers 2 --out rows.csv                 # the default ways; RESULTS.md also has grip 0.5, 0.6, 0.8
    python -m tools.let_go.shoulder --summarize rows.csv

The script pulls the sleeve up as always. It stops with the held point 4 to 16 cm in front of the shoulder joint. Then the robot is taken away and a hand leads that point on: up, to the top of the shoulder,
down, and lets go. The ways:
    stop              the hand lets go where the script stopped
    over 3            the held point comes to lie on top of the shoulder, 3 cm from the joint towards the neck; on the way the sleeve's opening is turned to the neck, as on a gown that is worn
    over 3 straight   the same without the turn: the opening still looks along the forward arm
    over 3 grip 1.0   with this friction of the cloth on the person, not 0.39
    piece 31 open     with a shoulder piece (piece.py) with 31 g at each end; it comes in when the sleeve lies on the shoulder
    piece 31 collar 2 the same, and the gown is closed behind the neck: the piece's inner edge can move 2 cm further from the neck, no more
Looked at 10 s after letting go, and after the person has raised the arm by 20 degrees and lowered it again. Only people whose sleeve was up in the robot's hand count. The hand goes no further when the cloth
presses on the person with more than 10 N. Two measures, along the upper arm, 0 the elbow, 1 the joint: the middle ring (the task's own rule: 0.6) and the wide end (``edge``: 0.8 is a sleeve that is worn).
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

WAYS = 'stop;over 3;over 6;over 9;over 6 straight;over 6 grip 1.0;piece 31 open;piece 31 collar 2'
FIELDS = ('person', 'robot', 'cond', 'gender', 'way', 'slope', 'held', 'peak_n', 'in_front', 'path_cm', 'cut', 'lead_n', 'place', 'edge', 'inside', 'at_10s', 'edge_10s', 'inside_10s', 'there', 'back', 'edge_back', 'rest_n',
          'move_n', 'seconds', 'error')
SPEED, ABOVE, INNER, MOST = 0.05, 0.04, 0.12, 10.0                       # m/s of the led point; m over the shoulder on the way; m from the joint towards the neck where the arm's line begins; N
PLACE, EDGE = 0.6, 0.8


def up(sleeve, x, to_neck, tip, ring):
    """How far up this ring is: 0 to 1 along the upper arm, above 1 when it is over the shoulder; 0 when the arm does not go through it. ``x``: places of shoulder, elbow, wrist."""
    from tools.dressing_path.ring import through
    s, e, w = x
    n = sleeve.N_AROUND
    net, at = through(sleeve.positions().reshape(-1, 3)[ring * n:(ring + 1) * n], np.array([s + INNER * to_neck, s, e, w, w + tip * (w - e) / np.linalg.norm(w - e)]))
    got = [1 + (1 - t) * INNER / np.linalg.norm(s - e) if k == 0 else 1 - t for k, t in at if k < 2]
    return float(np.mean(got)) if net and got else 0.0


def surface(m, d, x, y):
    """Height of the person's body here (without the head), m; -9: nothing."""
    import mujoco
    best, at, down = -9.0, np.array([x, y, 2.5]), np.array([0, 0, -1.0])
    for g in range(m.ngeom):
        name = m.body(int(m.geom_bodyid[g])).name
        if m.geom_contype[g] & 4 and name.startswith('human/') and not name.endswith('head'):
            r = mujoco.mj_rayMesh(m, d, g, at, down, None) if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH else mujoco.mju_rayGeom(d.geom_xpos[g], d.geom_xmat[g], m.geom_size[g], at, down, int(m.geom_type[g]), None)
            best = max(best, 2.5 - r) if r >= 0 else best
    return best


def about_up(a):
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


class Scene:
    """The person and the cloth without the robot, and what is asked of them."""

    def __init__(self, second, person, tip):
        from assistive_mujoco.envs.agents.sleeve import Sleeve
        from tools.let_go.moves import Person
        from tools.let_go.piece import flex
        from tools.let_go.run import Shim
        self.second, self.M, self.D, self.tip = second, second.model, second.data, tip
        self.sleeve = Sleeve()
        self.sleeve.bind(Shim(model=self.M, data=self.D))
        a = self.M.flex_vertadr[flex(self.M, 'cloth/sleeve')]
        self.sleeve.positions = lambda: self.D.flexvert_xpos[a:a + len(self.sleeve.vertices)]
        self.ids = [self.M.body('human/left_' + k).id for k in ('upperarm', 'forearm', 'hand')]
        self.joint, neck = self.D.xpos[self.ids[0]].copy(), self.D.xpos[self.M.body('human/neck').id]
        level = np.array([*(neck - self.joint)[:2], 0.0])
        self.to_neck = level / np.linalg.norm(level)
        self.hand = self.M.body_mocapid[self.M.body('cloth/anchor').id]
        self.holds = [self.M.equality('cloth/hold%d' % k).id for k in self.sleeve.held]
        b = self.M.body('cloth/anchor').id
        for e, v in zip(self.holds, self.held()):                        # the gym ties them 1 m to the side of both (MuJoCo's default), which only shows when the hand turns
            self.M.eq_data[e, :3], self.M.eq_data[e, 3:6] = 0, self.D.xmat[b].reshape(3, 3).T @ (v - self.D.xpos[b])
        who = Person(second, person, False, 'left')
        self.still, self.arm = who.path('still'), who.path('arm')

    def held(self):
        return self.sleeve.positions()[list(self.sleeve.held)].copy()                                    # points 11, 0, 1

    def look(self, ring):
        return up(self.sleeve, self.D.xpos[self.ids], self.to_neck, self.tip, ring)

    def seen(self, after):
        return {'at' + after if after == '_10s' else after or 'place': self.look(self.sleeve.RING), 'edge' + ('_back' if after == 'back' else after): self.look(0)}

    def inside(self):
        return 100 * float((self.held()[1] - self.joint) @ self.to_neck)

    def lay(self, inside, turned):
        """Leads the held points to the top of the shoulder. -> what the hand did."""
        from tools.let_go.run import cloth_on_person
        import mujoco
        M, D, dt = self.M, self.D, 0.02
        a0, h0 = D.mocap_pos[self.hand].copy(), self.held()
        top0, wide = h0[1].copy(), np.array([0.0, 1.0, 0.0])            # the wide end looks along +y of the world until the hand turns
        angle = float(np.arctan2(np.cross(wide, self.to_neck)[2], wide @ self.to_neck)) if turned else 0.0
        rest = lambda q, a: max(surface(M, D, *(q + about_up(a) @ (h - top0))[:2]) - (h - top0)[2] for h in h0) + self.sleeve.RADIUS + 0.002                        # noqa: E731
        goal = self.joint + inside / 100 * self.to_neck
        goal[2] = 0.0
        flat = lambda k: top0 * [1, 1, 0] + k * (goal - top0 * [1, 1, 0])                                 # noqa: E731
        high = max(top0[2], max(rest(flat(k), k * angle) for k in np.linspace(0, 1, 15)) + ABOVE)
        out = dict(in_front=100 * float(np.linalg.norm((top0 - self.joint)[:2] - ((top0 - self.joint) @ self.to_neck) * self.to_neck[:2])), path_cm=100 * float(np.linalg.norm(goal - top0 * [1, 1, 0])), lead_n=0.0)

        def go(at, a):
            R, q = about_up(a), np.zeros(4)
            D.mocap_pos[self.hand] = at + R @ (a0 - top0)
            mujoco.mju_axisAngle2Quat(q, np.array([0, 0, 1.0]), a)
            D.mocap_quat[self.hand] = q
            self.second.lead(self.still, dt)
            now = cloth_on_person(self.second)
            out['lead_n'] = max(out['lead_n'], now)
            return now <= MOST
        z, share = top0[2], 0.0
        for z in np.linspace(z, high, max(2, round((high - z) / SPEED / dt)))[1:]:
            if not go(np.array([*top0[:2], z]), 0.0):
                break
        for share in np.linspace(0, 1, max(2, round(out['path_cm'] / 100 / SPEED / dt), round(abs(angle) / 1.0 / dt)))[1:]:                  # turns with at most 1 rad/s
            if not go(flat(share) + [0, 0, z], share * angle):
                break
        out['cut'] = (1 - share) * out['path_cm']
        low = max(rest(flat(share), share * angle), z - 0.20)
        for z in np.linspace(z, low, max(2, round((z - low) / SPEED / dt)))[1:]:
            go(flat(share) + [0, 0, z], share * angle)
        self.second.lead(self.still, 1.0)
        return out

    def let_go(self, more=()):
        from tools.let_go.moves import HELD, SECONDS
        from tools.let_go.run import cloth_on_person
        D, out = self.D, dict(self.seen(''), inside=self.inside())
        D.eq_active[self.holds + list(more)] = False
        self.second.lead(self.still, 10.0)
        out.update(self.seen('_10s'), inside_10s=self.inside(), rest_n=cloth_on_person(self.second), move_n=0.0)
        t1 = D.time
        for k in range(round(SECONDS / 0.1)):
            self.second.lead(lambda x: self.arm(np.asarray(x) - t1), 0.1)
            out['move_n'] = max(out['move_n'], cloth_on_person(self.second))
            if k + 1 == round(HELD / 0.1):
                out['there'] = self.look(self.sleeve.RING)
        return dict(out, **self.seen('back'))


def person_rows(job):
    person, ways = job
    import mujoco
    from assistive_mujoco.envs.human_params import human_params
    from tools.compare import sleeve as task
    from tools.compare.run import ROBOTS, SIX
    from tools.dressing_path.ring import ring_up
    from tools.let_go import piece, second as two
    t0, robot, cond = time.time(), ROBOTS[person % 5], SIX[person // 5 % 6]
    head, out = dict(person=person, robot=robot, cond=cond, error=''), []
    try:
        env, way, _ = task.start(robot, cond, person)
        u = env.unwrapped
        m, d, script, peak = u.sim.model, u.sim.data, task.method('script', u, way, person), 0.0
        while True:
            _, _, term, trunc, info = env.step(np.clip(script.action(), -1, 1))
            peak = max(peak, info['total_force_on_human_newtons'])
            if term or trunc:
                break
        lie = d.xpos[u.shoulder_id] - d.xpos[u.elbow_id]
        head.update(gender=u.gender, held=ring_up(u)[0], peak_n=peak, slope=np.degrees(np.arcsin(lie[2] / np.linalg.norm(lie))))
        if head['held'] < PLACE:
            return [dict(head, way='', seconds=round(time.time() - t0))]
        first = two.Second(m, d, u.compiled_model(u.gender, u.model_variant(u.human_draws)))
    except Exception as x:                                                                               # noqa: BLE001
        from tools.tuned_script import run
        run._ENVS.clear()
        return [dict(head, way='', error='%s: %s' % (type(x).__name__, str(x)[:100]), seconds=round(time.time() - t0))]
    tip, usual = 2 * human_params(u.gender).hand_radius, first.model.flex_friction.copy()
    for w in ways:
        t, row, a = time.time(), dict(head, way=w), w.split()
        try:
            first.back()
            first.data.mocap_pos[:], first.data.mocap_quat[:] = d.mocap_pos[[m.body_mocapid[m.body('cloth/anchor').id]]], [1, 0, 0, 0]
            first.model.flex_friction[:] = usual
            if 'grip' in a:
                first.model.flex_friction[:, 0] = float(a[a.index('grip') + 1])
            mujoco.mj_forward(first.model, first.data)
            s, clamps = Scene(first, person, tip), []
            if a[0] != 'stop':
                row.update(s.lay(float(a[1]) if a[0] == 'over' else 1.0, 'straight' not in a))
            if a[0] == 'piece':
                hand = first.data.mocap_pos[s.hand].copy(), first.data.xmat[first.model.body('cloth/anchor').id].reshape(3, 3).copy()
                then = Scene(two.Second(first.model, first.data, more=piece.add(s.sleeve.AREA_DENSITY, s.sleeve.FRICTION)), person, tip)
                then.D.mocap_quat[:] = first.data.mocap_quat
                clamps = piece.stage(then.second, s.held(), hand, s.to_neck, lambda q: surface(then.M, then.D, *q[:2]), float(a[1]))
                then.second.lead(then.still, 2.0)
                if 'collar' in a:
                    piece.close_collar(then.second, float(a[3]) / 100)
                s = then
            row.update(s.let_go(clamps))
        except Exception as x:                                                                           # noqa: BLE001
            row['error'] = '%s: %s' % (type(x).__name__, str(x)[:100])
        out.append(dict(row, seconds=round(time.time() - t)))
    return [{k: round(float(v), 3) if isinstance(v, (float, np.floating)) else v for k, v in r.items()} for r in out]


def summarize(path):
    with open(path) as f:
        R = list(csv.DictReader(f))
    errors = [r for r in R if r['error']]
    print('%d people, sleeve up in the hand %d, errors %d %s' % (len({r['person'] for r in R}), len({r['person'] for r in R if r['held'] and float(r['held']) >= PLACE}), len(errors), {r['error'] for r in errors} or ''))
    print('| Way | led there | in place: let go | 10 s later | after the arm | worn (wide end): let go | 10 s later | after the arm | middle ring | wide end | held point inside the joint, cm | most force while led, N |\n|' + '---|' * 12)
    for w in dict.fromkeys(r['way'] for r in R if r['way']):
        r = [x for x in R if x['way'] == w and not x['error']]
        if not r:
            continue
        g = lambda x, k: float(x[k] or 0)                                                                # noqa: E731
        yes = lambda least, *k: '%.0f %% (%d of %d)' % (100 * np.mean([all(g(x, j) >= least for j in k) for x in r]), sum(all(g(x, j) >= least for j in k) for x in r), len(r))      # noqa: E731
        f = lambda *k: ' → '.join('%.2f' % np.median([g(x, j) for x in r]) for j in k)                    # noqa: E731
        print('| %s |' % ' | '.join([w, '%d of %d' % (sum(g(x, 'cut') < 0.5 for x in r), len(r)), yes(PLACE, 'place'), yes(PLACE, 'at_10s'), yes(PLACE, 'at_10s', 'there', 'back'), yes(EDGE, 'edge'), yes(EDGE, 'edge_10s'),
                                     yes(EDGE, 'edge_10s', 'edge_back'), f('place', 'at_10s', 'back'), f('edge', 'edge_10s', 'edge_back'), f('inside', 'inside_10s'), '%s, at most %.1f' % (f('lead_n'), max(g(x, 'lead_n') for x in r))]))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--ways', default=WAYS)
    a.add_argument('--workers', type=int, default=2)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    lo, hi = map(int, a.people.split('-'))
    assert hi < 500000 or lo > 500299, 'these people are locked for the final test'
    jobs = sorted(((p, a.ways.split(';')) for p in range(lo, hi + 1)), key=lambda j: (j[0] % 5, j[0] // 5 % 6))
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for rows in pool.imap_unordered(person_rows, jobs):
            w.writerows({k: v for k, v in r.items() if k in FIELDS} for r in rows)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
