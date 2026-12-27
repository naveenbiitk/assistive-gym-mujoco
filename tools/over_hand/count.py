"""Where each ring of the sleeve leaves the arm, read after every physics step (hub card #516). The count is card #512's (tools/firm_contacts/through.py) with the laptop's rule for a good run; all rings at once."""
import os

import numpy as np

from assistive_mujoco.core.sim import Simulator

class TooHard(Exception):
    """OVER_HAND_STOP=25: a practice run ends where the cloth presses with more (N); it is a miss at 10 and at 15 N either way."""


FAR, MOST = 5.0, 1                                                         # cm from the finger tips; rings that may leave further up


def crossings(rings, line):
    """For every ring (rings x points x 3), the sum with signs of the crossings of the line through the surface that spans it from its middle, and the crossing nearest to the line's end, as (piece + place on it).
    The same sum as tools/dressing_path/ring.py, all rings and pieces at once."""
    c = rings.mean(axis=1, keepdims=True)
    P = rings - c
    Q = np.roll(P, -1, axis=1)
    n = np.cross(P, Q)
    net, last = np.zeros(len(rings), int), np.full(len(rings), -1.0)
    for k, (a, b) in enumerate(zip(line[:-1], line[1:])):
        d, r = a - b, a - c
        det = n @ d
        ok = np.abs(det) >= 1e-15
        by = np.where(ok, det, 1.0)
        t, u, v = (n * r).sum(-1) / by, (np.cross(r, Q) @ d) / by, (np.cross(P, r) @ d) / by
        hit = ok & (t >= 0) & (t < 1) & (u >= 0) & (v > 0) & (u + v <= 1)
        net += np.where(hit, np.sign(det), 0).sum(axis=1).astype(int)
        last = np.maximum(last, np.where(hit, k + t, -1.0).max(axis=1))
    return net, last


class Rings:
    """After every physics step: which rings have the arm in them, and where on the arm each had it last."""

    def __init__(self):
        self.u, self.trace, self.of = None, os.environ.get('OVER_HAND_TRACE'), {}
        self.stop, self.tick = float(os.environ.get('OVER_HAND_STOP') or 0), 0

    def begin(self, u, teacher):
        n = u.sleeve.N_ALONG
        self.u, self.teacher, self.now, self.last, self.count, self.rows, self.most, self.each, self.then = u, teacher, np.zeros(n, bool), np.full(n, np.nan), 0, [], {}, [], None
        self.body = np.array(u.sleeve.body_of)
        self.read(u.sim)

    def read(self, sim):
        from tools.sleeve_off import run as off
        u = self.u
        if u is None or u.sim is not sim:
            return
        line = np.array(ARM_LINE(u))
        p = sim.data.xpos[self.body].reshape(u.sleeve.N_ALONG, u.sleeve.N_AROUND, 3)
        net, at = crossings(p, line)
        on = net != 0
        if on.any():
            long = np.linalg.norm(np.diff(line, axis=0), axis=1)
            to_tip = np.append(np.cumsum(long[::-1])[::-1], 0.0)
            k = np.minimum(at[on].astype(int), len(long) - 1)
            self.last[on] = 100 * (to_tip[k] - (at[on] - k) * long[k])
        self.now = on
        self.tick += 1
        if self.stop and self.tick % 8 == 0 and self.pressed(sim) > self.stop:
            raise TooHard('stopped: over %g N' % self.stop)
        if self.trace:
            self.see(sim, p, line, off)

    def pressed(self, sim):
        m, d = sim.model, sim.data
        if id(m) not in self.of:
            self.of[id(m)] = np.array([m.body(int(b)).name.startswith('human/') for b in m.geom_bodyid])
        c = d.contact
        geom = c.geom
        k = np.flatnonzero((c.flex >= 0).any(axis=1) & (c.efc_address >= 0) & (geom >= 0).any(axis=1))
        return float(d.efc_force[c.efc_address[k[self.of[id(m)][geom[k].max(axis=1)]]]].sum())

    def see(self, sim, p, line, off):
        m, d = sim.model, sim.data
        c = d.contact
        geom = c.geom
        human = getattr(self, 'human', {}).get(id(m))
        if human is None:
            human = [m.body(int(b)).name for b in m.geom_bodyid]
            self.human = {id(m): human}
        by, each, others = {}, [], {}
        for i in np.flatnonzero((c.flex >= 0).any(axis=1) & (c.efc_address >= 0) & (geom >= 0).any(axis=1)):
            name = human[int(geom[i].max())]
            if name.startswith('human/'):
                by[name[6:]] = by.get(name[6:], 0.0) + float(d.efc_force[c.efc_address[i]])
                each.append((float(d.efc_force[c.efc_address[i]]), name[6:], int(c.vert[i].max()), int(c.elem[i].max()), 1000 * float(c.dist[i]), np.round(c.pos[i], 4).tolist(), np.round(c.frame[i, :3], 3).tolist()))
            else:
                others[name.split('/')[-1]] = round(others.get(name.split('/')[-1], 0.0) + float(d.efc_force[c.efc_address[i]]), 2)
        if sum(by.values()) > sum(self.most.values()):
            self.most, self.each = by, sorted(each, key=lambda x: -x[0])[:8]
            self.then = dict(pull=round(self.u.sleeve.pull(), 2), line=np.round(line, 4).tolist(), points=np.round(p, 4).tolist(), vel=[round(float(np.linalg.norm(d.cvel[b][3:])), 2) for b in (self.u.elbow_id, self.u.wrist_id)])
        self.count += 1
        if self.count % max(1, round(0.1 / m.opt.timestep)) == 0:
            self.rows.append(dict(t=round(self.count * m.opt.timestep, 2), phase=self.teacher.__dict__.get('phase', ''), pull=round(self.u.sleeve.pull(), 2), on=int(self.now.sum()), press={k: round(v, 2) for k, v in self.most.items() if v > 0.05},
                                  ee=[round(float(x), 3) for x in d.site_xpos[self.u.ee_site]], line=np.round(line, 3).tolist(), ring=np.round(p.mean(axis=1), 3).tolist(), points=np.round(p, 3).tolist(), each=self.each, then=self.then, others=others, held=np.round(d.mocap_pos[self.u.sleeve.hand2], 3).tolist()))
            self.most, self.each, self.then = {}, [], None

    def end(self):
        self.u = None
        places = ['on' if a else '-' if np.isnan(x) else round(float(x), 1) for a, x in zip(self.now, self.last)]
        return places, sum(isinstance(x, float) and x > FAR for x in places)


RINGS = Rings()
ARM_LINE = None


def install():
    global ARM_LINE
    if getattr(Simulator, 'over_hand', None):
        return
    from tools.sleeve_off import run as off
    ARM_LINE, step = off.arm_line, Simulator.physics_step

    def with_rings(self):
        step(self)
        RINGS.read(self)
    Simulator.physics_step, Simulator.over_hand = with_rings, True
