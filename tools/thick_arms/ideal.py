"""Can the sleeve go over a thick bent arm at all? An ideal hand, no robot in the way, told the arm exactly (card 411).

    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes python -m tools.thick_arms.ideal --people "1.6 times thicker:446000-446014" --ways 'script;round' --out rows.csv

'script': the common command's script with an ideal hand. 'round|out=0.03|...': the same until the wide end is past the elbow; then the hand lets go, takes the narrow end,
brings it round the elbow, lets go, takes the wide end again and goes on up the arm.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.blanket_cover.run import people_of                                                            # noqa: E402

FIELDS = ('group', 'way', 'person', 'good', 'share', 'peak_n', 'steps', 'at', 'phase_at', 'round_n', 'cuff_past', 'bend', 'raised', 'gender', 'size_mm', 'seconds', 'error')
ROUND = dict(past=0.06, out=0.03, beyond=0.05, up=0.10, speed=0.10, side='bend', hold=8.0, late=260, friction=0.0, wide=1.0, longer=100, wrong=0.0, thick=1.0)      # thick=1: the rule for thick arms with the turn kept, 2: as in card 358, 0: none


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


def arm_of(u):
    return tuple(u.sim.data.xpos[i].copy() for i in (u.shoulder_id, u.elbow_id, u.wrist_id))


def rings_at(u):
    p = u.sleeve.positions().reshape(u.sleeve.N_ALONG, u.sleeve.N_AROUND, 3)
    return p


class Round:
    """Works with any hand that has ``toward(goal)``; here the ideal one."""

    def __init__(self, u, teacher, hand, v):
        self.u, self.t, self.hand, self.v, self.phase, self.n = u, teacher, hand, v, 'on', 0
        self.path, self.k, self.tried = None, 0, 0

    def cuff_past(self):
        """How far (m) the middle of the narrow end is past the elbow, up the upper arm; negative on the forearm."""
        s, e, w = arm_of(self.u)
        c = rings_at(self.u)[-1].mean(axis=0) - e
        up, along = unit(s - e), unit(w - e)
        return float(c @ up) if c @ up > c @ along else -float(c @ along)

    def take(self, points):
        sl = self.u.sleeve
        self.hand.jump(sl.positions()[points[len(points) // 2]])
        sl.hold(points, self.hand.hand)

    def action(self):
        u, v, sl = self.u, self.v, self.u.sleeve
        self.n += 1
        s, e, w = arm_of(u)
        up, along = unit(s - e), unit(w - e)
        if self.phase == 'on':
            top = rings_at(u)[0].mean(axis=0) - e
            stuck = self.t.held > 15 and top @ up > 0.02
            if (top @ up > v['past'] or stuck) and self.t.thread is None and self.cuff_past() < 0.03:
                sl.release()
                r = max(float(u.sim.model.geom_size[g][0]) for g in u.human_geoms if u.sim.model.body(u.sim.model.geom_bodyid[g]).name.endswith('left_forearm'))
                bend = unit(-(up + along))                              # away from the inside of the elbow
                side = dict(bend=bend, top=np.array([0, 0, 1.0]), lateral=unit(np.cross(up, along)) * np.sign(np.cross(up, along) @ (s - u.sim.data.body('human/chest').xpos)))[v['side']]
                off = unit(side - (side @ along) * along)               # square to the forearm
                off2 = unit(side - (side @ up) * up)                    # square to the upper arm
                self.take(sl.points('cuff', off))
                a = self.hand.hand.copy()
                d = r + v['out']
                self.path = [a + v['out'] * off, e + d * off + 0.02 * along, e + d * bend - v['beyond'] * unit(up + along) * 0, e + d * off2 + v['up'] * up]
                self.phase, self.k, self.goal = 'round', 0, a
            else:
                return self.t.action()
        if self.phase == 'round':
            target = self.path[self.k]
            step = v['speed'] * 0.1 * (1.0 if u.cloth_force_newtons < v['hold'] else -0.5 if u.cloth_force_newtons > v['hold'] + 1 else 0.0)
            x = target - self.goal
            self.goal = self.goal + unit(x) * min(step, np.linalg.norm(x))
            if np.linalg.norm(target - self.goal) < 0.003:
                self.k += 1
            self.since = getattr(self, 'since', 0) + 1
            if self.k >= len(self.path) or self.since > 150:
                sl.let_go()
                self.phase = 'up'
                self.take(sl.points('top', (0, 0, 1)))
                self.goal = self.hand.hand.copy()
            else:
                return self.hand.toward(self.goal)
        if self.phase == 'up':
            from tools.dressing_path.ring import ring_up
            if ring_up(u)[0] < 0.65:
                f = u.cloth_force_newtons
                step = v['speed'] * 0.1 * (1.0 if f < v['hold'] else -0.5 if f > v['hold'] + 1 else 0.0)
                end = s + 0.05 * up + [0, 0, 0.06]
                x = end - self.goal
                self.goal = self.goal + unit(x) * min(step, np.linalg.norm(x))
            return self.hand.toward(self.goal)


def way_of(way):
    name, *more = way.split('|')
    v = dict(ROUND)
    for m in more:
        k, x = m.split('=')
        v[k] = x if k == 'side' else float(x)
    return name, v


def episode(job, watch=None):
    from tools.compare.sleeve import OURS
    from tools.dressing_path.ring import ring_up
    from tools.dressing_path.run import ROBOTS
    from tools.dressing_path.teacher import bend, raised
    from tools.thick_arms.hand import IdealHand, two_grips
    from tools.tuned_script import run as script
    group, way, person = job
    t0, (name, v) = time.time(), way_of(way)
    row, hand = dict(group=group, way=way, person=person, error=''), None
    try:
        change = {}
        if v['friction']:
            change['FRICTION'] = v['friction']
        if v['wide'] != 1:
            change.update(BASE_RADIUS=0.11 * v['wide'], CUFF_RADIUS=0.075 * v['wide'])
        two_grips(ROBOTS[person % 5], 'nominal' if group == 'usual' else group, change)
        text = '|'.join(m for m in OURS.split('|') if not m.startswith(('longer', 'look', 'room', 'climb', 'fit', 'thick', 'keep')))      # what belongs to the robot's arm is not needed
        env, text, _ = script.begin(ROBOTS[person % 5], 'nominal' if group == 'usual' else group, text + '|healthy=1|wrong=%g|room=0|longer=%d' % (v['wrong'], v['longer']) + ('|thick=1' if v['thick'] else '') + ('|keep=1' if v['thick'] == 1 else ''), person, script.HAND)
        u = env.unwrapped
        t = script.teacher_with(u, script.HAND, text, person)
        u.sleeve.garment = u.sleeve.from_hand = None
        hand = IdealHand(u)
        t._move = lambda err, d: hand.toward(hand.hand + err)
        t.room = None
        m = Round(u, t, hand, v) if name == 'round' else t
        peak, at, steps, round_n, where = 0.0, 0, 0, 0.0, ''
        a0 = arm_of(u)
        while True:
            _, _, term, trunc, info = env.step(np.clip(m.action(), -1, 1))
            steps += 1
            f = info['cloth_force_on_human_newtons']
            if f > peak:
                peak, at, where = f, steps, getattr(m, 'phase', '')
            if getattr(m, 'phase', '') == 'round':
                round_n = max(round_n, f)
            if watch:
                watch(u, m, steps)
            if term or trunc:
                break
        up = float(ring_up(u)[0])
        row.update(good=int(script.good(round(up, 3), round(peak, 2))), share=round(up, 3), peak_n=round(peak, 2), steps=steps, at=at, phase_at=where, round_n=round(round_n, 2), cuff_past=round(Round(u, t, hand, v).cuff_past(), 3),
                   bend=round(bend(*a0)), raised=round(raised(*a0[:2])), gender=u.gender, size_mm=round(1000 * script.arm_radius(u), 1))
    except Exception as x:                                                                               # noqa: BLE001
        script._ENVS.clear()
        row.update(good=0, error='%s: %s' % (type(x).__name__, str(x)[:100]))
    finally:
        if hand:
            u.sleeve.hold_again()
            hand.restore()
    return dict(row, seconds=round(time.time() - t0))


def several(jobs):
    return [episode(j) for j in jobs]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True, help='group:first-last, ; between')
    a.add_argument('--ways', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--least', type=float, default=0, help='only arms from this radius on, mm (men at 1.3 times)')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    jobs = []
    for part in a.people.split(';'):
        g, r = part.split(':')
        who = people_of(r)
        assert max(who) < 500000, 'used people only'
        for k in range(5):
            for w in a.ways.split(';'):
                v = [(g, w, p) for p in who if p % 5 == k]
                jobs += [v[i:i + 6] for i in range(0, len(v), 6)]
    rows = []
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for some in pool.imap_unordered(several, [j for j in jobs if j]):
            w.writerows(some)
            f.flush()
            rows += some
    summary(rows, a.least)


def summary(rows, least=0):
    for g in dict.fromkeys(r['group'] for r in rows):
        for w in dict.fromkeys(r['way'] for r in rows):
            v = [r for r in rows if r['group'] == g and r['way'] == w and float(r.get('size_mm') or 999) >= least]
            if v:
                x = [r for r in v if not r['error']]
                print('%-18s %-60s good %d of %d | over 10 N %d | not up %d | errors %d | median force %.1f | cuff past the elbow %d' % (g, w, sum(int(r['good']) for r in v), len(v), sum(float(r['peak_n']) > 10 for r in x), sum(float(r['share']) < 0.6 for r in x), len(v) - len(x),
                      np.median([float(r['peak_n']) for r in x] or [0]), sum(float(r['cuff_past']) > 0 for r in x)))


if __name__ == '__main__':
    main()
